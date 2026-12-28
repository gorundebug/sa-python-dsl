from sa_dsl import (
    Appearance,
    Function,
    LOCAL_MODULE,
)

from processorder.packages.substreamanalytics import substreamanalytics_package
from processorder.services.analytics_service.service import substream_analytics_pipeline
from processorder.types.analytics_event import analytics_event
from processorder.types.analytics_result import analytics_result

analyze_analytics_substream = substream_analytics_pipeline.substream(
    'analyzeAnalyticsSubstream',
    value_type=analytics_event,
    appearance=Appearance(x=-1740, y=-2860),
)

analyze_analytics_substream.name = 'Analyze Analytics Substream'

build_substream_analytics_result = substream_analytics_pipeline.map(
    'buildSubstreamAnalyticsResult',
    function=Function(
        name='BuildSubstreamAnalyticsResult',
        package=substreamanalytics_package,
        description='Return a substream analytics result that keeps the event key and has twice the event value as its total.',
        module=LOCAL_MODULE,
    ),
    value_type=analytics_result,
    appearance=Appearance(x=-1110, y=-2860),
)

build_substream_analytics_result.name = 'Build Substream Analytics Result'

build_substream_analytics_result >> analyze_analytics_substream

analyze_analytics_substream >> build_substream_analytics_result
