# Agent Instructions — Trimble Fleet OTel Demo

This file provides context and working guidelines for any AI coding agent assisting with this project. Read it before making changes.

---

## Project Purpose

This is an **educational** project, not production software. The goal is to learn OpenTelemetry step by step. Prioritize clarity and explicitness over cleverness or abstraction. Every piece of code should be easy to read and trace back to an OTel concept.

---

## Current Phase

Check `README.md` for the 6-phase learning path. Before making any change, identify which phase it belongs to and confirm you are not skipping ahead or back-filling complexity that belongs to a later phase.

---

## Tech Stack (fixed)

Do not suggest alternatives unless asked. The stack is intentional:

| Component | Version / Image |
|---|---|
| Python | 3.11+ |
| uv (Astral) | package + venv manager — use `uv add` / `uv run` |
| opentelemetry-sdk | latest stable |
| opentelemetry-exporter-otlp | latest stable (gRPC preferred) |
| OTel Collector | `otel/opentelemetry-collector-contrib` |
| Prometheus | `prom/prometheus` |
| Grafana Tempo | `grafana/tempo:2.7.2` (pinned — v3 requires Kafka) |
| Grafana | `grafana/grafana` |

All backend services run in Docker Compose. Do not introduce additional dependencies (e.g. Jaeger, Zipkin, InfluxDB) without being asked.

---

## Repository Layout

```
OTel-Demo/
├── docker/               # Docker Compose stack and backend configs
│   ├── docker-compose.yml
│   ├── otel-collector-config.yaml
│   ├── prometheus.yml
│   └── tempo.yaml
├── simulator/            # Python device simulator
│   ├── device.py
│   ├── fleet.py
│   └── telemetry.py      # TracerProvider / MeterProvider bootstrap
├── dashboards/           # Grafana dashboard JSON exports
└── README.md
```

If a file does not exist yet, do not reference or import it. Create it only when the current phase calls for it.

---

## Coding Conventions

- **Python style:** PEP 8. No type annotations unless asked. No dataclasses or Pydantic — plain classes are fine.
- **No frameworks:** No FastAPI, Flask, asyncio, or similar. Plain synchronous Python with `threading` where concurrency is needed.
- **OTel SDK usage:** Always use the high-level SDK (TracerProvider, MeterProvider). Never call the API without a configured SDK — this hides signal loss bugs.
- **Resource attributes:** Set `service.name`, `device.id`, and `device.region` on every Resource. These are how devices are distinguished in Tempo and Prometheus.
- **Span naming:** Use `verb.noun` convention, e.g. `device.report`, `sensor.read`.
- **No logging to stdout** beyond a single startup confirmation line per device. OTel signals carry the data — do not duplicate it in print statements.

---

## Docker / Infrastructure Rules

- All services defined in a single `docker/docker-compose.yml`.
- Use named volumes, not bind mounts, for Prometheus and Tempo data.
- Expose only the ports needed for learning: Grafana `3000`, Prometheus `9090`, Tempo `3200`, Collector OTLP gRPC `4317`.
- Config files are mounted read-only into containers.

---

## What to Avoid

- Do not add features beyond the current phase scope.
- Do not refactor working code unless explicitly asked.
- Do not add `try/except` blocks "just in case" — let errors surface so they can be understood.
- Do not generate Grafana dashboard JSON from scratch unless in Phase 6. Grafana UI is used to build dashboards; JSON is exported afterward.
- Do not add a `.env` file or secrets management — this demo has no secrets.

---

## Explaining OTel Concepts

When writing code that touches OTel primitives, add a **one-line comment** explaining the concept, not the syntax. Examples:

```python
# Resource = who is sending; set once per process
resource = Resource.create({...})

# Span = one unit of work with a start/end time
with tracer.start_as_current_span("device.report") as span:
    ...

# Gauge = current value; no history; Prometheus scrapes it
battery_gauge.set(battery_level, attributes={...})
```

Keep comments short. One line per OTel concept, not per line of code.

---

## Verification Checklist (per phase)

Before declaring a phase complete:

- [ ] Docker stack healthy (`docker compose ps` shows all services `Up`)
- [ ] Python simulator runs without errors for 30 seconds
- [ ] At least one span visible in Tempo
- [ ] At least one metric visible in Prometheus (`/api/v1/query`)
- [ ] No hardcoded IP addresses (use Docker service names)
