#!/bin/sh
# Overlay user-owned code, build through generated Docker targets, then test
# the actual service over an isolated generated Compose network.
set -eu
language=${1:?Choose a target from project.py}
export DOCKER_IMAGE_TAG="${DOCKER_IMAGE_TAG:-sa-$language}"
project=$(CDPATH= cd -- "${2:?Pass the generated project directory}" && pwd)
example=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
service="$project/measurementworker"
name="sa-grpc-$language-$$"
cp -R "$example/$language/." "$service/"
cp -R "$example/measurement_api/." "$project/measurement_api/"
case "$language" in
go|python|typescript|rust) module_context=MEASUREMENT_API_SOURCE_CONTEXT ;;
cpp-userver|cpp-coro) module_context=MODULE_MEASUREMENT_API_SOURCE_CONTEXT ;;
*) echo "Unsupported example target: $language" >&2; exit 2 ;;
esac
cat > "$project/docker-compose.grpc-test.yml" <<'YAML'
services:
  measurementworker:
    ports: !reset []
YAML
cleanup() {
    status=$?
    if [ "$status" -ne 0 ]; then
        (cd "$project" && docker compose -p "$name" -f docker-compose.yml -f docker-compose.grpc-test.yml logs --no-color measurementworker) || true
    fi
    (cd "$project" && docker compose -p "$name" -f docker-compose.yml -f docker-compose.grpc-test.yml down --volumes) || true
    rm -f "$project/docker-compose.grpc-test.yml"
}
trap cleanup EXIT
make -C "$service" docker-build "$module_context=../measurement_api"
make -C "$project" -f Makefile -f - grpc-test GRPC_TEST_PROJECT="$name" GRPC_TEST_SOURCE="$example" <<'MAKE'
.PHONY: grpc-test
grpc-test:
	docker compose -p "$(GRPC_TEST_PROJECT)" -f docker-compose.yml -f docker-compose.grpc-test.yml up -d --no-build --no-deps measurementworker
	docker build --add-host host.docker.internal:host-gateway --build-arg DEPENDENCY_DOCKER_REGISTRY="$${DEPENDENCY_DOCKER_REGISTRY:-docker.io}" --build-arg PIP_INDEX_URL="$(if $(DEPENDENCY_PROXY_DOCKER_BASE),$(DEPENDENCY_PROXY_DOCKER_BASE)/pypi-proxy/simple,https://pypi.org/simple)" --build-arg PIP_TRUSTED_HOST="$(if $(DEPENDENCY_PROXY_DOCKER_BASE),$(DEPENDENCY_PROXY_DOCKER_HOST),)" -t sa-grpc-acceptance:local -f "$(GRPC_TEST_SOURCE)/Dockerfile.acceptance" "$(GRPC_TEST_SOURCE)"
	docker run --rm --network "$(GRPC_TEST_PROJECT)_app_net" sa-grpc-acceptance:local
MAKE
