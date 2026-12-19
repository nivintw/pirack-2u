# SPDX-FileCopyrightText: © 2026 Tyler Nivin
# SPDX-License-Identifier: MIT

"""Host-compiled unit tests for the C++ 3-mode fan control logic in fan_control.h."""

from __future__ import annotations

import shutil
import subprocess
from typing import TYPE_CHECKING

from conftest import REPO

if TYPE_CHECKING:
    from pathlib import Path

INCLUDE_DIR = REPO / "esphome" / "includes"

CPP_TEST_HARNESS = r"""
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <string>

#include "fan_control.h"

namespace {

int failures = 0;

void expect_true(bool cond, const char *msg) {
  if (!cond) {
    std::cerr << "FAIL: " << msg << "\n";
    ++failures;
  }
}

void expect_near(float actual, float expected, float eps, const char *msg) {
  if (!std::isfinite(actual) || std::fabs(actual - expected) > eps) {
    std::cerr << "FAIL: " << msg << " (got " << actual << ", expected " << expected << ")\n";
    ++failures;
  }
}

}  // namespace

int main() {
  using pirack::ControlMode;
  using pirack::CurveConfig;
  using pirack::compute_zone_control;
  using pirack::interpolate_curve;
  using pirack::is_fan_stalled;
  using pirack::mode_name;

  const float nan = std::numeric_limits<float>::quiet_NaN();
  const float inf = std::numeric_limits<float>::infinity();

  const CurveConfig cfg{
      50.0f,    // normal_min_temp_c
      70.0f,    // normal_max_temp_c
      30.0f,    // backup_min_temp_c
      40.0f,    // backup_max_temp_c
      20.0f,    // min_speed_pct
      120000U,  // cpu_temp_stale_timeout_ms (2 min)
  };

  // --- Normal mode curve ---
  {
    auto r = compute_zone_control(true, true, 40.0f, 10000U, 5000U, 35.0f, cfg);
    expect_true(r.mode == ControlMode::NORMAL, "Normal mode active below 50 C");
    expect_near(r.speed_pct, 20.0f, 0.01f, "Normal mode <=50 C clamps to 20%");

    r = compute_zone_control(true, true, 50.0f, 10000U, 5000U, 35.0f, cfg);
    expect_near(r.speed_pct, 20.0f, 0.01f, "Normal mode at 50 C is 20%");

    r = compute_zone_control(true, true, 60.0f, 10000U, 5000U, 35.0f, cfg);
    expect_near(r.speed_pct, 60.0f, 0.01f, "Normal mode midpoint 60 C is 60%");

    r = compute_zone_control(true, true, 70.0f, 10000U, 5000U, 35.0f, cfg);
    expect_near(r.speed_pct, 100.0f, 0.01f, "Normal mode at 70 C is 100%");

    r = compute_zone_control(true, true, 85.0f, 10000U, 5000U, 35.0f, cfg);
    expect_near(r.speed_pct, 100.0f, 0.01f, "Normal mode >70 C clamps to 100%");
  }

  // --- Staleness boundary & uint32_t millis() rollover ---
  {
    // Exactly at timeout (120000 ms) is still fresh.
    auto r = compute_zone_control(true, true, 60.0f, 125000U, 5000U, 35.0f, cfg);
    expect_true(r.mode == ControlMode::NORMAL, "Age == 120000 ms stays Normal");

    // 1 ms past timeout falls back to Backup.
    r = compute_zone_control(true, true, 60.0f, 125001U, 5000U, 35.0f, cfg);
    expect_true(r.mode == ControlMode::BACKUP, "Age == 120001 ms falls back to Backup");
    expect_near(r.speed_pct, 60.0f, 0.01f, "Backup mode midpoint 35 C is 60%");

    // Rollover: last=0xFFFFF000, now=0x00000100 -> age=4352 ms (fresh).
    r = compute_zone_control(true, true, 55.0f, 0x00000100U, 0xFFFFF000U, 39.0f, cfg);
    expect_true(r.mode == ControlMode::NORMAL, "Rollover fresh age stays Normal");

    // Rollover stale: last=0xFFFFF000, now=0x00020000 -> age=135168 ms (>120000 ms).
    r = compute_zone_control(true, true, 55.0f, 0x00020000U, 0xFFFFF000U, 39.0f, cfg);
    expect_true(r.mode == ControlMode::BACKUP, "Rollover stale age switches to Backup");
  }

  // --- Backup mode triggers & curve ---
  {
    // HA disconnected.
    auto r = compute_zone_control(false, true, 55.0f, 10000U, 9000U, 25.0f, cfg);
    expect_true(r.mode == ControlMode::BACKUP, "HA disconnected triggers Backup");
    expect_near(r.speed_pct, 20.0f, 0.01f, "Backup <=30 C is 20%");

    // Never received CPU temp yet.
    r = compute_zone_control(true, false, 55.0f, 10000U, 0U, 40.0f, cfg);
    expect_true(r.mode == ControlMode::BACKUP, "No CPU temp received yet triggers Backup");
    expect_near(r.speed_pct, 100.0f, 0.01f, "Backup at 40 C is 100%");

    // CPU temp is NaN.
    r = compute_zone_control(true, true, nan, 10000U, 9000U, 32.5f, cfg);
    expect_true(r.mode == ControlMode::BACKUP, "NaN CPU temp triggers Backup");
    expect_near(r.speed_pct, 40.0f, 0.01f, "Backup at 32.5 C is 40%");
  }

  // --- Last Resort mode & independent zones ---
  {
    auto left = compute_zone_control(false, true, 55.0f, 10000U, 9000U, 35.0f, cfg);
    auto right = compute_zone_control(false, true, 55.0f, 10000U, 9000U, nan, cfg);
    expect_true(left.mode == ControlMode::BACKUP, "Healthy left probe stays in Backup");
    expect_near(left.speed_pct, 60.0f, 0.01f, "Healthy left probe follows backup curve");
    expect_true(right.mode == ControlMode::LAST_RESORT, "Missing right probe enters Last Resort");
    expect_near(right.speed_pct, 100.0f, 0.01f, "Last Resort drives 100%");

    auto inf_probe = compute_zone_control(false, false, nan, 10000U, 0U, inf, cfg);
    expect_true(inf_probe.mode == ControlMode::LAST_RESORT, "Inf probe enters Last Resort");

    auto oob_probe = compute_zone_control(false, false, nan, 10000U, 0U, 150.0f, cfg);
    expect_true(oob_probe.mode == ControlMode::LAST_RESORT, "OOB probe -> Last Resort");
  }

  // --- Hard 20% floor & misconfigured curve failsafe ---
  {
    expect_near(interpolate_curve(20.0f, 50.0f, 70.0f, 0.0f), 20.0f, 0.01f, "Clamp 0% -> 20%");
    expect_near(interpolate_curve(20.0f, 50.0f, 70.0f, 10.0f), 20.0f, 0.01f, "Clamp 10% -> 20%");
    expect_near(interpolate_curve(55.0f, 70.0f, 50.0f, 20.0f), 100.0f, 0.01f, "Inverted -> 100%");
    expect_near(interpolate_curve(55.0f, 60.0f, 60.0f, 20.0f), 100.0f, 0.01f, "Zero span -> 100%");
    expect_near(interpolate_curve(nan, 50.0f, 70.0f, 20.0f), 100.0f, 0.01f, "NaN temp -> 100%");
  }

  // --- Mode display names ---
  {
    expect_true(std::string(mode_name(ControlMode::NORMAL)) == "Normal", "Normal label");
    expect_true(std::string(mode_name(ControlMode::BACKUP)) == "Backup", "Backup label");
    expect_true(
        std::string(mode_name(ControlMode::LAST_RESORT)) == "Last Resort", "Last Resort label");
  }

  // --- Fan stall detection ---
  {
    expect_true(is_fan_stalled(20.0f, 0.0f), "0 RPM at 20% speed is stalled");
    expect_true(is_fan_stalled(100.0f, nan), "NaN RPM while commanded is stalled");
    expect_true(!is_fan_stalled(20.0f, 450.0f), "450 RPM at 20% speed is healthy");
    expect_true(!is_fan_stalled(0.0f, 0.0f), "0 RPM when commanded 0% is not stalled");
  }

  return failures == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
"""


def test_fan_control_cpp_logic(tmp_path: Path) -> None:
    """Compile and run the C++ unit test harness against esphome/includes/fan_control.h."""
    compiler = shutil.which("c++")
    assert compiler is not None, "A C++ compiler (`c++`) is required to run fan_control.h tests"

    source_file = tmp_path / "test_fan_control.cpp"
    binary_file = tmp_path / "test_fan_control"
    source_file.write_text(CPP_TEST_HARNESS, encoding="utf-8")

    compile_result = subprocess.run(  # noqa: S603
        [
            compiler,
            "-std=c++17",
            "-Wall",
            "-Wextra",
            "-Werror",
            f"-I{INCLUDE_DIR}",
            str(source_file),
            "-o",
            str(binary_file),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert compile_result.returncode == 0, (
        f"Failed to compile fan_control.h harness:\n{compile_result.stderr}"
    )

    run_result = subprocess.run(  # noqa: S603
        [str(binary_file)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert run_result.returncode == 0, f"fan_control.h assertions failed:\n{run_result.stderr}"
