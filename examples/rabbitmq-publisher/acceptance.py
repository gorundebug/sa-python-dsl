"""Verify native RabbitMQ acceptance and inspect actual queued message bodies."""
import base64
import concurrent.futures
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from proton.utils import BlockingConnection

for attempt in range(120):
    try:
        with urllib.request.urlopen("http://eventprocessor:8080/health/ready", timeout=2) as response:
            if response.status == 200:
                break
    except OSError:
        time.sleep(0.5)
else:
    raise RuntimeError("event processor did not start")


def verify(index):
    identity = f"event-{index}"
    body = json.dumps({"id": identity, "value": f"  sample {index}  "}).encode()
    request = urllib.request.Request("http://eventprocessor:8080/event", data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=15) as response:
        assert json.load(response) == {"id": identity, "accepted": True, "reason": ""}


with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
    list(executor.map(verify, range(1, 5)))

# Inspect the actual AMQP 1.0 deliveries with an independent native client.
connection = BlockingConnection("amqp://example:example-local-only@rabbitmq:5672/", timeout=10)
try:
    receiver = connection.create_receiver("/queues/example.processed", credit=4)
    actual = []
    for _ in range(4):
        message = receiver.receive(timeout=10)
        actual.append(json.loads(message.body if isinstance(message.body, str) else bytes(message.body)))
        receiver.accept()
finally:
    connection.close()
assert sorted(actual, key=lambda event: event["id"]) == [{"id": f"event-{index}", "value": f"SAMPLE {index}"} for index in range(1, 5)]
# Remove only the test's own binding to exercise native unroutable delivery.
credentials = base64.b64encode(b"example:example-local-only").decode()
base = "http://rabbitmq:15672/api/bindings/%2F/e/example.events/q/example.processed"
headers = {"Authorization": f"Basic {credentials}"}
with urllib.request.urlopen(urllib.request.Request(base, headers=headers), timeout=10) as response:
    bindings = json.load(response)
assert len(bindings) == 1, bindings
binding = urllib.parse.quote(bindings[0]["properties_key"], safe="")
with urllib.request.urlopen(urllib.request.Request(base + "/" + binding, method="DELETE", headers=headers), timeout=10):
    pass
request = urllib.request.Request("http://eventprocessor:8080/event", data=b'{"id":"unroutable","value":"test"}', headers={"Content-Type":"application/json"})
try:
    urllib.request.urlopen(request, timeout=15).close()
except urllib.error.HTTPError as error:
    outcome = json.load(error)
    assert error.code == 503 and outcome["id"] == "unroutable" and not outcome["accepted"] and outcome["reason"], outcome
else:
    raise AssertionError("Unroutable publication was reported as accepted")
print("TypeScript RabbitMQ native Sink acceptance, queue payloads and unroutable outcome verified")
