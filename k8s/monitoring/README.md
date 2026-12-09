# Monitoring add-ons

The `monitoring` namespace runs `kube-prometheus-stack` (Prometheus, Grafana,
Alertmanager, node-exporter, kube-state-metrics). These files add the
project-specific dashboard and alert delivery on top of the Helm release.

## Readit dashboard

`readit-dashboard.json` is the source of truth for the **Readit Monitoring
(Django)** dashboard (uid `webapp-monitoring`). It reads real cAdvisor /
kube-state-metrics series for the `deployx` namespace:

- replicas ready / desired, pod ready, container restarts
- CPU (mCPU) and memory (MiB) of the `django` container
- network RX/TX, CPU throttling
- SQLite `readit-data` volume usage

Apply it as a Grafana sidecar ConfigMap (label `grafana_dashboard=1`):

```bash
kubectl apply -f k8s/monitoring/readit-dashboard-configmap.yaml
```

The Grafana sidecar discovers the ConfigMap automatically; the dashboard
appears under **Dashboards → Readit Monitoring (Django)** within ~30s.

> App-level HTTP metrics (request rate, latency, status codes) are not exposed
> by the Django image yet. To add them, install `django-prometheus`, expose
> `/metrics`, and add a `ServiceMonitor` selecting `app=readit` on port `http`.

## Shared ALB ingresses

Grafana and Prometheus are exposed through the same internet-facing ALB as the
app (IngressGroup `devops27-shared-public`), at `/grafana` and `/prometheus`:

```bash
kubectl apply -f k8s/monitoring/grafana-ingress.yaml
kubectl apply -f k8s/monitoring/prometheus-ingress.yaml
```

> **Health check path matters.** Prometheus is served under the `/prometheus`
> route prefix, so its ALB health check must be `/prometheus/-/healthy`. A bare
> `/-/healthy` returns `404`, leaves the target group `unhealthy`, and can cause
> intermittent `503`s at the ALB. Grafana uses `/api/health`.

## Telegram alerting

This is **live**: the Alertmanager CR references the
`alertmanager-telegram-config` Secret through `spec.configSecret`, and
`warning` / `critical` alerts are delivered to Telegram with `send_resolved`.
The always-firing `Watchdog` alert stays on the silent `null` receiver.

The real Secret manifest is `alertmanager-telegram.yaml` (git-ignored because it
contains the bot token). To recreate it on a fresh cluster, copy the template,
fill in the bot token and chat id, then apply it and point the CR at the Secret:

```bash
cp k8s/monitoring/alertmanager-telegram.example.yaml k8s/monitoring/alertmanager-telegram.yaml
# edit k8s/monitoring/alertmanager-telegram.yaml
kubectl apply -f k8s/monitoring/alertmanager-telegram.yaml
kubectl -n monitoring patch alertmanager monitoring-kube-prometheus-alertmanager \
  --type=merge -p '{"spec":{"configSecret":"alertmanager-telegram-config"}}'
kubectl -n monitoring rollout status statefulset/alertmanager-monitoring-kube-prometheus-alertmanager
```

The operator copies the Secret into the generated
`alertmanager-monitoring-kube-prometheus-alertmanager-generated` Secret that the
StatefulSet actually mounts. Verify delivery by checking
`alertmanager_notifications_total{integration="telegram"}` and
`alertmanager_notifications_failed_total{integration="telegram"}` on the
Alertmanager metrics endpoint.
