from device import Device

device = Device(
    device_id="trimble-001",
    region="eu-west",
    lat=51.5074,  # starting position: London
    lon=-0.1278,
)

device.run()
