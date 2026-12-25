from sa_dsl import (
    Appearance,
    Function,
    LOCAL_MODULE,
)

from processorder.endpoints.local_cron import endpoint_local_schedule
from processorder.endpoints.temporal import endpoint_activity_job
from processorder.endpoints.temporal import endpoint_fan_out_workflow_job
from processorder.endpoints.temporal import endpoint_workflow_job
from processorder.packages.automation import automation_package
from processorder.services.automation_service.service import submit_automation_jobs_pipeline
from processorder.types.automation_job import automation_job

local_schedule = submit_automation_jobs_pipeline.input(
    'localSchedule',
    endpoint=endpoint_local_schedule,
    value_type=automation_job,
    appearance=Appearance(x=-1250, y=500),
)

local_schedule.name = 'Local Schedule'

split_on_demand_jobs = submit_automation_jobs_pipeline.split(
    'splitOnDemandJobs',
    appearance=Appearance(x=-1010, y=500),
)

split_on_demand_jobs.name = 'Split On-Demand Jobs'

submit_activity_job = submit_automation_jobs_pipeline.sink(
    'submitActivityJob',
    endpoint=endpoint_activity_job,
    value_type=automation_job,
    appearance=Appearance(x=-760, y=350),
)

submit_activity_job.name = 'Submit Activity Job'

observe_activity_result = submit_automation_jobs_pipeline.map(
    'observeActivityResult',
    function=Function(
        name='ObserveActivityResult',
        package=automation_package,
        description='Preserve the result returned through the on-demand Activity endpoint.\n',
        module=LOCAL_MODULE,
    ),
    value_type=automation_job,
    appearance=Appearance(x=-500, y=500),
)

observe_activity_result.name = 'Observe Activity Result'

submit_workflow_job = submit_automation_jobs_pipeline.sink(
    'submitWorkflowJob',
    endpoint=endpoint_workflow_job,
    value_type=automation_job,
    appearance=Appearance(x=-807, y=629),
)

submit_workflow_job.name = 'Submit Workflow Job'

observe_workflow_result = submit_automation_jobs_pipeline.map(
    'observeWorkflowResult',
    function=Function(
        name='ObserveWorkflowResult',
        package=automation_package,
        description='Preserve the result returned through the on-demand Workflow endpoint.\n',
        module=LOCAL_MODULE,
    ),
    value_type=automation_job,
    appearance=Appearance(x=-650, y=788),
)

observe_workflow_result.name = 'Observe Workflow Result'

submit_fan_out_workflow_job = submit_automation_jobs_pipeline.sink(
    'submitFanOutWorkflowJob',
    endpoint=endpoint_fan_out_workflow_job,
    value_type=automation_job,
    appearance=Appearance(x=-967, y=1034),
)

submit_fan_out_workflow_job.name = 'Submit Fan-Out Workflow Job'

local_schedule >> split_on_demand_jobs

split_on_demand_jobs >> submit_activity_job

submit_activity_job >> observe_activity_result

split_on_demand_jobs >> submit_workflow_job

submit_workflow_job >> observe_workflow_result

split_on_demand_jobs >> submit_fan_out_workflow_job
