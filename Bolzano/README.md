# Bolzano parking · Open Data Dashboard

Mohammed Bouchrite · Coding Capstone · Free University of Bozen-Bolzano

[Requirements review](documentation/audit.md) · [First lesson](documentation/walkthrough.md) · [Concept map](documentation/concept-map.md)

**Start in the Bolzano folder.** The repository root launches the original Checkpoint 3 demo. This folder runs independently.


The dashboard counts Open Data Hub parking station records inside a fixed
rectangle around Bolzano. Choose a station to highlight its location and
read its coordinates. The original Open Data Hub dataset catalog remains
available below the plot.

## Run on your Mac

1. Start Docker Desktop. Open the unzipped folder in VS Code and choose **Terminal → New Terminal**.
2. Run `docker compose up --build` in the folder containing `docker-compose.yml`.
3. Open [the dashboard](http://127.0.0.1:8080/) and choose **Locate a station**.
4. To stop, press Control+C in the terminal and run `docker compose down`.

Docker Compose starts Nginx and the Python API together. An internet connection
is required for live data. The dashboard listens on your computer only. If
port 8080 is already taken by your earlier demo, stop that container first or
change the host port in `docker-compose.yml` and use the new port in the URL.

## Geographic rule

[The backend configuration](microservice/bolzano.json) defines this project’s
study area. The rectangle approximates Bolzano and does not follow the exact
municipal boundary. All four edges are included.

| Side | WGS 84 coordinate |
| --- | --- |
| West | 11.30° E |
| South | 46.45° N |
| East | 11.40° E |
| North | 46.53° N |

The Python service asks the [Open Data Hub Mobility API](https://docs.opendatahub.com/use-data/time-series-api/filtering/)
for `ParkingStation` records using the following condition.

```text
where=scoordinate.bbi.(11.3,46.45,11.4,46.53,4326)
```

[Inspect the upstream query](https://mobility.api.opendatahub.com/v2/flat/ParkingStation?where=scoordinate.bbi.%2811.3,46.45,11.4,46.53,4326%29&limit=-1&select=scode,sname,scoordinate,sactive)

The backend checks longitude (`scoordinate.x`) and latitude (`scoordinate.y`)
again before returning data. It skips records with missing or invalid coordinates
and records explicitly marked with another coordinate system. Request parameters
cannot expand the rectangle. Rebuild after changing the configuration.

The count includes all station records inside the box. Multiple records may
share a location. The active subtotal counts records where `sactive` is true.
Neither figure measures available parking spaces. Values can change when the
source is updated.

## Test the API

| Local request | Expected result |
| --- | --- |
| [GET /health](http://127.0.0.1:8080/health) | Backend status without an external request |
| [GET /stations](http://127.0.0.1:8080/stations) | Area, bounds, count and station records |
| [GET /stations?name=Laurin](http://127.0.0.1:8080/stations?name=Laurin) | Case-insensitive name search inside the area |
| GET /stations/{id} | One local record or 404 |
| GET /stations/{id}/availability | Latest free spaces and measurement time, or null fields when absent |
| [GET /parking-stations/count](http://127.0.0.1:8080/parking-stations/count) | Filtered record count using the Checkpoint 3 response format |

The earlier paths `/api/parking-stations/count` and `/parking-count` also work.
A valid empty list returns HTTP 200 and count zero. An unavailable or malformed
upstream response returns HTTP 502 and the dashboard offers a retry.

## Automated checks

Open [the three catalog tests](http://127.0.0.1:8080/tests.html) in a browser.
Run these commands from the project folder with Python 3. No extra packages
or network connection are required for these checks.

```sh
python3 -B -m unittest discover -s microservice -v
python3 -B microservice/performance.py
```

The first command checks the four edges, coordinate order, invalid inputs,
name search, count compatibility and error handling. The second runs
100 HTTP requests with four workers against a temporary local server. It uses
40 simulated records, 30 inside the box. It reports failed requests and
median and 95th-percentile latency. This measures the local service without
external network delays. No course latency target has been specified.

See the [concept map](documentation/concept-map.md) for the request flow.

## Live check

With Docker running, open a second terminal in this folder and run `python3 check_live.py` with Python 3.11 or newer. This sends real requests through Nginx. Use the actual station ID from the list when testing manually. Click **Availability JSON** to see the timestamp. Clear the name field and click **Filter** to return to all stations.

Data from [Open Data Hub Mobility](https://mobility.api.opendatahub.com/) · [ParkingStation dataset](https://databrowser.opendatahub.com/dataset/table/mobility/v2/flat/ParkingStation?language=en).
