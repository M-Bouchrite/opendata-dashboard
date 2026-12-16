# First lesson · From a rectangle to a parking reading

**Mohammed Bouchrite · Software Engineering · Bolzano**

## 1. Which number am I counting?

The Checkpoint 3 demo counted station records across the full dataset. An earlier saved response contained **932** records. Applying our box to that snapshot left **27** records. Neither number tells us how many spaces are free. The live feed may change and multiple records can share one site.

## 2. Draw the box

Longitude runs left to right. Latitude runs bottom to top. The four edges count as inside.

![Three sample points and the four boundaries](bounds.svg)

| Example | Longitude | Latitude | Result |
|---|---:|---:|---|
| A | 11.35 | 46.49 | Inside |
| B | 11.40 | 46.51 | On the east edge, included |
| C | 11.42 | 46.47 | Too far east, excluded |

Open [bolzano.json](../microservice/bolzano.json) to see the four limits. [parking.py](../microservice/parking.py) sends them to Open Data Hub and checks each returned coordinate. This also protects the detail and availability routes if someone types an outside ID directly.

## 3. Follow one station

Open the dashboard. Type **Laurin**, click **Filter**, then open **Station JSON**. The saved example used ID `105`. If it changes, use the ID returned by your list.

| Question | HTTP request | What to look for |
|---|---|---|
| Which stations match? | [GET /stations?name=Laurin](http://127.0.0.1:8080/stations?name=Laurin) | A list, its count and the fixed bounds |
| Which record did I select? | [GET /stations/105](http://127.0.0.1:8080/stations/105) | Name, coordinates and active status |
| How many places were free? | [GET /stations/105/availability](http://127.0.0.1:8080/stations/105/availability) | Latest free-space value and time |

The braces in `{id}` mean “replace this with one station code.” The bounding box is the area shared by all requests. A station ID is one record within that area.

## 4. Explain the result

The [live Docker test](https://github.com/M-Bouchrite/opendata-dashboard/actions/runs/49836814034) found the following reading for Laurin on 16 December 2026 at 16:45:30 in Bolzano. This is a historical example.

```json
{"id":"105","freeSpaces":13,"measuredAt":"2026-12-16T15:45:30+00:00"}
```

Here 105 identifies the station, 13 counts free spaces, and the timestamp records when they were measured.

- **0** means the station reported no free spaces at the displayed time.
- **null** means no usable reading was found. Active status alone cannot answer this question.
- **404** means no matching station exists inside the box.
- **502** means the data request failed. Refresh to try again.

The most recent measurement can be old. Always read its timestamp.

## 5. Show the architecture

[Open the concept map](concept-map.md). The browser calls Nginx on your Mac at port 8080. Nginx forwards parking requests to the Python container on port 8000. Docker Compose starts both containers. Python returns JSON, and JavaScript turns it into a count, dots and a reading.

**Practice for Professor Janes**

“I limit the parking catalog to a fixed rectangle around Bolzano. My backend checks the coordinates twice, first in the request and again in Python. If the ID belongs to this area, I can return its details and request the latest reading. I keep zero separate from missing data so drivers can tell the difference.”
