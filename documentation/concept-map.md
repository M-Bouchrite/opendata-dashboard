# Open Data Dashboard · Checkpoint 3

The user selects one supported dataset and sees the total number of rows
returned by Open Data Hub. The dashboard presents the result while the
statistics service calculates it.

```mermaid
sequenceDiagram
    participant U as User
    participant B as Browser
    participant D as Dashboard container
    participant S as Statistics container
    participant O as Open Data Hub
    U->>B: Select a dataset
    B->>D: GET /api/count with dataset ID
    D->>S: POST /count with JSON dataset ID
    S->>O: GET all rows, station codes only
    O-->>S: JSON records
    S->>S: Count rows in memory
    S-->>D: JSON dataset ID and count
    D-->>B: Validated JSON result
    B-->>U: Display dataset and count
```

## Component boundaries

1. **Catalog** provides the supported dataset IDs and labels. The expanded
   catalog comes from the Open Data Hub Tourism metadata API.
2. **Statistics** accepts an allowed ID and calls the Mobility API. Its only
   input from the dashboard is the dataset ID. It uses no database.
3. **Dashboard** sends the selection to the service, checks that the returned
   dataset ID matches and displays the total. If the service fails, the user
   can still browse the catalog and retry the count.
