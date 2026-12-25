from sa_dsl import Function

from processorder.connectors.order_events import connector_order_events
from processorder.packages.endpoint import endpoint_package

endpoint_order_processed = connector_order_events.topic(
    'Order Processed',
    enabled=True,
    create_topic=True,
    topic='order-processed',
    partitions=1,
    consumer_group='analytics-service',
    replication_factor=1,
    use_partitioner=False,
    function=Function(
        name='OrderProcessedEndpoint',
        package=endpoint_package,
        public=False,
        description='Exchange at-least-once OrderProcessed events keyed by order ID for partitioning. Include a stable event ID so consumers can recognize redelivery of the same result.\nProducers include the final status, processing time, total and confirmed item counts, and a failure reason for unsuccessful orders.\nConsumers decode the event and mark its Kafka message processed only after the pipeline handles it successfully.\n',
    ),
)
