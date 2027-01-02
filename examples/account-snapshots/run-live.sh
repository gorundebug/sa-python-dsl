#!/bin/sh
# Build the generated service's test image, then run its integration tests on
# the same isolated Compose network as the fixture PostgreSQL service.
set -eu
language=${1:?Choose a target from project.py}
project=$(CDPATH= cd -- "${2:?Pass the generated project directory}" && pwd)
example=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
service="$project/snapshotworker"
name="sa-snapshot-$language-$$"
image="$name:live"
cp -R "$example/$language/." "$service/"

case "$language" in
go)
    stage='FROM test AS snapshot-live
RUN --mount=type=cache,id=servicegen-go-mod-v1-${TARGETARCH},target=/go/pkg/mod,sharing=locked --mount=type=cache,id=servicegen-go-build-v1-${TARGETARCH},target=/root/.cache/go-build,sharing=locked go test -mod=mod -c -o /workspace/internal/app/snapshot-test ./internal/app'
    command='cd /workspace/internal/app && ./snapshot-test -test.v -test.run ^TestAccountSnapshots$'
    ;;
python)
    stage=''
    image=snapshotworker-python:test
    command='cd /workspace && uv run --no-sync pytest -v tests/test_snapshots.py'
    ;;
typescript)
    stage=''
    image=snapshotworker-typescript:test
    command='cd /workspace && corepack pnpm test'
    ;;
rust)
    stage='FROM test AS snapshot-live
RUN --mount=type=cache,id=snapshotworker-cargo-registry,target=/usr/local/cargo/registry --mount=type=cache,id=snapshotworker-cargo-git,target=/usr/local/cargo/git --mount=type=cache,id=snapshotworker-target,target=/workspace/service/target cargo test --test snapshots --no-run --message-format=json > /tmp/snapshot-build.json && binary=$(grep -o '\''"executable":"[^"]*"'\'' /tmp/snapshot-build.json | tail -1 | cut -d '\''"'\'' -f 4) && test -n "$binary" && cp "$binary" /tmp/snapshots-test'
    command='cd /workspace/service && /tmp/snapshots-test --nocapture'
    ;;
cpp-userver|cpp-coro)
    if ! grep -Fq 'include(live/live_test.cmake)' "$service/CMakeLists.txt"; then
        printf '\ninclude(live/live_test.cmake)\n' >> "$service/CMakeLists.txt"
    fi
    case "$language" in
        cpp-userver) cache=accountsnapshots-debug-build-v2 ;;
        cpp-coro) cache=accountsnapshots-epoll-debug-build ;;
    esac
    stage="FROM test-builder AS snapshot-live
RUN --mount=type=cache,id=$cache-\${TARGETARCH},target=/workspace/build,sharing=locked --mount=type=cache,id=servicegen-conan2-\${TARGETARCH},target=/conan,sharing=locked mkdir -p /tmp/live-libs && cp /workspace/build/snapshots_live /tmp/snapshots-test && ldd /workspace/build/snapshots_live | awk '\$3 ~ /^\\/(conan|workspace\\/build)\\// {print \$3}' | xargs -r -I '{}' cp -L '{}' /tmp/live-libs/"
    command='cd /workspace && LD_LIBRARY_PATH=/tmp/live-libs /tmp/snapshots-test'
    ;;
*) echo "Unsupported live test target: $language" >&2; exit 2 ;;
esac

# A fixture-owned Dockerfile uses the generated builder stages and dependency
# settings. It exports the test executable so it can reach real infrastructure.
cat "$service/Dockerfile" > "$service/Dockerfile.snapshot-live"
printf '\n%s\n' "$stage" >> "$service/Dockerfile.snapshot-live"
case "$language" in
cpp-userver|cpp-coro) build_service=cpp-test ;;
*) build_service=snapshotworker ;;
esac
cat > "$service/docker-compose.snapshot-live.yml" <<YAML
services:
  $build_service:
    image: $image
    build:
      dockerfile: Dockerfile.snapshot-live
      target: snapshot-live
YAML
cat > "$project/docker-compose.snapshot-live.yml" <<YAML
services:
  snapshotdb:
    image: \${DEPENDENCY_DOCKER_REGISTRY:-docker.io}/library/postgres:16.4-bookworm
    environment:
      POSTGRES_HOST_AUTH_METHOD: trust
      POSTGRES_DB: snapshots
    tmpfs:
      - /var/lib/postgresql/data
    volumes:
      - "$example/schema.sql:/docker-entrypoint-initdb.d/schema.sql:ro"
    networks: [app_net]
    healthcheck:
      test: [CMD, pg_isready, -h, 127.0.0.1, -U, postgres, -d, snapshots]
      interval: 2s
      retries: 30
YAML
cleanup() {
    (cd "$project" && docker compose -p "$name" -f docker-compose.yml -f docker-compose.snapshot-live.yml down --volumes) || true
    rm -f "$service/Dockerfile.snapshot-live" "$service/docker-compose.snapshot-live.yml" "$project/docker-compose.snapshot-live.yml"
}
trap cleanup EXIT
if [ "$build_service" = cpp-test ]; then
    make -C "$service" -f Makefile -f - test <<'MAKE'
test:
	docker compose -f docker-compose.cmake.generated.yml -f docker-compose.snapshot-live.yml build cpp-test
MAKE
elif [ -n "$stage" ]; then
    make -C "$service" test COMPOSE_CHECKS='docker compose -f docker-compose.generated.yml -f docker-compose.snapshot-live.yml'
else
    make -C "$service" test
fi
# Use the generated make environment so infrastructure images use the same local registry as service builds.
make -C "$project" -f Makefile -f - snapshot-infrastructure SNAPSHOT_PROJECT="$name" <<'MAKE'
.PHONY: snapshot-infrastructure
snapshot-infrastructure:
	docker compose -p "$(SNAPSHOT_PROJECT)" -f docker-compose.yml -f docker-compose.snapshot-live.yml up -d --wait snapshotdb
MAKE
dsn=postgresql://postgres@snapshotdb:5432/snapshots
if [ "$language" = go ]; then dsn="$dsn?sslmode=disable"; fi
docker run --rm --network "${name}_app_net" -e SA_SNAPSHOT_LIVE=1 -e "ACCOUNTS_CONNECTION_STRING=$dsn" --entrypoint /bin/sh "$image" -ec "$command"
