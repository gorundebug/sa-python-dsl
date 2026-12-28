from sa_dsl import (
    Appearance,
    Function,
    LOCAL_MODULE,
)

from processorder.endpoints.temporal import endpoint_sequential_activity_b
from processorder.packages.automation import automation_package
from processorder.services.automation_service.service import automation_service
from processorder.services.automation_service.service import sequential_activity_b_pipeline
from processorder.types.automation_job import automation_job

consume_sequential_activity_b = sequential_activity_b_pipeline.input(
    'consumeSequentialActivityB',
    endpoint=endpoint_sequential_activity_b,
    value_type=automation_job,
    appearance=Appearance(x=503, y=658),
)

consume_sequential_activity_b.name = 'Consume Sequential Activity B'

process_sequential_activity_b = sequential_activity_b_pipeline.map(
    'processSequentialActivityB',
    function=Function(
        name='ProcessSequentialActivityB',
        package=automation_package,
        description="Return the job prefixed with sequential:b: as the result of Activity B.\n",
        module=LOCAL_MODULE,
    ),
    value_type=automation_job,
    appearance=Appearance(x=804, y=660),
)

process_sequential_activity_b.name = 'Process Sequential Activity B'

process_sequential_activity_b >> consume_sequential_activity_b

consume_sequential_activity_b >> process_sequential_activity_b

consume_sequential_activity_b.function_call(
    process_sequential_activity_b,
)
