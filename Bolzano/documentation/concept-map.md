# How the parking dashboard works

```mermaid
flowchart TD
    Driver["User selects a station"] --> Web["Dashboard · Nginx"]
    Web -->|HTTP GET| API["Python API"]
    API --> Catalog["Station catalog · parking.py"]
    Box["bolzano.json · fixed rectangle"] --> Catalog
    Catalog -->|Request stations inside box| Hub["Open Data Hub"]
    Hub -->|Station records| Check["Check each coordinate locally"]
    Box --> Check
    Check --> List["List and name filter"]
    Check --> Match{"Requested ID inside?"}
    Match -->|No| Missing["404 · station not found"]
    Match -->|Yes| Detail["Station details"]
    Match -->|Availability requested| Read["availability.py"]
    Read -->|Same box · latest free spaces| Hub
    Hub -->|Measurements| Validate["Match ID and coordinates, compare timestamps"]
    Validate --> Result["Free spaces + time, or null"]
    List --> JSON["JSON response to dashboard"]
    Detail --> JSON
    Result --> JSON
    Missing --> JSON
```

The catalog decides which IDs belong to the area. Availability reads measurements only after that decision. Both modules run in the Python container. They can later become separate services. A source failure returns HTTP 502.

The optional Tourism catalog below the parking panel uses a separate data source.
