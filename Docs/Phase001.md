# Phase 1 — Infrastructure

## Goal

Stand up the complete backend stack using Docker Compose before writing any application code. By the end of this phase you will have four services running — OTel Collector, Prometheus, Grafana Tempo, and Grafana — all wired together and reachable from your browser. Every later phase sends data into this stack.

---

## Folder Structure

Create the following layout inside `OTel-Demo/`:

```
OTel-Demo/
└── docker/
    ├── docker-compose.yml
    ├── otel-collector-config.yaml
    ├── prometheus.yml
    └── tempo.yaml
```

---

## Implementation

### 1. `docker/docker-compose.yml`

Defines all four services on a shared bridge network so they can reach each other by service name.

```yaml
version: "3.8"

networks:
  otel:
    driver: bridge

volumes:
  prometheus_data:
  tempo_data:

services:

  # ── OTel Collector ────────────────────────────────────────────────
  collector:
    image: otel/opentelemetry-collector-contrib:latest
    container_name: otel-collector
    volumes:
      - ./otel-collector-config.yaml:/etc/otelcol-contrib/config.yaml:ro
    ports:
      - "4317:4317"    # OTLP gRPC  — Python simulator sends here
      - "13133:13133"  # Health check
    networks:
      - otel

  # ── Prometheus ────────────────────────────────────────────────────
  prometheus:
    image: prom/prometheus:latest
    container_name: prometheus
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml:ro
      - prometheus_data:/prometheus
    ports:
      - "9090:9090"
    networks:
      - otel

  # ── Grafana Tempo ─────────────────────────────────────────────────
  tempo:
    image: grafana/tempo:latest
    container_name: tempo
    command: ["-config.file=/etc/tempo.yaml"]
    volumes:
      - ./tempo.yaml:/etc/tempo.yaml:ro
      - tempo_data:/var/tempo
    ports:
      - "3200:3200"    # Tempo HTTP API (Grafana queries here)
      - "4318:4318"    # OTLP HTTP  — Collector forwards traces here
    networks:
      - otel

  # ── Grafana ───────────────────────────────────────────────────────
  grafana:
    image: grafana/grafana:latest
    container_name: grafana
    environment:
      - GF_AUTH_ANONYMOUS_ENABLED=true
      - GF_AUTH_ANONYMOUS_ORG_ROLE=Admin
      - GF_AUTH_DISABLE_LOGIN_FORM=true
    ports:
      - "3000:3000"
    networks:
      - otel
    depends_on:
      - prometheus
      - tempo
```

> `GF_AUTH_ANONYMOUS_ENABLED` skips the Grafana login screen — fine for a local demo.

---

### 2. `docker/otel-collector-config.yaml`

The Collector receives OTLP signals from the Python simulator and fans them out to Prometheus (metrics) and Tempo (traces).

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317   # Python simulator connects here

processors:
  batch:
    # Buffers spans/metrics before forwarding — reduces network chatter

exporters:

  # Exposes a /metrics endpoint that Prometheus scrapes
  prometheus:
    endpoint: "0.0.0.0:8889"

  # Forwards traces to Tempo over OTLP HTTP
  otlphttp/tempo:
    endpoint: "http://tempo:4318"
    tls:
      insecure: true

  # Prints every span to the Collector log — useful for debugging
  debug:
    verbosity: basic

extensions:
  health_check:
    endpoint: 0.0.0.0:13133

service:
  extensions: [health_check]
  pipelines:

    traces:
      receivers:  [otlp]
      processors: [batch]
      exporters:  [otlphttp/tempo, debug]

    metrics:
      receivers:  [otlp]
      processors: [batch]
      exporters:  [prometheus]
```

Key concepts:
- **Receiver** — one entry point for all signals (OTLP gRPC on port 4317).
- **Processor** — `batch` groups data before export; keeps backends from being hammered.
- **Exporter** — one exporter per backend; the same data can go to multiple exporters (fan-out).
- **Pipeline** — wires receiver → processor → exporter per signal type.

---

### 3. `docker/prometheus.yml`

Tells Prometheus where to scrape metrics. The Collector exposes them on port `8889`.

```yaml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: "otel-collector"
    static_configs:
      - targets: ["collector:8889"]
```

> `collector` resolves to the OTel Collector container because both services share the `otel` Docker network.

---

### 4. `docker/tempo.yaml`

Minimal Tempo configuration. Accepts traces over OTLP HTTP and stores them locally.

```yaml
server:
  http_listen_port: 3200

distributor:
  receivers:
    otlp:
      protocols:
        http:
          endpoint: 0.0.0.0:4318

storage:
  trace:
    backend: local
    local:
      path: /var/tempo/traces
    wal:
      path: /var/tempo/wal
```

---

## Starting the Stack

From the `docker/` directory:

```bash
cd docker
docker compose up -d
```

To follow logs while services start:

```bash
docker compose logs -f
```

To stop and remove containers (data volumes are preserved):

```bash
docker compose down
```

To also wipe stored data:

```bash
docker compose down -v
```

---

## Success Criteria

All four checks must pass before moving to Phase 2.

### 1. All containers running

```bash
docker compose ps
```

Expected: every service shows `Up` (not `Exited` or `Restarting`).

```
NAME             IMAGE                                      STATUS
grafana          grafana/grafana:latest                     Up
otel-collector   otel/opentelemetry-collector-contrib:...  Up
prometheus       prom/prometheus:latest                     Up
tempo            grafana/tempo:latest                       Up
```

### 2. Collector health check

```
http://localhost:13133
```

Expected response body: `{"status":"Server available","upSince":...}`

### 3. Prometheus is up

```
http://localhost:9090
```

Expected: Prometheus UI loads. Navigate to **Status → Targets** — the `otel-collector` target should show `UP` within 30 seconds of startup.

### 4. Tempo is ready

```
http://localhost:3200/ready
```

Expected response body: `ready`

### 5. Grafana loads

```
http://localhost:3000
```

Expected: Grafana home page loads without a login prompt.

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `tempo` exits immediately | Bad YAML indentation in `tempo.yaml` | Check indentation with a YAML linter |
| Prometheus target shows `DOWN` | Collector not yet exposing `:8889` | Wait 15 s and refresh, or check Collector logs |
| Port already in use | Another process owns 4317/9090/3000 | `docker compose down` any old stacks, or change the host port mapping |
| Grafana shows login screen | Anonymous auth not applied | Confirm the `GF_AUTH_*` environment variables are set in compose |

---

## What You Have After This Phase

```
Python simulator  →  [not built yet]
                         │
                    OTel Collector  (localhost:4317)
                    ├── Prometheus exporter  ←  Prometheus  (localhost:9090)
                    └── Tempo exporter       →  Tempo        (localhost:3200)
                                                    └── Grafana  (localhost:3000)
```

The pipeline is ready. Phase 2 will send the first real signal through it.
