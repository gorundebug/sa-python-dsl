from processorder.project.processorder import project

connector_local_cron = project.cron_connector(
    'Local Cron',
    implementations={'golang': 'go/gocron', 'cppUserver': 'cpp/libcron', 'cppCoro': 'cpp/libcron', 'python': 'python/apscheduler', 'rust': 'rust/croner', 'typescript': 'node/croner'},
)
