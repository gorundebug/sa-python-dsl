from sa_dsl import (
    Appearance,
    Function,
    LOCAL_MODULE,
)

from processorder.endpoints.temporal import endpoint_activity_job
from processorder.packages.automation import automation_package
from processorder.services.automation_service.service import activity_job_pipeline
from processorder.services.automation_service.service import automation_service
from processorder.types.automation_job import automation_job

consume_activity_job = activity_job_pipeline.input(
    'consumeActivityJob',
    endpoint=endpoint_activity_job,
    value_type=automation_job,
    appearance=Appearance(x=-500, y=350),
)

consume_activity_job.name = 'Consume Activity Job'

activity_pause = activity_job_pipeline.delay(
    'activityPause',
    duration=250,
    function=Function(
        name='ActivityPause',
        package=automation_package,
        description='Apply the ordinary local Delay while processing an on-demand Temporal Activity.\n',
        module=LOCAL_MODULE,
    ),
    appearance=Appearance(x=-251, y=219),
)

activity_pause.name = 'Activity Pause'

process_activity_job = activity_job_pipeline.map(
    'processActivityJob',
    function=Function(
        name='ProcessActivityJob',
        package=automation_package,
        description='Record Activity progress with DurableCallHeartbeat, using the value processing: followed by the job. Return the job prefixed with activity:processed:\n',
        module=LOCAL_MODULE,
    ),
    value_type=automation_job,
    appearance=Appearance(x=10, y=350),
)

process_activity_job.name = 'Process Activity Job'

process_activity_job >> consume_activity_job

consume_activity_job >> activity_pause

consume_activity_job.function_call(
    activity_pause,
)

activity_pause >> process_activity_job
