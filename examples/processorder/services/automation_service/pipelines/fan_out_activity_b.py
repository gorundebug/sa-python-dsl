from sa_dsl import (
    Appearance,
    Function,
    LOCAL_MODULE,
)

from processorder.endpoints.temporal import endpoint_fan_out_activity_b
from processorder.packages.automation import automation_package
from processorder.services.automation_service.service import automation_service
from processorder.services.automation_service.service import fan_out_activity_b_pipeline
from processorder.types.automation_job import automation_job

consume_fan_out_activity_b = fan_out_activity_b_pipeline.input(
    'consumeFanOutActivityB',
    endpoint=endpoint_fan_out_activity_b,
    value_type=automation_job,
    appearance=Appearance(x=295, y=996),
)

consume_fan_out_activity_b.name = 'Consume Fan-Out Activity B'

process_fan_out_activity_b = fan_out_activity_b_pipeline.map(
    'processFanOutActivityB',
    function=Function(
        name='ProcessFanoutActivityB',
        package=automation_package,
        description="Return the job prefixed with fanout:b: as the result of Activity B.\n",
        module=LOCAL_MODULE,
    ),
    value_type=automation_job,
    appearance=Appearance(x=705, y=1001),
)

process_fan_out_activity_b.name = 'Process Fan-Out Activity B'

process_fan_out_activity_b >> consume_fan_out_activity_b

consume_fan_out_activity_b >> process_fan_out_activity_b

consume_fan_out_activity_b.function_call(
    process_fan_out_activity_b,
)
