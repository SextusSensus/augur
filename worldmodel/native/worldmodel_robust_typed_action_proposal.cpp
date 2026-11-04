#include "worldmodel_robust_typed_action_proposal.h"

#include <cmath>
#include <cstddef>
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1;
constexpr uint32_t ALIAS = 7;
thread_local wm_robust_typed_action_proposal_certificate cert_scratch;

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

bool valid_revalidation(
    const wm_robust_live_state_revalidation_certificate &r) {
  if (r.struct_size != sizeof(r) || r.abi_version != 104 || r.accepted != 1 ||
      (r.status != WM_ROBUST_LIVE_STATE_REVALIDATED &&
       r.status != WM_ROBUST_LIVE_STATE_ABSTAINED) ||
      !r.revalidation_revision || r.episode_match > 1 || r.state_match > 1 ||
      r.observation_nondecreasing > 1 || r.clock_match > 1 ||
      r.time_match > 1 || r.upstream_current > 1 || r.reserved0 ||
      !r.revalidation_evidence_hash || !r.revalidation_id ||
      !r.revalidation_provenance_hash || !r.live_episode_id ||
      !r.live_state_identity || !r.live_observation_id ||
      !r.live_clock_domain_id || !r.freshness_identity || !r.freshness_id ||
      !r.context_identity || !r.objective_id || !r.constraint_semantics_id ||
      !r.embodiment_id || !r.action_space_id ||
      r.freshness.struct_size != sizeof(r.freshness) ||
      r.freshness.abi_version != 103 || r.freshness.accepted != 1)
    return false;
  const uint64_t freshness_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&r.freshness),
      sizeof(r.freshness));
  if (!freshness_identity || freshness_identity != r.freshness_identity ||
      r.freshness_id != r.freshness.freshness_id ||
      r.context_identity != r.freshness.context_identity ||
      r.objective_id != r.freshness.objective_id ||
      r.constraint_semantics_id != r.freshness.constraint_semantics_id ||
      r.embodiment_id != r.freshness.embodiment_id ||
      r.action_space_id != r.freshness.action_space_id ||
      r.upstream_current != r.freshness.current)
    return false;
  const bool should_revalidate = r.upstream_current && r.episode_match &&
                                 r.state_match && r.observation_nondecreasing &&
                                 r.clock_match && r.time_match;
  return should_revalidate
             ? r.status == WM_ROBUST_LIVE_STATE_REVALIDATED &&
                   r.revalidated == 1 && !r.abstained && r.candidate_id &&
                   r.candidate_id == r.freshness.candidate_id
             : r.status == WM_ROBUST_LIVE_STATE_ABSTAINED && !r.revalidated &&
                   r.abstained == 1 && !r.candidate_id;
}
} // namespace

extern "C" uint32_t wm_materialize_robust_typed_action_proposal(
    const wm_robust_typed_action_proposal_request *request,
    wm_robust_typed_action_proposal_certificate *output,
    wm_robust_typed_action_proposal_summary *summary) {
  if (!request || !output || !summary || !request->revalidation)
    return INVALID;
  if (overlaps(output, sizeof(*output), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(summary, sizeof(*summary), request, sizeof(*request)) ||
      overlaps(output, sizeof(*output), request->revalidation,
               sizeof(*request->revalidation)) ||
      overlaps(summary, sizeof(*summary), request->revalidation,
               sizeof(*request->revalidation)))
    return ALIAS;
  if (request->struct_size != sizeof(*request) || request->abi_version != 105 ||
      request->proposal_only != 1 || !request->action_revision ||
      request->reserved0 || request->reserved1 ||
      !request->action_evidence_hash || !request->action_id ||
      !request->action_provenance_hash || !request->action_schema_id ||
      !request->expected_revalidation_identity ||
      !request->expected_embodiment_id || !request->expected_action_space_id ||
      !valid_revalidation(*request->revalidation))
    return INVALID;
  const auto &r = *request->revalidation;
  const uint64_t identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&r), sizeof(r));
  if (!identity || identity != request->expected_revalidation_identity ||
      request->expected_embodiment_id != r.embodiment_id ||
      request->expected_action_space_id != r.action_space_id)
    return INVALID;

  if (!r.revalidated) {
    if (request->expected_candidate_id || request->control_mode ||
        request->channel_count)
      return INVALID;
    for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
      if (request->axis_ids[i] || request->axis_units[i] ||
          request->values[i] != 0.0 || request->lower_bounds[i] != 0.0 ||
          request->upper_bounds[i] != 0.0)
        return INVALID;
  } else {
    if (!request->expected_candidate_id ||
        request->expected_candidate_id != r.candidate_id ||
        request->control_mode < WM_ROBUST_CONTROL_JOINT_POSITION ||
        request->control_mode > WM_ROBUST_CONTROL_GRIPPER_NORMALIZED ||
        !request->channel_count ||
        request->channel_count > WM_MAX_ROBUST_ACTION_CHANNELS ||
        (request->control_mode == WM_ROBUST_CONTROL_GRIPPER_NORMALIZED &&
         request->channel_count != 1))
      return INVALID;
    for (uint32_t i = 0; i < request->channel_count; ++i) {
      const double value = request->values[i], lower = request->lower_bounds[i],
                   upper = request->upper_bounds[i];
      if (!request->axis_ids[i] ||
          (i && request->axis_ids[i - 1] >= request->axis_ids[i]) ||
          !unit_ok(request->control_mode, request->axis_units[i]) ||
          !std::isfinite(value) || !std::isfinite(lower) ||
          !std::isfinite(upper) || lower > value || value > upper)
        return INVALID;
      if (request->control_mode == WM_ROBUST_CONTROL_GRIPPER_NORMALIZED &&
          (lower < 0.0 || upper > 1.0))
        return INVALID;
    }
    for (uint32_t i = request->channel_count; i < WM_MAX_ROBUST_ACTION_CHANNELS;
         ++i)
      if (request->axis_ids[i] || request->axis_units[i] ||
          request->values[i] != 0.0 || request->lower_bounds[i] != 0.0 ||
          request->upper_bounds[i] != 0.0)
        return INVALID;
  }

  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 105;
  c.accepted = 1;
  c.action_revision = request->action_revision;
  c.action_evidence_hash = request->action_evidence_hash;
  c.action_id = request->action_id;
  c.action_provenance_hash = request->action_provenance_hash;
  c.action_schema_id = request->action_schema_id;
  c.revalidation_identity = identity;
  c.revalidation_id = r.revalidation_id;
  c.context_identity = r.context_identity;
  c.embodiment_id = r.embodiment_id;
  c.action_space_id = r.action_space_id;
  c.live_state_identity = r.live_state_identity;
  wm_robust_typed_action_proposal_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 105;
  s.accepted = 1;
  s.proposal_only = 1;
  s.action_id = c.action_id;
  s.embodiment_id = c.embodiment_id;
  s.action_space_id = c.action_space_id;
  s.live_state_identity = c.live_state_identity;
  if (r.revalidated) {
    c.status = WM_ROBUST_ACTION_MATERIALIZED;
    c.materialized = 1;
    c.control_mode = request->control_mode;
    c.channel_count = request->channel_count;
    c.candidate_id = r.candidate_id;
    std::memcpy(c.axis_ids, request->axis_ids, sizeof(c.axis_ids));
    std::memcpy(c.axis_units, request->axis_units, sizeof(c.axis_units));
    std::memcpy(c.values, request->values, sizeof(c.values));
    std::memcpy(c.lower_bounds, request->lower_bounds, sizeof(c.lower_bounds));
    std::memcpy(c.upper_bounds, request->upper_bounds, sizeof(c.upper_bounds));
    s.status = c.status;
    s.materialized = 1;
    s.control_mode = c.control_mode;
    s.channel_count = c.channel_count;
    s.candidate_id = c.candidate_id;
  } else {
    c.status = WM_ROBUST_ACTION_ABSTAINED;
    c.abstained = 1;
    s.status = c.status;
    s.abstained = 1;
  }
  *output = c;
  *summary = s;
  return 0;
}
