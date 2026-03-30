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
