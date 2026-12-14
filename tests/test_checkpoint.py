"""Real, local HTTP between both components. Only Open Data Hub is simulated."""

import io
import json
import threading
import unittest
from contextlib import ExitStack, contextmanager
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from urllib.error import URLError

import dashboard_server as app
from microservice import server as stats


@contextmanager
def serve(handler):
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02})
        thread.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            thread.join()


def request(port, path, body=None, media="application/json"):
    connection = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request("GET" if body is None else "POST", path, body, {"Content-Type": media})
        response = connection.getresponse()
        if response.headers.get_content_type() != "application/json":
            raise AssertionError("Expected a JSON response")
        return response.status, json.load(response)
    finally:
        connection.close()


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.service = stack.enter_context(serve(stats.StatisticsHandler))
        stack.enter_context(patch.object(app, "STATISTICS_HOST", "127.0.0.1"))
        stack.enter_context(patch.object(app, "STATISTICS_PORT", self.service))
        self.dashboard = stack.enter_context(serve(app.DashboardHandler))
        self.source = stack.enter_context(patch.object(stats, "urlopen"))
        self.source.side_effect = lambda *a, **k: io.BytesIO(b'{"data":[{"scode":"X"},{"scode":"X"}]}')

    def test_select_all_three_datasets(self):
        code, menu = request(self.dashboard, "/api/datasets")
        self.assertEqual(code, 200)
        names = [item["Id"] for item in menu["Items"]]
        self.assertEqual(names, ["ParkingStation", "ParkingSensor", "MeteoStation"])
        for name in names:
            status, data = request(self.dashboard, "/api/count?dataset=" + name)
            self.assertEqual((status, data), (200, {"dataset": name, "count": 2}))
            self.source.assert_called_with(
                f"https://mobility.api.opendatahub.com/v2/flat/{name}?limit=-1&select=scode", timeout=30
            )

    def test_json_request_and_response(self):
        status, data = request(self.service, "/count", '{"dataset":"MeteoStation"}')
        self.assertEqual((status, data), (200, {"dataset": "MeteoStation", "count": 2}))

    def test_empty_data_returns_zero(self):
        self.source.side_effect = lambda *a, **k: io.BytesIO(b'{"data":[]}')
        self.assertEqual(request(self.dashboard, "/api/count?dataset=ParkingSensor"),
                         (200, {"dataset": "ParkingSensor", "count": 0}))

    def test_old_parking_count_route(self):
        for port in (self.dashboard, self.service):
            self.assertEqual(request(port, "/parking-stations/count"),
                             (200, {"dataset": "ParkingStation", "count": 2}))

    def test_unknown_missing_or_multiple_datasets(self):
        for query in ("", "?dataset=", "?dataset=Other", "?dataset=ParkingStation&dataset=MeteoStation"):
            self.assertEqual(request(self.dashboard, "/api/count" + query)[0], 400)
        self.source.assert_not_called()

    def test_invalid_json_and_unknown_datasets(self):
        for body in ("{", "[]", "{}", '{"dataset":"Unknown"}', '{"dataset":["MeteoStation"]}'):
            self.assertEqual(request(self.service, "/count", body)[0], 400)
        self.assertEqual(request(self.service, "/count", "x", "text/plain")[0], 415)
        self.source.assert_not_called()

    def test_unavailable_source_and_malformed_data(self):
        for failure in (URLError("offline"), io.BytesIO(b'{"data":false}'), io.BytesIO(b'invalid')):
            self.source.side_effect = [failure]
            status, payload = request(self.dashboard, "/api/count?dataset=ParkingStation")
            self.assertEqual(status, 502)
            self.assertNotIn("count", payload)

    def test_service_stops_and_recovers(self):
        with serve(stats.StatisticsHandler) as temporary_port:
            pass
        with patch.object(app, "STATISTICS_PORT", temporary_port):
            self.assertEqual(request(self.dashboard, "/api/count?dataset=ParkingStation")[0], 502)
            self.assertEqual(request(self.dashboard, "/api/datasets")[0], 200)
        self.assertEqual(request(self.dashboard, "/api/count?dataset=ParkingStation")[0], 200)

    def test_health_and_unknown_paths_are_local(self):
        for port in (self.service, self.dashboard):
            self.assertEqual(request(port, "/health"), (200, {"status": "ok"}))
            self.assertEqual(request(port, "/unknown")[0], 404)
        self.source.assert_not_called()


if __name__ == "__main__":
    unittest.main()
