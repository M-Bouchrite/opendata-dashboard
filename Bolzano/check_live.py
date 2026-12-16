"""Run from the host with Compose up. Uses a returned ID, never a hard-coded count."""
import json
from urllib.parse import quote
from urllib.request import urlopen


def get(path):
    with urlopen("http://127.0.0.1:8080" + path, timeout=40) as response:
        return json.load(response)


data = get("/stations")
print("Stations", data["count"])
assert data["count"] == len(data["stations"]) > 0
station = next((s for s in data["stations"] if s["active"]), data["stations"][0])
path = "/stations/" + quote(station["id"], safe="")
assert get(path)["id"] == station["id"]
assert station["id"] in [s["id"] for s in get("/stations?name=" + quote(station["name"]))["stations"]]
reading = get(path + "/availability")
assert reading["id"] == station["id"]
assert (reading["freeSpaces"] is None and reading["measuredAt"] is None) or (
    isinstance(reading["freeSpaces"], int) and reading["freeSpaces"] >= 0 and reading["measuredAt"])
print(station["name"], reading)
