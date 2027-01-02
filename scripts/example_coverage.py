#!/usr/bin/env python3
"""Inventory usable canonical examples against the six checked-in language packs."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

DSL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DSL / 'src'))
from sa_dsl.runtime_contracts import CONTRACT_LANGUAGES, contract_language
from sa_dsl.canonical_examples import catalogue

PACKS = DSL.parent / 'servicegen/internal/codegenerator/templates'
# These operators are configured graph nodes whose SDK intentionally generates
# the implementation. A canonical model is the appropriate source example.
GRAPH_ONLY = {'Convert', 'CycleLink', 'Error', 'FlatMapIterable', 'Merge', 'Split', 'SubStream', 'When'}
FEATURES = ('context', 'dependency-injection', 'config-listener', 'properties', 'errors', 'substream-call')


def load_targets():
    targets = {}
    for path in sorted(PACKS.glob('*/targets.json')):
        for target in json.loads(path.read_text())['languages']:
            targets[contract_language(target['name'])] = target
    if set(targets) != set(CONTRACT_LANGUAGES):
        raise ValueError('Language-pack coverage changed')
    return targets


def node(entry):
    return next(iter(entry.get('model', {}).get('node', {}).values()), {})


def has_call_semantics(entry, semantics):
    model = entry.get('model', {})
    links = list(model.get('links', {}).values())
    if any(link.get('callSemantics', 'Inherited') == semantics for link in links):
        return True
    if semantics != 'Inherited' or not model.get('node'):
        return False
    key = next(iter(model['node']))
    explicit = {(link.get('from'), link.get('to')) for link in links}
    edges = [(source, key) for source in model.get('producers', {})]
    edges.extend((key, target) for target in model.get('consumers', {}))
    return any(edge not in explicit for edge in edges)


def status(entries, graph_only=False):
    if any(e.get('pythonModelPath') and e.get('implementation') and e.get('tests') for e in entries):
        return 'example'
    if any(e.get('pythonModelPath') and e.get('implementation') for e in entries):
        return 'implementation'
    if any(e.get('kind') == 'handler-fragment' for e in entries):
        return 'fragment'
    if any(e.get('pythonModelPath') for e in entries):
        return 'model' if graph_only else 'model-only'
    if any(e.get('kind') == 'sdk-test' for e in entries):
        return 'sdk-test'
    return 'missing'


def matrix(targets, entries):
    rows = []
    def add(category, name, supported, matches, graph_only=False):
        row = {'category': category, 'capability': name, 'languages': {}}
        for lang in CONTRACT_LANGUAGES:
            found = [e for e in entries if e['language'] == lang and matches(e)]
            row['languages'][lang] = {'status': status(found, graph_only) if supported(lang) else 'unsupported',
                                     'examples': [e['id'] for e in found]}
        rows.append(row)
    for operator in sorted({op for target in targets.values() for op in target['streams']}):
        add('operator', operator, lambda lang: operator in targets[lang]['streams'], lambda e: e['operator'] == operator, operator in GRAPH_ONLY)
    for mode in ('Parallel', 'Sequential'):
        add('call-group', mode, lambda lang: 'CallGroup' in targets[lang]['streams'],
            lambda e: e['operator'] == 'CallGroup' and node(e).get('callMode') == mode)
    add('call-group', 'StopEarly', lambda lang: 'CallGroup' in targets[lang]['streams'],
        lambda e: e['operator'] == 'CallGroup' and node(e).get('stopEarly') is True)
    for mode in ('Inner', 'Left', 'Right', 'Outer'):
        add('join', mode, lambda lang: 'Join' in targets[lang]['streams'], lambda e: e['operator'] == 'Join' and node(e).get('joinType') == mode)
    for operator in ('Join','MultiJoin'):
        for storage in ('HashMap','RocksDB','Aerospike'):
            add('join-storage', f'{operator}/{storage}', lambda lang: operator in targets[lang]['streams'], lambda e: e['operator'] == operator and node(e).get('joinStorage') == storage)
    for semantics in sorted({s for t in targets.values() for s in t['callSemantics']}):
        add('call-semantics', semantics, lambda lang: semantics in targets[lang]['callSemantics'],
            lambda e: has_call_semantics(e, semantics), True)
    # Native PostgreSQL/S3 connector choices are different per target. Collapse
    # the family for the matrix while retaining specific source entry identities.
    def family(name):
        return 'PostgreSQL' if name.startswith('PostgreSQL') else 'S3' if name.startswith('S3') else name
    def connector_config(lang, connector):
        return next((v for k,v in targets[lang]['connectors'].items() if family(k)==connector), None)
    def direction(lang, connector, operation):
        config = connector_config(lang, connector)
        if config is None:
            return False
        return config.get('features',{}).get(operation,{}).get('supported', True)
    for connector in sorted({family(c) for t in targets.values() for c in t['connectors']}):
        if connector in ('PostgreSQL','S3'):
            operations = ('Rows','Execute','Transaction') if connector == 'PostgreSQL' else ('GetObject','HeadObject','ListObjects','PutObject','DeleteObject')
            for operation in operations:
                add('connector', f'{connector}/{operation}', lambda lang: direction(lang,connector,'transaction' if operation=='Transaction' else 'query'),
                    lambda e: family(e.get('connector',''))==connector and e.get('queryOperation')==operation)
            continue
        for op, d in [('Input','source'), ('Sink','sink')]:
            if connector=='Cron' and op=='Sink':
                continue
            add('connector', f'{connector}/{op}', lambda lang: direction(lang,connector,d),
                lambda e: family(e.get('connector',''))==connector and e['operator']==op)
        mode_field, modes = {'HTTP': ('httpMethodType', ('GET','POST')), 'gRPC': ('grpcMethodType', ('NoStreaming','ClientStreaming','ServerStreaming','BidirectionalStreaming')), 'Temporal': ('temporalExecutionType', ('Activity','Workflow'))}.get(connector, ('',()))
        for mode in modes:
            for op,d in [('Input','source'),('Sink','sink')]:
                add('endpoint-mode', f'{connector}/{op}/{mode}', lambda lang: direction(lang,connector,d),
                    lambda e: e.get('connector')==connector and e['operator']==op and e.get('model',{}).get('endpoint',{}).get(mode_field)==mode)
    add('query-mode', 'PostgreSQL/INSERT RETURNING', lambda lang: direction(lang, 'PostgreSQL', 'query'),
        lambda e: e['operator'] == 'Query' and e.get('queryOperation') == 'Rows'
        and e.get('model', {}).get('endpoint', {}).get('functionName') == 'Returning')
    for op in ('Rows', 'Execute'):
        add('transaction-mode', 'Statement/' + op, lambda lang: 'Statement' in targets[lang]['streams'],
            lambda e: e['operator'] == 'Statement' and e.get('queryOperation') == op)
    for isolation in ('ReadCommitted', 'RepeatableRead', 'Serializable'):
        add('transaction-mode', isolation, lambda lang: direction(lang, 'PostgreSQL', 'transaction'),
            lambda e: e['operator'] == 'Transaction' and e.get('model', {}).get('endpoint', {}).get('isolationLevel') == isolation)
    for read_only in (True, False):
        add('transaction-mode', 'ReadOnly' if read_only else 'ReadWrite', lambda lang: direction(lang, 'PostgreSQL', 'transaction'),
            lambda e: e['operator'] == 'Transaction' and e.get('model', {}).get('endpoint', {}).get('readOnly') is read_only)
    for feature in FEATURES:
        add('sdk-feature', feature, lambda lang: True, lambda e: feature in e['features'])
    return rows


def render(rows):
    lines = ['# Canonical example coverage', '', 'Generated from the language packs and MCP canonical example catalogue.',
             '', 'example = model, handler and related test source; implementation = model and handler; model = generated operator; model-only = no handler; sdk-test = SDK test only; fragment = incomplete compatible handler; missing = no example; unsupported = language pack excludes the capability. Test source does not establish a successful runtime test.', '',
             '| Category | Capability | ' + ' | '.join(CONTRACT_LANGUAGES) + ' |', '|---|---|' + '---|' * len(CONTRACT_LANGUAGES)]
    for row in rows:
        lines.append('| ' + ' | '.join([row['category'],row['capability'],*(row['languages'][lang]['status'] for lang in CONTRACT_LANGUAGES)]) + ' |')
    return '\n'.join(lines)+'\n'


def sync_matrix(check=False):
    rows=matrix(load_targets(),catalogue()['entries'])
    path=DSL/'docs/canonical-example-coverage.md'
    content=render(rows)
    if check:
        if path.read_text()!=content:
            raise SystemExit('Canonical example coverage matrix is stale')
    else:
        path.write_text(content)
    from collections import Counter
    print(dict(Counter(value['status'] for row in rows for value in row['languages'].values())))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    sync_matrix(parser.parse_args().check)
