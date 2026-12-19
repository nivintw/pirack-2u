/*
 * SPDX-FileCopyrightText: © 2026 Tyler Nivin
 * SPDX-License-Identifier: MIT
 */

#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>

namespace pirack {

enum class ControlMode : uint8_t {
  NORMAL = 0,
  BACKUP = 1,
  LAST_RESORT = 2,
};

struct CurveConfig {
  float normal_min_temp_c;
  float normal_max_temp_c;
  float backup_min_temp_c;
  float backup_max_temp_c;
  float min_speed_pct;
  uint32_t cpu_temp_stale_timeout_ms;
};

struct ZoneResult {
  ControlMode mode;
  float speed_pct;  // Guaranteed in [20.0f, 100.0f]
};

inline const char *mode_name(ControlMode mode) {
  switch (mode) {
    case ControlMode::NORMAL:
      return "Normal";
    case ControlMode::BACKUP:
      return "Backup";
    case ControlMode::LAST_RESORT:
    default:
      return "Last Resort";
  }
}

inline bool is_valid_temp(float temp_c) {
  // DS18B20 physical operating range is -55 C to +125 C.
  return std::isfinite(temp_c) && temp_c >= -55.0f && temp_c <= 125.0f;
}

inline bool is_cpu_temp_fresh(
    bool api_connected,
    bool has_received_cpu_temp,
    float cpu_temp_c,
    uint32_t now_ms,
    uint32_t last_update_ms,
    uint32_t stale_timeout_ms) {
  if (!api_connected || !has_received_cpu_temp || !is_valid_temp(cpu_temp_c)) {
    return false;
  }
  // Unsigned subtraction stays accurate across uint32_t millis() rollover (~49.7 days).
  const uint32_t age_ms = now_ms - last_update_ms;
  return age_ms <= stale_timeout_ms;
}

inline float interpolate_curve(
    float temp_c, float min_temp_c, float max_temp_c, float min_speed_pct) {
  // Hard safety floor: fan speed never drops below 20%.
  const float floor_pct = std::clamp(min_speed_pct, 20.0f, 100.0f);
  if (!std::isfinite(temp_c) || !std::isfinite(min_temp_c) || !std::isfinite(max_temp_c)) {
    return 100.0f;
  }
  // Misconfigured or inverted curve (max <= min): fail safe to 100%.
  if (max_temp_c <= min_temp_c) {
    return 100.0f;
  }
  if (temp_c <= min_temp_c) {
    return floor_pct;
  }
  if (temp_c >= max_temp_c) {
    return 100.0f;
  }
  const float ratio = (temp_c - min_temp_c) / (max_temp_c - min_temp_c);
  return std::clamp(floor_pct + ratio * (100.0f - floor_pct), floor_pct, 100.0f);
}

inline ZoneResult compute_zone_control(
    bool api_connected,
    bool has_received_cpu_temp,
    float cpu_temp_c,
    uint32_t now_ms,
    uint32_t last_cpu_update_ms,
    float probe_temp_c,
    const CurveConfig &cfg) {
  if (is_cpu_temp_fresh(
          api_connected,
          has_received_cpu_temp,
          cpu_temp_c,
          now_ms,
          last_cpu_update_ms,
          cfg.cpu_temp_stale_timeout_ms)) {
    return ZoneResult{
        ControlMode::NORMAL,
        interpolate_curve(
            cpu_temp_c, cfg.normal_min_temp_c, cfg.normal_max_temp_c, cfg.min_speed_pct),
    };
  }

  if (is_valid_temp(probe_temp_c)) {
    return ZoneResult{
        ControlMode::BACKUP,
        interpolate_curve(
            probe_temp_c, cfg.backup_min_temp_c, cfg.backup_max_temp_c, cfg.min_speed_pct),
    };
  }

  return ZoneResult{ControlMode::LAST_RESORT, 100.0f};
}

inline bool is_fan_stalled(float commanded_speed_pct, float measured_rpm) {
  if (!std::isfinite(commanded_speed_pct) || commanded_speed_pct <= 0.0f) {
    return false;
  }
  if (!std::isfinite(measured_rpm)) {
    return true;
  }
  return measured_rpm < 1.0f;
}

}  // namespace pirack
