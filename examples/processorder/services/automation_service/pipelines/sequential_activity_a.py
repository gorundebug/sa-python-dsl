from sa_dsl import (
    Appearance,
    Function,
    LOCAL_MODULE,
)

from processorder.endpoints.temporal import endpoint_sequential_activity_a
from processorder.packages.automation import automation_package
from processorder.services.automation_service.service import automation_service
from processorder.services.automation_service.service import sequential_activity_a_pipeline
from processorder.types.automation_job import automation_job

consume_sequential_activity_a = sequential_activity_a_pipeline.input(
    'consumeSequentialActivityA',
    endpoint=endpoint_sequential_activity_a,
    value_type=automation_job,
    appearance=Appearance(x=302, y=489),
)

consume_sequential_activity_a.name = 'Consume Sequential Activity A'

process_sequential_activity_a = sequential_activity_a_pipeline.map(
    'processSequentialActivityA',
    function=Function(
        name='ProcessSequentialActivityA',
        package=automation_package,
        description="Return the job prefixed with sequential:a: as the result of Activity A.\n",
        module=LOCAL_MODULE,
    ),
    value_type=automation_job,
    appearance=Appearance(x=568, y=486),
)

process_sequential_activity_a.name = 'Process Sequential Activity A'

process_sequential_activity_a >> consume_sequential_activity_a

consume_sequential_activity_a >> process_sequential_activity_a

consume_sequential_activity_a.function_call(
    process_sequential_activity_a,
)
