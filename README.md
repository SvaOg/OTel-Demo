# Trembler Fleet — OpenTelemetry Demo

A step-by-step educational project that simulates a fleet of IoT "trembler" devices sending telemetry through the full OpenTelemetry stack.

Each simulated device reports CPU load, battery level, and GPS location via the OpenTelemetry Python SDK. Signals flow through an OTel Collector to Prometheus (metrics) and Grafana Tempo (traces), with a Grafana Geomap dashboard showing all devices on a world map.

---

## What You Will Learn

| Topic | Signal |
|---|---|
| The three OTel signals: Traces, Metrics, Logs | All |
| Span attributes vs Resource attributes | Traces |
| TracerProvider & MeterProvider bootstrapping in Python | Traces + Metrics |
| OTel Collector fan-out pattern (one input → multiple backends) | All |
| Building a Grafana Geomap from Prometheus lat/lon metrics | Metrics |

---

## Tech Stack

| Component | Role | Why |
|---|---|---|
| **Python 3.11+** + `opentelemetry-sdk` | Device simulator | Widely used OTel SDK with excellent docs |
| **OTel Collector contrib** (Docker) | Fan-out hub | Decouples instrumentation from backends; real-world pattern |
| **Prometheus** | Metrics backend | Pull model, native Grafana integration |
| **Grafana Tempo** | Trace backend | Lightweight, TraceQL query language, Grafana-native |
| **Grafana** | Dashboards + Geomap | Unifies all signals in one UI |

---

## 6-Phase Learning Path

### Phase 1 — Infrastructure
Stand up the Docker Compose stack (Collector, Prometheus, Tempo, Grafana). Verify all endpoints are reachable before writing any application code.

### Phase 2 — Minimal Python OTel
Bootstrap a `TracerProvider` and `MeterProvider` with the OTLP exporter. Send a single hand-crafted span and one metric point. Confirm they arrive in the backends.

### Phase 3 — One Device
Build a `Device` class that emits spans and gauge metrics on a timer. Add a random-walk simulation for GPS coordinates, battery drain, and CPU load.

### Phase 4 — Multiple Devices
Spawn 5 concurrent devices using threads. Observe how Resource attributes (`device.id`, `device.region`) distinguish devices in Tempo and Prometheus.

### Phase 5 — Explore Traces
Use Tempo and TraceQL to navigate the trace data. Practice filtering by span attributes vs Resource attributes. Understand parent/child span relationships.

### Phase 6 — Geomap Dashboard
Build a Grafana Geomap panel. Use the Reduce + Join transformations to turn per-device `lat`/`lon` metrics into map markers. All devices visible on one map.

---

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (for the backend stack)
- Python 3.11 or later
- Basic Python knowledge (classes, threading)
- No prior OTel experience required
