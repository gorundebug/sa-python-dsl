from processorder.modules.inventory_service_api import inventory_service_api
from processorder.project.processorder import project

connector_inventory_service_api = project.grpc_connector(
    'Inventory Service API',
    implementations={'golang': 'google/grpc', 'cppUserver': 'userver/grpc', 'cppCoro': 'google/grpc', 'python': 'google/grpc', 'rust': 'rust/tonic', 'typescript': 'grpc/grpc-js'},
    address='dns:///localhost:9202',
    connections_count=1,
    module=inventory_service_api,
)
