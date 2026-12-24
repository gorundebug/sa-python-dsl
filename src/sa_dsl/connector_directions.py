"""Offline builtin direction policy projected from authoritative language packs."""
from functools import lru_cache
import json
from importlib.resources import files

@lru_cache(maxsize=1)
def direction_capabilities() -> dict:
    return json.loads(files('sa_dsl').joinpath('connector_directions.generated.json').read_text(encoding='utf-8'))

def unavailable_connector(language: str, protocol: str) -> str | None:
    """Report a connector the selected language pack does not carry at all.

    The projection records one entry per connector a language carries, and every
    carried connector declares at least one unsupported direction: a transport
    connector rejects query, and a storage connector rejects source and sink.
    A connector missing from a language is therefore absent from its pack rather
    than merely unrestricted.
    """
    for target in direction_capabilities()['languages']:
        if language not in (target['name'], target['backend'], str(target['id'])):
            continue
        if protocol not in target['connectors']:
            return f'{protocol} is unsupported for {language}: the language pack carries no {protocol} adapter'
    return None


def unsupported_direction(language: str, protocol: str, direction: str) -> str | None:
    for target in direction_capabilities()['languages']:
        if language not in (target['name'], target['backend'], str(target['id'])):
            continue
        feature = target['connectors'].get(protocol, {}).get(direction)
        if feature is not None and not feature['supported']:
            return feature.get('reason') or f'{protocol} {direction} is unsupported for {language}'
    return None
