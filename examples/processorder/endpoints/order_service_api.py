from sa_dsl import Function

from processorder.connectors.order_service_api import connector_order_service_api
from processorder.packages.endpoint import endpoint_package

endpoint_process_order = connector_order_service_api.post(
    'Process Order',
    path='/v1/processorder',
    function=Function(
        name='ProcessOrder',
        package=endpoint_package,
        public=False,
        description='Accept orders with at least one item, unique nonempty item IDs and positive quantities; reject malformed or invalid requests as client errors.\nRedact internal failure details in public item responses.\nReuse X-Request-ID when supplied, otherwise generate an order ID. Preserve customer, item, price, and X-Trace data, and apply the configured timeout of five seconds by default.\nReturn one response per order. When all items finish, use CONFIRMED only if every item was reserved; otherwise use PARTIALLY_CONFIRMED. If the deadline wins, return TIMED_OUT with the item results received so far.\nCalculate the total from processed item prices, falling back to the submitted total when no item result arrived, and include individual item failures in the response.\n',
    ),
)
