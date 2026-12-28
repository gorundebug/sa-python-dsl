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
        description='Produce two order analytics events for the join examples: key high-value with value 10 and key standard with value 1.',
    ),
)

endpoint_analytics_payments = connector_analytics_functions.endpoint(
    'Analytics Payments',
    enabled=True,
    function=Function(
        name='AnalyticsPayments',
        package=endpoint_package,
        public=False,
        description='Produce two payment analytics events for the join examples: key high-value with value 20 and key standard with value 2.',
    ),
)

endpoint_analytics_shipments = connector_analytics_functions.endpoint(
    'Analytics Shipments',
    enabled=True,
    function=Function(
        name='AnalyticsShipments',
        package=endpoint_package,
        public=False,
        description='Produce two shipment analytics events for the multi-way join example: key high-value with value 30 and key standard with value 3.',
    ),
)

endpoint_joined_analytics = connector_analytics_functions.endpoint(
    'Joined Analytics',
    enabled=True,
    function=Function(
        name='JoinedAnalytics',
        package=endpoint_package,
        public=False,
        description='Accept only the two-way join results with key high-value and total 30 or key standard and total 3; return an error for any other result.',
    ),
)

endpoint_high_value_analytics = connector_analytics_functions.endpoint(
    'High Value Analytics',
    enabled=True,
    function=Function(
        name='HighValueAnalytics',
        package=endpoint_package,
        public=False,
        description='Accept only the multi-way join result with key high-value and total 60; return an error for any other result.',
    ),
)

endpoint_standard_analytics = connector_analytics_functions.endpoint(
    'Standard Analytics',
    enabled=True,
    function=Function(
        name='StandardAnalytics',
        package=endpoint_package,
        public=False,
        description='Accept only the multi-way join result with key standard and total 6; return an error for any other result.',
    ),
)

endpoint_cycle_analytics_input = connector_analytics_functions.endpoint(
    'Cycle Analytics Input',
    enabled=True,
    function=Function(
        name='CycleAnalyticsInput',
        package=endpoint_package,
        public=False,
        description='Produce one analytics event with key cycle and value 0 that starts the finite feedback cycle.',
    ),
)

endpoint_cycle_analytics_result = connector_analytics_functions.endpoint(
    'Cycle Analytics Result',
    enabled=True,
    function=Function(
        name='CycleAnalyticsResult',
        package=endpoint_package,
        public=False,
        description='Accept only the terminal event of the feedback cycle, with key cycle and value 3; return an error for any other event.',
    ),
)

endpoint_substream_analytics_input = connector_analytics_functions.endpoint(
    'Substream Analytics Input',
    enabled=True,
    function=Function(
        name='SubstreamAnalyticsInput',
        package=endpoint_package,
        public=False,
        description='Produce one analytics event with key substream and value 7 for the service-local SubStream example.',
    ),
)

endpoint_substream_analytics_result = connector_analytics_functions.endpoint(
    'Substream Analytics Result',
    enabled=True,
    function=Function(
        name='SubstreamAnalyticsResult',
        package=endpoint_package,
        public=False,
        description='Accept only the SubStream result with key substream and total 14; return an error for any other result.',
    ),
)
