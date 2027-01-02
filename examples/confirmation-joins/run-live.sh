#!/bin/sh
# Build the generated service's test image, then run its integration tests on
# the same isolated Compose network as the generated Aerospike service.
set -eu
language=${1:?Choose a target from project.py}
project=$(CDPATH= cd -- "${2:?Pass the generated project directory}" && pwd)
example=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
service="$project/reconciliationworker"
name="sa-confirmation-$language-$$"
image="$name:live"
cp -R "$example/$language/." "$service/"

case "$language" in
go)
    stage='FROM test AS confirmation-live
RUN --mount=type=cache,id=servicegen-go-mod-v1-${TARGETARCH},target=/go/pkg/mod,sharing=locked --mount=type=cache,id=servicegen-go-build-v1-${TARGETARCH},target=/root/.cache/go-build,sharing=locked go test -mod=mod -c -o /workspace/internal/app/confirmation-test ./internal/app'
    command='cd /workspace/internal/app && ./confirmation-test -test.v -test.run ^TestConfirmationJoins$'
    ;;
python)
    stage=''
    image=reconciliationworker-python:test
    command='cd /workspace && uv run --no-sync pytest -v tests/test_confirmations.py'
    ;;
typescript)
    stage=''
    image=reconciliationworker-typescript:test
    command='cd /workspace && corepack pnpm test'
    ;;
rust)
    stage='FROM test AS confirmation-live
RUN --mount=type=cache,id=reconciliationworker-cargo-registry,target=/usr/local/cargo/registry --mount=type=cache,id=reconciliationworker-cargo-git,target=/usr/local/cargo/git --mount=type=cache,id=reconciliationworker-target,target=/workspace/service/target cargo test --test confirmations --no-run --message-format=json > /tmp/confirmation-build.json && binary=$(grep -o '\''"executable":"[^"]*"'\'' /tmp/confirmation-build.json | tail -1 | cut -d '\''"'\'' -f 4) && test -n "$binary" && cp "$binary" /tmp/confirmations-test'
    command='cd /workspace/service && /tmp/confirmations-test --nocapture'
    ;;
cpp-userver|cpp-coro)
    if ! grep -Fq 'include(live/live_test.cmake)' "$service/CMakeLists.txt"; then
        printf '\ninclude(live/live_test.cmake)\n' >> "$service/CMakeLists.txt"
    fi
    case "$language" in
        cpp-userver) cache=confirmationjoins-debug-build-v2 ;;
        cpp-coro) cache=confirmationjoins-epoll-debug-build ;;
    esac
    stage="FROM test-builder AS confirmation-live
RUN --mount=type=cache,id=$cache-\${TARGETARCH},target=/workspace/build,sharing=locked --mount=type=cache,id=servicegen-conan2-\${TARGETARCH},target=/conan,sharing=locked mkdir -p /tmp/live-libs && cp /workspace/build/confirmations_live /tmp/confirmations-test && ldd /workspace/build/confirmations_live | awk '\$3 ~ /^\\/(conan|workspace\\/build)\\// {print \$3}' | xargs -r -I '{}' cp -L '{}' /tmp/live-libs/"
    command='cd /workspace && LD_LIBRARY_PATH=/tmp/live-libs /tmp/confirmations-test'
    ;;
*) echo "Unsupported live test target: $language" >&2; exit 2 ;;
esac

# A fixture-owned Dockerfile uses the generated builder stages and dependency
# settings. It exports the test executable so it can reach real infrastructure.
cat "$service/Dockerfile" > "$service/Dockerfile.confirmation-live"
printf '\n%s\n' "$stage" >> "$service/Dockerfile.confirmation-live"
case "$language" in
cpp-userver|cpp-coro) build_service=cpp-test ;;
*) build_service=reconciliationworker ;;
esac
cat > "$service/docker-compose.confirmation-live.yml" <<YAML
services:
  $build_service:
    image: $image
    build:
      dockerfile: Dockerfile.confirmation-live
      target: confirmation-live
YAML
cat > "$project/docker-compose.confirmation-live.yml" <<'YAML'
services:
  aerospike:
    ports: !reset []
YAML
cleanup() {
    (cd "$project" && docker compose -p "$name" -f docker-compose.yml -f docker-compose.confirmation-live.yml down --volumes) || true
    rm -f "$service/Dockerfile.confirmation-live" "$service/docker-compose.confirmation-live.yml" "$project/docker-compose.confirmation-live.yml"
}
trap cleanup EXIT
if [ "$build_service" = cpp-test ]; then
    make -C "$service" -f Makefile -f - test <<'MAKE'
test:
	docker compose -f docker-compose.cmake.generated.yml -f docker-compose.confirmation-live.yml build cpp-test
MAKE
elif [ -n "$stage" ]; then
    make -C "$service" test COMPOSE_CHECKS='docker compose -f docker-compose.generated.yml -f docker-compose.confirmation-live.yml'
else
    make -C "$service" test
fi
# Use the generated make environment so infrastructure images use the same local registry as service builds.
make -C "$project" -f Makefile -f - confirmation-infrastructure CONFIRMATION_PROJECT="$name" <<'MAKE'
.PHONY: confirmation-infrastructure
confirmation-infrastructure:
	docker compose -p "$(CONFIRMATION_PROJECT)" -f docker-compose.yml -f docker-compose.confirmation-live.yml up -d --wait aerospike
MAKE
docker run --rm --network "${name}_app_net" -e SA_CONFIRMATION_LIVE=1 --entrypoint /bin/sh "$image" -ec "$command"
