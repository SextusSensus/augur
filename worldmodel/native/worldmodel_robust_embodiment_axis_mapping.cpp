#include "worldmodel_robust_embodiment_axis_mapping.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1;
constexpr uint32_t ALIAS = 7;
thread_local wm_robust_embodiment_axis_mapping_certificate cert_scratch;

struct Mapping {
  uint64_t source, target;
  int32_t sign;
  uint32_t source_index;
};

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

bool valid_action(const wm_robust_typed_action_proposal_certificate &a) {
  if (a.struct_size != sizeof(a) || a.abi_version != 105 || a.accepted != 1 ||
      (a.status != WM_ROBUST_ACTION_MATERIALIZED &&
       a.status != WM_ROBUST_ACTION_ABSTAINED) ||
      !a.action_revision || a.reserved0 || !a.action_evidence_hash ||
      !a.action_id || !a.action_provenance_hash || !a.action_schema_id ||
      !a.revalidation_identity || !a.revalidation_id || !a.context_identity ||
      !a.embodiment_id || !a.action_space_id || !a.live_state_identity)
    return false;
  if (a.status == WM_ROBUST_ACTION_MATERIALIZED) {
    if (a.materialized != 1 || a.abstained || !a.candidate_id ||
        a.control_mode < WM_ROBUST_CONTROL_JOINT_POSITION ||
        a.control_mode > WM_ROBUST_CONTROL_GRIPPER_NORMALIZED ||
        !a.channel_count || a.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS ||
        (a.control_mode == WM_ROBUST_CONTROL_GRIPPER_NORMALIZED &&
         a.channel_count != 1))
      return false;
  } else if (a.materialized || a.abstained != 1 || a.candidate_id ||
             a.control_mode || a.channel_count)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i) {
    if (i >= a.channel_count) {
      if (a.axis_ids[i] || a.axis_units[i] || a.values[i] != 0.0 ||
          a.lower_bounds[i] != 0.0 || a.upper_bounds[i] != 0.0)
        return false;
    } else if (!a.axis_ids[i] || (i && a.axis_ids[i - 1] >= a.axis_ids[i]) ||
               !unit_ok(a.control_mode, a.axis_units[i]) ||
               !std::isfinite(a.values[i]) ||
               !std::isfinite(a.lower_bounds[i]) ||
               !std::isfinite(a.upper_bounds[i]) ||
               a.lower_bounds[i] > a.values[i] ||
               a.values[i] > a.upper_bounds[i])
      return false;
  }
  return true;
}
} // namespace

extern "C" uint32_t wm_map_robust_embodiment_axes(
    const wm_robust_embodiment_axis_mapping_request *request,
    wm_robust_embodiment_axis_mapping_certificate *output,
    wm_robust_embodiment_axis_mapping_summary *summary) {
  if (!request || !output || !summary || !request->action)
    return INVALID;
  if (overlaps(output, sizeof(*output), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(summary, sizeof(*summary), request, sizeof(*request)) ||
      overlaps(output, sizeof(*output), request->action,
               sizeof(*request->action)) ||
      overlaps(summary, sizeof(*summary), request->action,
               sizeof(*request->action)))
    return ALIAS;
  if (request->struct_size != sizeof(*request) || request->abi_version != 106 ||
      request->proposal_only != 1 || !request->mapping_revision ||
      request->reserved0 || request->reserved1 || request->reserved2 ||
      request->mapping_count > WM_MAX_ROBUST_ACTION_CHANNELS ||
      !request->mapping_evidence_hash || !request->mapping_id ||
      !request->mapping_provenance_hash || !request->mapping_schema_id ||
      !request->calibration_provenance_hash ||
      !request->expected_action_identity ||
      !request->expected_source_embodiment_id ||
      !request->expected_source_action_space_id ||
      !request->target_embodiment_id || !request->target_action_space_id ||
      !valid_action(*request->action))
    return INVALID;
  const auto &a = *request->action;
  const uint64_t identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&a), sizeof(a));
  if (!identity || identity != request->expected_action_identity ||
      request->expected_source_embodiment_id != a.embodiment_id ||
      request->expected_source_action_space_id != a.action_space_id)
    return INVALID;

  Mapping mappings[WM_MAX_ROBUST_ACTION_CHANNELS]{};
  if (!a.materialized) {
    if (request->expected_candidate_id || request->mapping_count)
      return INVALID;
  } else {
    if (request->expected_candidate_id != a.candidate_id ||
        request->mapping_count != a.channel_count)
      return INVALID;
  }
  for (uint32_t i = 0; i < request->mapping_count; ++i) {
    if (!request->source_axis_ids[i] ||
        request->source_axis_ids[i] != a.axis_ids[i] ||
        !request->target_axis_ids[i] ||
        (request->signs[i] != -1 && request->signs[i] != 1))
      return INVALID;
    for (uint32_t j = 0; j < i; ++j)
      if (request->source_axis_ids[j] == request->source_axis_ids[i] ||
          request->target_axis_ids[j] == request->target_axis_ids[i])
        return INVALID;
    mappings[i] = {request->source_axis_ids[i], request->target_axis_ids[i],
                   request->signs[i], i};
  }
  for (uint32_t i = request->mapping_count; i < WM_MAX_ROBUST_ACTION_CHANNELS;
       ++i)
    if (request->source_axis_ids[i] || request->target_axis_ids[i] ||
        request->signs[i])
      return INVALID;
  std::sort(
      mappings, mappings + request->mapping_count,
      [](const Mapping &x, const Mapping &y) { return x.target < y.target; });

  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 106;
  c.accepted = 1;
  c.mapping_revision = request->mapping_revision;
  c.mapping_evidence_hash = request->mapping_evidence_hash;
  c.mapping_id = request->mapping_id;
  c.mapping_provenance_hash = request->mapping_provenance_hash;
  c.mapping_schema_id = request->mapping_schema_id;
  c.calibration_provenance_hash = request->calibration_provenance_hash;
  c.action_identity = identity;
  c.action_id = a.action_id;
  c.context_identity = a.context_identity;
  c.source_embodiment_id = a.embodiment_id;
  c.source_action_space_id = a.action_space_id;
  c.target_embodiment_id = request->target_embodiment_id;
  c.target_action_space_id = request->target_action_space_id;
  c.live_state_identity = a.live_state_identity;
  wm_robust_embodiment_axis_mapping_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 106;
  s.accepted = 1;
  s.proposal_only = 1;
  s.mapping_id = c.mapping_id;
  s.source_embodiment_id = c.source_embodiment_id;
  s.target_embodiment_id = c.target_embodiment_id;
  s.source_action_space_id = c.source_action_space_id;
  s.target_action_space_id = c.target_action_space_id;
  s.live_state_identity = c.live_state_identity;
  if (a.materialized) {
    c.status = WM_ROBUST_AXIS_MAPPING_VALID;
    c.valid = 1;
    c.control_mode = a.control_mode;
    c.channel_count = a.channel_count;
    c.candidate_id = a.candidate_id;
    for (uint32_t i = 0; i < c.channel_count; ++i) {
      const Mapping &m = mappings[i];
      const uint32_t j = m.source_index;
      c.source_axis_ids[i] = m.source;
      c.target_axis_ids[i] = m.target;
      c.signs[i] = m.sign;
      c.axis_units[i] = a.axis_units[j];
      c.values[i] = m.sign * a.values[j];
      if (m.sign > 0) {
        c.lower_bounds[i] = a.lower_bounds[j];
        c.upper_bounds[i] = a.upper_bounds[j];
      } else {
        c.lower_bounds[i] = -a.upper_bounds[j];
        c.upper_bounds[i] = -a.lower_bounds[j];
      }
    }
    s.status = c.status;
    s.valid = 1;
    s.control_mode = c.control_mode;
    s.channel_count = c.channel_count;
    s.candidate_id = c.candidate_id;
  } else {
    c.status = WM_ROBUST_AXIS_MAPPING_ABSTAINED;
    c.abstained = 1;
    s.status = c.status;
    s.abstained = 1;
  }
  *output = c;
  *summary = s;
  return 0;
}
