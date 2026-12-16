"""HTTP JSON API for parking stations in the configured Bolzano area."""

import json
import re
from urllib.parse import unquote
from availability import latest
from http import HTTPStatus
from http.client import HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from parking import BOUNDS, stations


class StatisticsHandler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/health":
            self.send_json(HTTPStatus.OK, {"status": "ok"})
            return
        detail = re.fullmatch(r"/stations/([^/]+)(/availability)?", url.path)
        if not detail and url.path not in ("/stations", "/parking-stations/count", "/parking-count"):
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "Unknown endpoint"})
            return

        name = parse_qs(url.query).get("name", [""])[0] if url.path == "/stations" else ""
        try:
            records = stations(name)
            if detail:
                code = unquote(detail[1])
                station = next((s for s in records if s["id"] == code), None)
                if station is None:
                    self.send_json(404, {"error": "Station not found in area"})
                    return
                self.send_json(200, latest(code) if detail[2] else station)
                return
        except (OSError, ValueError, HTTPException) as error:
            self.log_error("Open Data Hub request failed: %s", error)
            self.send_json(
                HTTPStatus.BAD_GATEWAY,
                {"error": "Could not load parking data"},
            )
            return

        result = {"dataset": "ParkingStation", "count": len(records)}
        if url.path == "/stations":
            result.update(area="Bolzano", bounds=BOUNDS, stations=records)
        self.send_json(HTTPStatus.OK, result)


if __name__ == "__main__":
    with ThreadingHTTPServer(("0.0.0.0", 8000), StatisticsHandler) as server:
        server.serve_forever()
