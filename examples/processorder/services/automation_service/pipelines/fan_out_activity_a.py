from sa_dsl import (
    Appearance,
    Function,
    LOCAL_MODULE,
)

from processorder.endpoints.temporal import endpoint_fan_out_activity_a
from processorder.packages.automation import automation_package
from processorder.services.automation_service.service import automation_service
from processorder.services.automation_service.service import fan_out_activity_a_pipeline
from processorder.types.automation_job import automation_job

consume_fan_out_activity_a = fan_out_activity_a_pipeline.input(
    'consumeFanOutActivityA',
    endpoint=endpoint_fan_out_activity_a,
    value_type=automation_job,
    appearance=Appearance(x=-277, y=1051),
)

consume_fan_out_activity_a.name = 'Consume Fan-Out Activity A'

process_fan_out_activity_a = fan_out_activity_a_pipeline.map(
    'processFanOutActivityA',
    function=Function(
        name='ProcessFanoutActivityA',
        package=automation_package,
        description="Return the job prefixed with fanout:a: before the Workflow splits into two branches.\n",
        module=LOCAL_MODULE,
    ),
    value_type=automation_job,
    appearance=Appearance(x=-268, y=819),
)

process_fan_out_activity_a.name = 'Process Fan-Out Activity A'

process_fan_out_activity_a >> consume_fan_out_activity_a

consume_fan_out_activity_a >> process_fan_out_activity_a

consume_fan_out_activity_a.function_call(
    process_fan_out_activity_a,
)
