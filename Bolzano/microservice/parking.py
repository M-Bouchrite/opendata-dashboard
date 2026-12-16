"""Station catalogue for the fixed Bolzano study area, in WGS 84 degrees."""

import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen


BOUNDS = json.loads(Path(__file__).with_name("bolzano.json").read_text(encoding="utf-8"))
if not (-180 <= BOUNDS["west"] < BOUNDS["east"] <= 180
        and -90 <= BOUNDS["south"] < BOUNDS["north"] <= 90):
    raise ValueError("Invalid Bolzano bounding box")

# Open Data Hub expects longitude first, then latitude, for both corners.
BOX = "{west},{south},{east},{north},4326".format(**BOUNDS)
PARKING_URL = "https://mobility.api.opendatahub.com/v2/flat/ParkingStation?" + urlencode({
    "where": f"scoordinate.bbi.({BOX})",
    "limit": -1,
    "select": "scode,sname,scoordinate,sactive",
}, safe=",()")


def inside_bolzano(point):
    if not isinstance(point, dict) or point.get("srid", 4326) != 4326:
        return False
    x, y = point.get("x"), point.get("y")
    return (
        type(x) in (int, float) and type(y) in (int, float)
        and BOUNDS["west"] <= x <= BOUNDS["east"]
        and BOUNDS["south"] <= y <= BOUNDS["north"]
    )


def stations(name=""):
    with urlopen(PARKING_URL, timeout=15) as response:
        payload = json.load(response)
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        raise ValueError("Unexpected Open Data Hub response")

    # Validate each station again, even if the upstream filter changes.
    results = []
    query = name.strip().casefold()
    for row in payload["data"]:
        if not isinstance(row, dict) or not inside_bolzano(row.get("scoordinate")):
            continue
        point = row["scoordinate"]
        code = str(row["scode"]) if type(row.get("scode")) in (str, int) else ""
        if not code.strip():
            continue
        label = str(row.get("sname") or code or "Unnamed station")
        if query in label.casefold():
            results.append({
                "id": code, "name": label, "active": row.get("sactive"),
                "longitude": point["x"], "latitude": point["y"],
            })
    return sorted(results, key=lambda item: item["name"].casefold())
