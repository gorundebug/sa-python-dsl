"""Exercise both server and client pipelines over the real HTTP listener."""
import concurrent.futures
import json
import os
import time
import urllib.parse
import urllib.request


base = os.environ.get("QUOTE_HTTP_URL", "http://quoteworker:8080")
for attempt in range(120):
    try:
        with urllib.request.urlopen(base + "/health/ready", timeout=2) as response:
            if response.status == 200:
                break
    except (OSError, urllib.error.HTTPError):
        time.sleep(0.5)
else:
    raise RuntimeError("quote HTTP service did not start")


def verify(index):
    # Concurrent requests have distinct IDs and must receive their own results.
    for prefix in ("", "/client"):
        identity = f"A{index}R"
        query = urllib.parse.urlencode({"request": identity})
        with urllib.request.urlopen(f"{base}{prefix}/quote/read?{query}", timeout=10) as response:
            actual = json.load(response)
            assert actual == {"id": identity, "text": "READ: QUOTE " + identity}, (prefix, actual)
        identity = f"A{index}S"
        body = json.dumps({"id": identity, "text": f"  hello {index}  "}).encode()
        req = urllib.request.Request(base + prefix + "/quote/submit", data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as response:
            actual = json.load(response)
            assert actual == {"id": identity, "text": f"HELLO {index}"}, (prefix, actual)


with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
    list(executor.map(verify, range(1, 9)))
print("HTTP GET, POST, Sink and typed prefix property verified")
