from sa_dsl import (
    Appearance,
    Function,
    LOCAL_MODULE,
)

from processorder.endpoints.temporal import endpoint_sequential_activity_a
from processorder.endpoints.temporal import endpoint_sequential_activity_b
from processorder.endpoints.temporal import endpoint_workflow_job
from processorder.packages.automation import automation_package
from processorder.pools.default_pool import default_pool
from processorder.services.automation_service.service import automation_service
from processorder.services.automation_service.service import workflow_job_pipeline
from processorder.types.automation_job import automation_job

consume_workflow_job = workflow_job_pipeline.input(
    'consumeWorkflowJob',
    endpoint=endpoint_workflow_job,
    value_type=automation_job,
    appearance=Appearance(x=-515, y=635),
)

consume_workflow_job.name = 'Consume Workflow Job'

workflow_pause = workflow_job_pipeline.delay(
    'workflowPause',
    duration=250,
    function=Function(
        name='WorkflowPause',
        package=automation_package,
        description='Use the same Delay contract backed by the Temporal Workflow timer.\n',
        module=LOCAL_MODULE,
    ),
    appearance=Appearance(x=-233, y=504),
)

workflow_pause.name = 'Workflow Pause'

call_sequential_activity_a = workflow_job_pipeline.sink(
    'callSequentialActivityA',
    endpoint=endpoint_sequential_activity_a,
    value_type=automation_job,
    appearance=Appearance(x=49, y=473),
)

call_sequential_activity_a.name = 'Call Sequential Activity A'

call_sequential_activity_b = workflow_job_pipeline.sink(
    'callSequentialActivityB',
    endpoint=endpoint_sequential_activity_b,
    value_type=automation_job,
    appearance=Appearance(x=270, y=650),
)

call_sequential_activity_b.name = 'Call Sequential Activity B'

process_workflow_job = workflow_job_pipeline.map(
    'processWorkflowJob',
    function=Function(
        name='ProcessWorkflowJob',
        package=automation_package,
        description='Continue the Workflow as new once with the job prefixed with continued: and then return the job without this prefix, prefixed with workflow:processed:\n',
        module=LOCAL_MODULE,
    ),
    value_type=automation_job,
    appearance=Appearance(x=-59, y=654),
)

process_workflow_job.name = 'Process Workflow Job'

process_workflow_job >> consume_workflow_job

consume_workflow_job >> workflow_pause

consume_workflow_job.function_call(
    workflow_pause,
)

workflow_pause >> call_sequential_activity_a

workflow_pause.task_pool_call(
    call_sequential_activity_a,
    pool=default_pool,
)

call_sequential_activity_a >> call_sequential_activity_b

call_sequential_activity_a.priority_task_pool_call(
    call_sequential_activity_b,
    priority=2,
    pool=default_pool,
)

call_sequential_activity_b >> process_workflow_job

call_sequential_activity_b.task_pool_call(
    process_workflow_job,
    pool=default_pool,
)
