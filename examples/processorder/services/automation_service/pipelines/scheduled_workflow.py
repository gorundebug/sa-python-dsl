from sa_dsl import (
    Appearance,
    Function,
    LOCAL_MODULE,
)

from processorder.endpoints.temporal import endpoint_temporal_workflow_schedule
from processorder.packages.automation import automation_package
from processorder.services.automation_service.service import scheduled_workflow_pipeline
from processorder.types.automation_job import automation_job

temporal_workflow_schedule = scheduled_workflow_pipeline.input(
    'temporalWorkflowSchedule',
    endpoint=endpoint_temporal_workflow_schedule,
    value_type=automation_job,
    appearance=Appearance(x=-1906, y=846),
)

temporal_workflow_schedule.name = 'Temporal Workflow Schedule'

scheduled_workflow_pause = scheduled_workflow_pipeline.delay(
    'scheduledWorkflowPause',
    duration=250,
    function=Function(
        name='ScheduledWorkflowPause',
        package=automation_package,
        description='Use the official Temporal Workflow timer for a scheduled Workflow.\n',
        module=LOCAL_MODULE,
    ),
    appearance=Appearance(x=-1684, y=1167),
)

scheduled_workflow_pause.name = 'Scheduled Workflow Pause'

process_scheduled_workflow = scheduled_workflow_pipeline.map(
    'processScheduledWorkflow',
    function=Function(
        name='ProcessScheduledWorkflow',
        package=automation_package,
        description='Return the scheduled Workflow job prefixed with workflow:processed:\n',
        module=LOCAL_MODULE,
    ),
    value_type=automation_job,
    appearance=Appearance(x=-1411, y=856),
)

process_scheduled_workflow.name = 'Process Scheduled Workflow'

process_scheduled_workflow >> temporal_workflow_schedule

temporal_workflow_schedule >> scheduled_workflow_pause

scheduled_workflow_pause >> process_scheduled_workflow
