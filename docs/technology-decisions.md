# Technology Decisions

| Component | Proposed Technology | Purpose |
|---|---|---|
| Programming Language | Python | Application development |
| API Framework | FastAPI | Gateway and service APIs |
| Database | PostgreSQL | Shared story state |
| Containerisation | Docker | Package application services |
| Orchestration | K3s | Manage containers across nodes |
| Monitoring | Prometheus | Collect performance metrics |
| Visualisation | Grafana | Display monitoring dashboards |

## Initial Design Approach

The application will first be developed and tested locally.

PostgreSQL will be the authoritative source of shared story state.
FastAPI will provide communication between application components.
Docker and K3s will be introduced after local integration testing.

These are initial technology decisions and may be revised after group discussion and implementation testing.
