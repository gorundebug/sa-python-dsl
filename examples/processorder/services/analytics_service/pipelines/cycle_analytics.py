from sa_dsl import (
    Appearance,
    Function,
    LOCAL_MODULE,
)

from processorder.endpoints.analytics_functions import endpoint_cycle_analytics_input
from processorder.endpoints.analytics_functions import endpoint_cycle_analytics_result
from processorder.packages.cycleanalytics import cycleanalytics_package
from processorder.services.analytics_service.service import cycle_analytics_pipeline
from processorder.types.analytics_event import analytics_event

cycle_analytics_input = cycle_analytics_pipeline.input(
    'cycleAnalyticsInput',
    endpoint=endpoint_cycle_analytics_input,
    value_type=analytics_event,
    appearance=Appearance(x=-2362, y=-1830),
)

cycle_analytics_input.name = 'Cycle Analytics Input'

merge_cycle_analytics = cycle_analytics_pipeline.merge(
    'mergeCycleAnalytics',
    appearance=Appearance(x=-1830, y=-1827),
)

merge_cycle_analytics.name = 'Merge Cycle Analytics'

advance_cycle_analytics = cycle_analytics_pipeline.map(
    'advanceCycleAnalytics',
    function=Function(
        name='AdvanceCycleAnalytics',
        package=cycleanalytics_package,
        description='Increment the cycle counter while preserving the analytics event identity.',
        module=LOCAL_MODULE,
    ),
    value_type=analytics_event,
    appearance=Appearance(x=-1502, y=-1648),
)

advance_cycle_analytics.name = 'Advance Cycle Analytics'

split_cycle_analytics = cycle_analytics_pipeline.split(
    'splitCycleAnalytics',
    appearance=Appearance(x=-830, y=-1687),
)

split_cycle_analytics.name = 'Split Cycle Analytics'

continue_cycle_analytics = cycle_analytics_pipeline.filter(
    'continueCycleAnalytics',
    function=Function(
        name='ContinueCycleAnalytics',
        package=cycleanalytics_package,
        description='Keep intermediate analytics events whose cycle counter is below three.',
        module=LOCAL_MODULE,
    ),
    appearance=Appearance(x=-879, y=-2196),
)

continue_cycle_analytics.name = 'Continue Cycle Analytics'

complete_cycle_analytics = cycle_analytics_pipeline.filter(
    'completeCycleAnalytics',
    function=Function(
        name='CompleteCycleAnalytics',
        package=cycleanalytics_package,
        description='Keep the terminal analytics event once its cycle counter reaches three.',
        module=LOCAL_MODULE,
    ),
    appearance=Appearance(x=-529, y=-1718),
)

complete_cycle_analytics.name = 'Complete Cycle Analytics'

cycle_analytics_link = cycle_analytics_pipeline.cycle_link(
    'cycleAnalyticsLink',
    appearance=Appearance(x=-1311, y=-2114),
)

cycle_analytics_link.name = 'Cycle Analytics Link'

write_cycle_analytics = cycle_analytics_pipeline.sink(
    'writeCycleAnalytics',
    endpoint=endpoint_cycle_analytics_result,
    value_type=analytics_event,
    appearance=Appearance(x=-545, y=-2204),
)

write_cycle_analytics.name = 'Write Cycle Analytics'

merge_cycle_analytics << cycle_analytics_input

merge_cycle_analytics << cycle_analytics_link

merge_cycle_analytics >> advance_cycle_analytics

advance_cycle_analytics >> split_cycle_analytics

split_cycle_analytics >> continue_cycle_analytics

split_cycle_analytics >> complete_cycle_analytics

continue_cycle_analytics >> cycle_analytics_link

complete_cycle_analytics >> write_cycle_analytics
