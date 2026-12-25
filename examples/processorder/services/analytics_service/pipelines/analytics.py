from sa_dsl import (
    Appearance,
    Function,
    LOCAL_MODULE,
    VisualStyle,
)

from processorder.endpoints.order_events import endpoint_order_processed
from processorder.packages.analytics import analytics_package
from processorder.services.analytics_service.service import analytics_pipeline
from processorder.types.order_processed import order_processed

consume_order_processed = analytics_pipeline.input(
    'consumeOrderProcessed',
    endpoint=endpoint_order_processed,
    value_type=order_processed,
    appearance=Appearance(x=-1453, y=-510),
)

consume_order_processed.name = 'Consume Order Processed'

count_order_processed = analytics_pipeline.process(
    'countOrderProcessed',
    visual_style=VisualStyle.ACCOUNT,
    function=Function(
        name='CountOrderProcessed',
        package=analytics_package,
        description='Count successful and unsuccessful order result events using the event ID to recognize redelivery, then return every event unchanged for acknowledgement.\n',
        module=LOCAL_MODULE,
    ),
    value_type=order_processed,
    appearance=Appearance(x=-1695, y=-518),
)

count_order_processed.name = 'Count Order Processed'

count_order_processed >> consume_order_processed

consume_order_processed >> count_order_processed
