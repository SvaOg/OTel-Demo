# Phase 2 — Minimal Python OTel

## Goal

Bootstrap a Python environment with the OpenTelemetry SDK. Write the smallest possible program that sends one span to Tempo and one metric to Prometheus. Confirm both arrive before adding any device simulation logic.

This phase proves the pipeline is wired correctly end to end.

---

## Folder Structure

Additions to the project after this phase:

```
OTel-Demo/
├── simulator/
│   ├── telemetry.py   # TracerProvider + MeterProvider bootstrap
│   └── probe.py       # Sends one span and one metric, then exits
├── pyproject.toml     # managed by uv
└── uv.lock
```

---

## Implementation

### 1. Initialise the project with uv

From the project root:

```bash
uv init
uv add opentelemetry-api opentelemetry-sdk opentelemetry-exporter-otlp-proto-grpc
```

`uv init` creates `pyproject.toml` and a `.venv` automatically. `uv add` installs the packages and writes `uv.lock`.

---

### 3. `simulator/telemetry.py`

Responsible for one thing: configure the SDK and return a ready-to-use tracer and meter. All other files import from here — they never touch providers directly.

```python
from opentelemetry import trace, metrics
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter


def init_telemetry(service_name):
    # Resource = who is sending; attached to every span and metric from this process
    resource = Resource.create({"service.name": service_name})

    # TracerProvider = factory for tracers; configured once per process
    tracer_provider = TracerProvider(resource=resource)
    tracer_provider.add_span_processor(
        # BatchSpanProcessor buffers spans and sends them in bulk
        BatchSpanProcessor(
            OTLPSpanExporter(endpoint="localhost:4317", insecure=True)
        )
    )
    trace.set_tracer_provider(tracer_provider)

    # MeterProvider = factory for meters; configured once per process
    meter_provider = MeterProvider(
        resource=resource,
        metric_readers=[
            # PeriodicExportingMetricReader pushes metrics every N milliseconds
            PeriodicExportingMetricReader(
                OTLPMetricExporter(endpoint="localhost:4317", insecure=True),
                export_interval_millis=5000,
            )
        ],
    )
    metrics.set_meter_provider(meter_provider)

    return (
        trace.get_tracer(service_name),
        metrics.get_meter(service_name),
    )
```

---

### 4. `simulator/probe.py`

Sends a single span and a single gauge reading, waits for the metric export cycle, then exits.

```python
import time
from telemetry import init_telemetry

tracer, meter = init_telemetry("trimble-probe")

# Span = one unit of work with a start time, end time, and attributes
with tracer.start_as_current_span("probe.ping") as span:
    span.set_attribute("probe.message", "hello from phase 2")
    print("span sent")

# Gauge = a current value; no history stored in the SDK
probe_gauge = meter.create_gauge("probe.value")
probe_gauge.set(42, {"probe.id": "test"})
print("metric queued — waiting for export cycle...")

# PeriodicExportingMetricReader exports every 5 s; wait to be sure it fires
time.sleep(10)
print("done")
```

---

## Running the Probe

Make sure the Docker stack is running, then from the project root:

```bash
uv run simulator/probe.py
```

Expected output:

```
span sent
metric queued — waiting for export cycle...
done
```

---

## Success Criteria

### 1. Span in Tempo

Open Grafana at `http://localhost:3000`.

- Go to **Explore** (compass icon in the left sidebar)
- Select **Tempo** as the data source
- Switch to **Search** tab
- Set **Service Name** = `trimble-probe`
- Click **Run query**

Expected: one trace appears. Click it to expand — you should see a single span named `probe.ping` with attribute `probe.message = hello from phase 2`.

### 2. Metric in Prometheus

Open Prometheus at `http://localhost:9090`.

- Go to **Graph**
- Query: `probe_value`
- Click **Execute**

Expected: one result with value `42` and label `probe_id="test"`.

> Note: Prometheus converts `.` to `_` in metric names, so `probe.value` becomes `probe_value`.

---

## Concepts Introduced

| Concept | Where it appears |
|---|---|
| `Resource` | Created in `telemetry.py`; carries `service.name` to every signal |
| `TracerProvider` | Configured once; all `tracer.start_as_current_span()` calls use it |
| `MeterProvider` | Configured once; all `meter.create_gauge()` calls use it |
| `BatchSpanProcessor` | Buffers spans in memory and flushes them in batches |
| `PeriodicExportingMetricReader` | Pushes metric snapshots to the Collector on a timer |
| `Gauge` | A metric instrument that records the current value (no accumulation) |
| OTLP gRPC | The wire protocol used to send signals to the Collector |

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `grpc._channel._InactiveRpcError` | Collector not running or wrong port | Run `docker compose ps` and confirm collector is `Up` |
| Trace appears in Tempo but metric missing in Prometheus | Exited before metric export fired | Increase `time.sleep()` to 15 s |
| `probe_value` not found in Prometheus | Collector prometheus exporter not scraping yet | Wait one scrape interval (15 s) and retry |
| `ModuleNotFoundError` | Wrong working directory or uv not used | Run with `uv run simulator/probe.py` from the project root |
