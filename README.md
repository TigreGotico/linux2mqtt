# linux2mqtt

linux2mqtt publishes a Linux box's power and system telemetry to MQTT, with
Home Assistant auto-discovery, and is built for the homelab. Power readings
come from the [powerguess](https://github.com/TigreGotico/powerguess) library
(measured or estimated, with provenance). linux2mqtt adds the system sensors
and the MQTT/Home Assistant bridge.

## Run

```bash
pip install linux2mqtt
MQTT_HOST=192.168.1.10 MQTT_USER=… MQTT_PASSWORD=… python -m linux2mqtt
```

Or run it in Docker (see [`docker-compose.yml`](docker-compose.yml), which
includes the Raspberry Pi `vcgencmd` recipe):

```bash
docker run -d --name linux2mqtt --network host --restart unless-stopped \
  -e MQTT_HOST=127.0.0.1 -e MQTT_USER=… -e MQTT_PASSWORD=… \
  ghcr.io/tigregotico/linux2mqtt:latest
```

## Calibrate the power estimate

```bash
linux2mqtt-calibrate            # smart plug over MQTT
linux2mqtt-calibrate --battery  # laptop battery, fully automatic (CPU+GPU load)
```

## Docs

| Page | Contents |
| :--- | :--- |
| [docs/index.md](docs/index.md) | Documentation index |
| [docs/entities.md](docs/entities.md) | Every entity group |
| [docs/homeassistant.md](docs/homeassistant.md) | Entities, cards, energy dashboard |
| [docs/deployment.md](docs/deployment.md) | Docker recipes per host |
| [docs/configuration.md](docs/configuration.md) | All environment variables |

Power estimation, calibration, and the dataset/model live in
[powerguess](https://github.com/TigreGotico/powerguess).

## License

Apache-2.0
