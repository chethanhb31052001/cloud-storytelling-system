# Technology Decisions

| Component | Selected Technology | Purpose |
|---|---|---|
| Programming Language | Python | Application and agent development |
| API Framework | FastAPI | Gateway and agent service APIs |
| HTTP Communication | HTTPX | Communication between the coordinator and agents |
| Database | PostgreSQL 16 | Persistent storage of stories and shared state |
| Containerisation | Docker | Package application services into containers |
| Container Orchestration | Google Kubernetes Engine (GKE) | Deploy, manage and scale containerised services |
| Cloud Platform | Google Cloud Platform (GCP) | Host the private-networked Kubernetes infrastructure |
| Networking | GCP VPC and Kubernetes ClusterIP Services | Private networking and internal service discovery |
| Persistent Storage | Kubernetes PersistentVolumeClaim | Retain PostgreSQL data |
| Monitoring | GKE Managed Service for Prometheus | Collect application and infrastructure metrics |
| Autoscaling | Kubernetes Horizontal Pod Autoscaler (HPA) | Scale agent replicas based on CPU utilisation |

## Technology Selection Rationale

### Python and FastAPI
Python was selected for application development and agent implementation. FastAPI provides HTTP endpoints for the gateway and individual agent services.

### PostgreSQL
PostgreSQL provides centralised persistent storage for stories, story versions and shared application state.

### Docker
Docker is used to package application components into container images, supporting consistent deployment across Kubernetes workloads.

### Google Cloud Platform and GKE
GCP was selected as the cloud hosting platform. GKE provides Kubernetes orchestration for the distributed application. Private worker nodes and VPC networking support internal communication between application services.

### Kubernetes Services
ClusterIP Services provide internal service discovery and communication between the gateway, agents and database.

### Monitoring and Autoscaling
GKE Managed Service for Prometheus collects metrics from the gateway and agent services through Kubernetes PodMonitoring resources. Horizontal Pod Autoscalers adjust the number of agent replicas according to CPU utilisation.

## Implementation Notes and Limitations

- The coordinator runs within the gateway application rather than as an independent deployment.
- The four specialised agents run as separate Kubernetes Deployments.
- PostgreSQL currently runs as a single-replica StatefulSet with persistent storage.
- Agent autoscaling is configured with a minimum of one and maximum of three replicas, targeting 70% CPU utilisation.
- Node-level autoscaling and database replication are not implemented.
- Grafana and additional load-testing tools used in local testing are separate from the GKE Managed Prometheus deployment.
