# Open Data Dashboard

**Checkpoint 3** · Mohammed Bouchrite · Coding Capstone · Free University of Bozen-Bolzano

Choose a dataset to see its current record count. The dashboard offers three
Open Data Hub datasets for counting and a separate view of the full catalog.
It shows loading, empty and error states. Switching datasets during a request
keeps the most recent selection on screen.

## Run on a Mac

1. Start Docker Desktop.
2. Open the project folder in VS Code and choose **Terminal → New Terminal**.
3. Run the following command in the folder containing `docker-compose.yml`.

```sh
sh run-demo.sh
```

This starts both containers, waits for their health checks, opens
[the dashboard](http://127.0.0.1:8080/) on macOS and checks a live count.
An internet connection is needed to download the Python base image and to
read Open Data Hub. If port 8080 is already in use, stop the earlier demo
that owns it before starting this one.

To run just the containers, use `docker compose up --build --wait`.
To stop this project, run `docker compose down` from the same directory.

## Demonstration

1. Select **Parking stations**, then **View JSON** to see the service result.
2. Return to the dashboard. Select **Weather stations** or **Parking sensors**.
   The heading and total should match the new selection.
3. Run `docker compose logs statistics`. A successful count produces a
   `POST /count` log entry with HTTP 200.
4. Run `docker compose stop statistics` and click **Refresh count**. The dashboard
   stays open, clears the previous count and offers a retry.
5. Run `docker compose start statistics`. Once the service is running,
   click **Try again**. A live count should return.

## What moved into Docker

The first implementation on this branch ran `count_records` inside
`dashboard_server.py`. The next commit moved it to
[microservice/server.py](microservice/server.py). The dashboard now sends the
selected identifier over HTTP. The statistics service fetches the station code
column from Open Data Hub, counts all returned rows in memory and replies with
JSON. It needs no database, database credentials or persistent storage.

| Component | Responsibility | Address |
| --- | --- | --- |
| Dashboard | Serves the page, dataset choices and catalog, then requests counts | `http://127.0.0.1:8080` on the Mac |
| Statistics | Validates the dataset, fetches records and calculates the count | `http://statistics:8000` inside Compose |

Only the dashboard port is published. The statistics container is reachable
by its service name on the Compose network. See the [concept map](documentation/concept-map.md).

## HTTP and JSON

For example, the browser requests [the parking count](http://127.0.0.1:8080/api/count?dataset=ParkingStation).
The dashboard sends this request to the statistics container.

```http
POST /count HTTP/1.1
Host: statistics:8000
Content-Type: application/json

{"dataset":"ParkingStation"}
```

An example response from the live check is shown below. The count changes with the source.

```json
{"dataset":"ParkingStation","count":932}
```

| Browser endpoint | Result |
| --- | --- |
| [GET /api/datasets](http://127.0.0.1:8080/api/datasets) | Three selectable datasets and their IDs |
| [GET /api/count?dataset=ParkingStation](http://127.0.0.1:8080/api/count?dataset=ParkingStation) | Parking station records |
| [GET /api/count?dataset=ParkingSensor](http://127.0.0.1:8080/api/count?dataset=ParkingSensor) | Parking sensor records |
| [GET /api/count?dataset=MeteoStation](http://127.0.0.1:8080/api/count?dataset=MeteoStation) | Weather station records |
| [GET /api/catalog](http://127.0.0.1:8080/api/catalog) | Full Open Data Hub catalog |
| [GET /health](http://127.0.0.1:8080/health) | Dashboard health |

The previous parking URLs `/parking-stations/count`, `/parking-count` and
`/api/parking-stations/count` remain available. The [Mobility API](https://docs.opendatahub.com/use-data/time-series-api/reference/)
query requests all rows with `limit=-1` and only one column with `select=scode`.
A valid empty dataset returns zero. Invalid selections return HTTP 400. An
unavailable service or bad upstream data returns HTTP 502.

This checkpoint counts records across each full dataset. The later Bolzano
geographic filter is maintained separately. Record counts do not measure free parking spaces.

## Tests

- Open [Run tests](http://127.0.0.1:8080/tests.html) for eight interface checks using simulated responses.
- Run `python3 -B -m unittest discover -s tests -v` for nine offline Python tests. They exercise the real HTTP connection on temporary local ports and simulate Open Data Hub.
- Run `docker compose exec -T dashboard python -B - < tests/check_live.py` to repeat the live check after startup.

The Python tests use only the standard library. To run the same services without Docker,
open two terminals in this directory. Run `python3 -m microservice.server` in the first
and `python3 dashboard_server.py` in the second. Use the same dashboard URL.

## Git history

Commit `a90ada0` contains the complete workflow before the extraction.
Compare that version with this branch to see the change from an in-process
function call to an HTTP request.

```sh
git diff a90ada0 HEAD -- dashboard_server.py microservice/server.py
```
