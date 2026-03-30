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
