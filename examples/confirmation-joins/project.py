"""Correlate independently obtained confirmations for one order reference."""
from sa_dsl import CppCoro, CppUserver, Function, Golang, JoinStorageType, JoinType, Project, Python, Rust, ServiceModule, TypeScript
from sa_dsl.runtime_contracts import CONTRACT_VERSION

TARGETS = {'go': lambda: Golang(version='1.26.4'), 'python': Python, 'typescript': TypeScript,
           'rust': Rust, 'cpp-userver': CppUserver, 'cpp-coro': CppCoro}


def build_project(target='go'):
    project = Project('Confirmation Joins', module_version=CONTRACT_VERSION, repo_path='example.com/confirmationjoins')
    reference = project.string_type('ConfirmationReference', use_alias=True,
        description='Unique reference for one reconciliation invocation. Each independently obtained confirmation retains this reference.')
    count = project.int_type('ConfirmationCount', use_alias=True,
        description='Number of independent parties that have confirmed the reference. Zero denotes a storage failure.')
    service = project.service('Reconciliation Worker', language=TARGETS[target](),
                              module=ServiceModule('example.com/confirmationjoins/reconciliationworker'))
    standard = project.pool('Confirmations', executors_count=2, queue_capacity=32)
    priority = project.pool('Priority Confirmations', executors_count=2, queue_capacity=32)
    key_function = Function('CorrelateConfirmation', description='Use the unique reconciliation reference as the key; preserve the confirmation value.')
    pair_function = Function('CountConfirmationPair', description='Emit the number of sources present, including provisional results when the join mode invokes the function early. Finish only when both sources are present; emit zero and finish on a storage error.')
    triple_function = Function('CountConfirmationTriple', description='Emit three only when all three independent sources have arrived. Finish then; emit zero and finish on a storage error.')

    def storage_config(storage, name):
        if storage == JoinStorageType.ROCKS_DB:
            return {'rocksdb': {'path': '/var/lib/service-architect/join/' + name}}
        if storage == JoinStorageType.AEROSPIKE:
            return {'aerospike': {'hosts': 'aerospike:3000', 'namespace': 'test', 'set': name, 'timeoutMs': 2500}}
        return {'hashMap': {}}

    def reconcile(name, storage, mode=None, dispatch=False):
        pipeline = service.pipeline(name)
        entry = pipeline.substream(name, value_type=reference)
        split = pipeline.split(name + ' Confirmation Requests', source=entry)
        parties = ('Order', 'Payment') if mode is not None else ('Order', 'Payment', 'Shipment')
        branches = [pipeline.key_by(name + ' ' + party, value_type=reference, key_type=reference,
                                    source=split, function=key_function) for party in parties]
        if dispatch:
            split.task_pool_call(branches[0], pool=standard, order=1)
            split.priority_task_pool_call(branches[1], pool=priority, priority=1, order=2)
            split.parallel_call(branches[2], order=3)
        else:
            ordered = list(reversed(branches)) if mode == JoinType.RIGHT else branches
            for position, branch in enumerate(ordered, 1):
                split.function_call(branch, order=position)
        settings = {'join_storage': storage, 'join_storage_config': storage_config(storage, entry.key), 'ttl': 5000,
                    'source': branches[0], 'sources': branches[1:], 'value_type': count}
        if mode is not None:
            join = pipeline.join(name + ' Pair', join_type=mode, function=pair_function, **settings)
        else:
            join = pipeline.multi_join(name + ' Triple', function=triple_function, **settings)
        join >> entry

    reconcile('Both Confirmations', JoinStorageType.HASH_MAP, JoinType.INNER)
    reconcile('Order First', JoinStorageType.ROCKS_DB, JoinType.LEFT)
    reconcile('Payment First', JoinStorageType.AEROSPIKE, JoinType.RIGHT)
    reconcile('Any Confirmation', JoinStorageType.HASH_MAP, JoinType.OUTER)
    reconcile('All Confirmations', JoinStorageType.HASH_MAP, dispatch=True)
    reconcile('Disk Confirmations', JoinStorageType.ROCKS_DB)
    reconcile('Remote Confirmations', JoinStorageType.AEROSPIKE)
    return project


project = build_project()
