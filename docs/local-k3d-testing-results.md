# Testing Results – Monitoring and Evaluation

All tests below were run on a local 3-node k3d (K3s) cluster, not yet on the Google Cloud environment. Results are from single runs and are indicative, not benchmarks.

## 1. Environment

| Item | Value |
|---|---|
| Cluster | k3d `cloud-storytelling`: 1 server + 2 agent nodes (K3s v1.35.5) |
| Host | One Windows laptop running Docker Desktop, the cluster, Prometheus, Grafana and k6 |
| Namespace | `cloud-storytelling` |
| Application | FastAPI app (gateway, coordinator and four agents in one container), 2 replicas initially |
| Database | PostgreSQL 16, StatefulSet with 1 replica |
| Monitoring | `kube-prometheus-stack` (Helm release `monitoring`) with a PodMonitor for the app |
| Load testing | k6, script `tests/load-test.js` |

## 2. Monitoring setup

- Prometheus and Grafana were installed with Helm in the `monitoring` namespace.
- The app exposes `GET /metrics`. Four application metrics were added: `agent_requests_total`, `agent_response_seconds`, `story_updates_total` and `conflicts_total`.
- A local PodMonitor configured Prometheus to scrape every application pod.
- A Grafana dashboard ("Cloud Storytelling Monitoring") shows agent requests, versions saved, conflicts, pod count, average agent response time, and CPU and memory per pod.
- Check: the query `sum(agent_requests_total) by (agent)` returned counts for the plot, character, dialogue and editor agents.

Evidence: `monitoring/screenshots/01-baseline-namespace-pods.png`, `06-app-metrics-dashboard.png`.

## 3. Horizontal scaling test

- Date: 22 November 2026.
- Action: `kubectl scale deployment storytelling-app --replicas=3 -n cloud-storytelling`.
- Result: the application ran as 3 pods; the third pod appeared in Grafana.
- Grafana namespace dashboard, before and after: CPU utilisation (from requests) 6.50% to 6.99%; memory utilisation (from requests) 24.1% to 34.5%.
- The new pod used more CPU while starting up than the existing pods.

Evidence: `02-scaling-3-replicas-pods.png`.

## 4. Pod failure and recovery test

- Date: 22 November 2026 (exact time not recorded).
- Action: one application pod was deleted with `kubectl delete pod`.
- Result: Kubernetes created a replacement pod (`storytelling-app-cd6f65964-lwwnq`), which reached `Running`; exact recovery time was not recorded. The "App pods running" panel returned to 3.
- `GET /health` returned `{"status":"healthy","application":"Cloud Storytelling System"}` after recovery.
- Observation: the metric counters are held in each pod's memory. After the pod was replaced, the counters on the new pod started from zero, while the stories stayed safe in PostgreSQL.

Evidence: `04-pod-failure-terminal.png`, `5-pod-failure-grafana.png`.

## 5. Load test (k6)

- Date: 23 November 2026.
- Script: each virtual user repeatedly creates a story (`POST /stories`), reads it back (`GET /stories/{id}`), then waits 1 second.
- Duration: 30 seconds per run. Traffic reached the cluster through `kubectl port-forward`.

| Virtual users | Total requests | Requests per second | Avg duration | p(95) | Slowest | Failed requests | Checks passed |
|---|---|---|---|---|---|---|---|
| 1 | 52 | 1.68 | 95.89 ms | 225.46 ms | 306.29 ms | 0.00% | 100% (78/78) |
| 5 | 202 | 6.48 | 259.22 ms | 896.31 ms | 2.17 s | 0.00% | 100% (303/303) |
| 10 | 192 | 6.03 | 1.11 s | 2.80 s | 3.05 s | 0.00% | 100% (288/288) |

Observations:
- No request failed at any level, and every story was created and read back correctly.
- Latency rose sharply from 1 to 10 users. Throughput grew about four times from 1 to 5 users but did not grow from 5 to 10 users, which suggests a limit was reached at around 5 users.
- The Grafana CPU panel showed that one pod did the work (the port-forward sends traffic to a single pod) and that it peaked at about 0.08 cores, against a 0.5 core limit. CPU was therefore not the limiting factor. The cause was not measured. Possible causes include the single PostgreSQL instance, the agents running one after another for each story, the port-forward tunnel, and k6 and the cluster sharing one laptop.
- The duration figures combine the slower `POST` and the faster `GET` requests, and throughput is also limited by the 1 second pause in the script.

Evidence: `07-k6-1-user.png`, `08-k6-5-users.png`, `09-k6-10-users.png`, `10-grafana-load-test.png`.

## 6. Shared-state consistency test

- Date: 23 November 2026.
- Test: `tests/test_concurrency.py`, run against the PostgreSQL instance in the cluster. Several database sessions read the same story version and try to save it at the same moment.

| Writers | Accepted | Rejected | Conflicts logged | Final version | Result |
|---|---|---|---|---|---|
| 2 | 1 | 1 | 1 | 2 | PASS (6/6 checks) |
| 8 | 1 | 7 | 7 | 2 | PASS (6/6 checks) |

- Exactly one update was accepted each time, every rejected update was logged, the story advanced by one version, and the history contained only the accepted version.
- Limitation: this test shows conflict detection, rejection and logging. It does not test automatic retry of a rejected update, because the application has no endpoint that updates an existing story.
- The application's `conflicts_total` metric stays at 0 during this test, because the test talks to the database directly and each normal story request creates its own story.

Evidence: `conflict test 2and8 writers.png`.

## 7. Known limitations

- Single PostgreSQL pod: a single point of failure for writes.
- These monitoring, load and shared-state tests were run locally on one machine and were not repeated on GKE. Separate GKE deployment, monitoring and recovery tests are documented in `architecture.md`.
- Tests were single runs of 30 seconds.
- The generated story text sometimes shows "Untitled Story" in the plot section although the stored title is correct (reported by the application developer).