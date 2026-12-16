import io
import json
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import urlopen

from test_parking import HttpCase, point, sample
from availability import LATEST_URL
from parking import BOX


def reading(value, time="2026-12-10 15:00:00.000+0100", code="A", x=11.35):
    return dict(scode=code, scoordinate=point(x, 46.49), mvalue=value, mvalidtime=time)


class RouteTests(HttpCase):

    def request(self, path, rows=None, status=200):
        def stream(obj):
            return io.BytesIO(json.dumps(obj).encode())
        with patch("parking.urlopen", return_value=stream(sample())), patch(
            "availability.urlopen", return_value=stream({"data": rows})
        ) as upstream:
            try:
                response = urlopen(f"http://127.0.0.1:{self.server.server_port}/stations/" + path)
            except HTTPError as exc:
                response = exc
            with response:
                self.assertEqual(response.status, status)
                if status == 404 or not path.endswith("/availability"):
                    upstream.assert_not_called()
                else:
                    upstream.assert_called_once_with(LATEST_URL, timeout=15)
                return json.load(response)

    def test_details(self):
        self.assertEqual(self.request("%41")["name"], "City")

    def test_outside_and_unknown(self):
        for code in ("C", "unknown", "D"):
            for suffix in ("", "/availability"):
                self.request(code + suffix, status=404)

    def test_zero_and_timezones(self):
        self.assertIn("scoordinate.bbi.(" + BOX + ")", LATEST_URL)
        result = self.request("A/availability", [reading(0), reading(9, "2026-12-10T13:59:00Z")])
        self.assertEqual(result["freeSpaces"], 0)
        self.assertIsNotNone(result["measuredAt"])

    def test_missing_and_cross_station(self):
        for rows in ([], [reading(None)], [reading(5, code="B"), reading(9, x=12)]):
            self.assertIsNone(self.request("A/availability", rows)["freeSpaces"])

    def test_positive(self):
        self.assertEqual(self.request("A/availability", [reading(8.0)])["freeSpaces"], 8)

    def test_bad_upstream(self):
        for rows in (None, [reading(-1)], [reading(True)], [reading(3, "bad")]):
            self.request("A/availability", rows, 502)
