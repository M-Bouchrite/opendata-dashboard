"""Read free-space observations. The caller first resolves an in-area station."""
import json
from datetime import datetime
from urllib.parse import urlencode
from urllib.request import urlopen

from parking import BOX, inside_bolzano

LATEST_URL = "https://mobility.api.opendatahub.com/v2/flat/ParkingStation/free/latest?" + urlencode({
    "where": f"scoordinate.bbi.({BOX})",
    "select": "scode,scoordinate,mvalidtime,mvalue",
    "limit": -1,
}, safe=",()")


def latest(station_id):
    with urlopen(LATEST_URL, timeout=15) as response:
        payload = json.load(response)
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        raise ValueError("Invalid measurement response")
    newest = None
    result = {"id": station_id, "freeSpaces": None, "measuredAt": None}
    for row in payload["data"]:
        if not isinstance(row, dict) or str(row.get("scode")) != station_id:
            continue
        if not inside_bolzano(row.get("scoordinate")):
            continue
        value = row.get("mvalue")
        if value is None:
            continue
        if type(value) not in (int, float) or not 0 <= value < float("inf") or int(value) != value:
            raise ValueError("Invalid free space count")
        stamp = datetime.fromisoformat(str(row.get("mvalidtime")).replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            raise ValueError("Missing timezone")
        if newest is None or stamp > newest:
            newest = stamp
            result.update(freeSpaces=int(value), measuredAt=stamp.isoformat())
    return result
