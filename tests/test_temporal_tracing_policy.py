"""Activity sampling is inherited; only Workflow exposes a tracing knob."""
import inspect

from sa_dsl.model import TemporalConnector


def test_activity_factory_has_no_tracing_policy_argument():
    assert "tracing_enabled" not in inspect.signature(TemporalConnector.activity).parameters
    assert "tracing_enabled" in inspect.signature(TemporalConnector.workflow).parameters
