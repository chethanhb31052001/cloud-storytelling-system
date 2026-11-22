
# Cloud Storytelling System – Kubernetes Deployment

## Overview

This directory contains Kubernetes manifests for deploying the Cloud Storytelling System using K3s.

The deployment consists of:
- FastAPI application running in multiple replicas.
- PostgreSQL database running as a StatefulSet.
- Kubernetes Services for internal communication.
- Persistent Volume Claim for database storage.
- ConfigMap for database initialisation.
- Kubernetes Secrets for database credentials.

## Prerequisites

- Docker
- kubectl
- K3s or a compatible Kubernetes cluster
- k3d (for local multi-node testing)
- OpenSSL
- Python application Docker image

## 1. Create the namespace

```bash
kubectl create namespace cloud-storytelling
```

If the namespace already exists, continue to the next step.

## 2. Generate database credentials

Generate random passwords without storing them in source files:

```bash
POSTGRES_PASSWORD="$(openssl rand -hex 24)"
APP_DB_PASSWORD="$(openssl rand -hex 24)"
```

Create the database connection string:

```bash
DATABASE_URL="postgresql://story_app:${APP_DB_PASSWORD}@storytelling-db:5432/storytelling"
```

**Important:** Run this credential-generation section only when setting up a fresh database. If the Secret already exists and PostgreSQL has been initialized, do not generate new passwords or overwrite the Secret unless you also update the corresponding PostgreSQL role passwords. Keep the existing credentials for subsequent deployments.

Create or update the Kubernetes Secret:

```bash
kubectl create secret generic storytelling-db-credentials \
  --namespace=cloud-storytelling \
  --from-literal=POSTGRES_PASSWORD="$POSTGRES_PASSWORD" \
  --from-literal=APP_DB_PASSWORD="$APP_DB_PASSWORD" \
  --from-literal=DATABASE_URL="$DATABASE_URL" \
  --dry-run=client -o yaml | kubectl apply -f -
```

Do not commit generated passwords, database connection strings, or Secret values to GitHub.

## 3. Create the database initialisation ConfigMap

From the project root:

```bash
kubectl apply -f k8s/db-init-configmap.yaml
```

## 4. Build the application Docker image

From the project root:

```bash
docker build -t cloud-storytelling-app:v1 .
```

For a local k3d cluster, import the image:

```bash
k3d image import cloud-storytelling-app:v1 -c cloud-storytelling
```

## 5. Deploy PostgreSQL

```bash
kubectl apply -f k8s/postgres.yaml
```

Wait for the database pod:

```bash
kubectl wait \
  --namespace=cloud-storytelling \
  --for=condition=Ready pod/storytelling-db-0 \
  --timeout=180s
```

## 6. Deploy the application

```bash
kubectl apply -f k8s/app.yaml
```

Check application pods:

```bash
kubectl get pods -n cloud-storytelling -o wide
```

Check deployment status:

```bash
kubectl get deployment storytelling-app -n cloud-storytelling
```

## 7. Scale the application

Increase the application replicas to three:

```bash
kubectl scale deployment storytelling-app \
  --replicas=3 \
  --namespace=cloud-storytelling
```

Verify:

```bash
kubectl get pods -n cloud-storytelling -o wide
```

## 8. Access the application

Forward the Kubernetes Service to localhost:

```bash
kubectl port-forward service/storytelling-app 8080:8000 \
  -n cloud-storytelling
```

Health endpoint:

http://localhost:8080/health

Interactive API documentation:

http://localhost:8080/docs

Stop port forwarding with Ctrl+C.

## 9. Verify Kubernetes resources

```bash
kubectl get nodes
kubectl get pods -n cloud-storytelling -o wide
kubectl get services -n cloud-storytelling
kubectl get pvc -n cloud-storytelling
kubectl get endpointslice -n cloud-storytelling
```

## Notes and limitations

- The PostgreSQL StatefulSet currently uses one replica.
- The local-path storage class provides persistent local storage, not replicated database storage.
- Application replicas demonstrate horizontal scaling and pod recovery.
- The application image must be available to the Kubernetes cluster before deployment.
- The local k3d environment is intended for development and multi-node testing.
- Final private-cloud deployment requires the approved cloud environment and its billing arrangements to be confirmed.
- For production deployment, use a secure secret-management solution, appropriate RBAC, and encryption at rest for secrets.
