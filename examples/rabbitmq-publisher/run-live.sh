#!/bin/sh
set -eu
project=$(CDPATH= cd -- "${1:?Pass the generated project directory}" && pwd)
example=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
service="$project/eventprocessor"
name="sa-rabbitmq-publisher-$$"
cp -R "$example/typescript/." "$service/"
cp -R "$example/event_api/." "$project/event_api/"
export RABBITMQ_DEFAULT_USER=example RABBITMQ_DEFAULT_PASS=example-local-only EVENTS_USERNAME=example EVENTS_PASSWORD=example-local-only
cat > "$project/docker-compose.rabbit-test.yml" <<'YAML'
services:
  eventprocessor:
    ports: !reset []
  rabbitmq:
    ports: !reset []
YAML
cleanup() {
    status=$?
    if [ "$status" -ne 0 ]; then
        (cd "$project" && docker compose -p "$name" -f docker-compose.yml -f docker-compose.rabbit-test.yml logs --no-color eventprocessor rabbitmq) || true
    fi
    (cd "$project" && docker compose -p "$name" -f docker-compose.yml -f docker-compose.rabbit-test.yml --profile rabbitmq down --volumes) || true
    rm -f "$project/docker-compose.rabbit-test.yml"
}
trap cleanup EXIT
make -C "$service" docker-build EVENT_API_SOURCE_CONTEXT=../event_api
make -C "$project" -f Makefile -f - rabbit-test RABBIT_TEST_PROJECT="$name" RABBIT_TEST_SOURCE="$example" <<'MAKE'
.PHONY: rabbit-test
rabbit-test:
	docker compose -p "$(RABBIT_TEST_PROJECT)" -f docker-compose.yml -f docker-compose.rabbit-test.yml --profile rabbitmq up -d --wait rabbitmq
	docker compose -p "$(RABBIT_TEST_PROJECT)" -f docker-compose.yml -f docker-compose.rabbit-test.yml up -d --no-build --no-deps eventprocessor
	docker build --add-host host.docker.internal:host-gateway --build-arg DEPENDENCY_DOCKER_REGISTRY="$${DEPENDENCY_DOCKER_REGISTRY:-docker.io}" --build-arg DEPENDENCY_APT_DEBIAN_URL="$${DEPENDENCY_APT_DEBIAN_URL:-}" --build-arg DEPENDENCY_APT_DEBIAN_SECURITY_URL="$${DEPENDENCY_APT_DEBIAN_SECURITY_URL:-}" --build-arg PIP_INDEX_URL="$(if $(DEPENDENCY_PROXY_DOCKER_BASE),$(DEPENDENCY_PROXY_DOCKER_BASE)/pypi-proxy/simple,https://pypi.org/simple)" --build-arg PIP_TRUSTED_HOST="$(if $(DEPENDENCY_PROXY_DOCKER_BASE),$(DEPENDENCY_PROXY_DOCKER_HOST),)" -t sa-rabbitmq-acceptance:local -f "$(RABBIT_TEST_SOURCE)/Dockerfile.acceptance" "$(RABBIT_TEST_SOURCE)"
	docker run --rm --network "$(RABBIT_TEST_PROJECT)_app_net" sa-rabbitmq-acceptance:local
MAKE
