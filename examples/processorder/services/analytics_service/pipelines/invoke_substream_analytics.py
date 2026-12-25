from sa_dsl import (
    Appearance,
    Function,
    LOCAL_MODULE,
)

from processorder.endpoints.analytics_functions import endpoint_substream_analytics_input
from processorder.endpoints.analytics_functions import endpoint_substream_analytics_result
from processorder.packages.substreamanalytics import substreamanalytics_package
from processorder.services.analytics_service.service import invoke_substream_analytics_pipeline
from processorder.types.analytics_event import analytics_event
from processorder.types.analytics_result import analytics_result

substream_analytics_input = invoke_substream_analytics_pipeline.input(
    'substreamAnalyticsInput',
    endpoint=endpoint_substream_analytics_input,
    value_type=analytics_event,
    appearance=Appearance(x=-2362, y=-2530),
)

substream_analytics_input.name = 'Substream Analytics Input'

invoke_analytics_substream = invoke_substream_analytics_pipeline.map(
    'invokeAnalyticsSubstream',
    function=Function(
        name='InvokeAnalyticsSubstream',
        package=substreamanalytics_package,
        description='Invoke the service-local analytics SubStream and emit its returned result.',
        module=LOCAL_MODULE,
    ),
    value_type=analytics_result,
    appearance=Appearance(x=-1740, y=-2530),
)

invoke_analytics_substream.name = 'Invoke Analytics Substream'

write_substream_analytics = invoke_substream_analytics_pipeline.sink(
    'writeSubstreamAnalytics',
    endpoint=endpoint_substream_analytics_result,
    value_type=analytics_result,
    appearance=Appearance(x=-1110, y=-2530),
)

write_substream_analytics.name = 'Write Substream Analytics'

substream_analytics_input >> invoke_analytics_substream

invoke_analytics_substream >> write_substream_analytics
