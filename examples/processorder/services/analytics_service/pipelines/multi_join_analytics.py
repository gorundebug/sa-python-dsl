from sa_dsl import (
    Appearance,
    Function,
    JoinStorageType,
    LOCAL_MODULE,
)

from processorder.endpoints.analytics_functions import endpoint_high_value_analytics
from processorder.endpoints.analytics_functions import endpoint_standard_analytics
from processorder.packages.multijoinanalytics import multijoinanalytics_package
from processorder.services.analytics_service.service import multi_join_analytics_pipeline
from processorder.types.analytics_event import analytics_event
from processorder.types.analytics_key import analytics_key
from processorder.types.analytics_result import analytics_result

key_orders_for_multi_join = multi_join_analytics_pipeline.key_by(
    'keyOrdersForMultiJoin',
    function=Function(
        name='KeyOrdersForMultiJoin',
        package=multijoinanalytics_package,
        description='Key the order analytics event for the multi-way join.',
        module=LOCAL_MODULE,
    ),
    value_type=analytics_event,
    key_type=analytics_key,
    appearance=Appearance(x=-1325, y=-1256),
)

key_orders_for_multi_join.name = 'Key Orders For Multi Join'

key_payments_for_multi_join = multi_join_analytics_pipeline.key_by(
    'keyPaymentsForMultiJoin',
    function=Function(
        name='KeyPaymentsForMultiJoin',
        package=multijoinanalytics_package,
        description='Key the payment analytics event for the multi-way join.',
        module=LOCAL_MODULE,
    ),
    value_type=analytics_event,
    key_type=analytics_key,
    appearance=Appearance(x=-1984, y=-1293),
)

key_payments_for_multi_join.name = 'Key Payments For Multi Join'

key_shipments_for_multi_join = multi_join_analytics_pipeline.key_by(
    'keyShipmentsForMultiJoin',
    function=Function(
        name='KeyShipmentsForMultiJoin',
        package=multijoinanalytics_package,
        description='Key the shipment analytics event for the multi-way join.',
        module=LOCAL_MODULE,
    ),
    value_type=analytics_event,
    key_type=analytics_key,
    appearance=Appearance(x=-365, y=-1315),
)

key_shipments_for_multi_join.name = 'Key Shipments For Multi Join'

multi_join_analytics_events = multi_join_analytics_pipeline.multi_join(
    'multiJoinAnalyticsEvents',
    join_storage=JoinStorageType.HASH_MAP,
    ttl=60000,
    renew_ttl=True,
    function=Function(
        name='MultiJoinAnalyticsEvents',
        package=multijoinanalytics_package,
        description='Combine matching order, payment, and shipment analytics events.',
        module=LOCAL_MODULE,
    ),
    value_type=analytics_result,
    appearance=Appearance(x=-812, y=-1446),
)

multi_join_analytics_events.name = 'Multi Join Analytics Events'

route_analytics_result = multi_join_analytics_pipeline.case(
    'routeAnalyticsResult',
    function=Function(
        name='RouteAnalyticsResult',
        package=multijoinanalytics_package,
        description='Route analytics results with a total of at least 50 to the first branch and all others to the second branch.',
        module=LOCAL_MODULE,
    ),
    appearance=Appearance(x=-89, y=-1589),
)

route_analytics_result.name = 'Route Analytics Result'

high_value_analytics = multi_join_analytics_pipeline.when(
    'highValueAnalytics',
    value_type=analytics_result,
    appearance=Appearance(x=398, y=-1650),
)

high_value_analytics.name = 'High Value Analytics'

standard_analytics = multi_join_analytics_pipeline.when(
    'standardAnalytics',
    value_type=analytics_result,
    appearance=Appearance(x=463, y=-1449),
)

standard_analytics.name = 'Standard Analytics'

write_high_value_analytics = multi_join_analytics_pipeline.sink(
    'writeHighValueAnalytics',
    endpoint=endpoint_high_value_analytics,
    value_type=analytics_result,
    appearance=Appearance(x=820, y=-1669),
)

write_high_value_analytics.name = 'Write High Value Analytics'

write_standard_analytics = multi_join_analytics_pipeline.sink(
    'writeStandardAnalytics',
    endpoint=endpoint_standard_analytics,
    value_type=analytics_result,
    appearance=Appearance(x=966, y=-1453),
)

write_standard_analytics.name = 'Write Standard Analytics'

key_orders_for_multi_join >> multi_join_analytics_events

multi_join_analytics_events << key_payments_for_multi_join

multi_join_analytics_events << key_shipments_for_multi_join

multi_join_analytics_events >> route_analytics_result

route_analytics_result >> high_value_analytics

route_analytics_result >> standard_analytics

high_value_analytics >> write_high_value_analytics

standard_analytics >> write_standard_analytics
