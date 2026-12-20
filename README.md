<!--
SPDX-FileCopyrightText: © 2026 Tyler Nivin
SPDX-License-Identifier: MIT
-->

# Pi Rack 2U

ESPHome firmware and hardware documentation for a wired-Ethernet, PoE-powered **Waveshare
ESP32-S3-ETH** fan controller for a 2U Raspberry Pi rack.

- **4 × Noctua NF-A8 4-pin PWM fans** (2 per half), driven at 25 kHz with independent left/right
  control and per-fan hardware PCNT tachometer monitoring + 0 RPM stall alerts.
- **2 × DS18B20 1-Wire exhaust probes** (1 per half, pinned by 64-bit ROM address; expandable on
  the same bus).
- **3-mode failsafe control loop:** Normal (HA Prometheus `max(node_thermal_zone_temp)`, 20% at
  ≤ 50 °C → 100% at ≥ 70 °C) → Backup (per-half exhaust probe, 20% at ≤ 30 °C → 100% at ≥ 40 °C
  when HA is offline or stale > 2 min) → Last Resort (100% if no readable temp). Speed never
  drops below 20%.

## Repository layout

- `mise.toml` — Pinned repo-level CLIs (`bun`, `uv`, `prek`, `hawkeye`, `osv-scanner`, `taplo`) and
  project tasks (`mise tasks`).
- `esphome/pirack-2u.yaml` — ESPHome device configuration (Waveshare ESP32-S3-ETH, W5500, ESP-IDF).
- `esphome/includes/fan_control.h` — Pure C++ 3-mode thermal control & stall-detection logic.
- `esphome/secrets.yaml.example` — Template for local `esphome/secrets.yaml` (gitignored).
- `tests/` — `esphome config` validation, GPIO conflict checks, and host-compiled C++ unit tests
  for `fan_control.h`.
- `docs/` — Astro Starlight site (built with Bun) covering
  [hardware/wiring](docs/src/content/docs/hardware.md) (including the pre-power-up PoE isolation
  check) and [bring-up/Home Assistant](docs/src/content/docs/bringup.md).

## Getting started

Requires [mise](https://mise.jdx.dev/). `mise.toml` is the single source of truth (locally and
in CI) for repo-level CLIs (`bun`, `uv`, `prek`, `hawkeye`, `osv-scanner`, `taplo`) and project
tasks, while [uv](https://docs.astral.sh/uv/) manages Python (`.python-version`) and `.venv`. Setting
`python.uv_venv_auto = "source"` in `~/.config/mise/config.toml` makes `mise` auto-activate
`.venv` on `cd`.

```bash
mise trust && mise install
mise run setup                                        # uv sync + bun install + prek install
cp esphome/secrets.yaml.example esphome/secrets.yaml  # then set a real key (openssl rand -base64 32)
mise run config                                       # validate firmware config
mise run flash                                        # build & flash (USB first, then Ethernet OTA)
mise run docs:dev                                     # preview the Starlight docs site locally
mise run check                                        # run pytest + full prek quality gate
```

## Quality gate

This project carries the shared `copier-everything` quality baseline: prek hooks (git hygiene,
gitleaks, typos, rumdl, yamllint, SPDX/REUSE headers, ruff, ty) run via `mise` identically
locally and in CI. Conventional Commits are enforced at commit-msg time (`.cz.toml`); releases
on `main` are managed by release-please.

```bash
mise run gate    # run every prek hook on demand (same task CI runs)
mise run check   # run pytest + full prek quality gate
```

## License

[MIT](LICENSE) — and [REUSE](https://reuse.software)-compliant.
