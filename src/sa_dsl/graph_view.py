"""Bounded views of the exported canonical graph.

The overview is complete in breadth and shallow in detail; every other view
returns its objects whole. No view cuts a list: what it leaves out is named in
``omitted`` together with the call that returns it.
"""

from __future__ import annotations

import difflib
from collections import Counter
from typing import Any, Iterable, Mapping

# About 25k tokens. Above it a passive resource answers with an overview and
# the address of the full document instead of filling the agent's context.
LARGE_RESOURCE_CHARS = 100_000


class GraphViewError(ValueError):
    def __init__(self, message: str, *, path: str, choices: Iterable[str] = ()) -> None:
        super().__init__(message)
        self.path = path
        self.choices = list(choices)


class CanonicalGraph:
    def __init__(self, document: Mapping[str, Any]) -> None:
        self.document = document
        self.services: Mapping[str, Any] = document.get("services") or {}
        self.connectors: Mapping[str, Any] = document.get("dataConnectors") or {}
        self.endpoints = {key: (connector, value) for connector, body in self.connectors.items()
                          for key, value in (body.get("endpoints") or {}).items()}
        # Stream keys are unique within a service, not across the project.
        self.nodes: dict[tuple[str, str], tuple[str, Mapping[str, Any]]] = {}
        self.consumers: dict[tuple[str, str], list[str]] = {}
        self.users: dict[str, list[tuple[str, str, str]]] = {}
        for service, body in self.services.items():
            for pipeline, streams in (body.get("pipelines") or {}).items():
                for key, node in streams.items():
                    self.nodes[service, key] = (pipeline, node)
                    for source in _sources(node):
                        self.consumers.setdefault((service, source), []).append(key)
                    if node.get("endpoint"):
                        self.users.setdefault(node["endpoint"], []).append((service, pipeline, key))

    def overview(self) -> dict[str, Any]:
        services = {}
        for key, body in self.services.items():
            pipelines = body.get("pipelines") or {}
            services[key] = {
                "name": body.get("name"), "language": body.get("programmingLanguage"),
                "nodes": sum(map(len, pipelines.values())),
                "pipelines": {name: len(streams) for name, streams in pipelines.items()},
            }
        connections: Counter[tuple[str, str, str]] = Counter()
        connectors = {}
        for key, body in self.connectors.items():
            endpoints = {}
            for endpoint in body.get("endpoints") or {}:
                received, called = self._endpoint_services(endpoint)
                endpoints[endpoint] = {**({"receivedBy": received} if received else {}),
                                       **({"calledBy": called} if called else {})}
                connections.update((source, target, key) for source in called for target in received)
            connectors[key] = {**{name: value for name, value in body.items() if name != "endpoints"},
                               "endpoints": endpoints}
        return {
            "view": "overview",
            "counts": {"services": len(services), "pipelines": sum(len(item["pipelines"]) for item in services.values()),
                       "nodes": len(self.nodes), "connectors": len(connectors), "endpoints": len(self.endpoints),
                       "types": len(self.document.get("types") or {})},
            "services": services,
            "connectors": connectors,
            "serviceConnections": [{"from": source, "to": target, "connector": connector, "endpoints": count}
                                   for (source, target, connector), count in sorted(connections.items())],
            "complete": ["services", "pipelines", "connectors", "endpoints", "serviceConnections"],
            "omitted": {
                "nodes": "the number after each pipeline is its node count; request service, then pipeline",
                "endpoint definitions": "request connector",
                "types, modules, pools and settings": "read the full graph resource",
            },
        }

    def _endpoint_services(self, endpoint: str) -> tuple[list[str], list[str]]:
        received, called = set(), set()
        for service, _, key in self.users.get(endpoint, ()):
            (received if self.nodes[service, key][1].get("type") == "Input" else called).add(service)
        return sorted(received), sorted(called)

    def service(self, name: str) -> dict[str, Any]:
        service = self._find(self.services, name, "service")
        body = self.services[service]
        pipelines = {}
        for pipeline, streams in (body.get("pipelines") or {}).items():
            pipelines[pipeline] = {
                "nodes": {key: node.get("type") for key, node in streams.items()},
                **_present("inputs", {key: node.get("endpoint") for key, node in streams.items() if node.get("type") == "Input"}),
                **_present("callableEntries", [key for key, node in streams.items() if node.get("type") in {"SubStream", "Transaction"}]),
                **_present("calls", {key: node["endpoint"] for key, node in streams.items()
                                     if node.get("endpoint") and node.get("type") != "Input"}),
                **_present("declaredCalls", {key: node["calls"] for key, node in streams.items() if node.get("calls")}),
                **_present("otherPipelines", sorted({edge["pipeline"] for edge in self._crossing(service, pipeline)})),
            }
        return {
            "view": "service", "service": service,
            "properties": {key: value for key, value in body.items() if key not in {"pipelines", "links", "appearance"}},
            "pipelines": pipelines,
            "complete": ["pipelines", "nodes with their types", "endpoint use"],
            "omitted": {"node definitions, edges and links": "request pipeline or node",
                        "Designer appearance": "read the full graph resource"},
        }

    def pipeline(self, name: str, service: str | None = None) -> dict[str, Any]:
        owners = [self._find(self.services, service, "service")] if service else list(self.services)
        choices = [(owner, key) for owner in owners for key in self.services[owner].get("pipelines") or {}]
        matched = [item for item in choices if item[1] == name] or [item for item in choices if _same(item[1], name)]
        owner, key = self._single(matched, choices, name, "pipeline")
        streams = self.services[owner]["pipelines"][key]
        used = {node["endpoint"] for node in streams.values() if node.get("endpoint")}
        return {
            "view": "pipeline", "service": owner, "pipeline": key, "nodes": streams,
            "links": self._links(owner, set(streams)),
            "otherPipelines": self._crossing(owner, key),
            "endpoints": {item: self._endpoint(item) for item in sorted(used)},
            "complete": ["nodes", "links", "edges to other pipelines", "endpoints used here"],
            "omitted": {"type definitions": "request node"},
        }

    def node(self, name: str, service: str | None = None, pipeline: str | None = None) -> dict[str, Any]:
        owner = self._find(self.services, service, "service") if service else None
        choices = [(item, key) for (item, key), (parent, _) in self.nodes.items()
                   if (owner is None or item == owner) and (pipeline is None or _same(parent, pipeline))]
        matched = [item for item in choices if item[1] == name] or [
            item for item in choices if _same(item[1], name) or _same(str(self.nodes[item][1].get("name")), name)]
        found, key = self._single(matched, choices, name, "node")
        parent, node = self.nodes[found, key]
        before, after = _sources(node), self.consumers.get((found, key), [])
        types = self.document.get("types") or {}
        related = [node, *(self.nodes[found, item][1] for item in (*before, *after) if (found, item) in self.nodes)]
        used = {item[field] for item in related for field in ("valueType", "keyType") if item.get(field) in types}
        return {
            "view": "node", "service": found, "pipeline": parent, "node": {key: node},
            "producers": {item: self._neighbour(found, item) for item in before},
            "consumers": {item: self._neighbour(found, item) for item in after},
            "links": self._links(found, {key}),
            **_present("declaredCallers", self._callers(key)),
            **({"endpoint": self._endpoint(node["endpoint"])} if node.get("endpoint") else {}),
            "types": {item: types[item] for item in sorted(used)},
            "complete": ["the node", "direct producers and consumers", "their links, endpoint and types"],
            "omitted": {"nodes further away": "request pipeline"},
        }

    def connector(self, name: str) -> dict[str, Any]:
        key = self._find(self.connectors, name, "connector")
        body = self.connectors[key]
        return {
            "view": "connector", "connector": key,
            "properties": {item: value for item, value in body.items() if item != "endpoints"},
            "endpoints": {item: self._endpoint(item) for item in body.get("endpoints") or {}},
            "complete": ["properties", "endpoints", "every node using them"], "omitted": {},
        }

    def _callers(self, key: str) -> list[str]:
        return [*(caller for (_, caller), (_, node) in self.nodes.items() if key in (node.get("calls") or ())),
                *(f"endpoint {name}" for name, (_, body) in self.endpoints.items() if key in (body.get("calls") or ()))]

    def _neighbour(self, service: str, key: str) -> Mapping[str, Any]:
        pipeline, node = self.nodes.get((service, key), (None, {}))
        return {"pipeline": pipeline, **node}

    def _endpoint(self, key: str) -> dict[str, Any]:
        connector, body = self.endpoints.get(key, (None, {}))
        return {"connector": connector, **body, "usedBy": [
            {"service": service, "pipeline": pipeline, "node": node, "type": self.nodes[service, node][1].get("type")}
            for service, pipeline, node in self.users.get(key, ())]}

    def _links(self, service: str, keys: set[str]) -> dict[str, Any]:
        return {key: link for key, link in (self.services[service].get("links") or {}).items()
                if link.get("from") in keys or link.get("to") in keys}

    def _crossing(self, service: str, pipeline: str) -> list[dict[str, str]]:
        result = []
        for key, node in (self.services[service]["pipelines"][pipeline] or {}).items():
            for direction, others in (("from", _sources(node)), ("to", self.consumers.get((service, key), ()))):
                for other in others:
                    parent = self.nodes.get((service, other), (None, {}))[0]
                    if parent is not None and parent != pipeline:
                        result.append({"node": key, "direction": direction, "pipeline": parent, "other": other})
        return result

    @staticmethod
    def _find(collection: Mapping[str, Any], name: str, kind: str) -> str:
        if name in collection:
            return name
        matched = [key for key, body in collection.items() if _same(key, name) or _same(str(body.get("name")), name)]
        if len(matched) == 1:
            return matched[0]
        raise GraphViewError(f"no single {kind} matches {name!r}", path=f"$.{kind}",
                             choices=matched or _near(name, collection))

    @staticmethod
    def _single(matched: list[tuple[str, str]], choices: list[tuple[str, str]], name: str, kind: str) -> tuple[str, str]:
        if len(matched) == 1:
            return matched[0]
        if matched:
            raise GraphViewError(f"{name!r} names {len(matched)} {kind}s; repeat with service or its exact key",
                                 path=f"$.{kind}", choices=[f"{owner}/{key}" for owner, key in matched])
        keys = {key: f"{owner}/{key}" for owner, key in choices}
        raise GraphViewError(f"no {kind} matches {name!r}", path=f"$.{kind}",
                             choices=[keys[key] for key in _near(name, keys)])


def _sources(node: Mapping[str, Any]) -> list[str]:
    return list(dict.fromkeys([*([node["source"]] if node.get("source") else []), *(node.get("sources") or [])]))


def _present(name: str, value: Any) -> dict[str, Any]:
    return {name: value} if value else {}


def _plain(value: str) -> str:
    return "".join(character for character in value.lower() if character.isalnum())


def _same(left: str, right: str) -> bool:
    return _plain(left) == _plain(right)


def _near(name: str, choices: Iterable[str]) -> list[str]:
    plain = {_plain(item): item for item in choices}
    return [plain[item] for item in difflib.get_close_matches(_plain(name), plain, n=5, cutoff=0.5)]


def view_graph(document: Mapping[str, Any], *, service: str | None = None, pipeline: str | None = None,
               node: str | None = None, connector: str | None = None) -> dict[str, Any]:
    graph = CanonicalGraph(document)
    if connector is not None:
        if service or pipeline or node:
            raise GraphViewError("connector cannot be combined with service, pipeline or node", path="$.connector")
        return graph.connector(connector)
    if node is not None:
        return graph.node(node, service, pipeline)
    if pipeline is not None:
        return graph.pipeline(pipeline, service)
    return graph.service(service) if service is not None else graph.overview()
