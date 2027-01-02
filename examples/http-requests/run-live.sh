#!/bin/sh
# Overlay user-owned code, build through generated Docker targets, then test
# the actual service over an isolated generated Compose network.
set -eu
language=${1:?Choose a target from project.py}
export DOCKER_IMAGE_TAG="${DOCKER_IMAGE_TAG:-sa-$language}"
project=$(CDPATH= cd -- "${2:?Pass the generated project directory}" && pwd)
example=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
service="$project/quoteworker"
name="sa-http-$language-$$"
cp -R "$example/$language/." "$service/"
cp -R "$example/quote_api/." "$project/quote_api/"
# This fixture uses one configured property and one omitted property.
if ! grep -Fq '    prefix: "READ: "' "$service/config/config.yaml"; then
    printf '\nstreams:\n  readQuoteNormalization:\n    prefix: "READ: "\n' >> "$service/config/config.yaml"
fi
case "$language" in
go|python|typescript|rust) module_context=QUOTE_API_SOURCE_CONTEXT ;;
cpp-userver|cpp-coro) module_context=MODULE_QUOTE_API_SOURCE_CONTEXT ;;
*) echo "Unsupported example target: $language" >&2; exit 2 ;;
esac
cat > "$project/docker-compose.quote-test.yml" <<'YAML'
services:
  quoteworker:
    ports: !reset []
YAML
cleanup() {
    status=$?
    if [ "$status" -ne 0 ]; then
        (cd "$project" && docker compose -p "$name" -f docker-compose.yml -f docker-compose.quote-test.yml logs --no-color quoteworker) || true
    fi
    (cd "$project" && docker compose -p "$name" -f docker-compose.yml -f docker-compose.quote-test.yml down --volumes) || true
    rm -f "$project/docker-compose.quote-test.yml"
}
trap cleanup EXIT
make -C "$service" docker-build "$module_context=../quote_api"
make -C "$project" -f Makefile -f - quote-test QUOTE_TEST_PROJECT="$name" QUOTE_TEST_SOURCE="$example/acceptance.py" <<'MAKE'
.PHONY: quote-test
quote-test:
	docker compose -p "$(QUOTE_TEST_PROJECT)" -f docker-compose.yml -f docker-compose.quote-test.yml up -d --no-build --no-deps quoteworker
	docker run --rm --network "$(QUOTE_TEST_PROJECT)_app_net" -v "$(QUOTE_TEST_SOURCE):/acceptance.py:ro" "$${DEPENDENCY_DOCKER_REGISTRY:-docker.io}/library/python:3.12-slim-bookworm" python /acceptance.py
MAKE
