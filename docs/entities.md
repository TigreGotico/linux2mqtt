# Entities

<!-- agent-hint: the entity list of linux2mqtt, by group. -->

Under one Home Assistant device, linux2mqtt publishes these entities:

- **Power**: total device watts (measured from INA219, Pi 5 PMIC, or
  battery, or estimated), plus current and voltage. Source, error margin, and
  the idle/peak envelope are diagnostic entities. Energy and cost are not
  exposed.
- **CPU**: utilization, frequency, temperature, and package power (RAPL).
- **GPU** (NVIDIA): utilization, temperature, VRAM, and validated power.
- **Raspberry Pi**: throttling, overheating, overclocking, and undervoltage
  binary sensors.
- **System**: memory/swap, disk usage and free space (per mount), uptime,
  load average, network and disk-IO throughput, fan speed, CPU cores, OS
  info, and a configurable process/service watch (`WATCH_PROCESSES`). See
  [system.md](system.md).
- **Audio & media**: PipeWire/PulseAudio/ALSA status, volume/mic control
  (number/switch), and MPRIS now-playing and transport buttons. See
  [audio.md](audio.md).
- **WiFi & Bluetooth**: connected signal, periodic AP/BT scans (a
  geolocation fingerprint), and BT presence sensors (`WATCH_BT_MACS`). See
  [radio.md](radio.md).

A ready Lovelace dashboard is in
[`dashboards/linux2mqtt.yaml`](../dashboards/linux2mqtt.yaml).
