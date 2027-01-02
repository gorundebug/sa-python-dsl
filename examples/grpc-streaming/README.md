# Streaming measurement RPCs

The typed model defines three native gRPC streaming modes and three unary client entry points. Upload aggregates a client stream, Download emits a sequence of readings, and Exchange returns each incoming reading after calibration. Each unary entry point exercises the corresponding streaming Sink. The request ID and sequence index correlate results, and per-request state holds the aggregate.

Generate the model for one of the six targets and run `./run-live.sh TARGET GENERATED_PROJECT_DIRECTORY`. The script overlays the authored handlers and protobuf definitions, builds with the generated Docker target, starts the service on an isolated Compose network, and executes the same native gRPC acceptance test for every target.
