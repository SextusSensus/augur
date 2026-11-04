#include "worldmodel_robust_temporal_slew_envelope.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1;
constexpr uint32_t ALIAS = 7;
thread_local wm_robust_temporal_slew_envelope_certificate cert_scratch;

bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}

bool valid_calibration(
    const wm_robust_calibrated_axis_transform_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 107 || c.accepted != 1 ||
      (c.status != WM_ROBUST_CALIBRATION_VALID &&
       c.status != WM_ROBUST_CALIBRATION_ABSTAINED) ||
      !c.calibration_revision || c.reserved0 || !c.calibration_evidence_hash ||
      !c.calibration_id || !c.calibration_provenance_hash ||
      !c.calibration_schema_id || !c.mapping_identity || !c.mapping_id ||
      !c.context_identity || !c.embodiment_id || !c.action_space_id ||
      !c.live_state_identity)
    return false;
  if (c.status == WM_ROBUST_CALIBRATION_VALID) {
    if (c.valid != 1 || c.abstained || !c.candidate_id ||
        c.control_mode < WM_ROBUST_CONTROL_JOINT_POSITION ||
        c.control_mode > WM_ROBUST_CONTROL_GRIPPER_NORMALIZED ||
        !c.channel_count || c.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS)
      return false;
  } else if (c.valid || c.abstained != 1 || c.candidate_id || c.control_mode ||
             c.channel_count)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i) {
    if (i >= c.channel_count) {
      if (c.target_axis_ids[i] || c.source_units[i] || c.target_units[i] ||
          c.gains[i] != 0.0 || c.offsets[i] != 0.0 || c.values[i] != 0.0 ||
          c.lower_bounds[i] != 0.0 || c.upper_bounds[i] != 0.0)
        return false;
    } else if (!c.target_axis_ids[i] ||
               (i && c.target_axis_ids[i - 1] >= c.target_axis_ids[i]) ||
               !c.source_units[i] || !c.target_units[i] ||
               !std::isfinite(c.gains[i]) || c.gains[i] <= 0.0 ||
               !std::isfinite(c.offsets[i]) || !std::isfinite(c.values[i]) ||
               !std::isfinite(c.lower_bounds[i]) ||
               !std::isfinite(c.upper_bounds[i]) ||
               c.lower_bounds[i] > c.values[i] ||
               c.values[i] > c.upper_bounds[i])
      return false;
  }
  return true;
}
} // namespace

extern "C" uint32_t wm_evaluate_robust_temporal_slew_envelope(
    const wm_robust_temporal_slew_envelope_request *request,
    wm_robust_temporal_slew_envelope_certificate *output,
    wm_robust_temporal_slew_envelope_summary *summary) {
  if (!request || !output || !summary || !request->calibration)
    return INVALID;
  if (overlaps(output, sizeof(*output), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(summary, sizeof(*summary), request, sizeof(*request)) ||
      overlaps(output, sizeof(*output), request->calibration,
               sizeof(*request->calibration)) ||
      overlaps(summary, sizeof(*summary), request->calibration,
               sizeof(*request->calibration)))
    return ALIAS;
  if (request->struct_size != sizeof(*request) || request->abi_version != 108 ||
      request->proposal_only != 1 || !request->envelope_revision ||
      request->channel_count > WM_MAX_ROBUST_ACTION_CHANNELS ||
      request->time_unit != WM_ROBUST_SLEW_TIME_UNIT_SECOND ||
      request->reserved0 || request->reserved1 ||
      !request->envelope_evidence_hash || !request->envelope_id ||
      !request->envelope_provenance_hash ||
      !request->previous_command_state_id ||
      !request->previous_command_identity ||
      !request->previous_clock_domain_id || !request->current_clock_domain_id ||
      request->previous_clock_domain_id != request->current_clock_domain_id ||
      !request->expected_calibration_identity ||
      !request->expected_embodiment_id || !request->expected_action_space_id ||
      !request->expected_live_state_identity ||
      !std::isfinite(request->duration_seconds) ||
      request->duration_seconds <= 0.0 ||
      !valid_calibration(*request->calibration))
    return INVALID;
  const auto &c0 = *request->calibration;
  const uint64_t identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&c0), sizeof(c0));
  if (!identity || identity != request->expected_calibration_identity ||
      request->expected_embodiment_id != c0.embodiment_id ||
      request->expected_action_space_id != c0.action_space_id ||
      request->expected_live_state_identity != c0.live_state_identity)
    return INVALID;
  if (!c0.valid) {
    if (request->expected_candidate_id || request->channel_count)
      return INVALID;
  } else if (request->expected_candidate_id != c0.candidate_id ||
             request->channel_count != c0.channel_count)
    return INVALID;

  double reach_lo[WM_MAX_ROBUST_ACTION_CHANNELS]{},
      reach_hi[WM_MAX_ROBUST_ACTION_CHANNELS]{};
  double feasible_lo[WM_MAX_ROBUST_ACTION_CHANNELS]{},
      feasible_hi[WM_MAX_ROBUST_ACTION_CHANNELS]{};
  bool feasible = c0.valid != 0;
  for (uint32_t i = 0; i < request->channel_count; ++i) {
    if (request->axis_ids[i] != c0.target_axis_ids[i] ||
        request->axis_units[i] != c0.target_units[i] ||
        !std::isfinite(request->previous_values[i]) ||
        !std::isfinite(request->maximum_slew_rates[i]) ||
        request->maximum_slew_rates[i] < 0.0)
      return INVALID;
    const double delta =
        request->maximum_slew_rates[i] * request->duration_seconds;
    reach_lo[i] = request->previous_values[i] - delta;
    reach_hi[i] = request->previous_values[i] + delta;
    if (!std::isfinite(delta) || !std::isfinite(reach_lo[i]) ||
        !std::isfinite(reach_hi[i]))
      return INVALID;
    feasible_lo[i] = std::max(reach_lo[i], c0.lower_bounds[i]);
    feasible_hi[i] = std::min(reach_hi[i], c0.upper_bounds[i]);
    if (feasible_lo[i] > feasible_hi[i] || c0.values[i] < feasible_lo[i] ||
        c0.values[i] > feasible_hi[i])
      feasible = false;
  }
  for (uint32_t i = request->channel_count; i < WM_MAX_ROBUST_ACTION_CHANNELS;
       ++i)
    if (request->axis_ids[i] || request->axis_units[i] ||
        request->previous_values[i] != 0.0 ||
        request->maximum_slew_rates[i] != 0.0)
      return INVALID;

  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 108;
  c.accepted = 1;
  c.status = feasible ? WM_ROBUST_SLEW_FEASIBLE : WM_ROBUST_SLEW_ABSTAINED;
  c.feasible = feasible ? 1U : 0U;
  c.abstained = feasible ? 0U : 1U;
  c.envelope_revision = request->envelope_revision;
  c.control_mode = c0.control_mode;
  c.channel_count = c0.valid ? c0.channel_count : 0;
  c.time_unit = request->time_unit;
  c.envelope_evidence_hash = request->envelope_evidence_hash;
  c.envelope_id = request->envelope_id;
  c.envelope_provenance_hash = request->envelope_provenance_hash;
  c.previous_command_state_id = request->previous_command_state_id;
  c.previous_command_identity = request->previous_command_identity;
  c.previous_clock_domain_id = request->previous_clock_domain_id;
  c.current_clock_domain_id = request->current_clock_domain_id;
  c.calibration_identity = identity;
  c.calibration_id = c0.calibration_id;
  c.context_identity = c0.context_identity;
  c.embodiment_id = c0.embodiment_id;
  c.action_space_id = c0.action_space_id;
  c.live_state_identity = c0.live_state_identity;
  c.duration_seconds = request->duration_seconds;
  if (c0.valid) {
    c.candidate_id = c0.candidate_id;
    std::memcpy(c.axis_ids, request->axis_ids, sizeof(c.axis_ids));
    std::memcpy(c.axis_units, request->axis_units, sizeof(c.axis_units));
    std::memcpy(c.proposed_values, c0.values, sizeof(c.proposed_values));
    std::memcpy(c.previous_values, request->previous_values,
                sizeof(c.previous_values));
    std::memcpy(c.maximum_slew_rates, request->maximum_slew_rates,
                sizeof(c.maximum_slew_rates));
    std::memcpy(c.reachable_lower, reach_lo, sizeof(c.reachable_lower));
    std::memcpy(c.reachable_upper, reach_hi, sizeof(c.reachable_upper));
    std::memcpy(c.feasible_lower, feasible_lo, sizeof(c.feasible_lower));
    std::memcpy(c.feasible_upper, feasible_hi, sizeof(c.feasible_upper));
  }
  wm_robust_temporal_slew_envelope_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 108;
  s.status = c.status;
  s.accepted = 1;
  s.feasible = c.feasible;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.control_mode = c.control_mode;
  s.channel_count = c.channel_count;
  s.envelope_id = c.envelope_id;
  s.candidate_id = c.candidate_id;
  s.embodiment_id = c.embodiment_id;
  s.action_space_id = c.action_space_id;
  s.live_state_identity = c.live_state_identity;
  *output = c;
  *summary = s;
  return 0;
}
