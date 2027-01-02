import pytest
from sa_dsl.canonical_examples import find_examples
from sa_dsl.runtime_contracts import CONTRACT_LANGUAGES
from scripts.example_coverage import load_targets, matrix, catalogue


@pytest.mark.parametrize('language', CONTRACT_LANGUAGES)
def test_call_group_modes_have_business_handlers_and_connected_test_sources(language):
    for feature in ('call-group-parallel', 'call-group-sequential', 'call-group-stop-early'):
        result = find_examples(language, 'CallGroup', feature=feature, limit=1)
        assert result['total'] > 0
        example = result['examples'][0]
        assert example['project'] == 'call-group'
        assert example['implementation']['code']
        assert example['pythonModel']['code']
        assert example['tests']
        assert example['testScope'] == 'project'
    iterable = find_examples(language, 'FlatMapIterable', limit=1)['examples'][0]
    assert iterable['project'] == 'call-group'
    assert iterable['pythonModel']['code']
    assert iterable['tests']
    assert 'implementation' not in iterable


def test_coverage_separates_unsupported_and_missing():
    rows = {(row['category'], row['capability']): row['languages'] for row in matrix(load_targets(), catalogue()['entries'])}
    assert rows['connector', 'RabbitMQ/Input']['typescript']['status'] == 'unsupported'
    assert rows['connector', 'HTTP/Sink']['go']['status'] != 'unsupported'
    assert rows['operator', 'FlatMapIterable']['go']['status'] == 'model'


@pytest.mark.parametrize('language', CONTRACT_LANGUAGES)
def test_streaming_grpc_modes_have_native_input_and_sink_examples(language):
    for feature in ('grpc-client-streaming', 'grpc-server-streaming', 'grpc-bidirectional-streaming'):
        for operator in ('Input', 'Sink'):
            example = find_examples(language, operator, 'gRPC', feature=feature, limit=1)['examples'][0]
            assert example['project'] == 'grpc-streaming'
            assert example['implementation']['code']
            assert example['tests']


def test_catalogue_covers_all_supported_modes():
    rows = matrix(load_targets(), catalogue()['entries'])
    gaps = [(row['category'], row['capability'], lang, result['status'])
            for row in rows for lang, result in row['languages'].items()
            if result['status'] in {'missing', 'fragment', 'model-only', 'implementation', 'sdk-test'}]
    assert gaps == []
    rabbit = find_examples('typescript', 'Sink', 'RabbitMQ', limit=1)['examples'][0]
    assert rabbit['project'] == 'rabbitmq-publisher'
    assert rabbit['tests']
