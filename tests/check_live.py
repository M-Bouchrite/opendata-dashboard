"""Check the running dashboard, its private statistics API and a live count."""

import json
import os
from urllib.request import Request, urlopen


def fetch(url, payload=None):
    body = json.dumps(payload).encode() if payload is not None else None
    request = Request(url, data=body, headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=40) as response:
        if response.status != 200 or response.headers.get_content_type() != "application/json":
            raise ValueError(f"{url} did not return HTTP 200 with JSON")
        return json.load(response)


def check():
    app = "http://127.0.0.1:8080"
    host = os.getenv("STATISTICS_HOST", "127.0.0.1")
    port = os.getenv("STATISTICS_PORT", "8000")
    service = f"http://{host}:{port}"
    for url in (app, service):
        if fetch(url + "/health") != {"status": "ok"}:
            raise ValueError(f"Health check failed for {url}")
        print("PASS", url, "is healthy")
    choices = fetch(app + "/api/datasets")["Items"]
    if {row["Id"] for row in choices} != {"ParkingStation", "ParkingSensor", "MeteoStation"}:
        raise ValueError("Unexpected dataset list")
    print("PASS The dashboard offers all three datasets")
    data = fetch(app + "/api/count?dataset=ParkingStation")
    if data["dataset"] != "ParkingStation" or type(data["count"]) is not int or data["count"] < 0:
        raise ValueError("Invalid live count")
    print("PASS Live count through the dashboard", json.dumps(data))


if __name__ == "__main__":
    check()
