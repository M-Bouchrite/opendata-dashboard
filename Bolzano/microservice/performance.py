"""Small repeatable HTTP benchmark with no traffic to Open Data Hub."""

import io
import json
import statistics
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from urllib.request import urlopen

from server import StatisticsHandler, ThreadingHTTPServer

# Ten of the 40 records are east of the configured boundary.
SAMPLE = json.dumps({"data": [
    {"scode": str(i), "sname": f"Station {i}",
     "scoordinate": {"x": 11.35 if i < 30 else 11.5, "y": 46.49, "srid": 4326}}
    for i in range(40)
]}).encode()


class QuietHandler(StatisticsHandler):
    def log_message(self, *args):
        pass


def measure(url):
    start = time.perf_counter()
    try:
        with urlopen(url, timeout=5) as response:
            result = json.load(response)
            if result["count"] != 30 or len(result["stations"]) != 30:
                return None
    except (OSError, ValueError, KeyError):
        return None
    return (time.perf_counter() - start) * 1000


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler) as server:
        url = f"http://127.0.0.1:{server.server_port}/stations"
        threading.Thread(target=server.serve_forever, daemon=True).start()
        with patch("parking.urlopen", lambda *args, **kwargs: io.BytesIO(SAMPLE)):
            with ThreadPoolExecutor(max_workers=4) as pool:
                results = list(pool.map(measure, [url] * 100))
        server.shutdown()
    times = sorted(t for t in results if t is not None)
    failures = len(results) - len(times)
    print(f"{len(results)} local requests, 4 workers, {failures} failures")
    if times:
        print(f"Median {statistics.median(times):.2f} ms, 95th percentile {times[(95 * len(times) - 1) // 100]:.2f} ms")
    raise SystemExit(1 if failures else 0)
