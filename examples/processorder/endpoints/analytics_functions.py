from sa_dsl import Function

from processorder.connectors.analytics_functions import connector_analytics_functions
from processorder.packages.endpoint import endpoint_package

endpoint_analytics_orders = connector_analytics_functions.endpoint(
    'Analytics Orders',
    enabled=True,
    function=Function(
        name='AnalyticsOrders',
        package=endpoint_package,
        public=False,
        description='Produce a deterministic order analytics event for the canonical join examples.',
    ),
)

endpoint_analytics_payments = connector_analytics_functions.endpoint(
    'Analytics Payments',
    enabled=True,
    function=Function(
        name='AnalyticsPayments',
        package=endpoint_package,
        public=False,
        description='Produce a deterministic payment analytics event for the canonical join examples.',
    ),
)

endpoint_analytics_shipments = connector_analytics_functions.endpoint(
    'Analytics Shipments',
    enabled=True,
    function=Function(
        name='AnalyticsShipments',
        package=endpoint_package,
        public=False,
        description='Produce a deterministic shipment analytics event for the canonical multi-way join example.',
    ),
)

endpoint_joined_analytics = connector_analytics_functions.endpoint(
    'Joined Analytics',
    enabled=True,
    function=Function(
        name='JoinedAnalytics',
        package=endpoint_package,
        public=False,
        description='Validate the result of the two-way analytics join.',
    ),
)

endpoint_high_value_analytics = connector_analytics_functions.endpoint(
    'High Value Analytics',
    enabled=True,
    function=Function(
        name='HighValueAnalytics',
        package=endpoint_package,
        public=False,
        description='Validate analytics results routed to the high-value Case branch.',
    ),
)

endpoint_standard_analytics = connector_analytics_functions.endpoint(
    'Standard Analytics',
    enabled=True,
    function=Function(
        name='StandardAnalytics',
        package=endpoint_package,
        public=False,
        description='Validate analytics results routed to the standard Case branch.',
    ),
)

endpoint_cycle_analytics_input = connector_analytics_functions.endpoint(
    'Cycle Analytics Input',
    enabled=True,
    function=Function(
        name='CycleAnalyticsInput',
        package=endpoint_package,
        public=False,
        description='Produce one deterministic analytics event that exercises the finite feedback cycle.',
    ),
)

endpoint_cycle_analytics_result = connector_analytics_functions.endpoint(
    'Cycle Analytics Result',
    enabled=True,
    function=Function(
        name='CycleAnalyticsResult',
        package=endpoint_package,
        public=False,
        description='Validate the terminal event emitted after three passes through the feedback cycle.',
    ),
)

endpoint_substream_analytics_input = connector_analytics_functions.endpoint(
    'Substream Analytics Input',
    enabled=True,
    function=Function(
        name='SubstreamAnalyticsInput',
        package=endpoint_package,
        public=False,
        description='Produce one deterministic analytics event that invokes the service-local SubStream example.',
    ),
)

endpoint_substream_analytics_result = connector_analytics_functions.endpoint(
    'Substream Analytics Result',
    enabled=True,
    function=Function(
        name='SubstreamAnalyticsResult',
        package=endpoint_package,
        public=False,
        description='Validate the result returned by the service-local SubStream example.',
    ),
)
