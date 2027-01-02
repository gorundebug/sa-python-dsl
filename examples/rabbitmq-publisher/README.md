# TypeScript RabbitMQ publication

Submit an event over HTTP, normalize its value in the graph, and publish it through the native RabbitMQ Sink. The HTTP response reports the broker's publication outcome. The acceptance test independently retrieves messages from the real RabbitMQ queue to verify their contents.

Generate the TypeScript project, then run `./run-live.sh GENERATED_PROJECT_DIRECTORY`. The script uses the generated Docker build and Compose RabbitMQ profile with isolated test credentials and resources.
