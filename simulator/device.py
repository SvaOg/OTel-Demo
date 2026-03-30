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
        self.battery = 100.0
        self.cpu_load = random.uniform(10.0, 40.0)

        # device.id and device.region on the Resource = they appear on every signal
        self.tracer, self.meter = init_telemetry(
            service_name="trimble-device",
            extra_attributes={
                "device.id": device_id,
                "device.region": region,
            },
        )

        # Instruments created once and reused every tick
        self._battery_gauge = self.meter.create_gauge(
            "device.battery", unit="%", description="Battery level"
        )
        self._cpu_gauge = self.meter.create_gauge(
            "device.cpu_load", unit="%", description="CPU utilisation"
        )
        self._lat_gauge = self.meter.create_gauge(
            "device.latitude", description="GPS latitude"
        )
        self._lon_gauge = self.meter.create_gauge(
            "device.longitude", description="GPS longitude"
        )

    def _update_state(self):
        # Random walk: small nudge per tick keeps values realistic over time
        self.lat += random.uniform(-0.01, 0.01)
        self.lon += random.uniform(-0.01, 0.01)
        self.battery = max(0.0, self.battery - random.uniform(0.05, 0.2))
        self.cpu_load = max(0.0, min(100.0, self.cpu_load + random.uniform(-5.0, 5.0)))

    def _report(self):
        attrs = {"device.id": self.device_id, "device.region": self.region}

        # Span = one reporting cycle; span attributes carry the instantaneous readings
        with self.tracer.start_as_current_span("device.report") as span:
            span.set_attribute("device.id", self.device_id)
            span.set_attribute("device.battery", round(self.battery, 2))
            span.set_attribute("device.cpu_load", round(self.cpu_load, 2))
            span.set_attribute("device.latitude", round(self.lat, 6))
            span.set_attribute("device.longitude", round(self.lon, 6))

        # Gauges = current values; Prometheus scrapes these on its own schedule
        self._battery_gauge.set(round(self.battery, 2), attrs)
        self._cpu_gauge.set(round(self.cpu_load, 2), attrs)
        self._lat_gauge.set(round(self.lat, 6), attrs)
        self._lon_gauge.set(round(self.lon, 6), attrs)

    def run(self):
        print(f"device {self.device_id} started ({self.region})")
        while True:
            self._update_state()
            self._report()
            time.sleep(REPORT_INTERVAL)
