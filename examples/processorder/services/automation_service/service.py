from sa_dsl import (
    Appearance,
    GrpcServer,
    Golang,
    HttpServer,
    ServiceModule,
)

from processorder.project.processorder import project

automation_service = project.service(
    'Automation Service',
    appearance=Appearance(color='#00A86B'),
    language=Golang(version='1.26.4'),
    module=ServiceModule(path='github.com/gorundebug/automationservice'),
    http_server=HttpServer(port=9094),
    grpc_server=GrpcServer(port=9204, default_timeout=0),
)

submit_automation_jobs_pipeline = automation_service.pipeline('submitAutomationJobs')

activity_job_pipeline = automation_service.pipeline('activityJob')

workflow_job_pipeline = automation_service.pipeline('workflowJob')

sequential_activity_a_pipeline = automation_service.pipeline('sequentialActivityA')

sequential_activity_b_pipeline = automation_service.pipeline('sequentialActivityB')

fan_out_activity_a_pipeline = automation_service.pipeline('fanOutActivityA')

fan_out_activity_b_pipeline = automation_service.pipeline('fanOutActivityB')

fan_out_activity_c_pipeline = automation_service.pipeline('fanOutActivityC')

fan_out_workflow_job_pipeline = automation_service.pipeline('fanOutWorkflowJob')

scheduled_activity_pipeline = automation_service.pipeline('scheduledActivity')

scheduled_workflow_pipeline = automation_service.pipeline('scheduledWorkflow')

from processorder.services.automation_service.pipelines import submit_automation_jobs as _submit_automation_jobs_pipeline

from processorder.services.automation_service.pipelines import activity_job as _activity_job_pipeline

from processorder.services.automation_service.pipelines import workflow_job as _workflow_job_pipeline

from processorder.services.automation_service.pipelines import sequential_activity_a as _sequential_activity_a_pipeline

from processorder.services.automation_service.pipelines import sequential_activity_b as _sequential_activity_b_pipeline

from processorder.services.automation_service.pipelines import fan_out_activity_a as _fan_out_activity_a_pipeline

from processorder.services.automation_service.pipelines import fan_out_activity_b as _fan_out_activity_b_pipeline

from processorder.services.automation_service.pipelines import fan_out_activity_c as _fan_out_activity_c_pipeline

from processorder.services.automation_service.pipelines import fan_out_workflow_job as _fan_out_workflow_job_pipeline

from processorder.services.automation_service.pipelines import scheduled_activity as _scheduled_activity_pipeline

from processorder.services.automation_service.pipelines import scheduled_workflow as _scheduled_workflow_pipeline
