"""Offline checks for the geographic filter and JSON API."""

import io
import json
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit
from urllib.request import urlopen

from parking import BOUNDS, PARKING_URL, inside_bolzano
from server import StatisticsHandler, ThreadingHTTPServer


def point(x, y):
    return {"x": x, "y": y, "srid": 4326}


def sample():
    return {"data": [
        {"scode": "A", "sname": "City", "scoordinate": point(11.35, 46.49), "sactive": True},
        {"scode": "B", "sname": "Airport", "scoordinate": point(11.33, 46.46), "sactive": False},
        {"scode": "C", "sname": "City outside", "scoordinate": point(11.50, 46.49)},
        {"scode": "D", "scoordinate": None}, {},
    ]}


class BoxTests(unittest.TestCase):
    def test_upstream_request_uses_box_and_all_records(self):
        params = parse_qs(urlsplit(PARKING_URL).query)
        self.assertEqual(params["where"], ["scoordinate.bbi.(11.3,46.45,11.4,46.53,4326)"])
        self.assertEqual(params["limit"], ["-1"])
        self.assertIn("scoordinate", params["select"][0].split(","))

    def test_corners_included(self):
        for x in (BOUNDS["west"], BOUNDS["east"]):
            for y in (BOUNDS["south"], BOUNDS["north"]):
                self.assertTrue(inside_bolzano(point(x, y)))

    def test_outside_each_edge_and_swapped_axes(self):
        for x, y in ((11.2999, 46.49), (11.4001, 46.49), (11.35, 46.4499),
                     (11.35, 46.5301), (46.49, 11.35)):
            self.assertFalse(inside_bolzano(point(x, y)))

    def test_bad_coordinates(self):
        for p in (None, {}, [], {"x": 11.35}, point("11.35", 46.49),
                  point(11.35, None), point(float("nan"), 46.49),
                  dict(point(11.35, 46.49), srid=3857)):
            self.assertFalse(inside_bolzano(p))


class HttpCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), StatisticsHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()

class ApiTests(HttpCase):
    def get(self, path, payload=None):
        data = json.dumps(sample() if payload is None else payload).encode()
        with patch("parking.urlopen", return_value=io.BytesIO(data)) as upstream:
            with urlopen(f"http://127.0.0.1:{self.server.server_port}{path}", timeout=3) as response:
                self.assertEqual(response.headers.get_content_type(), "application/json")
                if path == "/health":
                    upstream.assert_not_called()
                else:
                    upstream.assert_called_once_with(PARKING_URL, timeout=15)
                return json.load(response)

    def test_list_rechecks_coordinates_and_rejects_wider_area(self):
        data = self.get("/stations?west=0&east=180")
        self.assertEqual(data["bounds"], BOUNDS)
        self.assertEqual(data["count"], 2)
        self.assertEqual([s["id"] for s in data["stations"]], ["B", "A"])

    def test_name_filter_cannot_include_an_outside_match(self):
        result = self.get("/stations?name=CITY")
        self.assertEqual([s["id"] for s in result["stations"]], ["A"])

    def test_legacy_counts_are_filtered(self):
        for path in ("/parking-stations/count", "/parking-count"):
            self.assertEqual(self.get(path), {"dataset": "ParkingStation", "count": 2})

    def test_empty_list_is_success(self):
        self.assertEqual(self.get("/stations", {"data": []})["count"], 0)

    def test_upstream_error_is_not_a_zero_count(self):
        with self.assertRaises(HTTPError) as error:
            self.get("/stations", {"data": None})
        self.assertEqual(error.exception.code, 502)
        with patch("parking.urlopen", side_effect=URLError("offline")):
            with self.assertRaises(HTTPError) as error:
                urlopen(f"http://127.0.0.1:{self.server.server_port}/parking-stations/count", timeout=3)
            self.assertEqual(error.exception.code, 502)

    def test_health_is_local(self):
        self.assertEqual(self.get("/health"), {"status": "ok"})


if __name__ == "__main__":
    unittest.main()
