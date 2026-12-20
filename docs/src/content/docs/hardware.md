---
title: Hardware & Wiring
description: Waveshare ESP32-S3-ETH pin map, Noctua 4-pin & DS18B20 wiring, and the pre-power-up PoE isolation multimeter check.
---

## Components

- **Controller:** Waveshare ESP32-S3-ETH with PoE module, seated on a screw-terminal breakout
  board.
- **Fans:** 4 × Noctua NF-A8 4-pin PWM fans (2 on the left half, 2 on the right half),
  powered by a separate PoE splitter.
- **Temperature probes:** 2 × DS18B20 waterproof 1-Wire sensors (1 exhaust probe per rack
  half) with one shared **4.7 kΩ pull-up resistor** between the data line and **3.3 V**.

## Pre-power-up PoE isolation check

:::danger[Verify PoE DC ground isolation before tying grounds together]
The Noctua PWM and tachometer signals need a **common DC ground reference** between the
fan power supply and the ESP32-S3-ETH. Before connecting the fan GND to the ESP32 GND,
confirm with a multimeter that at least one (ideally both) of the PoE power supplies is
**galvanically isolated**. Tying DC grounds across two non-isolated PoE supplies can short
the PoE bus and damage the switch port or controller.
:::

1. Power both the **Waveshare PoE module** and the **fan PoE splitter** from the PoE switch
   with **no signal or ground wires** connecting the two circuits yet.
2. Measure **DC voltage** between the ESP32 board `GND` and the fan splitter `GND` (start on
   the 200 V DC range, then step down).
3. Repeat on **AC voltage**.
4. Power both down, unplug both Ethernet cables, and check **resistance/continuity** between
   the Ethernet jack PoE pairs and the DC outputs if your splitter datasheet doesn't already
   specify IEEE 802.3af/at 1500 Vrms isolation.
5. **Pass condition:** Isolated supplies show ~0 V floating (tiny phantom reading that drops
   toward 0 V with a 10 kΩ bleed resistor) and open-circuit resistance from Ethernet pairs to
   DC rails. Only then tie fan `GND` to ESP32 `GND`.

## Waveshare ESP32-S3-ETH pin map

All pin numbers below are defined under `substitutions:` at the top of
`esphome/pirack-2u.yaml` and verified by `tests/test_esphome_config.py`.

### Assigned GPIOs

| Signal | GPIO | Direction | Notes |
| --- | --- | --- | --- |
| Left half PWM | `GPIO16` | Output (25 kHz LEDC) | Wire to PWM pin of Left Fan 1 & Left Fan 2 |
| Right half PWM | `GPIO17` | Output (25 kHz LEDC) | Wire to PWM pin of Right Fan 1 & Right Fan 2 |
| DS18B20 1-Wire bus | `GPIO18` | Bidirectional | Shared data wire for all probes; **4.7 kΩ pull-up to 3.3 V** |
| Left Fan 1 tach | `GPIO39` | Input (PCNT 0) | Open-collector; internal 3.3 V pull-up enabled |
| Left Fan 2 tach | `GPIO40` | Input (PCNT 1) | Open-collector; internal 3.3 V pull-up enabled |
| Right Fan 1 tach | `GPIO41` | Input (PCNT 2) | Open-collector; internal 3.3 V pull-up enabled |
| Right Fan 2 tach | `GPIO42` | Input (PCNT 3) | Open-collector; internal 3.3 V pull-up enabled |

### Reserved board GPIOs (do not use for fan/sensor wiring)

| Peripheral | GPIOs | Why reserved |
| --- | --- | --- |
| W5500 Ethernet SPI | `GPIO9` (RST), `GPIO10` (INT), `GPIO11` (MOSI), `GPIO12` (MISO), `GPIO13` (SCLK), `GPIO14` (CS) | Hardwired onboard Ethernet chip |
| TF / microSD card slot | `GPIO4`–`GPIO7` | Hardwired onboard card slot |
| Native USB D− / D+ | `GPIO19`, `GPIO20` | USB flashing and serial logs |
| Onboard WS2812 LED | `GPIO21` | Hardwired onboard RGB LED |
| Octal PSRAM (internal) | `GPIO33`–`GPIO37` | ESP32-S3R8 internal memory bus |
| UART0 console | `GPIO43`, `GPIO44` | Serial console TX/RX |
| Strapping pins | `GPIO0`, `GPIO3`, `GPIO45`, `GPIO46` | Boot/strap configuration |

## Noctua NF-A8 4-pin wiring notes

Noctua standard 4-pin wire colors:

| Wire | Noctua color | Connect to |
| --- | --- | --- |
| Ground | Black | Fan PoE splitter `GND` + ESP32 `GND` (after PoE isolation check) |
| +12 V (or +5 V for 5 V NF-A8 variant) | Yellow | Fan PoE splitter `+V` **only** — never to ESP32 |
| Tachometer (2 pulses/rev) | Green | Dedicated ESP32 tach GPIO (`GPIO39`–`GPIO42`) |
| PWM input (25 kHz) | Blue | Zone PWM GPIO (`GPIO16` left, `GPIO17` right) |

:::caution[ESP32-S3 GPIOs are 3.3 V only]
The Noctua tachometer pin is an open-collector output that pulls to GND twice per
revolution. Firmware enables the ESP32-S3's internal 3.3 V pull-up. If you add external
pull-up resistors for noise immunity on longer wire runs, pull up strictly to **3.3 V**
(e.g., 10 kΩ to `3V3`), **never** to 5 V or 12 V.
:::

## DS18B20 1-Wire wiring & expanding to 4 probes

- Connect all DS18B20 probes in parallel: `VCC` → `3V3`, `GND` → `GND`, `DATA` → `GPIO18`.
- Place a single **4.7 kΩ resistor** between `GPIO18` (`DATA`) and `3V3`.
- **Expanding later (e.g., PoE switch + power brick probes):** Because 1-Wire is a shared bus,
  adding 2 more probes requires **zero extra GPIOs** — splice them onto `3V3`/`GND`/`GPIO18`,
  read their new ROM addresses from the boot log, and add two `dallas_temp` sensor blocks in
  `esphome/pirack-2u.yaml`.
