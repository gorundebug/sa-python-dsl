#!/bin/sh
# Overlay the handlers of a language on a generated project, build it and run
# the live test, all in containers: run-live.sh <language> <generated project>
set -eu
language=${1:?Choose a language of project.py}
generated=$(CDPATH= cd -- "${2:?Pass the generated project directory}" && pwd)
example=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
workspace=$(CDPATH= cd -- "$example/../../.." && pwd)
name="sa-transactions-$language-$$"

case "$language" in
go)
    image=${SA_TRANSACTION_GO_IMAGE:-golang:1.26.4-bookworm}
    dsn="postgres://postgres@$name:5432/transfers?sslmode=disable"
    set -- -e "GOPROXY=${GOPROXY:-https://proxy.golang.org,direct}" -e "GOSUMDB=${GOSUMDB:-sum.golang.org}" \
        -e GOWORK=off -e GOTOOLCHAIN=local -v sa-example-go-mod:/go/pkg/mod -v sa-example-go-build:/root/.cache/go-build \
        -v "$workspace/servicelib:/sdk:ro"
    check='cd transferworker; cp -r /overlay/internal/. internal/
        test -z "$(gofmt -l /overlay | tee /dev/stderr)"
        go mod edit -replace github.com/gorundebug/servicelib=/sdk
        go vet -mod=mod ./...
        go test -mod=mod -race -count=1 -timeout=120s ./...'
    ;;
python)
    # The image has the dependencies of the SDK: make -C pyservicelib build-test-image
    image=${SA_TRANSACTION_PYTHON_IMAGE:-pyservicelib-test}
    dsn="postgresql://postgres@$name:5432/transfers"
    set -- -v "$workspace/pyservicelib:/sdk:ro"
    check='cd transferworker; cp -r /overlay/. .
        PYTHONPATH=src:/sdk/src python -m pytest -q -p no:cacheprovider tests/test_live_transfers.py'
    ;;
rust)
    # The image has the toolchain and the configured registry: make -C rustservicelib docker-build DOCKER_TARGET=toolchain
    image=${SA_TRANSACTION_RUST_IMAGE:-rustservicelib-toolchain}
    dsn="postgresql://postgres@$name:5432/transfers"
    set -- -e "ACCOUNTS_CONNECTION_STRING=$dsn" -e CARGO_TARGET_DIR=/target \
        -v sa-example-cargo-registry:/usr/local/cargo/registry -v sa-example-cargo-target:/target \
        -v "$workspace/rustservicelib:/sdk:ro"
    check='cd transferworker; cp -r /overlay/. .
        sed -i "s/let _ = makers;/calls::install_call_makers(makers);/; \$ a mod calls;" src/internal/app/service.rs
        sed -i "s#^servicelib-gorundebug = .*#servicelib-gorundebug = { path = \"/sdk\" }#" Cargo.toml
        cargo test -- --nocapture'
    ;;
typescript)
    # The image has the SDK and its dependencies: make -C tsservicelib docker-build DOCKER_TARGET=build
    image=${SA_TRANSACTION_TYPESCRIPT_IMAGE:-tsservicelib-test}
    dsn="postgresql://postgres@$name:5432/transfers"
    set -- -e "ACCOUNTS_CONNECTION_STRING=$dsn"
    check='cp -r /overlay/. transferworker/
        ln -s /workspace/node_modules node_modules
        mkdir -p transferworker/node_modules/@gorundebug
        ln -s /workspace transferworker/node_modules/@gorundebug/tsservicelib
        cd transferworker
        npm_config_update_notifier=false npx --no-install tsc --build tsconfig.test.json
        node --conditions=test --test --enable-source-maps "dist-test/test/**/*.test.js"'
    ;;
cpp-userver)
    # The image has the toolchain: make -C cppservicelib test-postgresql builds it and fills its Conan cache
    image=${SA_TRANSACTION_CPP_USERVER_IMAGE:-cppservicelib-build}
    dsn="postgresql://postgres@$name:5432/transfers"
    set -- -e "ACCOUNTS_CONNECTION_STRING=$dsn" -e CPPSERVICELIB_ENABLE_POSTGRESQL=True -e CCACHE_DIR=/ccache \
        -e CMAKE_BUILD_PARALLEL_LEVEL="${CMAKE_BUILD_PARALLEL_LEVEL:-4}" -v sa-example-cpp-userver-ccache:/ccache \
        -v "${SA_TRANSACTION_CPP_USERVER_CONAN:-cppservicelib_cppservicelib-conan2}:/conan" -v "$workspace/cppservicelib:/sdk:ro"
    check='cp -r /overlay/. transferworker/; cd transferworker
        printf "\ninclude(live/live_test.cmake)\n" >> CMakeLists.txt
        bash /sdk/scripts/conan-install.sh Debug /build/conan
        cmake -S . -B /build/service -G Ninja -DCMAKE_BUILD_TYPE=Debug -DFETCH_CPP_DEPENDENCIES=OFF \
            -DSERVICELIB_SOURCE_DIR=/framework -DCMAKE_TOOLCHAIN_FILE="$(cat /build/conan/toolchain.path)" \
            -DCMAKE_CXX_COMPILER_LAUNCHER=ccache
        cmake --build /build/service
        ctest --test-dir /build/service --output-on-failure
        /build/service/live_transfers'
    ;;
cpp-coro)
    # The image has the toolchain: make -C cppcoroservicelib test-postgresql builds it and fills its Conan cache
    image=${SA_TRANSACTION_CPP_CORO_IMAGE:-cppcoroservicelib-conan-build}
    dsn="postgresql://postgres@$name:5432/transfers"
    set -- -e "ACCOUNTS_CONNECTION_STRING=$dsn" -e SERVICELIB_SOURCE_DIR=/framework -e CONAN_HOME=/conan -e CCACHE_DIR=/ccache \
        -e DEPENDENCY_CONAN_REMOTE_URL -e DEPENDENCY_GITHUB_RAW_URL \
        -e CMAKE_BUILD_PARALLEL_LEVEL="${CMAKE_BUILD_PARALLEL_LEVEL:-4}" -v sa-example-cpp-coro-ccache:/ccache \
        -v "${SA_TRANSACTION_CPP_CORO_CONAN:-cppcoroservicelib-conan2}:/conan" -v "$workspace/cppcoroservicelib:/sdk:ro"
    check='cp -r /overlay/. transferworker/; cd transferworker
        printf "\ninclude(live/live_test.cmake)\n" >> CMakeLists.txt
        mkdir /framework; tar -C /sdk --exclude=./build --exclude=./.git -cf - . | tar -C /framework -xf - # Conan writes there
        bash scripts/conan-install.generated.sh Debug /build/conan
        cmake -S . -B /build/service -G Ninja -DCMAKE_BUILD_TYPE=Debug -DFETCH_CPP_DEPENDENCIES=OFF \
            -DSERVICELIB_SOURCE_DIR=/framework -DCMAKE_TOOLCHAIN_FILE="$(cat /build/conan/toolchain.path)" \
            -DCMAKE_CXX_COMPILER_LAUNCHER=ccache
        cmake --build /build/service
        ctest --test-dir /build/service --output-on-failure
        /build/service/live_transfers'
    ;;
*) echo "No handlers for $language" >&2; exit 2 ;;
esac

cleanup() { docker rm -f "$name" >/dev/null 2>&1 || true; docker network rm "$name" >/dev/null 2>&1 || true; }
trap cleanup EXIT INT TERM
docker network create "$name" >/dev/null
docker run -d --rm --name "$name" --network "$name" --tmpfs /var/lib/postgresql/data \
    -v "$example/schema.sql:/docker-entrypoint-initdb.d/schema.sql:ro" \
    -e POSTGRES_HOST_AUTH_METHOD=trust -e POSTGRES_DB=transfers \
    "${SA_TRANSACTION_PG_IMAGE:-postgres:16.4-bookworm}" >/dev/null
# The initialization server does not listen on TCP, so this waits for the final one.
attempt=0
until docker exec "$name" pg_isready -h 127.0.0.1 -U postgres -d transfers >/dev/null 2>&1; do
    attempt=$((attempt + 1)); [ "$attempt" -lt 60 ] || { docker logs "$name" >&2; exit 1; }
    sleep 1
done
docker run --rm --entrypoint bash --network "$name" --add-host host.docker.internal:host-gateway -e "SA_TRANSACTION_PG_DSN=$dsn" "$@" \
    -v "$generated:/generated:ro" -v "$example/$language:/overlay:ro" \
    "$image" -ec "cp -r /generated /work; cd /work; $check"
