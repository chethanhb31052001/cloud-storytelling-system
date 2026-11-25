# Cloud Storytelling System

A distributed multi-agent storytelling application developed for the CO7219 Internet and Cloud Computing module.

## Project Overview

The system uses multiple specialised AI agents to generate and manage stories. A FastAPI gateway exposes the application API and coordinates the agents through internal Kubernetes services.

## Architecture

The application consists of:

- **Gateway and Coordinator:** Provides the API and manages the storytelling workflow.
- **Plot Agent:** Develops the story plot.
- **Character Agent:** Handles character information and development.
- **Dialogue Agent:** Generates story dialogue.
- **Editor Agent:** Refines the generated story.
- **PostgreSQL:** Stores shared story data and version information.

The agents communicate through Kubernetes ClusterIP services. PostgreSQL uses persistent storage.

## Cloud Deployment

The application is deployed on Google Cloud Platform using a private-networked Google Kubernetes Engine (GKE) cluster.

Key infrastructure components include:

- Google Cloud VPC and subnet
- Private GKE worker nodes
- Kubernetes Deployments, Services and StatefulSet
- PersistentVolumeClaim for PostgreSQL storage
- Horizontal Pod Autoscalers for the four agents
- GKE Managed Service for Prometheus for monitoring

The GKE control plane is Google-managed; the application workloads run on private worker nodes.

## Monitoring and Scalability

The deployment includes GKE Managed Prometheus integration using Kubernetes PodMonitoring resources. The gateway and agents expose metrics through their `/metrics` endpoints.

Horizontal Pod Autoscalers are configured for the four agents, with a CPU utilisation target of 70% and a replica range of 1–3.

## Documentation

- [Architecture](docs/architecture.md)
- [Technology Decisions](docs/technology-decisions.md)
- [Team Roles and Responsibilities](docs/team-roles.md)
- [AI Usage Log](docs/ai-usage-log.md)

## Current Limitations

- PostgreSQL runs as a single replica; database high availability and replication are not configured.
- Kubernetes node autoscaling is not enabled.
- The GKE deployment and local k3d testing are separate environments; test results should be interpreted in the context of the environment in which they were collected.
