#!/bin/sh
# Overlay only user-owned handlers and tests, then use generated test targets.
set -eu
language=${1:?Choose a target from project.py}
project=$(CDPATH= cd -- "${2:?Pass the generated project directory}" && pwd)
example=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
case "$language" in
go|python|typescript|rust|cpp-coro|cpp-userver) ;;
*) echo "Unsupported example target: $language" >&2; exit 2 ;;
esac
cp -R "$example/$language/." "$project/quoteworker/"
case "$language" in
cpp-coro|cpp-userver)
    if ! grep -Fq 'include(live/live_test.cmake)' "$project/quoteworker/CMakeLists.txt"; then
        printf '\ninclude(live/live_test.cmake)\n' >> "$project/quoteworker/CMakeLists.txt"
    fi
    ;;
esac
make -C "$project" test
