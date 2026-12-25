from sa_dsl import (
    KafkaSaslMechanism,
    KafkaCluster,
    KafkaSecurity,
    KafkaSecurityProtocol,
)

from processorder.project.processorder import project

connector_order_events = project.kafka_connector(
    'Order Events',
    implementations={'golang': 'IBM/Sarama', 'cppUserver': 'userver/kafka', 'cppCoro': 'librdkafka', 'python': 'aiokafka', 'rust': 'rust/rdkafka', 'typescript': 'confluent/kafka-javascript'},
    cluster=KafkaCluster(brokers='redpanda:9092', version='2.8.0', dial_timeout=5000),
    security=KafkaSecurity(protocol=KafkaSecurityProtocol.PLAINTEXT, mechanism=KafkaSaslMechanism.SCRAM_SHA_512, username='', password=''),
)
