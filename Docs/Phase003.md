# Phase 3 — One Device

## Goal

Build a `Device` class that continuously simulates one IoT device: GPS position, battery level, and CPU load drift over time via a random walk. On each tick the device emits a span and updates four gauge metrics. By the end of this phase you can watch a single device's telemetry flow live in Tempo and Prometheus.

---

## Folder Structure

Additions after this phase:

```
OTel-Demo/
└── simulator/
    ├── telemetry.py     # updated — accepts extra Resource attributes
    ├── device.py        # new — Device class
    ├── run_device.py    # new — starts a single device
    └── probe.py         # unchanged
```

---

## Key OTel Concept: Resource vs Span Attributes

Before looking at the code, understand this distinction — it matters throughout the project:

| | Resource attribute | Span / Metric attribute |
|---|---|---|
| **What it describes** | The entity sending the signal (the device) | One event or measurement |
| **When it is set** | Once, at TracerProvider creation | Each time a span/metric is recorded |
| **Example** | `device.id = trimble-001` | `device.battery = 87.3` |
| **Visible in Tempo** | "Resource" section of a trace | Span attributes panel |
| **Visible in Prometheus** | Label on every metric series | Label on individual readings |

`device.id` and `device.region` go on the **Resource** because they identify the device, not the reading.

---

## Implementation

### 1. Update `simulator/telemetry.py`

Add an `extra_attributes` parameter so callers can inject Resource attributes (device ID, region) at bootstrap time.

```python
from opentelemetry import trace, metrics
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter


def init_telemetry(service_name, extra_attributes=None):
    attrs = {"service.name": service_name}
    if extra_attributes:
        attrs.update(extra_attributes)

    # Resource = who is sending; all attributes here appear on every signal
    resource = Resource.create(attrs)

    # TracerProvider = factory for tracers; configured once per process
    tracer_provider = TracerProvider(resource=resource)
    tracer_provider.add_span_processor(
        BatchSpanProcessor(
            OTLPSpanExporter(endpoint="localhost:4317", insecure=True)
        )
    )
    trace.set_tracer_provider(tracer_provider)

    # MeterProvider = factory for meters; configured once per process
    meter_provider = MeterProvider(
        resource=resource,
        metric_readers=[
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

### 2. `simulator/device.py`

```python
import time
import random
from telemetry import init_telemetry

REPORT_INTERVAL = 5  # seconds between ticks


class Device:
    def __init__(self, device_id, region, lat, lon):
        self.device_id = device_id
        self.region = region

        # Simulation state — initial sensor readings
        self.lat = lat
        self.lon = lon
        self.battery = 1.0                          # hw.battery.charge is a ratio: 1.0 = 100%
        self.cpu_load = random.uniform(0.10, 0.40)  # hw.cpu.utilization is a ratio: 0.0–1.0

        # device.id and device.region on the Resource = they appear on every signal
        self.tracer, self.meter = init_telemetry(
            service_name="trimble-device",
            extra_attributes={
                "device.id": device_id,
                "device.region": region,  # custom attribute; no OTel standard exists for device region
            },
        )

        # Instruments created once and reused every tick
        self._battery_gauge = self.meter.create_gauge(
            "hw.battery.charge", unit="1", description="Remaining battery charge as a fraction (0–1)"
        )
        self._cpu_gauge = self.meter.create_gauge(
            "hw.cpu.utilization", unit="1", description="CPU utilisation as a fraction (0–1)"
        )
        self._lat_gauge = self.meter.create_gauge(
            "geo.location.lat", description="GPS latitude (WGS84)"
        )
        self._lon_gauge = self.meter.create_gauge(
            "geo.location.lon", description="GPS longitude (WGS84)"
        )

    def _update_state(self):
        # Random walk: small nudge per tick keeps values realistic over time
        self.lat += random.uniform(-0.01, 0.01)
        self.lon += random.uniform(-0.01, 0.01)
        self.battery = max(0.0, self.battery - random.uniform(0.0005, 0.002))
        self.cpu_load = max(0.0, min(1.0, self.cpu_load + random.uniform(-0.05, 0.05)))

    def _report(self):
        attrs = {"device.id": self.device_id, "device.region": self.region}

        # Span = one reporting cycle; span attributes carry the instantaneous readings
        with self.tracer.start_as_current_span("device.report") as span:
            span.set_attribute("device.id", self.device_id)
            span.set_attribute("hw.battery.charge", round(self.battery, 4))
            span.set_attribute("hw.cpu.utilization", round(self.cpu_load, 4))
            span.set_attribute("geo.location.lat", round(self.lat, 6))
            span.set_attribute("geo.location.lon", round(self.lon, 6))

        # Gauges = current values; Prometheus scrapes these on its own schedule
        self._battery_gauge.set(round(self.battery, 4), attrs)
        self._cpu_gauge.set(round(self.cpu_load, 4), attrs)
        self._lat_gauge.set(round(self.lat, 6), attrs)
        self._lon_gauge.set(round(self.lon, 6), attrs)

    def run(self):
        print(f"device {self.device_id} started ({self.region})")
        while True:
            self._update_state()
            self._report()
            time.sleep(REPORT_INTERVAL)
```

---

### 3. `simulator/run_device.py`

```python
from device import Device

device = Device(
    device_id="trimble-001",
    region="eu-west",
    lat=51.5074,    # starting position: London
    lon=-0.1278,
)

device.run()
```

---

## Running the Device

Make sure the Docker stack is running, then from the project root:

```bash
uv run simulator/run_device.py
```

Expected output (one line, then silence while it runs):

```
device trimble-001 started (eu-west)
```

Let it run for at least 30 seconds before checking the backends. Stop it with `Ctrl+C`.

---

## Success Criteria

### 1. Spans in Tempo

- Open Grafana → **Explore** → select **Tempo**
- Switch to the **Search** tab
- Set **Service Name** = `trimble-device`
- Click **Run query**

Expected: multiple traces appear, one per tick (~every 5 s). Click any trace — you should see a single span named `device.report` with attributes `hw.battery.charge`, `hw.cpu.utilization`, `geo.location.lat`, `geo.location.lon`.

Also check the **Resource** section of the trace — `device.id` and `device.region` should appear there, not under span attributes. This confirms they were set on the Resource.

### 2. Metrics in Prometheus

Open `http://localhost:9090` and run each query:

```
hw_battery_charge{device_id="trimble-001"}
hw_cpu_utilization{device_id="trimble-001"}
geo_location_lat{device_id="trimble-001"}
geo_location_lon{device_id="trimble-001"}
```

Expected: each query returns one time series. Battery and CPU values are between 0 and 1 (ratios). Lat/lon are decimal degrees.

> Note: Prometheus converts `.` to `_` in metric names and label keys.

### 3. Values are drifting

Switch the Prometheus query view to **Graph** mode and run `hw_battery_charge{device_id="trimble-001"}` over the last 5 minutes. The line should slope gently downward — battery draining over time.

---

## Concepts Introduced

| Concept | Where it appears |
|---|---|
| Resource attributes for identity | `device.id`, `device.region` in `init_telemetry()` |
| Span attributes for readings | `hw.battery.charge`, `geo.location.lat` etc. set inside `device.report` span |
| Instrument reuse | Gauges created in `__init__`, not inside `_report()` |
| Random walk simulation | `_update_state()` — bounded drift per tick |
| Separation of concerns | `_update_state()` mutates state; `_report()` only reads and emits |

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `device.id` appears under span attributes, not Resource | `init_telemetry` called without `extra_attributes` | Pass `device.id` and `device.region` in `extra_attributes` |
| Metrics missing `device_id` label | Attributes not passed to gauge `.set()` | Confirm `attrs` dict is passed as second arg to every `.set()` call |
| Battery stuck at 1.0 | `_update_state()` not called before `_report()` | Check call order in `run()` |
| No new traces after first one | Loop broken by exception | Check terminal for a Python traceback |
