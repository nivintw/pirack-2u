---
title: Bring-Up & Home Assistant
description: Local mise setup, secrets generation, first USB flash, DS18B20 ROM discovery, and Home Assistant integration.
---

## 1. Local environment & secrets

Requires [mise](https://mise.jdx.dev/). `mise.toml` pins the repo-level CLIs and defines all
project tasks (run `mise tasks` to list them), while [uv](https://docs.astral.sh/uv/) manages
Python and `.venv`.

```bash
mise trust && mise install
mise run setup   # runs `uv sync`, `bun install`, and `prek install`
cp esphome/secrets.yaml.example esphome/secrets.yaml
```

Generate a 32-byte Noise encryption key and paste it into `esphome/secrets.yaml` (gitignored):

```bash
openssl rand -base64 32
```

The single `api_encryption_key` secures both the Home Assistant native API and encrypted OTA
updates.

Validate the configuration before touching hardware:

```bash
mise run config
```

## 2. First flash & DS18B20 address discovery

1. Connect the Waveshare ESP32-S3-ETH over USB-C and flash:

   ```bash
   mise run flash
   ```

2. Watch the startup logs (`mise run logs`). The `one_wire` component logs every detected
   DS18B20 64-bit ROM address:

   ```text
   [one_wire.gpio]: Found devices:
   [one_wire.gpio]:   0x1234567890abcdef (DS18B20)
   [one_wire.gpio]:   0xfedcba0987654321 (DS18B20)
   ```

3. Paste both addresses into `left_probe_address` and `right_probe_address` under
   `substitutions:` in `esphome/pirack-2u.yaml`, then re-flash (subsequent flashes can run over
   Ethernet OTA).
4. Hold one probe between your fingers for ~15 s and watch which sensor climbs in Home
   Assistant (or logs). Swap the two addresses if Left and Right are reversed.

## 3. Home Assistant setup

### Add the ESPHome device

Home Assistant auto-discovers `pirack-2u-fans` over mDNS once Ethernet is up, or add it via
**Settings → Devices & Services → Add Integration → ESPHome** using the controller's IP and
the `api_encryption_key` from `esphome/secrets.yaml`.

### Publish cluster max CPU temperature from Prometheus

`esphome/pirack-2u.yaml` subscribes to `sensor.pi_cluster_max_cpu_temp` by default (override
`ha_cpu_temp_entity` in `substitutions:` if your entity has a different name). Example Home
Assistant Prometheus query sensor (`configuration.yaml`):

```yaml
sensor:
  - platform: prometheus_query
    prometheus_url: http://prometheus.local:9090
    scan_interval: 30
    queries:
      - name: "Pi Cluster Max CPU Temp"
        unique_id: pi_cluster_max_cpu_temp
        query: 'max(node_thermal_zone_temp)'
        unit_of_measurement: "°C"
        device_class: temperature
        state_class: measurement
```

:::note[Staleness timeout and steady temperatures]
The controller considers the CPU temperature fresh when a valid reading has arrived within
**CPU Temp Stale Timeout** (default `120 s`). Home Assistant only pushes updates over the
ESPHome API when the entity's value changes. Raw `node_thermal_zone_temp` readings
typically fluctuate by tenths of a degree across a cluster, keeping updates flowing. If
your sensor is heavily rounded and stays flat for over 2 minutes, either raise **CPU Temp
Stale Timeout** in Home Assistant or add small jitter/raw precision to the Prometheus
query.
:::

### Exposed Home Assistant entities

| Category | Entities |
| --- | --- |
| **Fan RPM** | `Left Fan 1 RPM`, `Left Fan 2 RPM`, `Right Fan 1 RPM`, `Right Fan 2 RPM` |
| **Fan Speed** | `Left Fans Speed` (%), `Right Fans Speed` (%) |
| **Temperatures** | `Cluster Max CPU Temperature`, `Left Exhaust Temperature`, `Right Exhaust Temperature` |
| **Control Mode** | `Left Zone Control Mode`, `Right Zone Control Mode` (`Normal`, `Backup`, `Last Resort`) |
| **Alerts** | `Left Fan 1/2 Stall Alert`, `Right Fan 1/2 Stall Alert`, `Any Fan Stall Alert`, `Left/Right Exhaust Probe Fault`, `Thermal Failsafe Active` |
| **Tunable Curves** | `Normal Curve Min/Max Temp`, `Backup Curve Min/Max Temp`, `Minimum Fan Speed` (≥ 20%), `CPU Temp Stale Timeout` |
| **Diagnostics** | `IP Address`, `Uptime`, `Controller Status`, `Restart Controller` |

All tunable curve numbers use `restore_value: true`, so adjustments made in Home Assistant
survive controller reboots without recompiling.
