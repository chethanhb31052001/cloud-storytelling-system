# Cloud Storytelling System Architecture

## 1. Project Overview

The Cloud Storytelling System is a distributed multi-agent application deployed on Google Cloud Platform (GCP) using Google Kubernetes Engine (GKE). It uses containerised services, Kubernetes orchestration, internal service communication, persistent database storage, monitoring and horizontal pod autoscaling.

The application generates stories through collaboration between four specialised agents: Plot, Character, Dialogue and Editor.

![Cloud Storytelling System Architecture](cloud-storytelling-system-architecture.png)

## 2. Main Components

- **Gateway:** FastAPI application that receives user requests and exposes the application API.
- **Coordinator:** Manages the storytelling workflow and invokes the agents sequentially. It runs within the gateway application rather than as a separate Kubernetes deployment.
- **Plot Agent:** Develops the story plot.
- **Character Agent:** Develops the story characters.
- **Dialogue Agent:** Generates character dialogue.
- **Editor Agent:** Combines and refines the contributions into the final story.
- **PostgreSQL:** Stores stories, versions and shared application data using persistent storage.

The four agents run as independent Kubernetes Deployments and communicate through Kubernetes internal Services.

## 3. Agent Communication

The Gateway receives requests through the FastAPI API and invokes the coordinator workflow.

The Coordinator communicates with the four agent services using HTTP requests through Python's `httpx` client. The workflow invokes the agents sequentially in the following order:

1. Plot Agent
2. Character Agent
3. Dialogue Agent
4. Editor Agent

Each agent processes its assigned task and interacts with the shared PostgreSQL database. Kubernetes ClusterIP Services provide internal service discovery and communication between application components.

## 4. Shared State Management

PostgreSQL acts as the central persistent data store for the application.

The database stores story content and version information. Concurrent update tests demonstrated version-based conflict detection: conflicting updates are rejected and recorded rather than automatically retried. Shared PostgreSQL storage makes persisted story state available to application components. The current system does not provide live push-based synchronisation or collaborative editing.

PostgreSQL is deployed using a Kubernetes StatefulSet with one replica and a 1Gi persistent volume claim. The database is accessible internally through a Kubernetes Service.

The current deployment does not implement database replication or high availability.

## 5. Cloud Infrastructure

The application is deployed on Google Cloud Platform using Google Kubernetes Engine.

The infrastructure includes:

- **GCP Virtual Private Cloud (VPC):** `storytelling-private-vpc`
- **Subnet:** `storytelling-private-subnet`
- **GKE cluster:** `storytelling-private-gke`
- **Deployment zone:** `europe-west2-a`
- **Private worker nodes:** Worker nodes do not have external IP addresses.
- **Kubernetes pod networking:** `10.24.0.0/20`
- **Kubernetes service networking:** `10.25.0.0/24`

Docker containers package the application components, while Kubernetes manages their deployment, service discovery, health checks and scaling.

The cluster's control-plane endpoint and authorised network access are configured to restrict administrative access.

## 6. Monitoring and Scaling

GKE Managed Service for Prometheus is enabled to collect application and infrastructure metrics.

Kubernetes PodMonitoring resources configure metric collection from the gateway and four agent services. Metrics are exposed through their `/metrics` endpoints and scraped at 30-second intervals.

Horizontal Pod Autoscalers (HPAs) are configured for all four agent Deployments:

- **Minimum replicas:** 1
- **Maximum replicas:** 3
- **Target CPU utilisation:** 70%

A controlled test of the Plot Agent demonstrated automatic scaling from one to three replicas under CPU load, followed by scaling back to one replica when the load decreased.

Node-level autoscaling is not enabled in the current deployment.

## 7. Fault Tolerance and Recovery

Kubernetes Deployments manage agent pod availability and replace failed or deleted pods.

A controlled Plot Agent pod deletion test demonstrated automatic pod replacement and rescheduling on another worker node.

The worker node pool was scaled down to zero nodes and subsequently restored to two nodes. Application workloads recovered, the PostgreSQL persistent volume remained bound, and previously stored story data remained accessible. This verifies recovery after a controlled worker-pool shutdown, not recovery from an unexpected physical node failure.

The current architecture has a single PostgreSQL replica. Database replication, database high availability and automatic database failover are not implemented. These remain limitations of the current deployment.