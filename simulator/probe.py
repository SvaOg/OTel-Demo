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
