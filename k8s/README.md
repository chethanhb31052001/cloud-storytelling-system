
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
- Horizontal Pod Autoscaler (HPA) for the main application in the local K3s environment.

## Prerequisites

- Docker
- kubectl
- K3s or a compatible Kubernetes cluster
- k3d (for local multi-node testing)
- OpenSSL
- Python application Docker image

For the GKE deployment:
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

**Local K3s image version information:**

- Main application: `cloud-storytelling-app:v2`
- Character Agent: `cloud-storytelling-app:v2`
- Dialogue Agent: `cloud-storytelling-app:v2`
- Editor Agent: `cloud-storytelling-app:v2`
- Plot Agent: `cloud-storytelling-app:v3`

In local K3s, the Plot Agent uses v3 because it contains the latest plot-title correction. The other services use v2. In the current GKE deployment, all four agents and the main application use the v2 image.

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

## 7. Configure automatic application scaling in local K3s (HPA)

Apply the Horizontal Pod Autoscaler to the local K3s environment only:

```bash
kubectl apply -f k8s/hpa.yaml
```

The HPA configuration:
- Minimum replicas: 2
- Maximum replicas: 4
- Target average CPU utilisation: 60%

The HPA automatically adjusts the number of main application replicas based on CPU utilisation in local K3s. GKE currently has no HPA configured; do not apply this HPA manifest to GKE as part of the documented deployment.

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

## 11. Google Kubernetes Engine (GKE) deployment

The Cloud Storytelling System has been successfully deployed and tested on Google Kubernetes Engine (GKE).

### GKE environment

| Configuration | Value |
|---|---|
| Cloud provider | Google Cloud Platform |
| Kubernetes service | Google Kubernetes Engine (GKE) Standard |
| Cluster | cloud-storytelling-gke |
| Location | europe-west2-a |
| Namespace | cloud-storytelling |
| Worker node pool | default-pool |
| Worker nodes | 1 |
| Machine type | e2-medium |
| Container registry | Google Artifact Registry |
| Application image | cloud-storytelling-app:v2 |

The cluster currently uses one worker node. All application and database pods are scheduled on this node.

### Deployed architecture

The GKE namespace contains:

- storytelling-app: FastAPI application and coordinator.
- plot-agent: independent plot generation service.
- character-agent: independent character generation service.
- dialogue-agent: independent dialogue generation service.
- editor-agent: independent story editing service.
- storytelling-db: PostgreSQL StatefulSet.

The four agents run as separate Kubernetes Deployments and communicate with the coordinator through internal ClusterIP Services.

PostgreSQL uses a PersistentVolumeClaim with a 1 GiB persistent volume.

### Deployment verification

The following checks were successfully completed:

- All five application Deployments reported 1/1 available replicas.
- The PostgreSQL StatefulSet reported 1/1 ready.
- All four agent Services had healthy endpoints.
- The application health endpoint returned HTTP 200.
- The application successfully created a story using all four agents.
- All four agents returned success.
- The generated story reached version 5.
- A separate GET request retrieved the saved story from PostgreSQL.

End-to-end test evidence:

| Test | Result |
|---|---|
| Story creation | Successful |
| Plot agent | Successful |
| Character agent | Successful |
| Dialogue agent | Successful |
| Editor agent | Successful |
| Final story version | 5 |
| Story retrieval | Successful |
| Database persistence | Verified |

The GKE test story used ID 3 and the title "GKE Independent Agents Test".

### Resource monitoring and scaling

The Kubernetes metrics server was available and node and pod metrics were collected.

At the time of verification:

- Node CPU utilisation: approximately 25%.
- Node memory utilisation: approximately 76%.
- CPU requests allocated: 925m (98%).
- Memory requests allocated: approximately 75%.

The GKE namespace does not currently have a Horizontal Pod Autoscaler (HPA). The main application and each agent currently run with one replica.

HPA is configured and tested in the local K3s environment. GKE autoscaling has not yet been enabled because the single worker node has limited unallocated CPU request capacity.

### Deployment limitations and security considerations

- The GKE deployment currently uses one worker VM. The application and agents are separate pods but are not distributed across multiple worker VMs.
- The GKE cluster uses public nodes and a public control-plane endpoint. It should not be presented as a private GKE cluster.
- GKE is a managed Kubernetes service running on Google Cloud; its use alone does not establish that the deployment is a private cloud.
- GKE horizontal pod autoscaling is not currently configured.
- PostgreSQL runs as a single StatefulSet replica.
- Production use would require additional database availability, backup, security, monitoring and disaster-recovery arrangements.
- Cloud resource usage may incur charges.

The local three-node K3s environment remains the project's environment for multi-node orchestration and HPA testing.

## 12. Important deployment notes

- Do not overwrite existing PostgreSQL credentials without checking the current database configuration.
- Do not commit database passwords, credentials or Kubernetes Secret values.
- Ensure the required Docker images are available to the Kubernetes cluster.
- Use the K3s-specific manifests for local deployment and the GKE deployment configuration for the cloud environment. Verify image references, resource settings and database credentials before applying manifests.
- Keep deployment documentation updated when image versions, replica counts or architecture change.
