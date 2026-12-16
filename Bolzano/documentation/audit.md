# Requirements review · 16 December 2026

Compared both classroom photos with the [Checkpoint 3 branch](https://github.com/M-Bouchrite/opendata-dashboard/tree/checkpoint-3-ready) and the separate Bolzano prototype. This folder contains the integrated parking project. The parent folder preserves the original three-dataset demonstration.

| Requirement | Before integration | Current implementation |
|---|---|---|
| Off-street parking backend | CP3 counted records. The prototype already used ParkingStation. | [Catalog](../microservice/parking.py) and [HTTP handler](../microservice/server.py) |
| One fixed, documented area | Already in prototype | [Configuration](../microservice/bolzano.json) and [diagram](bounds.svg) |
| Limit source and recheck coordinates | Catalog already did both | Applied to measurements as well |
| List and filter stations | List and API name filter existed | Added dashboard search and retained station plot |
| Individual station in area | Missing | ID lookup after geographic validation, otherwise 404 |
| Latest availability | Missing | [Measurements](../microservice/availability.py) match ID, check area and compare timestamps |
| Separate catalog and availability logic | Catalog only | Two Python modules in one backend container |
| Docker and Compose | Two containers already existed | Updated Python image and Nginx routing for nested URLs |
| Concept map | Described list and count only | [Updated flow](concept-map.md) covers all three routes |
| Performance test requested separately | Script already existed | Reran locally and on GitHub Actions |

## Evidence

- [Successful Docker run](https://github.com/M-Bouchrite/opendata-dashboard/actions/runs/49836571953) built both images, started Compose and checked the live endpoints. The list returned 27 records. FIRMIAN had no free-space reading. A missing reading is a valid result.
- [Second live test](https://github.com/M-Bouchrite/opendata-dashboard/actions/runs/49836814034) returned 27 records and a reading of 13 free spaces for P05 - Laurin at 15:45:30 UTC on 16 December 2026.
- 10 original Python tests and 6 new route tests passed. Cases include a direct lookup outside the box, a newer zero reading, timezone differences, unrelated stations, missing data and malformed results.
- Three catalog tests ran in a simulated browser environment (jsdom). Additional UI checks exercised a saved 27-record response, selection, name filtering, zero, missing data and failure.
- The [performance script](../microservice/performance.py) sent 100 local HTTP requests with four workers using 40 simulated stations, 30 inside. On the GitHub runner there were zero failures, median 2.17 ms and 95th percentile 3.28 ms. These timings exclude Docker networking and the external API. No latency target was specified.

## Design choices

Name filtering ignores case. IDs come from the source field `scode`. The area approximates Bolzano and includes the rectangle edges. It does not follow municipal borders. All matching station records are included, even inactive records. The code queries the latest `free` series, without estimating availability from active status. Each availability call checks the station catalog first, which adds network time but avoids relying on a stale list.
