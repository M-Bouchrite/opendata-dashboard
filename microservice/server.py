"""Database-free HTTP service for Open Data Hub record counts."""

import json
import os
from http.client import HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import urlopen

from datasets import DATASETS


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


class StatisticsHandler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def serve_count(self, dataset):
        if not isinstance(dataset, str) or dataset not in DATASETS:
            return self.send_json(400, {"error": "Unsupported dataset"})
        try:
            result = count_records(dataset)
        except (OSError, ValueError, HTTPException):
            return self.send_json(502, {"error": "Could not load Open Data Hub records"})
        self.send_json(200, result)

    def do_POST(self):
        if self.path != "/count":
            return self.send_json(404, {"error": "Unknown endpoint"})
        if self.headers.get_content_type() != "application/json":
            return self.send_json(415, {"error": "Expected application/json"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 1024:
                raise ValueError("Invalid request length")
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError("Expected an object")
        except ValueError:
            return self.send_json(400, {"error": "Invalid JSON request"})
        self.serve_count(payload.get("dataset"))

    def do_GET(self):
        if self.path == "/health":
            return self.send_json(200, {"status": "ok"})
        if self.path in ("/parking-stations/count", "/parking-count"):
            return self.serve_count("ParkingStation")
        self.send_json(404, {"error": "Unknown endpoint"})


if __name__ == "__main__":
    with ThreadingHTTPServer((os.getenv("BIND_HOST", "127.0.0.1"), 8000), StatisticsHandler) as server:
        server.serve_forever()
