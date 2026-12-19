# SPDX-FileCopyrightText: © 2026 Tyler Nivin
# SPDX-License-Identifier: MIT

"""Validation tests for the ESPHome configuration and hardware pin safety invariants."""

from __future__ import annotations

import shutil
import subprocess
import sys
from typing import TYPE_CHECKING, Any

import pytest
import yaml
from conftest import REPO

if TYPE_CHECKING:
    from pathlib import Path

ESPHOME_DIR = REPO / "esphome"
CONFIG_PATH = ESPHOME_DIR / "pirack-2u.yaml"
SECRETS_EXAMPLE_PATH = ESPHOME_DIR / "secrets.yaml.example"

# Reserved / unsafe GPIOs on the Waveshare ESP32-S3-ETH board.
W5500_PINS = {"GPIO9", "GPIO10", "GPIO11", "GPIO12", "GPIO13", "GPIO14"}
TF_CARD_PINS = {"GPIO4", "GPIO5", "GPIO6", "GPIO7"}
USB_PINS = {"GPIO19", "GPIO20"}
ONBOARD_LED_PINS = {"GPIO21"}
PSRAM_PINS = {"GPIO33", "GPIO34", "GPIO35", "GPIO36", "GPIO37"}
UART0_PINS = {"GPIO43", "GPIO44"}
STRAPPING_PINS = {"GPIO0", "GPIO3", "GPIO45", "GPIO46"}

RESERVED_FOR_PERIPHERALS = (
    W5500_PINS
    | TF_CARD_PINS
    | USB_PINS
    | ONBOARD_LED_PINS
    | PSRAM_PINS
    | UART0_PINS
    | STRAPPING_PINS
)

USER_PIN_SUBSTITUTION_KEYS = (
    "left_pwm_pin",
    "right_pwm_pin",
    "one_wire_pin",
    "left_fan_1_tach_pin",
    "left_fan_2_tach_pin",
    "right_fan_1_tach_pin",
    "right_fan_2_tach_pin",
)

ETH_PIN_SUBSTITUTION_KEYS = (
    "eth_clk_pin",
    "eth_miso_pin",
    "eth_mosi_pin",
    "eth_cs_pin",
    "eth_interrupt_pin",
    "eth_reset_pin",
)

MIN_SAFE_FAN_SPEED_PCT = 20.0
NOCTUA_PWM_FREQUENCY = "25000 Hz"
EXPECTED_PWM_ZONES = 2


class _ESPHomeLoader(yaml.SafeLoader):
    """YAML loader that accepts ESPHome custom tags such as !secret."""


def _secret_constructor(loader: yaml.SafeLoader, node: yaml.ScalarNode) -> str:
    return f"!secret:{loader.construct_scalar(node)}"


_ESPHomeLoader.add_constructor("!secret", _secret_constructor)


def _load_raw_config() -> dict[str, Any]:
    """Load the raw ESPHome YAML configuration file."""
    with CONFIG_PATH.open(encoding="utf-8") as handle:
        data: Any = yaml.load(handle, Loader=_ESPHomeLoader)  # noqa: S506
    assert isinstance(data, dict)
    return data


def test_esphome_config_validates_without_warnings(tmp_path: Path) -> None:
    """Running `esphome config` succeeds cleanly with zero warnings."""
    staged_dir = tmp_path / "esphome"
    shutil.copytree(ESPHOME_DIR, staged_dir)
    shutil.copyfile(staged_dir / "secrets.yaml.example", staged_dir / "secrets.yaml")

    result = subprocess.run(  # noqa: S603
        [sys.executable, "-m", "esphome", "config", str(staged_dir / "pirack-2u.yaml")],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, f"esphome config failed:\n{result.stdout}\n{result.stderr}"
    assert "Configuration is valid!" in result.stderr
    assert "WARNING" not in result.stderr, f"Unexpected ESPHome warning:\n{result.stderr}"


def test_pin_assignments_are_unique_and_conflict_free() -> None:
    """All GPIO pins are unique and user I/O avoids onboard peripherals and strapping pins."""
    config = _load_raw_config()
    subs = config["substitutions"]

    eth_pins = {subs[key] for key in ETH_PIN_SUBSTITUTION_KEYS}
    assert eth_pins == W5500_PINS, "W5500 SPI pins must match Waveshare ESP32-S3-ETH hardware"

    user_pins = [subs[key] for key in USER_PIN_SUBSTITUTION_KEYS]
    assert len(user_pins) == len(set(user_pins)), f"Duplicate user GPIO pin in {user_pins}"

    conflicts = set(user_pins) & RESERVED_FOR_PERIPHERALS
    assert not conflicts, f"User GPIO pins conflict with reserved pins: {sorted(conflicts)}"


def test_safety_and_hardware_invariants() -> None:
    """Verify Noctua 25 kHz PWM, HA disconnect resilience, OTA encryption, and 20% speed floor."""
    config = _load_raw_config()

    # 25 kHz PWM per Noctua NF-A8 / Intel 4-pin specification.
    outputs = config["output"]
    ledc_outputs = [item for item in outputs if item.get("platform") == "ledc"]
    assert len(ledc_outputs) == EXPECTED_PWM_ZONES
    for output in ledc_outputs:
        assert output["frequency"] == NOCTUA_PWM_FREQUENCY

    # Never reboot when Home Assistant is unreachable (stay in Backup mode).
    assert config["api"]["reboot_timeout"] == "0s"

    # OTA must enable Noise encryption.
    ota_entries = config["ota"]
    assert any(
        entry.get("platform") == "esphome" and "encryption" in entry for entry in ota_entries
    )

    # Minimum fan speed config entity must enforce >= 20% floor.
    numbers = {item["id"]: item for item in config["number"]}
    min_speed = numbers["cfg_min_fan_speed"]
    assert float(min_speed["min_value"]) >= MIN_SAFE_FAN_SPEED_PCT
    assert float(min_speed["initial_value"]) >= MIN_SAFE_FAN_SPEED_PCT


@pytest.mark.parametrize("secret_key", ["api_encryption_key"])
def test_secrets_example_defines_required_keys(secret_key: str) -> None:
    """Every required !secret key is documented in secrets.yaml.example."""
    with SECRETS_EXAMPLE_PATH.open(encoding="utf-8") as handle:
        secrets: Any = yaml.safe_load(handle)
    assert isinstance(secrets, dict)
    assert secret_key in secrets
    assert secrets[secret_key]
