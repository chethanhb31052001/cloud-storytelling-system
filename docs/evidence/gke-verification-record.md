# GKE Verification Record

**Project:** Cloud Storytelling System  
**Environment:** Google Kubernetes Engine (GKE)  
**Date:** 25 November 2026  
**Purpose:** Record of deployment, application, monitoring and recovery verification.

## 1. Multi-node deployment

- GKE cluster: storytelling-private-gke
- Zone: europe-west2-a
- Worker pool: default-pool
- Worker nodes: 2 private nodes
- All 6 application and database pods were Running and Ready.
- All pods had zero restarts during the verification check.

Pod distribution:

| Worker node | Workloads |
|---|---|
| Node ending 80f9 | Character Agent, Dialogue Agent |
| Node ending qvzq | Editor Agent, Plot Agent, Storytelling App, PostgreSQL |

Result: PASS

## 2. Agent collaboration and story generation

A story was generated through the deployed GKE application using POST /stories.

Test story:
- Story ID: 9
- Title: GKE Collaboration Verification
- Final version: 5
- Status: completed

All four agents reported success:
- Plot Agent
- Character Agent
- Dialogue Agent
- Editor Agent

The generated story was subsequently retrieved using GET /stories/9.

Result: PASS

## 3. Concurrent and newly joining client retrieval

Two independent client processes sent concurrent GET requests for story ID 9.

Results:
- Client 1: HTTP 200
- Client 2: HTTP 200
- Both returned story ID 9.
- Both returned version 5.
- Both returned identical persisted story data.

This verifies concurrent access to shared persisted story state. It does not demonstrate simultaneous collaborative editing or authenticated user sessions.

Result: PASS

## 4. Resource monitoring

The following command returned live CPU and memory metrics:

kubectl top pods -n cloud-storytelling

| Workload | CPU | Memory |
|---|---:|---:|
| Character Agent | 3m | 44Mi |
| Dialogue Agent | 3m | 44Mi |
| Editor Agent | 3m | 44Mi |
| Plot Agent | 3m | 44Mi |
| Storytelling App | 4m | 53Mi |
| PostgreSQL | 22m | 27Mi |

GKE PodMonitoring resources:

- storytelling-agents
- storytelling-gateway

Both resources were present.

The application metrics endpoint exposed:
- storytelling_agent_requests_total
- storytelling_agent_response_seconds
- story_updates_total

Each of the four agents had one successful request recorded in the inspected gateway metrics output.

Result: PASS

## 5. Dynamic scaling

The four agent HPAs were active.

| HPA | CPU at inspection | Target | Min | Max | Replicas |
|---|---:|---:|---:|---:|---:|
| character-agent | 9% | 70% | 1 | 3 | 1 |
| dialogue-agent | 9% | 70% | 1 | 3 | 1 |
| editor-agent | 9% | 70% | 1 | 3 | 1 |
| plot-agent | 9% | 70% | 1 | 3 | 1 |

A previous controlled test successfully scaled the Plot Agent from 1 to 3 replicas under CPU load and back to 1 after the load stopped.

Result: PASS

## 6. Persistent database storage

PostgreSQL StatefulSet:
- Name: storytelling-db
- Ready: 1/1

Persistent Volume Claim:
- Name: database-data-storytelling-db-0
- Status: Bound
- Capacity: 1Gi
- Access mode: ReadWriteOnce
- Storage class: standard-rwo
- Volume: pvc-cc8e1a23-f8d2-4086-b82e-153e78461a18

Result: PASS

## 7. Deployment health

All five application deployments reported 1/1 READY, 1 UP-TO-DATE and 1 AVAILABLE:

- character-agent
- dialogue-agent
- editor-agent
- plot-agent
- storytelling-app

The PostgreSQL StatefulSet was separately verified as 1/1 Ready.

Result: PASS

## 8. Fault-tolerance and recovery evidence

Previously completed controlled GKE tests included:
- Plot Agent pod deletion and Kubernetes replacement.
- Worker-pool scaling down to zero and subsequent restoration to two nodes.
- Application workload recovery after worker-pool restoration.
- PostgreSQL PVC remaining Bound.
- Previously stored story data successfully retrieved after recovery.

The worker-pool test was a controlled shutdown and recovery, not an unexpected physical node failure.

PostgreSQL uses one replica. Database replication, automatic database failover and intentional network-partition testing were not implemented or demonstrated.

Result: Controlled application recovery and persistence verified.

## 9. CAP design trade-off

The architecture uses PostgreSQL as the central persisted source of truth.

The design prioritises consistency for database-backed story updates when PostgreSQL is reachable. Version tracking and conflict detection reject conflicting writes rather than silently accepting them.

When database connectivity is unavailable, database-dependent operations may become unavailable instead of proceeding with inconsistent persisted state.

This describes the intended consistency-oriented trade-off; it is not a claim of a formally proven CP guarantee for the entire application.

## 10. Performance evidence reference

Performance tests using k6 at 1, 5 and 10 virtual users were conducted on the local k3d environment.

Their results are recorded separately in:

docs/local-k3d-testing-results.md

These results must not be presented as GKE load-test results.

---

**Evidence note:** This record summarises observed command outputs and previously completed tests. It is not a substitute for original terminal screenshots or raw test output.
