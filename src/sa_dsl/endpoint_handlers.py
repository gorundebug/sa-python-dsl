from __future__ import annotations

from typing import Any, Mapping

from .request_identity import REQUEST_IDENTITY


# Every statement here is taken from the handler interface documentation in the
# SDK: datasource/*, datasink/*, dataquery/* and their per-connector packages.
# Signatures are checked by the compiler; the contract below is not.
ENDPOINT_HANDLERS: Mapping[str, Any] = {
    "purpose": "Implement an endpoint handler against its actual contract: which callback runs when, which may run concurrently, what each one owns, and what it must not assume.",
    "whyItMatters": "The compiler checks the signature and nothing else. Every rule below is a runtime contract: breaking it produces unsynchronized state, unacknowledged messages or released state that an asynchronous callback still holds, none of which a build reports.",
    "lifecycle": {
        "order": [
            "BeginRequest returns the context the rest of the request runs under, the application-owned handler state, and an error.",
            "ConsumeMessage handles the admitted message. A source converts and emits into the graph; a sink converts the outgoing value and sends it.",
            "Eof, where the connector has one, signals the end of the inbound stream.",
            "EndRequest finalises the request and receives the error that stopped it, or nothing on the happy path.",
        ],
        "beginRequestFailure": "A failed BeginRequest is not followed by EndRequest. Whatever it acquired is released on its own failure path, and returning no context is itself an error.",
        "handlerState": "The state is the application's own type. It is created in BeginRequest and reaches every later callback of that request. The SDK neither inspects nor releases it.",
        "contextRule": "Derive from the context you were given and return a derived one; never substitute a fresh root. The context carries the request's cancellation, deadline, tracing and node identity.",
    },
    "requestIdentity": REQUEST_IDENTITY,
    "threadSafety": {
        "rule": "This is the first thing to get right, and the usual mistake.",
        "sequential": "BeginRequest, ConsumeMessage, Eof and EndRequest are called sequentially, by one task per request or message. Nothing needs synchronizing among them.",
        "concurrent": "GetMessageID and the result callbacks registered through SetResultCallback may be called concurrently with each other and with an in-progress ConsumeMessage, one per result that arrives. On a bidirectional gRPC sink, HandleResponse may run concurrently with ConsumeMessage.",
        "consequence": "Handler state shared between the sequential group and the concurrent group must be synchronized inside the handler. A plain map or slice reached from both is a data race that no build reports.",
        "asyncOutliving": "Asynchronous send callbacks can outlive EndRequest. Do not release state they still capture.",
    },
    "methods": {
        "BeginRequest": "Acquire what the request needs and return (context, state, error). It is the right place to open a resource whose lifetime is the request. Release on its own failure path. Do not open a database transaction here to join several nodes: model a Transaction, see transactions in servicegen://semantics/query.",
        "ConsumeMessage": "The admitted message. On a source it converts and emits into the graph; on a sink it converts the outgoing value and calls Send. Returning an error ends the request and skips Eof.",
        "Eof": "End of the inbound message stream. For unary and server-streaming it is called once, right after the single successful ConsumeMessage; for client-streaming and bidirectional it is called when the client closes its send side. It is not called if ConsumeMessage returned an error.",
        "EndRequest": "Finalise. It receives the error that stopped the pipeline, or nothing on success. Whether it may return an error differs by connector; see differences below.",
        "GetMessageID": "Correlates an inbound pipeline result with the message that originated it, so the framework routes the result to the right callback. It receives the result value, not the incoming message. It may be called concurrently. A Temporal Sink has a method of the same name that chooses the Workflow ID instead: requestIdentity.sinks.temporal.",
        "HandleResponse": "A sink method for a received response: convert it and push it into the pipeline. Returning non-nil aborts further receiving.",
        "OnError": "Transport and consumer-group errors, including failures that happen before any message or handler state exists. It may run concurrently with requests and must return promptly. It does not select the retry policy and it acknowledges nothing.",
        "Concurrency": "The maximum number of messages processed in parallel. It is called on every incoming message, so the limit can change at runtime; zero means unlimited.",
        "RestoreCheckpoint": "Next offsets from externally restored durable state, keyed by partition. Returning nothing keeps broker-managed positions; a non-nil map enables strict restoration and must cover every assigned partition. Use already loaded state and never mutate the map you return.",
        "BuildQuery": "A storage method: build the native query or statement from the message and the database handle it receives: that handle is the open transaction when there is one, never a pool kept elsewhere. It returns an interface, so a builder created from a transaction satisfies it just as one created from the pool does.",
        "BuildRequest": "The same role for an object-storage operation: build the native request. Returning no request is an error.",
        "HandleRow": "Map the current row only. Iteration and closing belong to the SDK.",
        "HandleResult": "Map the native result and emit zero or more values. Do not retain the native response or its body beyond the call.",
    },
    "byDirection": {
        "source": ["BeginRequest", "ConsumeMessage", "GetMessageID", "EndRequest", "plus Eof, OnError, Concurrency or RestoreCheckpoint where the connector has them"],
        "sink": ["BeginRequest", "ConsumeMessage", "EndRequest", "plus HandleResponse or OnError where the connector has them"],
        "query": ["BeginRequest", "EndRequest", "plus the operation's own BuildQuery or BuildRequest and HandleRow or HandleResult"],
        "transaction": ["BeginRequest before the transaction opens: set a deadline, change the options or refuse", "EndRequest after it ended, with the outcome and the error"],
        "statement": "not an endpoint, but its function has the methods of a query handler",
    },
    "connectorDifferences": [
        "EndRequest returns an error on gRPC and returns nothing on Kafka and the brokers. Copying a handler between connectors without re-reading the interface produces code that does not compile at best and silently drops the final error at worst.",
        "Kafka adds RestoreCheckpoint and Concurrency; the brokers add OnError; gRPC adds Eof and, on a sink, HandleResponse.",
        "On a gRPC source, EndRequest may write to the sender and its return value becomes the final RPC error. For unary and client-streaming calls writing there is meaningful only if no result has been sent yet.",
        "A Query endpoint runs one native operation per message, so its handler has no ConsumeMessage at all.",
    ],
    "acknowledgement": {
        "rule": "Completion is not acknowledgement.",
        "detail": "Done denotes completed processing, not failure, and a completed result wins a simultaneous cancellation. A successfully processed message still requires the explicit acknowledgement its connector defines, according to the handler's delivery contract. Publication acceptance on a broker is likewise not downstream business completion.",
    },
    "languages": {
        "note": "The same lifecycle exists in every runtime under its own spelling.",
        "spellings": "GoLang BeginRequest/ConsumeMessage/GetMessageID/EndRequest; Python begin_request/consume_message/get_message_id/end_request; TypeScript beginRequest/consumeMessage/getMessageId/endRequest; Rust begin_request/consume_message/get_message_id/end_request; C++ follows its own pack. The generated stub has the exact signatures of the selected runtime: use them, not a signature remembered from another.",
    },
    "reviewQuestions": [
        "For an HTTP or gRPC Input whose task has a `Call example`: does the command send a valid request to this endpoint, and is the recorded response one that was really returned?",
        "Does every result keep the stream ID of the request that waits for it, through splits, joins and sinks, and does GetMessageID return an ID that was registered before Collect?",
        "Can two different requests get the same stream ID, for example because code puts an order or customer ID into the context as the stream ID?",
        "Can two active messages of one request get the same message ID, so that the second callback replaces the first?",
        "Is any handler state reached both from ConsumeMessage and from GetMessageID or a result callback without synchronization?",
        "Does BeginRequest release what it acquired on its own failure path, knowing EndRequest will not run?",
        "Does any callback substitute a fresh context root instead of deriving from the one it received?",
        "Is every successfully processed message acknowledged explicitly, rather than assumed acknowledged by completion?",
        "Does any asynchronous send callback capture state that EndRequest releases?",
        "Does the handler map the native result and release the native response within the call, rather than retaining it?",
    ],
    "relatedResources": [
        "servicegen://semantics/query",
        "servicegen://semantics/transports",
        "servicegen://semantics/connector-selection",
        "servicegen://semantics/service-composition",
        "servicegen://authoring/connector-capabilities",
        "servicegen://authoring/implementation-guidelines",
    ],
    "verification": {
        "enforced": ["Signatures, by the compiler of the selected runtime."],
        "notEnforced": [
            "Which callbacks may run concurrently and what that requires of handler state.",
            "Acknowledgement of processed messages.",
            "The lifetime of state captured by asynchronous callbacks.",
            "Release on the BeginRequest failure path.",
        ],
    },
}
