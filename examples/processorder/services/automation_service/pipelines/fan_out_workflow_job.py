from sa_dsl import (
    Appearance,
    Function,
    LOCAL_MODULE,
)

from processorder.endpoints.temporal import endpoint_fan_out_activity_a
from processorder.endpoints.temporal import endpoint_fan_out_activity_b
from processorder.endpoints.temporal import endpoint_fan_out_activity_c
from processorder.endpoints.temporal import endpoint_fan_out_workflow_job
from processorder.packages.automation import automation_package
from processorder.pools.default_pool import default_pool
from processorder.services.automation_service.service import automation_service
from processorder.services.automation_service.service import fan_out_workflow_job_pipeline
from processorder.types.automation_job import automation_job

consume_fan_out_workflow_job = fan_out_workflow_job_pipeline.input(
    'consumeFanOutWorkflowJob',
    endpoint=endpoint_fan_out_workflow_job,
    value_type=automation_job,
    appearance=Appearance(x=-635, y=1287),
)

consume_fan_out_workflow_job.name = 'Consume Fan-Out Workflow Job'

call_fan_out_activity_a = fan_out_workflow_job_pipeline.sink(
    'callFanOutActivityA',
    endpoint=endpoint_fan_out_activity_a,
    value_type=automation_job,
    appearance=Appearance(x=-271, y=1284),
)

call_fan_out_activity_a.name = 'Call Fan-Out Activity A'

split_activity_aresult = fan_out_workflow_job_pipeline.split(
    'splitActivityAResult',
    appearance=Appearance(x=40, y=1312),
)

split_activity_aresult.name = 'Split Activity A Result'

call_fan_out_activity_b = fan_out_workflow_job_pipeline.sink(
    'callFanOutActivityB',
    endpoint=endpoint_fan_out_activity_b,
    value_type=automation_job,
    appearance=Appearance(x=7, y=990),
)

call_fan_out_activity_b.name = 'Call Fan-Out Activity B'

observe_fan_out_activity_b = fan_out_workflow_job_pipeline.map(
    'observeFanOutActivityB',
    function=Function(
        name='ObserveFanoutActivityB',
        package=automation_package,
        description='Observe the typed result returned by the Activity B fan-out branch.\n',
        module=LOCAL_MODULE,
    ),
    value_type=automation_job,
    appearance=Appearance(x=-11, y=793),
)

observe_fan_out_activity_b.name = 'Observe Fan-Out Activity B'

call_fan_out_activity_c = fan_out_workflow_job_pipeline.sink(
    'callFanOutActivityC',
    endpoint=endpoint_fan_out_activity_c,
    value_type=automation_job,
    appearance=Appearance(x=317, y=1313),
)

call_fan_out_activity_c.name = 'Call Fan-Out Activity C'

observe_fan_out_activity_c = fan_out_workflow_job_pipeline.map(
    'observeFanOutActivityC',
    function=Function(
        name='ObserveFanoutActivityC',
        package=automation_package,
        description='Observe the typed result returned by the Activity C fan-out branch.\n',
        module=LOCAL_MODULE,
    ),
    value_type=automation_job,
    appearance=Appearance(x=587, y=1121),
)

observe_fan_out_activity_c.name = 'Observe Fan-Out Activity C'

consume_fan_out_workflow_job >> call_fan_out_activity_a

consume_fan_out_workflow_job.task_pool_call(
    call_fan_out_activity_a,
    pool=default_pool,
)

call_fan_out_activity_a >> split_activity_aresult

split_activity_aresult >> call_fan_out_activity_b

split_activity_aresult.priority_task_pool_call(
    call_fan_out_activity_b,
    order=1,
    priority=2,
    pool=default_pool,
)

call_fan_out_activity_b >> observe_fan_out_activity_b

split_activity_aresult >> call_fan_out_activity_c

split_activity_aresult.priority_task_pool_call(
    call_fan_out_activity_c,
    order=2,
    priority=7,
    pool=default_pool,
)

call_fan_out_activity_c >> observe_fan_out_activity_c
