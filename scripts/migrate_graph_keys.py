#!/usr/bin/env python3
"""Migrate generated graph identities without modifying task contracts or business code."""
from __future__ import annotations

import argparse
import collections
import hashlib
import importlib.util
import inspect
import json
from pathlib import Path
import sys
import re
import difflib

import yaml


def named_keys(old, new):
    by_name = collections.defaultdict(list)
    for key, value in new.items():
        by_name[value.get('name', key)].append(key)
    result = {}
    for key, value in old.items():
        matches = by_name[value.get('name', key)]
        if len(matches) != 1:
            raise ValueError(f'Cannot bind {key!r}: {matches}')
        result[key] = matches[0]
    if len(set(result.values())) != len(result):
        raise ValueError('Non-bijective graph identity mapping')
    return result


def mappings(old, authored):
    groups = {name: named_keys(old.get(name, {}), authored.get(name, {}))
              for name in ('services', 'dataConnectors', 'types', 'modules', 'pools')}
    nodes, endpoints, links, subjects = {}, {}, {}, {}
    for service, new_service in groups['services'].items():
        before, after = old['services'][service], authored['services'][new_service]
        if set(before['pipelines']) != set(after['pipelines']):
            raise ValueError(f'Pipeline mismatch in {service}')
        subjects[service] = new_service
        for pipeline, streams in before['pipelines'].items():
            subjects[f'{service}/{pipeline}'] = f'{new_service}/{pipeline}'
            for key, new_key in named_keys(streams, after['pipelines'][pipeline]).items():
                if key in nodes:
                    raise ValueError(f'Duplicate node {key}')
                nodes[key] = new_key
                subjects[f'{service}/{pipeline}/{key}'] = f'{new_service}/{pipeline}/{new_key}'
    for connector, new_connector in groups['dataConnectors'].items():
        before, after = old['dataConnectors'][connector], authored['dataConnectors'][new_connector]
        for key, new_key in named_keys(before.get('endpoints', {}), after.get('endpoints', {})).items():
            if key in endpoints:
                raise ValueError(f'Duplicate endpoint {key}')
            endpoints[key] = new_key
            subjects[f'{connector}/{key}'] = f'{new_connector}/{new_key}'
    for group in ('types', 'modules'):
        subjects.update({f'{group}/{key}': f'{group}/{value}' for key, value in groups[group].items()})
    for service, new_service in groups['services'].items():
        before = old['services'][service].get('links', {})
        after = authored['services'][new_service].get('links', {})
        for key, link in before.items():
            pair = (nodes[link['from']], nodes[link['to']])
            matches = [k for k, v in after.items() if (v['from'], v['to']) == pair]
            if len(matches) != 1:
                raise ValueError(f'Cannot bind link {service}/{key}: {matches}')
            links[service, key] = matches[0]
    if len(set(nodes.values())) != len(nodes) or len(set(endpoints.values())) != len(endpoints):
        raise ValueError('Non-bijective node or endpoint mapping')
    return groups, nodes, endpoints, links, subjects


def rewrite_yaml(document, maps):
    groups, nodes, endpoints, links, _ = maps
    edits = []
    references = {'source': nodes, 'sources': nodes, 'from': nodes, 'to': nodes,
                  'calls': nodes, 'requests': nodes, 'errorStream': nodes,
                  'endpoint': endpoints, 'valueType': groups['types'], 'keyType': groups['types'],
                  'module': groups['modules'], 'functionModule': groups['modules'], 'pool': groups['pools']}

    def edit(node, mapping):
        value = mapping.get(node.value, node.value)
        if value != node.value:
            edits.append((node.start_mark.index, node.end_mark.index, value if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value) else json.dumps(value, ensure_ascii=False)))

    def visit(node, path=()):
        if isinstance(node, yaml.MappingNode):
            for key, value in node.value:
                if len(path) == 1 and path[0] in groups:
                    edit(key, groups[path[0]])
                elif len(path) == 3 and path[0] == 'dataConnectors' and path[-1] == 'endpoints':
                    edit(key, endpoints)
                elif path and path[0] == 'services':
                    if len(path) == 4 and path[2] == 'pipelines' or len(path) == 5 and path[2:4] == ('appearance', 'pipelines'):
                        edit(key, nodes)
                    elif len(path) == 3 and path[2] == 'links':
                        edit(key, {key.value: links[path[1], key.value]})
                visit(value, (*path, key.value))
        elif isinstance(node, yaml.SequenceNode):
            for value in node.value:
                visit(value, path)
        elif path and path[-1] in references and node.tag == 'tag:yaml.org,2002:str':
            edit(node, references[path[-1]])

    visit(yaml.compose(document))
    for start, end, value in sorted(edits, reverse=True):
        document = document[:start] + value + document[end:]
    yaml.safe_load(document)
    return document


def rewrite_index(index, maps):
    groups, nodes, endpoints, _, _ = maps
    for service in index['services']:
        service['key'] = groups['services'][service['key']]
        for stream in service['streams']:
            stream['key'] = nodes[stream['key']]
            if 'sources' in stream:
                stream['sources'] = [nodes[key] for key in stream['sources']]
        for link in service.get('links', []):
            for field in ('from', 'to'):
                link[field] = nodes[link[field]]
    for task in index['tasks']:
        for use in task.get('uses', []):
            use['service'] = groups['services'][use['service']]
            use['stream'] = nodes[use['stream']]
            if 'endpoint' in use:
                use['endpoint'] = endpoints[use['endpoint']]
    return index


def json_document(value):
    # Match the Go encoder's formatting for generated metadata.
    return json.dumps(value, ensure_ascii=False, indent=2).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026') + '\n'


def digest(value):
    return hashlib.sha256(value).hexdigest()


def plan(project, authored):
    root = next((project / 'graph').glob('*.generated.yaml'))
    original = root.read_text()
    maps = mappings(yaml.safe_load(original), yaml.safe_load(authored.read_text()))
    documents = {}
    graph_paths = [root, *project.glob('*/graph/*.generated.yaml')]
    for path in graph_paths:
        before = path.read_text()
        after = rewrite_yaml(before, maps)
        if before != after:
            documents[path] = after
    index_path = project / 'spec/tasks.generated.json'
    index = json.loads(index_path.read_text())
    new_index = rewrite_index(json.loads(index_path.read_text()), maps)
    if index != new_index:
        documents[index_path] = json_document(new_index)
    integrity_path = project / 'scripts/architecture-integrity.generated.json'
    integrity = json.loads(integrity_path.read_text())
    for path, content in documents.items():
        relative = path.relative_to(project).as_posix()
        if integrity['files'].get(relative) != digest(path.read_bytes()):
            raise ValueError(f'Existing integrity mismatch: {relative}')
        integrity['files'][relative] = digest(content.encode())
    if documents:
        documents[integrity_path] = json_document(integrity)
    return maps, documents, index, new_index, root


def transfer_evidence(project, maps, documents, index, new_index, root):
    # Use the project's own checker semantics, including its pinned rules.
    sys.path.insert(0, str(project / 'scripts'))
    spec = importlib.util.spec_from_file_location('project_checker', project / 'scripts/architecture_check.generated.py')
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    from architecture_review import ReviewQueue, location_tree, REVIEW_LINE, CITATION, VERDICTS

    files = list(checker.project_files(project))
    catalog = checker.read_json(checker.CATALOG)
    integrity = checker.integrity_manifest(project)['files']
    old = ReviewQueue(project, index, catalog, files, integrity)
    new = ReviewQueue(project, new_index, catalog, files, integrity)
    new_graph = documents.get(root, root.read_text())
    new.graph = yaml.safe_load(new_graph)
    new.graph_services = new.graph['services']
    new.locations = dict(location_tree(yaml.compose(new_graph)))
    new.endpoints = collections.defaultdict(list)
    for key, connector in new.graph.get('dataConnectors', {}).items():
        for endpoint, definition in connector.get('endpoints', {}).items():
            new.endpoints[endpoint].append((key, connector, definition))
    new.source_lines[new.graph_path] = new_graph.splitlines()
    new.ledger = {}
    task_ids = {t['id'] for t in index['tasks']}
    unit_args = {'review_tasks': task_ids} if 'review_tasks' in inspect.signature(old.units).parameters else {}
    old_units = old.units(**unit_args)
    new_units = {(u['rule'], u['subject']): u for u in new.units(**unit_args)}
    subjects = maps[-1]
    replacements = collections.defaultdict(dict)
    expected = {}
    migrated = 0
    for unit in old_units:
        key = unit['rule'], unit['subject']
        new_key = key[0], subjects.get(key[1], key[1])
        target = new_units.get(new_key)
        if target is None or unit['tasks'] != target['tasks'] or unit['rule_fingerprint'] != target['rule_fingerprint']:
            raise ValueError(f'Review unit changed meaning: {key} -> {new_key}')
        expected[new_key] = unit['state']
        row = old.ledger.get(key)
        if row is None:
            continue
        line = row['line']
        if key[1] != new_key[1]:
            line = line.replace(f'`{key[1]}`', f'`{new_key[1]}`', 1)
        if unit['state'] in VERDICTS:
            citations = []
            for citation in unit.get('citations', []):
                citation = dict(citation)
                if citation['file'] == old.graph_path:
                    before = old.source_lines[old.graph_path][citation['line'] - 1]
                    after = new.source_lines[new.graph_path][citation['line'] - 1]
                    fragment = citation['fragment']
                    if fragment not in after:
                        # Scalars are replaced on the same line. Map the exact
                        # cited interval through that line's edits.
                        start = before.index(fragment)
                        end = start + len(fragment)
                        if before.count(fragment) != 1:
                            raise ValueError(f'Ambiguous graph citation: {citation}')
                        pieces = []
                        for op, i, j, x, y in difflib.SequenceMatcher(None, before, after, autojunk=False).get_opcodes():
                            if op == 'equal':
                                lo, hi = max(start, i), min(end, j)
                                if lo < hi:
                                    pieces.append(after[x + lo - i:x + hi - i])
                            elif i >= start and j <= end:
                                pieces.append(after[x:y])
                            elif i < end and j > start:
                                raise ValueError(f'Partial graph citation: {citation}')
                        citation['fragment'] = ''.join(pieces)
                citations.append(citation)
            if not new.audit(citations, sources=target['sources']):
                raise ValueError(f'Cannot preserve citation: {key}')
            iterator = iter(citations)
            def cite(match):
                value = next(iterator)
                return f'`{value["file"]}:{value["line"]}` {json.dumps(value["fragment"], ensure_ascii=False)}'
            line = CITATION.sub(cite, line)
            line = line.replace(f'subject:{row["subject_hash"]}', f'subject:{target["subject_fingerprint"]}')
        if row['line'] != line:
            replacements[row['file']][row['line']] = line
            migrated += 1
    if set(expected) != set(new_units):
        raise ValueError(f'Review unit set changed: {set(new_units) - set(expected)}')
    # Check every migrated row through the same review implementation in memory.
    for relative, rows in replacements.items():
        path = project / relative
        documents[path] = ''.join(rows.get(line.rstrip('\r\n'), line.rstrip('\r\n')) + line[len(line.rstrip('\r\n')):] for line in path.read_text().splitlines(keepends=True))
    new.ledger = {}
    for key, row in old.ledger.items():
        line = replacements[row['file']].get(row['line'], row['line'])
        parsed = REVIEW_LINE.fullmatch(line).groupdict()
        subject = parsed['subject'].strip('`') if parsed['subject'] else row['subject']
        parsed.update(subject=subject, file=row['file'], line=line,
                      cite=[{'file': m.group(1), 'line': int(m.group(2)), 'fragment': json.loads(m.group(3))} for m in CITATION.finditer(parsed['evidence'])])
        new.ledger[parsed['rule'], subject] = parsed
    actual = {(u['rule'], u['subject']): u['state'] for u in new.units(**unit_args)}
    if expected != actual:
        raise ValueError(f'Review states changed: {[(k, v, actual.get(k)) for k, v in expected.items() if actual.get(k) != v][:15]}')

    def revision(updated):
        h = hashlib.sha256()
        for relative, path in sorted(files):
            content = documents[path].encode() if updated and path in documents else path.read_bytes()
            h.update(relative.encode() + b'\0' + bytes.fromhex(digest(content)))
        return h.hexdigest()
    old_revision, new_revision = revision(False), revision(True)
    if old_revision != checker.fingerprint(project):
        raise ValueError('Project revision mismatch')
    evidence_path = project / checker.EVIDENCE
    evidence = checker.read_evidence(project)
    valid = 0
    for task in index['tasks']:
        receipt = evidence['tasks'].get(task['id'])
        document = (project / task['path']).read_text()
        if checker.valid_evidence(task, document, receipt, old_revision):
            receipt['sourceFingerprint'] = new_revision
            valid += 1
    if valid and old_revision != new_revision:
        documents[evidence_path] = json_document(evidence)
    return {'reviewStates': dict(collections.Counter(expected.values())), 'updatedReviewRows': migrated,
            'currentVerificationReceipts': valid, 'taskStates': dict(collections.Counter(checker.task_states(project, index).values()))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('authored', type=Path)
    parser.add_argument('--verify', action='store_true')
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    project = args.project.resolve()
    maps, documents, index, new_index, root = plan(project, args.authored.resolve())
    evidence = transfer_evidence(project, maps, documents, index, new_index, root) if args.verify or args.apply else {}
    if args.apply:
        originals = {path: path.read_bytes() for path in documents}
        try:
            for path, content in documents.items():
                path.write_text(content)
        except BaseException:
            for path, content in originals.items():
                path.write_bytes(content)
            raise
    print(json.dumps({'project': str(args.project), 'changedFiles': [str(p.relative_to(args.project.resolve())) for p in documents],
                      'renames': {group: sum(k != v for k, v in values.items()) for group, values in maps[0].items()},
                      'nodes': sum(k != v for k, v in maps[1].items()), 'endpoints': sum(k != v for k, v in maps[2].items()),
                      'links': sum(k[1] != v for k, v in maps[3].items()), **evidence}, indent=2))


if __name__ == '__main__':
    main()
