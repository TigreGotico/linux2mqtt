import time
from unittest.mock import MagicMock

import pytest

from linux2mqtt import __main__ as app
from linux2mqtt import radio


def test_radio_scan_does_not_block_the_measurement_callback(monkeypatch):
    for name in ("RPI", "CPU", "GPU", "SYSTEM", "AUDIO", "MPRIS", "INA219"):
        monkeypatch.setattr(app.Config, f"USE_{name}", False)
    monkeypatch.setattr(app.Config, "USE_RADIO", True)
    monkeypatch.setattr(app.Config, "DATASET_FILE", "")
    monkeypatch.setattr(radio, "_wifi_available", lambda: True)
    monkeypatch.setattr(radio, "_bt_available", lambda: False)
    monkeypatch.setattr(radio, "_wifi_connected", dict)
    monkeypatch.setattr(radio, "_wifi_scan", lambda: time.sleep(1) or [])

    monitor = MagicMock(has_battery=False, energy_wh=0.0)
    elapsed = []

    def one_reading():
        on_reading = monitor.add_callback.call_args.args[0]
        start = time.monotonic()
        on_reading(MagicMock(power=5.0, source="estimate", measured=False))
        elapsed.append(time.monotonic() - start)
        raise SystemExit

    monitor.start.side_effect = one_reading
    monkeypatch.setattr(app, "PowerStatMonitor", lambda **kwargs: monitor)
    monkeypatch.setattr(app, "MQTTClient", MagicMock())
    monkeypatch.setattr(app.signal, "signal", lambda *args: None)

    with pytest.raises(SystemExit):
        app.main()
    assert elapsed[0] < 0.5
