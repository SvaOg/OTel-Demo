# Phase 4 — Multiple Devices

## Goal

Scale from one device to five concurrent devices, each running in its own thread and
representing a different world region. By the end of this phase you can see five distinct
`device.id` values in Tempo and five independent metric series in Prometheus — all from a
single process. `device.py` is unchanged; `telemetry.py` requires a small but important fix.

---

## Folder Structure

Additions after this phase:

```
OTel-Demo/
└── simulator/
    ├── telemetry.py     # updated — bypass global provider
    ├── device.py        # unchanged
    ├── run_device.py    # unchanged
    ├── fleet.py         # new — entry point; spawns 5 Device threads
    └── probe.py         # unchanged
```

---

## Key OTel Concept: Bypass the Global, Use the Provider Directly

The OTel SDK enforces a **one-time-set** rule on its globals: `trace.set_tracer_provider()`
and `metrics.set_meter_provider()` succeed exactly once per process. Every subsequent call
is silently rejected with a warning:

```
Overriding of current TracerProvider is not allowed
Overriding of current MeterProvider is not allowed
```

If `init_telemetry()` were to call `trace.get_tracer()` after a rejected
`set_tracer_provider()`, it would receive a tracer backed by device-001's provider —
not the one just created. Devices 002–005 would all report as `trimble-001`.

**The fix: never touch the global at all.** Get the tracer and meter directly from
the provider objects that were just constructed:

```python
# Wrong — uses global, only correct for device-001
trace.set_tracer_provider(tracer_provider)
return trace.get_tracer(service_name)   # returns device-001's provider for all others

# Correct — bypasses global entirely
return tracer_provider.get_tracer(service_name)  # always this device's own provider
```

Each `Device` holds its own `tracer_provider` and `meter_provider` instances in memory.
The global is never set, and each device's signals always carry its own Resource attributes.

---

## Implementation

### `simulator/fleet.py`

```python
import time
import threading
from device import Device

DEVICES = [
    {"device_id": "trimble-001", "region": "eu-west",      "lat": 51.5074,  "lon":  -0.1278},
    {"device_id": "trimble-002", "region": "us-east",      "lat": 40.7128,  "lon": -74.0060},
    {"device_id": "trimble-003", "region": "ap-southeast", "lat":  1.3521,  "lon": 103.8198},
    {"device_id": "trimble-004", "region": "us-west",      "lat": 34.0522,  "lon":-118.2437},
    {"device_id": "trimble-005", "region": "eu-central",   "lat": 52.5200,  "lon":  13.4050},
]

for config in DEVICES:
    device = Device(**config)
    # daemon=True: thread exits automatically when the main process exits (Ctrl+C)
    t = threading.Thread(target=device.run, daemon=True)
    t.start()

# Main thread keeps the process alive; Ctrl+C exits cleanly via daemon threads
try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    pass
```

`device.py` is **unchanged** from Phase 3. `telemetry.py` drops the `set_tracer_provider` /
`set_meter_provider` calls and returns tracers/meters directly from their provider instances.

---

## Running the Fleet

Make sure the Docker stack is running, then from the project root:

```bash
uv run simulator/fleet.py
```

Expected output (5 startup lines, then silence while it runs):

```
device trimble-001 started (eu-west)
device trimble-002 started (us-east)
device trimble-003 started (ap-southeast)
device trimble-004 started (us-west)
device trimble-005 started (eu-central)
```

Stop with `Ctrl+C`. Because all device threads are daemon threads, they exit cleanly
when the main thread exits — no zombie processes.

---

## Success Criteria

### 1. Traces in Tempo — 5 distinct device IDs

- Open Grafana → **Explore** → select **Tempo**
- Switch to the **Search** tab
- Set **Service Name** = `trimble-device`
- Click **Run query**

Expected: traces from all 5 devices appear. Click any trace and check the **Resource** section — you should see a `device.id` value specific to that device (`trimble-001` through `trimble-005`) and a matching `device.region`.

### 2. Metrics in Prometheus — 5 series

Open `http://localhost:9090` and run:

```
hw_battery_charge
```

Expected: 5 time series, one per `device_id` label value.

### 3. Graph mode — 5 distinct lines

Switch to **Graph** mode with the same query. Expected: 5 lines drifting gently downward, each starting at a slightly different level due to independent random walks.

---

## Concepts Introduced

| Concept | Where it appears |
|---|---|
| Multiple TracerProviders in one process | Each `Device.__init__` calls `init_telemetry()` |
| OTel global is one-time-set | `set_tracer_provider` / `set_meter_provider` are rejected after first call |
| Bypass the global | `tracer_provider.get_tracer()` instead of `trace.get_tracer()` — always the right provider |
| Daemon threads | `threading.Thread(daemon=True)` — auto-exit on Ctrl+C |
| Resource attribute separation | `device.id` / `device.region` cleanly partition signals in Tempo and Prometheus |
| Fleet-level entry point | `fleet.py` separates orchestration from device logic |

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Fewer than 5 startup lines | One device threw during `__init__` | Check terminal for a Python traceback |
| All traces show the same `device.id` | Tracers resolved via global, which is one-time-set | Confirm `telemetry.py` uses `tracer_provider.get_tracer()`, not `trace.get_tracer()` |
| Warnings: "Overriding of current TracerProvider is not allowed" | `set_tracer_provider` / `set_meter_provider` still present in `telemetry.py` | Remove those calls — get tracers/meters directly from provider instances |
| Only 1 metric series in Prometheus | Labels not differentiating devices | Confirm `attrs` dict with `device.id` is passed to every `.set()` call in `_report()` |
| Process exits immediately | Daemon threads finished before main loop | Confirm the `while True: time.sleep(1)` block is present in `fleet.py` |
| `ModuleNotFoundError: device` | Running from wrong directory | Run as `uv run simulator/fleet.py` from the project root |
