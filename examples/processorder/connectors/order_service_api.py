from processorder.modules.order_service_api import order_service_api
from processorder.project.processorder import project

connector_order_service_api = project.http_connector(
    'Order Service API',
    implementations={'golang': 'net/http', 'cppUserver': 'userver/http', 'cppCoro': 'boost/beast-http', 'python': 'aiohttp', 'rust': 'rust/axum', 'typescript': 'node/http'},
    use_dedicated_listener=False,
    module=order_service_api,
)
