
# Cloud Storytelling System – Kubernetes Deployment

## Overview

This directory contains Kubernetes manifests for deploying the Cloud Storytelling System using local K3s or Google Kubernetes Engine (GKE).

The system uses a distributed multi-agent architecture consisting of:

- **Storytelling Application:** FastAPI gateway and coordinator.
- **Plot Agent:** Generates the story structure and plot.
- **Character Agent:** Develops story characters.
- **Dialogue Agent:** Generates character dialogue.
- **Editor Agent:** Combines and refines the generated story.
- **PostgreSQL:** Stores stories, versions and agent-generated content.

The application and four agents run as independent Kubernetes Deployments. The Coordinator communicates with the agents through internal Kubernetes Services.

The deployment also includes:
- PostgreSQL StatefulSet and Persistent Volume Claim.
- Kubernetes Services for internal communication.
- ConfigMap for database initialisation.
- Kubernetes Secrets for database credentials.
- Horizontal Pod Autoscaler (HPA) for the main application.

## Prerequisites

- Docker
- kubectl
- K3s or a compatible Kubernetes cluster
- k3d (for local multi-node testing)
- OpenSSL
- Python application Docker image

For the planned GKE deployment:
- Google Cloud CLI (`gcloud`)
- Access to a configured GKE cluster
- Google Artifact Registry repository
- Permission for GKE nodes to pull application images

## 1. Create the namespace

From the project root:

```bash
kubectl create namespace cloud-storytelling
```

If the namespace already exists, this step can be skipped.

## 2. Generate database credentials

Generate credentials only when setting up a fresh database.

```bash
POSTGRES_PASSWORD="$(openssl rand -hex 24)"
APP_DB_PASSWORD="$(openssl rand -hex 24)"

DATABASE_URL="postgresql://story_app:${APP_DB_PASSWORD}@storytelling-db:5432/storytelling"
```

Create the Kubernetes Secret:

```bash
kubectl create secret generic storytelling-db-credentials \
  --namespace=cloud-storytelling \
  --from-literal=POSTGRES_PASSWORD="$POSTGRES_PASSWORD" \
  --from-literal=APP_DB_PASSWORD="$APP_DB_PASSWORD" \
  --from-literal=DATABASE_URL="$DATABASE_URL" \
  --dry-run=client -o yaml | kubectl apply -f -
```

**Important:** Do not overwrite existing database credentials or Kubernetes Secrets without first checking the PostgreSQL configuration. Never commit passwords or Secret values to Git.

## 3. Create the database initialisation ConfigMap

From the project root:

```bash
kubectl apply -f k8s/db-init-configmap.yaml
```

## 4. Build the application Docker image

Build the application image:

```bash
docker build -t cloud-storytelling-app:v2 .
```

For a local k3d cluster, import the image:

```bash
k3d image import cloud-storytelling-app:v2 -c cloud-storytelling
```

**Image version information:**

- Main application: `cloud-storytelling-app:v2`
- Character Agent: `cloud-storytelling-app:v2`
- Dialogue Agent: `cloud-storytelling-app:v2`
- Editor Agent: `cloud-storytelling-app:v2`
- Plot Agent: `cloud-storytelling-app:v3`

The Plot Agent uses v3 because it contains the latest plot-title correction. The v2 image remains in use by the other services.

When rebuilding or updating images, ensure the appropriate image is imported into the local k3d cluster before updating the corresponding Deployment.

## 5. Deploy PostgreSQL

Apply the PostgreSQL StatefulSet and Service:

```bash
kubectl apply -f k8s/postgres.yaml
```

Wait for the database pod to become ready:

```bash
kubectl wait \
  --namespace=cloud-storytelling \
  --for=condition=Ready pod/storytelling-db-0 \
  --timeout=180s
```

Verify the database:

```bash
kubectl get pods -n cloud-storytelling
kubectl get services -n cloud-storytelling
```

## 6. Deploy the application and independent agents

Deploy the main application:

```bash
kubectl apply -f k8s/k3s-app.yaml
```

Deploy the four independent agent services:

```bash
kubectl apply -f k8s/agents.yaml
```

The agent Deployments use the following environment variables:

- `AGENT_NAME` identifies the agent running in each container.
- `DATABASE_URL` is obtained from the Kubernetes Secret.

Each agent exposes:
- `/health` for Kubernetes health checks.
- `/run` for Coordinator requests.

Verify all Deployments:

```bash
kubectl get deployments -n cloud-storytelling
```

Verify Services:

```bash
kubectl get services -n cloud-storytelling
```

Check the running pods:

```bash
kubectl get pods -n cloud-storytelling -o wide
```

## 7. Configure automatic application scaling (HPA)

Apply the Horizontal Pod Autoscaler:

```bash
kubectl apply -f k8s/hpa.yaml
```

The HPA configuration:
- Minimum replicas: 2
- Maximum replicas: 4
- Target average CPU utilisation: 60%

The HPA automatically adjusts the number of main application replicas based on CPU utilisation.

The four agent Deployments currently use one replica each. The HPA targets only the main `storytelling-app` Deployment.

Verify HPA status:

```bash
kubectl get hpa -n cloud-storytelling
```

Avoid manually scaling the main application while the HPA is managing its replica count.

## 8. Access the application

Forward the application Service to a local port:

```bash
kubectl port-forward \
  service/storytelling-app 8080:8000 \
  -n cloud-storytelling
```

Access the application:

- Health check: `http://127.0.0.1:8080/health`
- API documentation: `http://127.0.0.1:8080/docs`

Keep the port-forwarding terminal open while accessing the application.

## 9. Verify Kubernetes resources

Check cluster nodes:

```bash
kubectl get nodes -o wide
```

Check application Deployments:

```bash
kubectl get deployments -n cloud-storytelling -o wide
```

Check pods:

```bash
kubectl get pods -n cloud-storytelling -o wide
```

Check Services:

```bash
kubectl get services -n cloud-storytelling
```

Check Persistent Volume Claims:

```bash
kubectl get pvc -n cloud-storytelling
```

Check HPA:

```bash
kubectl get hpa -n cloud-storytelling
```

## 10. Deployment architecture and limitations

### Local K3s deployment

The local K3s environment is used for container orchestration, multi-node deployment testing and application integration.

The deployment demonstrates:

- Independent application and agent Deployments.
- Internal service-to-service communication.
- Containerised PostgreSQL persistence.
- Kubernetes health checks.
- Horizontal scaling of the main application.
- Multi-agent story generation and retrieval.

### Current limitations

- PostgreSQL currently runs with one replica.
- Database storage uses local-path storage and does not provide replicated database storage.
- The four agents currently run with one replica each.
- The HPA has been configured and tested in the local K3s environment.
- Kubernetes Secrets are used for credentials, but production-grade secret management and encryption-at-rest configuration require further work.
- Production deployment would require additional database availability, security, monitoring and backup arrangements.

## 11. Planned Google Kubernetes Engine (GKE) deployment

GKE is a possible cloud deployment target for the project, subject to confirmation of cloud access, billing arrangements and the required resources.

The GKE application manifest is:

```text
k8s/app.yaml
```

The manifest uses a Google Artifact Registry image.

Connect to the configured GKE cluster:

```bash
gcloud container clusters get-credentials cloud-storytelling-gke \
  --location=europe-west2-a \
  --project=cloud-storytelling-system
```

Verify the Kubernetes context:

```bash
kubectl config current-context
kubectl get nodes
```

Create the namespace if required:

```bash
kubectl create namespace cloud-storytelling
```

Ensure that the database credentials Secret and database initialisation ConfigMap are configured before deploying PostgreSQL.

Deploy PostgreSQL:

```bash
kubectl apply -f k8s/postgres.yaml
```

Deploy the GKE application:

```bash
kubectl apply -f k8s/app.yaml
```

Verify the deployment:

```bash
kubectl get deployments -n cloud-storytelling
kubectl get pods -n cloud-storytelling
kubectl get services -n cloud-storytelling
```

**GKE deployment considerations:**

- The application image must be built and pushed to the configured Google Artifact Registry repository.
- GKE nodes or their service account must have permission to pull the image.
- Database credentials must be configured securely.
- The current GKE application manifest defines the main application only; the four independent agent Deployments and their Services must also be configured for the complete distributed architecture.
- The GKE configuration has not yet been verified through an actual deployment.
- GKE is a managed Kubernetes service and should not automatically be described as a private cloud.
- Cloud resource usage may incur charges. Confirm credits, billing and project access before deployment.

## 12. Important deployment notes

- Do not overwrite existing PostgreSQL credentials without checking the current database configuration.
- Do not commit database passwords, credentials or Kubernetes Secret values.
- Ensure the required Docker images are available to the Kubernetes cluster.
- Use the K3s-specific manifest for local deployment and the GKE-specific manifest for the planned cloud deployment.
- Keep deployment documentation updated when image versions, replica counts or architecture change.
