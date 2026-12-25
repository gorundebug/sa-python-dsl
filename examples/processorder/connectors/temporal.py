from processorder.project.processorder import project

connector_temporal = project.temporal_connector(
    'Temporal',
    implementations={'golang': 'temporal/go', 'python': 'temporal/python', 'typescript': 'temporal/typescript'},
    address='temporal:7233',
    namespace='default',
    identity='example-automation',
    api_key='',
    tls_enabled=False,
    worker_stop_timeout=5000,
)
