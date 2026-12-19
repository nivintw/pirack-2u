<!--
SPDX-FileCopyrightText: © 2026 Tyler Nivin
SPDX-License-Identifier: MIT
-->

# Pi Rack 2U Fan Controller

ESPHome firmware and hardware documentation for a wired-Ethernet, PoE-powered **Waveshare
ESP32-S3-ETH** controller managing cooling for a 2U Raspberry Pi rack.

## What it does

- **Dual-zone PWM fan control:** Drives 4 Noctua NF-A8 4-pin PWM fans (2 per rack half) at
  25 kHz, controlling the left and right halves independently.
- **Per-fan tachometer monitoring & stall alerts:** Reads all 4 fan tach wires using the
  ESP32-S3's 4 hardware pulse-counter (PCNT) units. Any fan reading `0 RPM` for 15 s while
  commanded to run raises both a per-fan stall alert and an aggregate fault alert in Home
  Assistant.
- **Shared 1-Wire exhaust probes:** Reads 2 DS18B20 probes (1 per half) on a single 1-Wire
  bus, pinned by each sensor's 64-bit hardware ROM address so left and right never silently
  swap.
- **Three-mode failsafe thermal control:** Runs on-device every 5 s with `reboot_timeout: 0s`,
  so a Home Assistant outage never reboots the controller or stalls the fans.

| Mode | When active | Fans follow | 20% at | 100% at |
| --- | --- | --- | --- | --- |
| **Normal** | Home Assistant connected & CPU temp updated within 2 min | Hottest Pi CPU (`max(node_thermal_zone_temp)` from Prometheus) | ≤ 50 °C | ≥ 70 °C |
| **Backup** | CPU temp stale (> 2 min) or Home Assistant unreachable | That half's DS18B20 exhaust probe | ≤ 30 °C | ≥ 40 °C |
| **Last Resort** | Neither CPU temp nor that half's probe is readable | None (failsafe) | 100% | 100% |

Fan speed never drops below **20%** (enforced in both firmware and Home Assistant config
entities). All curve thresholds and the staleness timeout are exposed as Home Assistant config
numbers backed by NVS flash so you can tune them live without reflashing.

## Documentation

- [Hardware & Wiring Guide](hardware.md) — Waveshare ESP32-S3-ETH pin map, Noctua 4-pin &
  DS18B20 wiring, and the pre-power-up PoE isolation multimeter check.
- [Bring-Up & Home Assistant](bringup.md) — Secrets setup, first USB flash, DS18B20 ROM
  address discovery, Prometheus sensor snippet, and exposed entities.
