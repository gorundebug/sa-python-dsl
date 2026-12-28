from sa_dsl import (
    Appearance,
    Function,
    LOCAL_MODULE,
)

from processorder.endpoints.temporal import endpoint_temporal_activity_schedule
from processorder.packages.automation import automation_package
from processorder.services.automation_service.service import scheduled_activity_pipeline
from processorder.types.automation_job import automation_job

temporal_activity_schedule = scheduled_activity_pipeline.input(
    'temporalActivitySchedule',
    endpoint=endpoint_temporal_activity_schedule,
    value_type=automation_job,
    appearance=Appearance(x=-1917, y=639),
)

temporal_activity_schedule.name = 'Temporal Activity Schedule'

scheduled_activity_pause = scheduled_activity_pipeline.delay(
    'scheduledActivityPause',
    duration=250,
    function=Function(
        name='ScheduledActivityPause',
        package=automation_package,
        description='Apply the ordinary local Delay inside an Activity started by Temporal Schedule.\n',
        module=LOCAL_MODULE,
    ),
    appearance=Appearance(x=-1661, y=402),
)

scheduled_activity_pause.name = 'Scheduled Activity Pause'

process_scheduled_activity = scheduled_activity_pipeline.map(
    'processScheduledActivity',
    function=Function(
        name='ProcessScheduledActivity',
        package=automation_package,
        description='Record Activity progress with DurableCallHeartbeat, using the value processing: followed by the job. Return the job prefixed with activity:processed:\n',
        module=LOCAL_MODULE,
    ),
    value_type=automation_job,
    appearance=Appearance(x=-1442, y=655),
)

process_scheduled_activity.name = 'Process Scheduled Activity'

process_scheduled_activity >> temporal_activity_schedule

temporal_activity_schedule >> scheduled_activity_pause

scheduled_activity_pause >> process_scheduled_activity
