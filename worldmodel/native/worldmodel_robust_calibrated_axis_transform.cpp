#include "worldmodel_robust_calibrated_axis_transform.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1;
constexpr uint32_t ALIAS = 7;
thread_local wm_robust_calibrated_axis_transform_certificate cert_scratch;

bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}

bool unit_ok(uint32_t mode, uint32_t unit) {
  if (mode == WM_ROBUST_CONTROL_JOINT_POSITION)
    return unit == WM_ROBUST_ACTION_UNIT_RADIAN ||
           unit == WM_ROBUST_ACTION_UNIT_METER;
  if (mode == WM_ROBUST_CONTROL_JOINT_VELOCITY)
    return unit == WM_ROBUST_ACTION_UNIT_RADIAN_PER_SECOND ||
           unit == WM_ROBUST_ACTION_UNIT_METER_PER_SECOND;
  if (mode == WM_ROBUST_CONTROL_JOINT_TORQUE)
    return unit == WM_ROBUST_ACTION_UNIT_NEWTON_METER;
  return mode == WM_ROBUST_CONTROL_GRIPPER_NORMALIZED &&
         unit == WM_ROBUST_ACTION_UNIT_NORMALIZED;
}

bool valid_mapping(const wm_robust_embodiment_axis_mapping_certificate &m) {
  if (m.struct_size != sizeof(m) || m.abi_version != 106 || m.accepted != 1 ||
      (m.status != WM_ROBUST_AXIS_MAPPING_VALID &&
       m.status != WM_ROBUST_AXIS_MAPPING_ABSTAINED) ||
      !m.mapping_revision || m.reserved0 || !m.mapping_evidence_hash ||
      !m.mapping_id || !m.mapping_provenance_hash || !m.mapping_schema_id ||
      !m.calibration_provenance_hash || !m.action_identity || !m.action_id ||
      !m.context_identity || !m.source_embodiment_id ||
      !m.source_action_space_id || !m.target_embodiment_id ||
      !m.target_action_space_id || !m.live_state_identity)
    return false;
  if (m.status == WM_ROBUST_AXIS_MAPPING_VALID) {
    if (m.valid != 1 || m.abstained || !m.candidate_id ||
        m.control_mode < WM_ROBUST_CONTROL_JOINT_POSITION ||
        m.control_mode > WM_ROBUST_CONTROL_GRIPPER_NORMALIZED ||
        !m.channel_count || m.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS)
      return false;
  } else if (m.valid || m.abstained != 1 || m.candidate_id || m.control_mode ||
             m.channel_count)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i) {
    if (i >= m.channel_count) {
      if (m.source_axis_ids[i] || m.target_axis_ids[i] || m.signs[i] ||
          m.axis_units[i] || m.values[i] != 0.0 || m.lower_bounds[i] != 0.0 ||
          m.upper_bounds[i] != 0.0)
        return false;
    } else if (!m.source_axis_ids[i] || !m.target_axis_ids[i] ||
               (i && m.target_axis_ids[i - 1] >= m.target_axis_ids[i]) ||
               (m.signs[i] != -1 && m.signs[i] != 1) ||
               !unit_ok(m.control_mode, m.axis_units[i]) ||
               !std::isfinite(m.values[i]) ||
               !std::isfinite(m.lower_bounds[i]) ||
               !std::isfinite(m.upper_bounds[i]) ||
               m.lower_bounds[i] > m.values[i] ||
               m.values[i] > m.upper_bounds[i])
      return false;
  }
  return true;
}
} // namespace

extern "C" uint32_t wm_apply_robust_calibrated_axis_transform(
    const wm_robust_calibrated_axis_transform_request *request,
    wm_robust_calibrated_axis_transform_certificate *output,
    wm_robust_calibrated_axis_transform_summary *summary) {
  if (!request || !output || !summary || !request->mapping)
    return INVALID;
  if (overlaps(output, sizeof(*output), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(summary, sizeof(*summary), request, sizeof(*request)) ||
      overlaps(output, sizeof(*output), request->mapping,
               sizeof(*request->mapping)) ||
      overlaps(summary, sizeof(*summary), request->mapping,
               sizeof(*request->mapping)))
    return ALIAS;
  if (request->struct_size != sizeof(*request) || request->abi_version != 107 ||
      request->proposal_only != 1 || !request->calibration_revision ||
      request->reserved0 || request->reserved1 || request->reserved2 ||
      request->calibration_count > WM_MAX_ROBUST_ACTION_CHANNELS ||
      !request->calibration_evidence_hash || !request->calibration_id ||
      !request->calibration_provenance_hash ||
      !request->calibration_schema_id || !request->expected_mapping_identity ||
      !request->expected_embodiment_id || !request->expected_action_space_id ||
      !valid_mapping(*request->mapping))
    return INVALID;
  const auto &m = *request->mapping;
  const uint64_t identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&m), sizeof(m));
  if (!identity || identity != request->expected_mapping_identity ||
      request->expected_embodiment_id != m.target_embodiment_id ||
      request->expected_action_space_id != m.target_action_space_id)
    return INVALID;
  if (!m.valid) {
    if (request->expected_candidate_id || request->calibration_count)
      return INVALID;
  } else if (request->expected_candidate_id != m.candidate_id ||
             request->calibration_count != m.channel_count)
    return INVALID;

  double values[WM_MAX_ROBUST_ACTION_CHANNELS]{};
  double lowers[WM_MAX_ROBUST_ACTION_CHANNELS]{};
  double uppers[WM_MAX_ROBUST_ACTION_CHANNELS]{};
  for (uint32_t i = 0; i < request->calibration_count; ++i) {
    if (!request->target_axis_ids[i] ||
        request->target_axis_ids[i] != m.target_axis_ids[i] ||
        request->source_units[i] != m.axis_units[i] ||
        !unit_ok(m.control_mode, request->target_units[i]) ||
        !std::isfinite(request->gains[i]) || request->gains[i] <= 0.0 ||
        !std::isfinite(request->offsets[i]))
      return INVALID;
    values[i] = std::fma(request->gains[i], m.values[i], request->offsets[i]);
    lowers[i] =
        std::fma(request->gains[i], m.lower_bounds[i], request->offsets[i]);
    uppers[i] =
        std::fma(request->gains[i], m.upper_bounds[i], request->offsets[i]);
    if (!std::isfinite(values[i]) || !std::isfinite(lowers[i]) ||
        !std::isfinite(uppers[i]))
      return INVALID;
    lowers[i] = std::min(lowers[i], values[i]);
    uppers[i] = std::max(uppers[i], values[i]);
    if (request->target_units[i] == WM_ROBUST_ACTION_UNIT_NORMALIZED &&
        (lowers[i] < 0.0 || uppers[i] > 1.0))
      return INVALID;
  }
  for (uint32_t i = request->calibration_count;
       i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (request->target_axis_ids[i] || request->source_units[i] ||
        request->target_units[i] || request->gains[i] != 0.0 ||
        request->offsets[i] != 0.0)
      return INVALID;

  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 107;
  c.accepted = 1;
  c.calibration_revision = request->calibration_revision;
  c.calibration_evidence_hash = request->calibration_evidence_hash;
  c.calibration_id = request->calibration_id;
  c.calibration_provenance_hash = request->calibration_provenance_hash;
  c.calibration_schema_id = request->calibration_schema_id;
  c.mapping_identity = identity;
  c.mapping_id = m.mapping_id;
  c.context_identity = m.context_identity;
  c.embodiment_id = m.target_embodiment_id;
  c.action_space_id = m.target_action_space_id;
  c.live_state_identity = m.live_state_identity;
  wm_robust_calibrated_axis_transform_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 107;
  s.accepted = 1;
  s.proposal_only = 1;
  s.calibration_id = c.calibration_id;
  s.embodiment_id = c.embodiment_id;
  s.action_space_id = c.action_space_id;
  s.live_state_identity = c.live_state_identity;
  if (m.valid) {
    c.status = WM_ROBUST_CALIBRATION_VALID;
    c.valid = 1;
    c.control_mode = m.control_mode;
    c.channel_count = m.channel_count;
    c.candidate_id = m.candidate_id;
    std::memcpy(c.target_axis_ids, request->target_axis_ids,
                sizeof(c.target_axis_ids));
    std::memcpy(c.source_units, request->source_units, sizeof(c.source_units));
    std::memcpy(c.target_units, request->target_units, sizeof(c.target_units));
    std::memcpy(c.gains, request->gains, sizeof(c.gains));
    std::memcpy(c.offsets, request->offsets, sizeof(c.offsets));
    std::memcpy(c.values, values, sizeof(c.values));
    std::memcpy(c.lower_bounds, lowers, sizeof(c.lower_bounds));
    std::memcpy(c.upper_bounds, uppers, sizeof(c.upper_bounds));
    s.status = c.status;
    s.valid = 1;
    s.control_mode = c.control_mode;
    s.channel_count = c.channel_count;
    s.candidate_id = c.candidate_id;
  } else {
    c.status = WM_ROBUST_CALIBRATION_ABSTAINED;
    c.abstained = 1;
    s.status = c.status;
    s.abstained = 1;
  }
  *output = c;
  *summary = s;
  return 0;
}
