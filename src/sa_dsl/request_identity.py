"""How stream ID and message ID tie results to the request that waits for them.

Published as the requestIdentity section of servicegen://authoring/endpoint-handlers.
Compared with the SDK sources of the release after v0.2.208; the entry in
"exceptions" that names v0.2.208 describes the older behavior.
"""
from __future__ import annotations

from typing import Any, Mapping

REQUEST_IDENTITY: Mapping[str, Any] = {
    "purpose": "Follow one request through the graph: one call may enter an Input, turn into many messages, and still be answered once, by the caller that waits for it.",
    "invariant": "One stream ID means one request. Two different requests must never have the same stream ID; the runtime relies on this to return results. All messages inside one request share it, that is not a duplicate.",
    "pairInvariant": "The pair of stream ID and message ID identifies one expected message in the whole system. Two different messages that are active at the same time must never have the same pair.",
    "whereDuplicatesComeFrom": {
        "runtime": "Never from the runtime: the IDs it generates are unique, and every outgoing HTTP, unary or server-streaming gRPC call gets a new one.",
        "handler": "Application code puts a business key such as an order, customer or tenant ID into the context as the stream ID. This is an error in the application; the runtime sets the ID, a handler never does.",
        "messageId": "A handler registers a second callback under a message ID that is still in use, for example a constant ID for every message of a client-streaming call, or an item ID that occurs twice in one order. The second callback silently replaces the first, and the first message never gets its answer. Check the uniqueness of incoming IDs in BeginRequest, or add a position to the ID.",
        "client": "An external client repeats x-stream-id, for example when it retries. A client must send a new value for every request or leave the header out.",
        "severalMessages": "One request publishes several messages. This is not a duplicate: they belong to one request and rightly carry one ID. Kafka and broker Inputs process them at the same time and return each result to its own message.",
        "redelivery": "A broker delivers the same message again with the same header. This is a repeat of one message, not a second request: handle it by a business idempotency key.",
        "consequence": "HTTP, gRPC and local Inputs with a result usually reject the second active request. If the first has already ended, its late result can reach the second one. Fix the source of the duplicate; do not work around it in the Input.",
    },
    "ids": {
        "streamId": "Identifies one request: everything between BeginRequest and EndRequest of an Input. The runtime takes it from the incoming x-stream-id header or generates it, and keeps it in the context, not in the message. The consumer of a published message continues under the same ID.",
        "messageId": "On an Input it identifies one expected result inside that request. (A Temporal Sink uses the same name for something else, see sinks.temporal.) The runtime neither generates nor transports it: you choose the string in SetResultCallback, and GetMessageID returns the same string for a result value. Carry what it needs, for example an order or item ID, in the typed messages.",
        "relation": "One stream ID, any number of messages and message IDs. A message ID has to be unique within its request while it is in use. Several results may return the same message ID only when they are parts of one expected message and its callback collects them.",
    },
    "lifecycle": [
        "A request arrives. BeginRequest runs, and the context gets its stream ID.",
        "ConsumeMessage registers callbacks with SetResultCallback and then collects messages. In a client-streaming or bidirectional gRPC call it runs once per received message, all under the same stream ID.",
        "Functions may split a message into many, call other services and join the answers. Every message sent with the received context keeps the stream ID, also through links that run in parallel and through Delay.",
        "A result reaches the result stream of the Input. The runtime finds the waiting request by the stream ID in the context, calls GetMessageID on the value and runs the callback registered under that ID.",
        "The callback returns true when nothing more is expected under this message ID, false to stay registered.",
        "The request ends as its transport defines: Done for HTTP and message brokers, Send for unary gRPC, otherwise cancellation or the deadline. EndRequest runs and the stream ID is released. Results that arrive later are dropped.",
    ],
    "oneRequestManyMessages": {
        "joinInGraph": "Join the parts by a key into one value, then answer with one callback that returns true. Prefer this when completing the set is a business step.",
        "collectInCallback": "Register one message ID for the request. Every part returns it from GetMessageID; the callback counts parts, returns false until the last one, then writes the answer and finishes.",
        "separateResults": "Register a callback per item under the item ID and finish the request after the last one. Fits streaming responses.",
        "note": "Callbacks can run in parallel: guard the counter and the collected parts.",
    },
    "rules": [
        "Pass on the context you received. With a new context the result has no stream ID and the caller waits until its deadline.",
        "The stream ID is a technical ID. Do not use it as a business key, for idempotency or for ordering.",
        "When values of different requests meet in a Join, the output continues with the context of the value that completed the group, so only that request gets the result. If every caller needs an answer, the join key must separate the requests, for example by an ID generated per request and carried in the messages.",
        "Services and languages exchange the ID in x-stream-id. It is also the stream_id attribute of endpoint spans, which helps to follow one request in traces. Add it to your own logs if you need to; do not put it into metric labels.",
    ],
    "sinks": {
        "httpAndUnaryGrpc": "Each outgoing HTTP, unary or server-streaming gRPC call gets a new stream ID on the wire. The response continues in the graph under the original one, so the result still finds its request. You do nothing.",
        "streamingGrpc": "Client-streaming and bidirectional Sinks send all values with the same stream ID through one open call, until the handler calls Done. A value with another stream ID opens another call.",
        "messageSinks": [
            "Kafka and broker Sinks send the stream ID of the context in x-stream-id, and the consuming Input continues with it. A local Sink keeps it in the context. You do nothing: the handler has no method for it.",
            "All messages that one request publishes carry its ID, one or many. Results of the Sink, such as a delivery error, return to the waiting request.",
            "Without an ID in the context nothing is sent, and the consuming Input generates a new one.",
            "A business key belongs in the message or in the message key, never in the stream ID.",
        ],
        "temporal": [
            "GetMessageID of a Temporal Sink names the execution to start: the Workflow ID is built from it, both for Activity and Workflow endpoints. Inside a Workflow only child Workflows use it.",
            "The generated handler returns the stream ID, so by default one request starts one execution per endpoint. A second message of the same request, for example another item after FlatMap, starts nothing: it gets the result of the first one, or an error for a child Workflow.",
            "When a request sends several messages to one Temporal Sink, return an ID that is unique per message and stable on repetition, for example order ID plus item ID. The Workflow ID does not contain the stream ID, so this ID must be unique across all requests, not only within one: an item ID alone is not enough. An empty string means a new random ID: every repeated submission then starts a new execution.",
            "The stream ID travels separately, and the result returns to the graph under the original one.",
        ],
    },
    "exceptions": [
        "A Temporal Input binds the single result to its own call: no message ID and no callbacks. A Workflow started by a schedule uses its execution ID as stream ID.",
        "A Cron Input gets a new stream ID at every firing. The first result that arrives with it completes the run; there is no message ID.",
        "A SubStream call receives its results through its collector and needs neither ID.",
        "A Kafka or broker Input with a result binds each result to its own message through the context, so several messages with one stream ID can wait at the same time. A result that comes back with a new context, for example a reply read from another topic, is found by the stream ID only while exactly one message waits with it. With several, the runtime logs an error and drops the result as late; it does not guess. If you need such replies, let a request publish one message at a time, or join the parts inside one service.",
        "SDK v0.2.208 and earlier differ. There the handler of a Kafka, broker or local Sink has a method GetStreamID that chooses the ID: return the ID from the context, never a business key. There a Kafka or broker Input with a result can reject a second active message with the same ID. After an upgrade delete GetStreamID from your handlers: in Rust the code does not compile with it, in other languages nothing calls it.",
    ],
    "diagnostics": {
        "where": "events_total of the Input endpoint, label event.",
        "missing_stream_id": "The result came with a context that has no stream ID: the received context was replaced.",
        "late_result": "No active request has this stream ID: it already ended, or the context was replaced. Also counted when several messages wait with one ID and the result came with a new context; the log then says how many wait.",
        "unknown_message_id": "GetMessageID returned an ID that has no callback: it was never registered, was registered after Collect, or was already removed by returning true.",
        "duplicate_message_id": "Two results with one message ID were handled at the same time and both returned true.",
    },
    "spellings": "Go StreamIdFromContext(ctx); Python stream_id_from_context(); TypeScript context.streamId(); Rust context.stream_id(); C++ context.streamId().",
}
