from sa_dsl import Appearance

from processorder.endpoints.local_cron import endpoint_analytics_schedule
from processorder.services.analytics_service.service import analytics_schedule_pipeline
from processorder.types.automation_job import automation_job

analytics_schedule = analytics_schedule_pipeline.input(
    'analyticsSchedule',
    endpoint=endpoint_analytics_schedule,
    value_type=automation_job,
    appearance=Appearance(x=-1905, y=-497),
)

analytics_schedule.name = 'Analytics Schedule'
