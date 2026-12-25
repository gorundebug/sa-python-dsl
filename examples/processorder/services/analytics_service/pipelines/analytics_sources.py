from sa_dsl import Appearance

from processorder.endpoints.analytics_functions import endpoint_analytics_orders
from processorder.endpoints.analytics_functions import endpoint_analytics_payments
from processorder.endpoints.analytics_functions import endpoint_analytics_shipments
from processorder.services.analytics_service.service import analytics_sources_pipeline
from processorder.types.analytics_event import analytics_event

analytics_orders = analytics_sources_pipeline.input(
    'analyticsOrders',
    endpoint=endpoint_analytics_orders,
    value_type=analytics_event,
    appearance=Appearance(x=-1739, y=-1133),
)

analytics_orders.name = 'Analytics Orders'

split_analytics_orders = analytics_sources_pipeline.split(
    'splitAnalyticsOrders',
    appearance=Appearance(x=-1529, y=-1100),
)

split_analytics_orders.name = 'Split Analytics Orders'

analytics_payments = analytics_sources_pipeline.input(
    'analyticsPayments',
    endpoint=endpoint_analytics_payments,
    value_type=analytics_event,
    appearance=Appearance(x=-2307, y=-767),
)

analytics_payments.name = 'Analytics Payments'

split_analytics_payments = analytics_sources_pipeline.split(
    'splitAnalyticsPayments',
    appearance=Appearance(x=-1945, y=-776),
)

split_analytics_payments.name = 'Split Analytics Payments'

analytics_shipments = analytics_sources_pipeline.input(
    'analyticsShipments',
    endpoint=endpoint_analytics_shipments,
    value_type=analytics_event,
    appearance=Appearance(x=12, y=-1308),
)

analytics_shipments.name = 'Analytics Shipments'

analytics_orders >> split_analytics_orders

analytics_payments >> split_analytics_payments
