from sa_dsl import (
    Appearance,
    Function,
    LOCAL_MODULE,
)

from processorder.endpoints.temporal import endpoint_fan_out_activity_c
from processorder.packages.automation import automation_package
from processorder.services.automation_service.service import automation_service
from processorder.services.automation_service.service import fan_out_activity_c_pipeline
from processorder.types.automation_job import automation_job

consume_fan_out_activity_c = fan_out_activity_c_pipeline.input(
    'consumeFanOutActivityC',
    endpoint=endpoint_fan_out_activity_c,
    value_type=automation_job,
    appearance=Appearance(x=553, y=1503),
)

consume_fan_out_activity_c.name = 'Consume Fan-Out Activity C'

process_fan_out_activity_c = fan_out_activity_c_pipeline.map(
    'processFanOutActivityC',
    function=Function(
        name='ProcessFanoutActivityC',
        package=automation_package,
        description="Return the job prefixed with fanout:c: as the result of Activity C.\n",
        module=LOCAL_MODULE,
    ),
    value_type=automation_job,
    appearance=Appearance(x=931, y=1493),
)

process_fan_out_activity_c.name = 'Process Fan-Out Activity C'

process_fan_out_activity_c >> consume_fan_out_activity_c

consume_fan_out_activity_c >> process_fan_out_activity_c

consume_fan_out_activity_c.function_call(
    process_fan_out_activity_c,
)
