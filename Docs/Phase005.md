# Phase 5 — Grafana Dashboard

## Goal

Add a provisioned Grafana dashboard that gives the simulated IoT fleet a persistent home:
battery trends, CPU load, a current-readings table, and a live trace list — all auto-loaded
on stack startup with no manual import step.

## What Changed

| File | Change |
|---|---|
| `docker/docker-compose.yml` | Added 2 volume mounts to the `grafana` service |
| `docker/grafana-datasources.yaml` | Added explicit `uid` fields to both datasources |
| `docker/grafana-dashboards.yaml` | New — dashboard provisioning provider |
| `docker/dashboards/fleet.json` | New — Fleet Overview dashboard (4 panels) |

## How It Works

Grafana supports file-based provisioning for dashboards via a provider config placed in
`/etc/grafana/provisioning/dashboards/`. The provider tells Grafana to watch a directory and
load any `.json` files it finds as dashboards.

**`grafana-dashboards.yaml`** registers the provider pointing at `/var/lib/grafana/dashboards`.

Two new volume mounts in `docker-compose.yml` wire the host files into those container paths:
```yaml
- ./grafana-dashboards.yaml:/etc/grafana/provisioning/dashboards/dashboards.yaml:ro
- ./dashboards:/var/lib/grafana/dashboards:ro
```

Explicit UIDs were added to `grafana-datasources.yaml` so the dashboard JSON can reference
datasources by a stable ID (`prometheus`, `tempo`) rather than a Grafana-generated UUID.

## Dashboard Panels

### 1 — Battery Charge (Time Series)
- Metric: `hw_battery_charge`
- One line per `device_id`, unit `percentunit` (0–1 → 0–100 %)
- Soft threshold lines: orange at 0.2, red at 0.1

### 2 — CPU Utilization (Time Series)
- Metric: `hw_cpu_utilization`
- One line per `device_id`, unit `percentunit`

### 3 — Device Status (Table)
Four instant-value queries (`hw_battery_charge`, `hw_cpu_utilization`, `geo_location_lat`,
`geo_location_lon`) merged into a single table by `device_id` using Grafana's **Merge**
transform, then column names tidied with the **Organize** transform.

### 4 — Recent Traces (Tempo)
Native search query against the Tempo datasource filtered to `service.name = trimble-device`.
Each row links to the full trace view in Tempo.

## Running

```bash
# Restart the stack to pick up provisioning changes
cd docker
docker compose down && docker compose up -d

# Start the fleet simulator
uv run simulator/fleet.py
```

Open `http://localhost:3000` → **Dashboards** → **Fleet Overview**.

The dashboard auto-refreshes every 5 seconds and defaults to the last 15 minutes.

## Success Criteria

- Dashboard appears in Grafana sidebar without any manual import
- Battery panel shows 5 distinct lines drifting downward over time
- CPU panel shows 5 noisy lines staying within 0–1
- Status table shows all 5 devices with current readings
- Traces panel shows recent `device.report` spans, each linking to Tempo
