# Cloud Storytelling System Architecture

## 1. Project Overview
A private cloud platform hosting a distributed multi-agent storytelling application.

## 2. Main Components
- Gateway: receives requests from users.
- Coordinator: manages agent execution and workflow.
- Plot Agent: develops the story plot.
- Character Agent: develops characters.
- Dialogue Agent: generates dialogue.
- Editor Agent: combines and refines story contributions.
- PostgreSQL: stores the shared story and its version.

## 3. Agent Communication
The Gateway communicates with the Coordinator through an API.
The Coordinator communicates with individual agents.
Agents return their contributions to the Coordinator.

## 4. Shared State Management
PostgreSQL acts as the authoritative source of truth.
Story versions are used to detect conflicting updates.

## 5. Cloud Infrastructure
The application will be containerised using Docker and deployed across multiple nodes using K3s.

## 6. Monitoring and Scaling
Prometheus and Grafana will be used for monitoring.
Agent replicas will be scaled to evaluate horizontal scalability.

## 7. Fault Tolerance
Agent container failures and recovery will be tested.
Database availability limitations will be documented.
