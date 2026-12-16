# Open Data Dashboard concept map

```mermaid
flowchart TD
    Browser["Dashboard"] -->|GET /stations| Web["Nginx"]
    Web --> API["Python parking API"]
    Config["bolzano.json"] --> Query["Bounding box query"]
    API --> Query
    Query --> Hub["Open Data Hub Mobility"]
    Hub -->|Station records| Check["Check each coordinate"]
    Config --> Check
    Check -->|Inside the box| Results["Station list and count"]
    Check -->|Outside or invalid| Skip["Exclude record"]
    Results -->|JSON| Browser
    Browser -->|Dataset catalog| Catalog["Open Data Hub Tourism"]
```

The local Docker project keeps the dashboard and the parking API in two
containers. The station catalog in `microservice/parking.py` owns the geographic
rule. Both the list and the older count route use it. The separate Tourism
catalog continues to list datasets without the parking filter.

The next station detail and availability routes should reuse this geographic
check before returning data. Active status alone cannot tell a driver how
many spaces are free.
