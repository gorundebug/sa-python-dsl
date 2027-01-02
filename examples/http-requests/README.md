# Native HTTP requests and configuration properties

The service exposes a read operation (GET with an alphanumeric quote identifier) and a submit operation (POST with a JSON quote). Both enter the graph through HTTP Input, normalize the text, preserve the request identifier, and return a correlated response.

The client routes under `/client` use the corresponding HTTP Sink to invoke those endpoints over the real listener. The client entries also return the correlated result. The SDK owns the transport request lifecycle and the shared native client. The handlers map requests and responses, use bound request values, and register the source result callback before collecting into the graph.

`NormalizeQuote` reads the typed `prefix` property from the maker's configuration, with an empty default. The fixture sets `prefix: "READ: "` for the GET server normalization in the ordinary runtime configuration file. The POST normalization uses the default. Sink makers read `base_url` with a local default and use the endpoint's configured path.

Generate the target from `project.py` and run the live acceptance with the generated project directory:

```sh
export DEPENDENCY_PROXY_DIR="$HOME/.servicegen/dependency-proxy" # Optional local dependency cache
./run-live.sh go /absolute/path/to/generated/quotehttp
```

The six targets are `go`, `python`, `typescript`, `rust`, `cpp-userver`, and `cpp-coro`. The acceptance sends concurrent GET and POST requests both directly and through the client paths, checking the result identity, normalized payload and the configured/default property values. All builds and requests run in containers.
