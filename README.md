# Open Data Dashboard

Mohammed Bouchrite · Coding Capstone · Free University of Bozen-Bolzano

## Checkpoint 3, first stage

Run `python3 dashboard_server.py` from the project directory and open
[the dashboard](http://127.0.0.1:8080/). Select **Parking stations**,
**Parking sensors** or **Weather stations**. Each selection loads the real
dataset from Open Data Hub and displays its record count. The full catalog is
also available below. Open [the tests](http://127.0.0.1:8080/tests.html)
for offline examples of success, failure and empty results.

At this stage, `count_records` runs inside the dashboard server. It fetches
the station code column and counts every returned row in memory. Keeping
that operation in one function makes it possible to move it to a separate
service without changing the user interface.
