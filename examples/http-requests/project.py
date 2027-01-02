"""Read and submit a quote over native HTTP, exercising both connector directions."""
from sa_dsl import CppCoro, CppUserver, Function, Golang, Project, Python, Rust, ServiceModule, TypeScript
from sa_dsl.runtime_contracts import CONTRACT_VERSION

TARGETS = {"go": lambda: Golang(version="1.26.4"), "python": Python, "typescript": TypeScript,
           "rust": Rust, "cpp-userver": CppUserver, "cpp-coro": CppCoro}


def build_project(target="go"):
    project = Project("Quote HTTP", module_version=CONTRACT_VERSION, repo_path="example.com/quotehttp")
    value = project.struct_type("QuoteMessage", transfer_by_value=True, description="ID string (nonempty ASCII alphanumeric), Text string. ID correlates each HTTP request with its graph result.")
    api_module = project.module("quote_api", module_path="example.com/quotehttp/quoteapi", golang_version="1.26.4")
    service = project.service("Quote Worker", language=TARGETS[target](), module=ServiceModule("example.com/quotehttp/quoteworker"))
    api = project.http_connector("Quote API", module=api_module, host="127.0.0.1", port=8080, use_dedicated_listener=False)
    methods = (("Read quote", api.get, "/quote/read", "ReadQuote"), ("Submit quote", api.post, "/quote/submit", "SubmitQuote"))
    for name, method, path, function in methods:
        endpoint = method(name + " endpoint", path=path, function=Function(function,
            description="GET accepts an alphanumeric quote ID in the query and loads its sample quote text. POST accepts the quote record in its JSON body. Return the normalized quote. The client collects the response with the same invocation context."))
        server = service.pipeline(name + " server")
        incoming = server.input(name + " input", endpoint=endpoint, value_type=value)
        normalize = server.map(name + " normalization", source=incoming, value_type=value,
            function=Function("NormalizeQuote", description="Remove surrounding whitespace and convert ASCII letters to upper case. Apply the optional configured prefix."))
        normalize >> incoming
        trigger = method(name + " client endpoint", path="/client" + path, function=Function(function + "Client",
            description="Read the client request and return the response produced by the downstream HTTP call."))
        client = service.pipeline(name + " client")
        entry = client.input(name + " client input", endpoint=trigger, value_type=value)
        sink = client.sink(name + " HTTP call", endpoint=endpoint, source=entry, value_type=value)
        sink >> entry
    return project


project = build_project()
