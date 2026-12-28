from sa_dsl import (
    Appearance,
    Function,
    LOCAL_MODULE,
)

from processorder.endpoints.inventory_service_api import endpoint_process_order_item
from processorder.endpoints.order_events import endpoint_order_processed
from processorder.endpoints.order_service_api import endpoint_process_order
from processorder.packages.order import order_package
from processorder.pools.default_pool import default_pool
from processorder.services.order_service.service import order_pipeline
from processorder.services.order_service.service import order_service
from processorder.types.order import order
from processorder.types.order_item import order_item
from processorder.types.order_item_result import order_item_result
from processorder.types.order_processed import order_processed
from processorder.types.order_state import order_state

process_order = order_pipeline.input(
    'processOrder',
    endpoint=endpoint_process_order,
    value_type=order,
    appearance=Appearance(x=-760, y=-367),
)

process_order.name = 'Process Order'

convert_order = order_pipeline.convert(
    'convertOrder',
    value_type=order,
    appearance=Appearance(x=-760, y=-597),
)

convert_order.name = 'Convert Order'

split_pipeline = order_pipeline.split(
    'splitPipeline',
    appearance=Appearance(x=-640, y=-597),
)

split_pipeline.name = 'Split Pipeline'

soft_deadline = order_pipeline.delay(
    'softDeadline',
    duration=1000,
    function=Function(
        name='SoftDeadline',
        package=order_package,
        description='Trigger the timeout branch shortly before the request deadline, leaving the configured duration to assemble a response.\nWhen no request deadline exists, use the configured duration itself. Never wait past an existing deadline.\n',
        module=LOCAL_MODULE,
    ),
    appearance=Appearance(x=-477, y=-444),
)

soft_deadline.name = 'Soft Deadline'

map_to_order_state = order_pipeline.map(
    'mapToOrderState',
    function=Function(
        name='MapToOrderState',
        package=order_package,
        description='Produce a TIMED_OUT order result that preserves the order ID and submitted total.\nDo not add item results at this stage; results received before the timeout are included in the final response.\nRecord the time when this result is produced.\n',
        module=LOCAL_MODULE,
    ),
    value_type=order_state,
    appearance=Appearance(x=-368, y=-227),
)

map_to_order_state.name = 'Map to Order State'

merge_results = order_pipeline.merge(
    'mergeResults',
    appearance=Appearance(x=-228, y=130),
)

merge_results.name = 'Merge Results'

split_order_result = order_pipeline.split(
    'splitOrderResult',
    appearance=Appearance(x=-671, y=-129),
)

split_order_result.name = 'Split Order Result'

publish_order_processed = order_pipeline.sink(
    'publishOrderProcessed',
    endpoint=endpoint_order_processed,
    value_type=order_processed,
    appearance=Appearance(x=-944, y=-255),
)

publish_order_processed.name = 'Publish Order Processed'

process_order_items = order_pipeline.flat_map(
    'processOrderItems',
    function=Function(
        name='ProcessOrderItems',
        package=order_package,
        description="Emit every order item independently for inventory processing.\nPreserve each item's data and assign the parent order ID.\n",
        module=LOCAL_MODULE,
    ),
    value_type=order_item,
    appearance=Appearance(x=-198, y=-662),
)

process_order_items.name = 'Process Order Items'

process_order_item = order_pipeline.sink(
    'processOrderItem',
    endpoint=endpoint_process_order_item,
    value_type=order_item_result,
    appearance=Appearance(x=-60, y=-375),
)

process_order_item.name = 'Process Order Item'

map_order_item_result_to_order_state = order_pipeline.map(
    'mapOrderItemResultToOrderState',
    function=Function(
        name='MapOrderItemResultToOrderState',
        package=order_package,
        description='Produce an order result containing one inventory result and preserving its order ID.\nMark it CONFIRMED when the item was reserved; otherwise mark it PARTIALLY_CONFIRMED.\nRecord the time when this result is produced.\n',
        module=LOCAL_MODULE,
    ),
    value_type=order_state,
    appearance=Appearance(x=103, y=-52),
)

map_order_item_result_to_order_state.name = 'Map Order Item Result To Order State'

map_to_order_processed = order_pipeline.map(
    'mapToOrderProcessed',
    function=Function(
        name='MapToOrderProcessed',
        package=order_package,
        description='Create an OrderProcessed event from each order result or timeout.\nGive each result a deterministic event ID derived from the order ID, result kind and sorted item IDs. The same logical result retains its identity on replay.\nPreserve the order ID, status, and processing time. Count all item results and reserved items; for unsuccessful orders use the final status as the failure reason.\n',
        module=LOCAL_MODULE,
    ),
    value_type=order_processed,
    appearance=Appearance(x=-821, y=-26),
)

map_to_order_processed.name = 'MapToOrderProcessed'

process_order_item_error = order_pipeline.error(
    'processOrderItemError',
    value_type=order_state,
    appearance=Appearance(x=-134, y=-129),
)

process_order_item_error.name = 'ProcessOrderItemError'

split_order_result >> process_order

process_order >> convert_order

process_order.function_call(
    convert_order,
)

convert_order >> split_pipeline

convert_order.task_pool_call(
    split_pipeline,
    pool=default_pool,
)

split_pipeline >> soft_deadline

split_pipeline.parallel_call(
    soft_deadline,
    order=2,
)

soft_deadline >> map_to_order_state

merge_results << map_to_order_state

merge_results << map_order_item_result_to_order_state

merge_results << process_order_item_error

merge_results >> split_order_result

merge_results.function_call(
    split_order_result,
)

map_to_order_processed >> publish_order_processed

split_pipeline >> process_order_items

split_pipeline.parallel_call(
    process_order_items,
    order=1,
)

process_order_items >> process_order_item

process_order_item >> map_order_item_result_to_order_state

split_order_result >> map_to_order_processed

process_order_item >> process_order_item_error
