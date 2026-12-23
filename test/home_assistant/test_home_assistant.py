"""The ``linux2mqtt`` program, an MQTT broker and Home Assistant. Only the battery is fake."""
import json
import os
import signal
import subprocess
import sys
import time
import urllib.request
import uuid

import pytest

if not os.environ.get("TESTBED_HA"):
    pytest.skip("set TESTBED_HA to run the tests against a Home Assistant testbed", allow_module_level=True)

HA = os.environ["TESTBED_HA"]
CONTROL = os.environ.get("TESTBED_CONTROL", "http://127.0.0.1:8099")
MQTT_PORT = os.environ.get("TESTBED_MQTT_PORT", "1883")

# the program, with a battery that is the content of a JSON file
PROGRAM = """
import json, sys
from powerguess import guess
guess.get_battery_info = lambda: [json.load(open(sys.argv[1]))]
from linux2mqtt.__main__ import main
main()
"""
BATTERY = {"capacity": 73, "voltage": 11.4, "current": 1.5, "power": 17.1, "charge": 3.2, "status": "Discharging"}


def http(url, token=None, body=None):
    headers = {"Content-Type": "application/json"} | ({"Authorization": f"Bearer {token}"} if token else {})
    data = None if body is None else json.dumps(body).encode()
    with urllib.request.urlopen(urllib.request.Request(url, data, headers), timeout=10) as reply:
        return reply.read().decode()


def eventually(read, expected, seconds=30):
    end = time.monotonic() + seconds
    while (value := read()) != expected and time.monotonic() < end:
        time.sleep(0.2)
    assert value == expected


class Bridge:
    def __init__(self, path):
        self.path = path
        self.name = f"e2e{uuid.uuid4().hex[:8]}"
        self.token = json.loads(http(CONTROL + "/token"))["token"]
        self.process = None
        self.set_battery()

    def set_battery(self, **changes):
        new = self.path / "battery.new"
        new.write_text(json.dumps(BATTERY | changes))
        new.replace(self.path / "battery.json")

    def start(self):
        env = os.environ | {
            "HOME": str(self.path),
            "MQTT_HOST": "127.0.0.1", "MQTT_PORT": MQTT_PORT, "MQTT_CLIENT_ID": self.name,
            "MQTT_TOPIC_PREFIX": self.name, "DEVICE_NAME": self.name, "DEVICE_ID": self.name,
            "MEASURE_INTERVAL": "1", "PUBLISH_INTERVAL": "1", "AUTO_CALIBRATE": "false",
            "POWERGUESS_MODEL": "e2e model", "USE_POWERSTAT": "false", "USE_INA219": "false",
            "USE_CPU": "false", "USE_GPU": "false", "USE_RPI": "false", "USE_AUDIO": "false",
            "USE_MPRIS": "false", "USE_RADIO": "false"}
        with open(self.path / "program.log", "w") as log:
            self.process = subprocess.Popen([sys.executable, "-c", PROGRAM, str(self.path / "battery.json")],
                                            env=env, stdout=log, stderr=log)

    def stop(self, how=signal.SIGTERM):
        self.process.send_signal(how)
        try:
            self.process.wait(20)
        finally:
            self.process.kill()

    def entity(self, label):
        # Home Assistant can put the device name in front of an entity name that starts with it
        names = (f"{self.name} {label}", f"{self.name} {self.name} {label}")
        for state in json.loads(http(f"{HA}/api/states", self.token)):
            if state["attributes"].get("friendly_name") in names:
                return state
        return {"entity_id": "", "state": None, "attributes": {}}

    def state(self, label):
        return self.entity(label)["state"]

    def device(self, label, attribute):
        template = f"{{{{ device_attr('{self.entity(label)['entity_id']}', '{attribute}') }}}}"
        return http(f"{HA}/api/template", self.token, {"template": template})


@pytest.fixture
def bridge(tmp_path):
    bridge = Bridge(tmp_path)
    yield bridge
    if bridge.process:
        bridge.stop()


def host_readings():
    """Facts about this computer, read without the program."""
    with open("/proc/meminfo") as meminfo:
        memory_kb = int(meminfo.readline().split()[1])
    return {"RAM Total": str(round(memory_kb / 1024)),
            "CPU Cores": str(os.sysconf("SC_NPROCESSORS_ONLN")),
            "Operating System": f"{os.uname().sysname} {os.uname().release}",
            "Architecture": os.uname().machine}


@pytest.mark.parametrize("label, state, unit, device_class", [
    ("Power", "17.1", "W", "power"),
    ("Voltage", "11.4", "V", "voltage"),
    ("Current", "1.5", "A", "current"),
    ("Source", "battery", None, None),
    ("Model", "e2e model", None, None),
    ("Battery Level", "73", "%", "battery"),
    ("Battery Power", "17.1", "W", "power"),
    ("Battery Status", "Discharging", None, None),
    ("Charging", "off", None, "battery_charging"),
])
def test_a_reading(bridge, label, state, unit, device_class):
    bridge.start()
    eventually(lambda: bridge.state(label), state)
    attributes = bridge.entity(label)["attributes"]
    assert attributes.get("unit_of_measurement") == unit
    assert attributes.get("device_class") == device_class
    assert bridge.device(label, "name") == bridge.name
    assert bridge.device(label, "manufacturer") == "TigreGotico"
    assert bridge.device(label, "model") == "linux2mqtt"


def test_the_host_readings(bridge):
    bridge.start()
    for label, state in host_readings().items():
        eventually(lambda: bridge.state(label), state)


def test_a_battery_that_starts_to_charge(bridge):
    bridge.start()
    eventually(lambda: bridge.state("Charging"), "off")
    bridge.set_battery(capacity=41, status="Charging")
    eventually(lambda: bridge.state("Charging"), "on")
    eventually(lambda: bridge.state("Battery Level"), "41")
    eventually(lambda: bridge.state("Source"), "estimate")


@pytest.mark.parametrize("how", [signal.SIGTERM, signal.SIGKILL])
def test_the_entities_are_unavailable_after_the_program_stops(bridge, how):
    bridge.start()
    eventually(lambda: bridge.state("Battery Level"), "73")
    bridge.stop(how)
    for label in ("Power", "Battery Level", "Charging"):
        eventually(lambda: bridge.state(label), "unavailable")
