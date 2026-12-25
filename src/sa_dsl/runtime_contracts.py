"""Runtime behavior of generated business functions that signatures do not show.

The rules hold for all six runtimes; LANGUAGE_NOTES lists where one differs. Every
statement was compared with the SDK sources of CONTRACT_VERSION. The examples are
copied from the published example projects by scripts/sync_runtime_examples.py,
which refuses to run for another SDK version until this file has been reviewed.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

CONTRACT_VERSION = "v0.2.208"
CONTRACT_LANGUAGES = ("go", "python", "typescript", "rust", "cpp-userver", "cpp-coro")

_ALIASES = {
    "golang": "go", "py": "python", "ts": "typescript", "cpp": "cpp-userver",
    "userver": "cpp-userver", "cppuserver": "cpp-userver", "cppcoro": "cpp-coro", "coro": "cpp-coro",
}

_JOIN_CALLS = [
    "Calls for one key never overlap. Calls for different keys may run at the same time, so keep no per-key state in the function object.",
    "Return true when the key is finished: its values are dropped. Return false to wait for more values.",
    "What the function emits continues the request of the value that caused this call. If values of several requests share a key, only that request can get the result.",
    "Values within one input keep arrival order. The whole accumulated set is passed every time, not only the new value.",
    "A value arriving after the key finished starts a new, separate group for that key.",
    "An unfinished group ends after the ttl from the model, extended by every value when renew_ttl is set. If the context of its first value has a deadline, the group ends with that context instead: at its deadline or when it is cancelled.",
    "When a group ends unfinished, the function is called once more with the values collected so far and no error; the returned value is then ignored. Nothing marks this call, and the context may already be done.",
    "A storage failure calls the function with an error and without values.",
]

RUNTIME_CONTRACTS: dict[str, dict[str, Any]] = {
    "multi-join": {
        "behavior": [
            "values[0] holds the primary source; values[1], values[2]... the additional sources in the order the model connects them.",
            "Called for every arriving value once at least one primary value is present. Before that nothing is called, also not when the group ends.",
            *_JOIN_CALLS,
        ],
        "consequence": "To answer at a deadline with what has arrived, connect a Delay branch as one more joined source and finish when its value is present. This does not depend on ttl or on cancellation, after which the caller is already gone.",
    },
    "join": {
        "behavior": [
            "The join type decides when it is called: Inner once both sides have a value, Left once the left side has one, Right once the right side has one, Outer on every value.",
            "An unfinished group that never met this condition ends without a call.",
            *_JOIN_CALLS,
        ],
    },
    "delay": {
        "behavior": [
            "The function returns the duration; the same value is emitted once after it. The caller is not blocked: the value continues in another task.",
            "A zero or negative duration emits immediately, within the call that delivered the value.",
            "The duration configured in the model is not applied automatically. The generated maker receives it in its config argument, and the function must return it.",
            "If the context is cancelled or its deadline passes during the wait, nothing is emitted and the delay error function is not called.",
            "The delay error function is called only when the delay could not be scheduled, for example because the context was already done or the service is stopping. Emit the value there if the process must continue.",
            "An in-process delay does not survive a restart; inside a durable Temporal workflow the workflow timer is used.",
        ],
    },
    "http-endpoint": {
        "behavior": [
            "One HTTP request runs BeginRequest, ConsumeMessage, then waits for Done on the result context, then EndRequest. An Input without a result does not wait.",
            "If BeginRequest fails nothing else is called: write the error response there first.",
            "Register the callback with SetResultCallback before Collect: the result may arrive before Collect returns.",
            "A result reaches its request by the stream ID in the context, so pass on the context you were given. GetMessageID then selects among callbacks of that one request; with one result per request it returns the constant or ID used in SetResultCallback. One request can produce many messages and results: see requestIdentity in servicegen://authoring/endpoint-handlers.",
            "The callback writes the response and calls Done. Without Done the request waits until its context ends. Returning true removes the callback; false keeps it for further results.",
            "EndRequest without an error: the response is written, only clean up. With an error it is the last place to answer.",
        ],
    },
    "grpc-endpoint": {
        "behavior": [
            "Input, all methods: BeginRequest, ConsumeMessage per received message, Eof, then EndRequest. Results come back through SetResultCallback and GetMessageID as in http-endpoint.",
            "Input, unary: call Send on the sender exactly once; that ends the wait, Done has no effect. If the Input has no result, send the response in ConsumeMessage.",
            "Input, server streaming: call Send once per result and return false to keep the callback; call Done after the last one. Without Done the call stays open until its context ends. If results arrive in parallel, count them after sending.",
            "Sink: BeginRequest, ConsumeMessage converts the value and must call Send, HandleResponse for every response, then EndRequest. Unary has one response, server streaming any number.",
            "Sink, unary and server streaming: the call that delivered the value returns only after the last response. Use a task pool or ParallelCall on the incoming link when the rest of the graph must not wait.",
            "Sink results reach the graph only through Collect in HandleResponse. A failed call reaches only EndRequest as an error: nothing continues unless you emit there, to the result with Collect or to the Error stream of this Sink with the error output of the stream context.",
            "The deadline of the context also limits the outgoing call; EndRequest then receives its error.",
        ],
        "exampleNote": "A unary Input. A gRPC Sink is orderservice ProcessOrderItemSink in the same repository.",
    },
}

_ONE_THREAD = "Calls run on one event loop and interleave only at await, so memory needs no locks, but state changed across an await can be changed by another call."
_VALUES_LENGTH = "The list of inputs reaches only to the highest input that has arrived so far: check its length before indexing."
_LAST_CONTEXT = "Difference: with renew_ttl a new value also replaces the context that ends the group, so the deadline of the last value applies, not of the first."
_FINAL_ERROR = "Difference: a failed call stays failed whatever EndRequest does. It can add an error to a successful call, not remove one."

# language -> object kind -> what the common rules do not cover or get wrong for it.
LANGUAGE_NOTES: dict[str, dict[str, list[str]]] = {
    "go": {
        "multi-join": [_VALUES_LENGTH, "Values are interface{}: assert the type of each input."],
        "delay": ["cfg.Duration is in milliseconds; Duration returns time.Duration."],
        "http-endpoint": ["Callbacks and GetMessageID run on other goroutines, concurrently with ConsumeMessage and each other: guard shared state."],
        "grpc-endpoint": [
            "The error EndRequest returns on an Input is the final RPC result: return err unchanged to report a failure, nil turns it into success.",
            "Callbacks run on other goroutines: guard shared state. The Error stream output is sc.ErrorCollect.",
        ],
    },
    "python": {
        "multi-join": [_VALUES_LENGTH, _ONE_THREAD],
        "join": [_ONE_THREAD],
        "delay": ["_config.duration is in milliseconds; duration returns a timedelta. The deadline is in the request_deadline context variable."],
        "http-endpoint": [
            "The result callback must be a plain function, not async: its result is not awaited.",
            "An exception in begin_request or consume_message is answered automatically, unless a response was set: web.HTTPException as it is, any other as 500 with its text. Raise web.HTTPBadRequest for invalid input.",
            "Difference: only done() ends the wait. A request_deadline set in begin_request or a disconnected client does not, so make sure a result always arrives, for example from a Delay branch.",
        ],
        "grpc-endpoint": [
            "What end_request raises on an Input is the final RPC result: raise err to report a failure. Returning normally, as the example does, hides it: the client gets success, and a unary client an empty response.",
            "Here the result callback may be async. The Error stream output is sc.error_collect.",
        ],
    },
    "typescript": {
        "multi-join": [_VALUES_LENGTH, _ONE_THREAD, _LAST_CONTEXT],
        "join": [_ONE_THREAD, _LAST_CONTEXT],
        "delay": ["All durations are numbers in milliseconds."],
        "http-endpoint": [
            "Nothing is written for you: a response you do not end stays open, also after an error in beginRequest.",
        ],
        "grpc-endpoint": [_FINAL_ERROR, "A unary Input that ends without a Send fails the call. The Error stream output is stream.errorCollect."],
    },
    "rust": {
        "multi-join": ["downcast_join_values::<T>(&values, index) returns the values of one input, empty when it has none; it panics when T is not the type of that input."],
        "delay": [
            "Duration cannot be negative: use saturating_sub.",
            "delay_error has a default implementation that drops the value. Implement it if the process must continue.",
        ],
        "http-endpoint": ["The state arrives as Arc<Mutex<State>> and the callback locks the same mutex: release the lock before awaiting collect."],
        "grpc-endpoint": [
            "The result end_request returns on an Input is the final RPC result: return the error to report a failure, Ok(()) turns it into success.",
            "The state arrives as Arc<Mutex<State>>: release the lock before awaiting collect if a callback needs it. The Error stream output is stream.error_collect.",
        ],
    },
    "cpp-userver": {
        "multi-join": ["values is a tuple with a typed vector for every input: use std::get<N>, all inputs are always present and may be empty.", _LAST_CONTEXT],
        "join": ["values is a pair of vectors: left and right.", _LAST_CONTEXT],
        "delay": [
            "config.duration is in milliseconds; the function is a callable returning std::chrono::steady_clock::duration.",
            "Difference: there is no delay error function. A delay that cannot be scheduled throws into the call that delivered the value.",
        ],
        "http-endpoint": [
            "Callbacks run on other coroutines: guard shared state with userver::engine::Mutex.",
            "endRequest must not throw.",
            "Difference: a deadline set on the context in beginRequest does not end the wait. Only done() or cancellation of the request task by the server does, so make sure a result always arrives, for example from a Delay branch.",
        ],
        "grpc-endpoint": [_FINAL_ERROR, "Report a failure by throwing. The Error stream output is collectError."],
    },
    "cpp-coro": {
        "multi-join": ["values is a tuple with a typed vector for every input: use std::get<N>, all inputs are always present and may be empty.", _LAST_CONTEXT],
        "join": ["values is a pair of vectors: left and right.", _LAST_CONTEXT],
        "delay": [
            "config.duration is in milliseconds; the function is a callable returning std::chrono::steady_clock::duration.",
            "Difference: there is no delay error function. A delay that cannot be scheduled throws into the call that delivered the value.",
        ],
        "http-endpoint": [
            "Handler methods and callbacks are boost::asio::awaitable: co_await every collect and send. Do not hold a std::mutex across co_await.",
            "Callbacks may run on other threads: guard shared state.",
        ],
        "grpc-endpoint": [
            _FINAL_ERROR,
            "Handler methods and callbacks are boost::asio::awaitable: co_await every collect and send. Report a failure by throwing. The Error stream output is collectError.",
        ],
    },
}


def contract_language(language: str) -> str | None:
    """Return the canonical language name, or None when it is not a target."""
    normalized = language.strip().casefold().replace("_", "-").replace(" ", "-").replace("c++", "cpp")
    normalized = _ALIASES.get(normalized, _ALIASES.get(normalized.replace("-", ""), normalized))
    return normalized if normalized in CONTRACT_LANGUAGES else None


@lru_cache(maxsize=1)
def _examples() -> dict[str, Any]:
    path = Path(__file__).with_name("runtime_examples.generated.json")
    return json.loads(path.read_text(encoding="utf-8"))


def runtime_contract(kind: str, language: str | None = None) -> dict[str, Any] | None:
    """Return the common rules and, for a chosen language, its differences and example."""
    contract = RUNTIME_CONTRACTS.get(kind)
    if contract is None:
        return None
    result: dict[str, Any] = {
        "sdkVersion": CONTRACT_VERSION,
        "scope": "The rules hold for every target language; method names follow the spelling of the language. For another SDK version, read the interface the generated file implements.",
        "behavior": contract["behavior"],
    }
    if "consequence" in contract:
        result["consequence"] = contract["consequence"]
    if language is None:
        result["languages"] = list(CONTRACT_LANGUAGES)
        result["nextStep"] = "Repeat with language set to the language of the service: some rules differ, and an example in that language is returned."
        return result
    example = _examples()["languages"][language][kind]
    result.update(
        language=language, languageNotes=LANGUAGE_NOTES[language].get(kind, []),
        example=example["code"], exampleSource=example["source"])
    if "exampleNote" in contract:
        result["exampleNote"] = contract["exampleNote"]
    return result
