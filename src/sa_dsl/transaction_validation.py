"""Transaction and Statement: only what cannot work is rejected.

How the body is built, where its error branches lead and when to commit are the
author's decisions, so nothing here inspects them. A Statement outside a
transaction is a runtime error: its SubStream may be called from either place.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .connector_directions import supports_transactions
from .query_validation import POSTGRES_TARGETS

if TYPE_CHECKING:
    from .model import Stream
    from .validation import Validator

CALLABLE_TYPES = frozenset({"SubStream", "Transaction"})
ENDPOINT_TYPES = frozenset({"Input", "Sink", "Query", "Transaction"})
STATEMENT_OPERATIONS = ("Execute", "Rows")
ISOLATION_LEVELS = ("ReadCommitted", "RepeatableRead", "Serializable")


def validate_transaction_endpoint(validator: Validator, stream: Stream, path: str) -> None:
    from .validation import RANGE, UNSUPPORTED

    endpoint = stream.endpoint
    if not stream.properties.get("valueType"):
        _required_type(validator, stream, path, "the type of its argument")
    if endpoint is None:
        return
    connector = endpoint.connector
    language = stream.service.programming_language

    def reject(message: str) -> None:
        validator.add(RANGE, "schema", message, path + ".endpoint", "stream", stream.name,
                      transformationType=stream.type)

    if connector.type not in POSTGRES_TARGETS:
        reject(f"Transaction requires a connector with transactions; {connector.type} has none")
        return
    if endpoint.properties.get("queryOperation") != "Transaction":
        reject("Transaction requires an endpoint with queryOperation Transaction")
    level = endpoint.properties.get("isolationLevel")
    if level is not None and level not in ISOLATION_LEVELS:
        reject(f"isolationLevel must be one of {list(ISOLATION_LEVELS)}")
    read_only = endpoint.properties.get("readOnly")
    if read_only is not None and not isinstance(read_only, bool):
        reject("readOnly must be a boolean")
    if not supports_transactions(language, connector.type):
        validator.add(UNSUPPORTED, "capability", f"Transactions of {connector.type} are not supported for {language}",
                      path + ".endpoint", "stream", stream.name, feature="transaction",
                      connector=connector.type, language=language)


def validate_statement(validator: Validator, stream: Stream, path: str) -> None:
    from .validation import RANGE, UNSUPPORTED

    if not stream.properties.get("valueType"):
        _required_type(validator, stream, path, "an explicit result type")
    if stream.properties.get("queryOperation") not in STATEMENT_OPERATIONS:
        validator.add(RANGE, "schema", f"queryOperation of a Statement must be one of {list(STATEMENT_OPERATIONS)}",
                      path + ".queryOperation", "stream", stream.name, field="queryOperation")
    language = stream.service.programming_language
    if not supports_transactions(language):
        validator.add(UNSUPPORTED, "capability", f"Statement is not supported for {language}: no connector has transactions",
                      path + ".type", "stream", stream.name, feature="transaction", language=language)


def _required_type(validator: Validator, stream: Stream, path: str, what: str) -> None:
    from .validation import REQUIRED

    validator.add(REQUIRED, "schema", f"{stream.type} {stream.name!r} requires {what}",
                  path + ".valueType", "stream", stream.name, field="valueType")
