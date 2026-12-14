"""Serve the Open Data Dashboard on one browser origin."""

import json
import os
from http.client import HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from urllib.request import urlopen

from datasets import DATASETS

ROOT = Path(__file__).parent
FILES = {
    "index.html": "text/html",
    "tests.html": "text/html",
    "dashboard.js": "text/javascript",
    "main.js": "text/javascript",
    "dashboard.css": "text/css",
}
CATALOG = "https://tourism.api.opendatahub.com/v1/MetaData?pagesize=1000"


def count_records(dataset):
    """Count rows in this dataset, including rows with repeated station codes."""
    if dataset not in DATASETS:
        raise ValueError("Unsupported dataset")
    url = f"https://mobility.api.opendatahub.com/v2/flat/{dataset}?limit=-1&select=scode"
    with urlopen(url, timeout=30) as response:
        payload = json.load(response)
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        raise ValueError("Expected a list of records")
    return {"dataset": dataset, "count": len(payload["data"])}


def catalog():
    with urlopen(CATALOG, timeout=30) as response:
        payload = json.load(response)
    if not isinstance(payload, dict) or not isinstance(payload.get("Items"), list):
        raise ValueError("Invalid catalog")
    return {"Items": [{"Id": item.get("Id"), "Shortname": item.get("Shortname")}
                      for item in payload["Items"] if isinstance(item, dict)]}


class DashboardHandler(BaseHTTPRequestHandler):
    def send_body(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, data):
        self.send_body(status, json.dumps(data).encode(), "application/json")

    def do_GET(self):
        url = urlsplit(self.path)
        filename = "index.html" if url.path == "/" else url.path[1:]
        if filename in FILES:
            return self.send_body(200, (ROOT / filename).read_bytes(), FILES[filename])
        if url.path == "/health":
            return self.send_json(200, {"status": "ok"})
        if url.path == "/api/datasets":
            return self.send_json(200, {"Items": [
                {"Id": key, "Shortname": label} for key, label in DATASETS.items()
            ]})
        if url.path == "/api/catalog":
            try:
                result = catalog()
            except (OSError, ValueError, HTTPException):
                return self.send_json(502, {"error": "Could not load catalog"})
            return self.send_json(200, result)

        if url.path == "/api/count":
            names = parse_qs(url.query, keep_blank_values=True).get("dataset", [])
            if len(names) != 1 or names[0] not in DATASETS:
                return self.send_json(400, {"error": "Select one supported dataset"})
            dataset = names[0]
        elif url.path in ("/api/parking-stations/count", "/parking-stations/count", "/parking-count"):
            dataset = "ParkingStation"
        else:
            return self.send_json(404, {"error": "Unknown endpoint"})

        try:
            result = count_records(dataset)
        except (OSError, ValueError, HTTPException):
            return self.send_json(502, {"error": "Could not load record count"})
        self.send_json(200, result)


if __name__ == "__main__":
    with ThreadingHTTPServer((os.getenv("BIND_HOST", "127.0.0.1"), 8080), DashboardHandler) as server:
        server.serve_forever()
