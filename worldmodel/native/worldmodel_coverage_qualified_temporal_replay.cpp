#include "worldmodel_coverage_qualified_temporal_replay.h"

#include <cmath>
#include <cstddef>
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_coverage_qualified_temporal_replay_certificate cert_scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}
bool valid_qualified(
    const wm_coverage_qualified_calibrated_proposal_certificate &q) {
  if (q.struct_size != sizeof(q) || q.abi_version != 123 || q.accepted != 1 ||
      (q.status != WM_COVERAGE_QUALIFIED_PROPOSAL_VALID &&
       q.status != WM_COVERAGE_QUALIFIED_PROPOSAL_ABSTAINED) ||
      !q.qualification_revision || q.reserved0 || !q.qualification_id ||
      !q.context_identity || !q.context_reconstruction_id ||
      !q.proposal_identity || !q.calibration_id || !q.robust_context_identity ||
      !q.embodiment_id || !q.action_space_id || !q.live_state_identity ||
      !q.audit_dataset_id || !q.audit_split_id || !q.audit_partition_id ||
      !q.sensor_id || !q.assumption_declaration_id ||
      !q.family_delta_numerator || !q.family_delta_denominator ||
      !q.threshold_numerator || !q.threshold_denominator ||
      q.physical_context_match != 1 || q.live_state_fresh)
    return false;
  if (q.qualified) {
    if (q.status != WM_COVERAGE_QUALIFIED_PROPOSAL_VALID || q.abstained ||
        q.abstention_reason || q.evidence_sufficient != 1 || !q.candidate_id ||
        !q.control_mode || !q.channel_count ||
        q.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS)
      return false;
  } else if (q.status != WM_COVERAGE_QUALIFIED_PROPOSAL_ABSTAINED ||
             q.abstained != 1 || q.abstention_reason < 1 ||
             q.abstention_reason > 3 || q.candidate_id || q.control_mode ||
             q.channel_count)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (i < q.channel_count) {
      if (!q.axis_ids[i] || !q.axis_units[i] || !std::isfinite(q.values[i]) ||
          !std::isfinite(q.lower_bounds[i]) ||
          !std::isfinite(q.upper_bounds[i]) ||
          q.lower_bounds[i] > q.values[i] || q.values[i] > q.upper_bounds[i])
        return false;
    } else if (q.axis_ids[i] || q.axis_units[i] || q.values[i] != 0 ||
               q.lower_bounds[i] != 0 || q.upper_bounds[i] != 0)
      return false;
  return true;
}
bool valid_replay(const wm_timestamp_derived_temporal_replay_certificate &r) {
  if (r.struct_size != sizeof(r) || r.abi_version != 110 || r.accepted != 1 ||
      (r.status != WM_TIMESTAMP_REPLAY_FEASIBLE &&
       r.status != WM_TIMESTAMP_REPLAY_ABSTAINED) ||
      !r.replay_revision || r.control_mode > 4 ||
      r.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS ||
      r.time_unit != WM_TIMESTAMP_REPLAY_TIME_UNIT_SECOND ||
      r.mapping_verified != 1 || r.clock_verified != 1 ||
      r.time_monotonic != 1 || r.reserved0 || !r.replay_id ||
      !r.previous_identity || !r.previous_state_id || !r.calibration_identity ||
      !r.calibration_id || !r.mapping_identity || !r.mapping_id ||
      !r.revalidation_identity || !r.revalidation_id || !r.context_identity ||
      !r.source_embodiment_id || !r.source_action_space_id ||
      !r.target_embodiment_id || !r.target_action_space_id ||
      !r.live_state_identity || !r.clock_domain_id ||
      r.live_sample_time <= r.previous_sample_time ||
      r.elapsed_ticks != r.live_sample_time - r.previous_sample_time ||
      !std::isfinite(r.seconds_per_tick) || r.seconds_per_tick <= 0 ||
      !std::isfinite(r.duration_seconds) || r.duration_seconds <= 0)
    return false;
  if (r.feasible) {
    if (r.status != WM_TIMESTAMP_REPLAY_FEASIBLE || r.abstained ||
        !r.candidate_id || !r.control_mode || !r.channel_count)
      return false;
  } else if (r.status != WM_TIMESTAMP_REPLAY_ABSTAINED || r.abstained != 1 ||
             (r.channel_count && !r.control_mode))
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (i < r.channel_count) {
      if (!r.axis_ids[i] || !r.axis_units[i] ||
          (i && r.axis_ids[i - 1] >= r.axis_ids[i]) ||
          !std::isfinite(r.proposed_values[i]) ||
          !std::isfinite(r.previous_values[i]) ||
          !std::isfinite(r.maximum_slew_rates[i]) ||
          r.maximum_slew_rates[i] < 0 || !std::isfinite(r.reachable_lower[i]) ||
          !std::isfinite(r.reachable_upper[i]) ||
          !std::isfinite(r.feasible_lower[i]) ||
          !std::isfinite(r.feasible_upper[i]) ||
          r.reachable_lower[i] > r.reachable_upper[i] ||
          r.feasible_lower[i] > r.feasible_upper[i])
        return false;
      if (r.feasible && (r.proposed_values[i] < r.feasible_lower[i] ||
                         r.proposed_values[i] > r.feasible_upper[i]))
        return false;
    } else if (r.axis_ids[i] || r.axis_units[i] || r.proposed_values[i] != 0 ||
               r.previous_values[i] != 0 || r.maximum_slew_rates[i] != 0 ||
               r.reachable_lower[i] != 0 || r.reachable_upper[i] != 0 ||
               r.feasible_lower[i] != 0 || r.feasible_upper[i] != 0)
      return false;
  return true;
}
} // namespace
extern "C" uint32_t wm_join_coverage_qualified_temporal_replay(
    const wm_coverage_qualified_temporal_replay_request *q,
    wm_coverage_qualified_temporal_replay_certificate *out,
    wm_coverage_qualified_temporal_replay_summary *summary) {
  if (!q || !out || !summary || !q->qualified_proposal || !q->temporal_replay)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->qualified_proposal,
               sizeof(*q->qualified_proposal)) ||
      overlaps(summary, sizeof(*summary), q->qualified_proposal,
               sizeof(*q->qualified_proposal)) ||
      overlaps(out, sizeof(*out), q->temporal_replay,
               sizeof(*q->temporal_replay)) ||
      overlaps(summary, sizeof(*summary), q->temporal_replay,
               sizeof(*q->temporal_replay)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 124 ||
      q->proposal_only != 1 || !q->join_revision || q->reserved0 ||
      q->reserved1 || q->reserved2 || q->reserved3 || !q->join_evidence_hash ||
      !q->join_id || !q->join_provenance_hash ||
      !q->expected_qualified_proposal_identity ||
      !q->expected_temporal_replay_identity ||
      !valid_qualified(*q->qualified_proposal) ||
      !valid_replay(*q->temporal_replay))
    return INVALID;
  const auto &p = *q->qualified_proposal;
  const auto &r = *q->temporal_replay;
  const uint64_t pi = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&p), sizeof(p)),
                 ri = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&r), sizeof(r));
  if (!pi || !ri || pi != q->expected_qualified_proposal_identity ||
      ri != q->expected_temporal_replay_identity ||
      p.proposal_identity != r.calibration_identity ||
      p.calibration_id != r.calibration_id ||
      p.robust_context_identity != r.context_identity ||
      p.embodiment_id != r.target_embodiment_id ||
      p.action_space_id != r.target_action_space_id ||
      p.live_state_identity != r.live_state_identity)
    return INVALID;
  if (p.qualified) {
    if (p.candidate_id != r.candidate_id || p.control_mode != r.control_mode ||
        p.channel_count != r.channel_count)
      return INVALID;
    for (uint32_t i = 0; i < p.channel_count; ++i)
      if (p.axis_ids[i] != r.axis_ids[i] ||
          p.axis_units[i] != r.axis_units[i] ||
          p.values[i] != r.proposed_values[i])
        return INVALID;
  }
  const bool valid = p.qualified && r.feasible;
  if (r.duration_seconds !=
      static_cast<double>(r.elapsed_ticks) * r.seconds_per_tick)
    return INVALID;
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 124;
  c.accepted = 1;
  c.status = valid ? WM_COVERAGE_TEMPORAL_REPLAY_VALID
                   : WM_COVERAGE_TEMPORAL_REPLAY_ABSTAINED;
  c.valid = valid ? 1U : 0U;
  c.abstained = valid ? 0U : 1U;
  c.join_revision = q->join_revision;
  c.time_unit = r.time_unit;
  c.coverage_qualified = p.qualified;
  c.temporal_feasible = r.feasible;
  c.lineage_match = 1;
  c.join_evidence_hash = q->join_evidence_hash;
  c.join_id = q->join_id;
  c.join_provenance_hash = q->join_provenance_hash;
  c.qualified_proposal_identity = pi;
  c.qualification_id = p.qualification_id;
  c.temporal_replay_identity = ri;
  c.replay_id = r.replay_id;
  c.calibration_identity = r.calibration_identity;
  c.calibration_id = r.calibration_id;
  c.robust_context_identity = r.context_identity;
  c.embodiment_id = p.embodiment_id;
  c.action_space_id = p.action_space_id;
  c.live_state_identity = p.live_state_identity;
  c.clock_domain_id = r.clock_domain_id;
  c.previous_sample_time = r.previous_sample_time;
  c.live_sample_time = r.live_sample_time;
  c.elapsed_ticks = r.elapsed_ticks;
  c.audit_dataset_id = p.audit_dataset_id;
  c.audit_split_id = p.audit_split_id;
  c.audit_partition_id = p.audit_partition_id;
  c.sensor_id = p.sensor_id;
  c.assumption_declaration_id = p.assumption_declaration_id;
  c.family_delta_numerator = p.family_delta_numerator;
  c.family_delta_denominator = p.family_delta_denominator;
  c.threshold_numerator = p.threshold_numerator;
  c.threshold_denominator = p.threshold_denominator;
  c.limiting_axis_id = p.limiting_axis_id;
  c.seconds_per_tick = r.seconds_per_tick;
  c.duration_seconds = r.duration_seconds;
  c.weakest_lower_bound = p.weakest_lower_bound;
  c.evidence_margin = p.evidence_margin;
  if (valid) {
    c.control_mode = p.control_mode;
    c.channel_count = p.channel_count;
    c.candidate_id = p.candidate_id;
    std::memcpy(c.axis_ids, r.axis_ids, sizeof(c.axis_ids));
    std::memcpy(c.axis_units, r.axis_units, sizeof(c.axis_units));
    std::memcpy(c.proposed_values, r.proposed_values,
                sizeof(c.proposed_values));
    std::memcpy(c.previous_values, r.previous_values,
                sizeof(c.previous_values));
    std::memcpy(c.maximum_slew_rates, r.maximum_slew_rates,
                sizeof(c.maximum_slew_rates));
    std::memcpy(c.feasible_lower, r.feasible_lower, sizeof(c.feasible_lower));
    std::memcpy(c.feasible_upper, r.feasible_upper, sizeof(c.feasible_upper));
  }
  wm_coverage_qualified_temporal_replay_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 124;
  s.status = c.status;
  s.accepted = 1;
  s.valid = c.valid;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.control_mode = c.control_mode;
  s.channel_count = c.channel_count;
  s.coverage_qualified = c.coverage_qualified;
  s.temporal_feasible = c.temporal_feasible;
  s.join_id = c.join_id;
  s.candidate_id = c.candidate_id;
  s.embodiment_id = c.embodiment_id;
  s.action_space_id = c.action_space_id;
  s.live_state_identity = c.live_state_identity;
  s.clock_domain_id = c.clock_domain_id;
  s.live_sample_time = c.live_sample_time;
  *out = c;
  *summary = s;
  return 0;
}
