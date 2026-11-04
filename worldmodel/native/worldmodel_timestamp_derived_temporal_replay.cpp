#include "worldmodel_timestamp_derived_temporal_replay.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1;
constexpr uint32_t ALIAS = 7;
thread_local wm_timestamp_derived_temporal_replay_certificate cert_scratch;

bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}

bool valid_previous(const wm_timestamped_previous_command_state &p) {
  if (p.struct_size != sizeof(p) || p.abi_version != 110 ||
      p.proposal_only != 1 || !p.state_revision ||
      p.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS ||
      p.time_unit != WM_TIMESTAMP_REPLAY_TIME_UNIT_SECOND || p.reserved0 ||
      p.reserved1 || !p.state_evidence_hash || !p.state_id ||
      !p.state_provenance_hash || !p.clock_domain_id || !p.embodiment_id ||
      !p.action_space_id || !std::isfinite(p.seconds_per_tick) ||
      p.seconds_per_tick <= 0.0)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i) {
    if (i < p.channel_count) {
      if (!p.axis_ids[i] || (i && p.axis_ids[i - 1] >= p.axis_ids[i]) ||
          !p.axis_units[i] || !std::isfinite(p.values[i]))
        return false;
    } else if (p.axis_ids[i] || p.axis_units[i] || p.values[i] != 0.0)
      return false;
  }
  return true;
}

bool valid_live(const wm_robust_live_state_revalidation_certificate &r) {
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
      !r.embodiment_id || !r.action_space_id)
    return false;
  const bool ok = r.upstream_current && r.episode_match && r.state_match &&
                  r.observation_nondecreasing && r.clock_match && r.time_match;
  return ok ? (r.status == WM_ROBUST_LIVE_STATE_REVALIDATED &&
               r.revalidated == 1 && !r.abstained && r.candidate_id)
            : (r.status == WM_ROBUST_LIVE_STATE_ABSTAINED && !r.revalidated &&
               r.abstained == 1 && !r.candidate_id);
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
      !m.target_action_space_id || !m.live_state_identity ||
      m.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS)
    return false;
  if (m.status == WM_ROBUST_AXIS_MAPPING_VALID) {
    if (m.valid != 1 || m.abstained || !m.candidate_id || !m.channel_count)
      return false;
  } else if (m.valid || m.abstained != 1 || m.candidate_id || m.control_mode ||
             m.channel_count)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i) {
    if (i < m.channel_count) {
      if (!m.source_axis_ids[i] || !m.target_axis_ids[i] || !m.axis_units[i] ||
          (m.signs[i] != -1 && m.signs[i] != 1) ||
          !std::isfinite(m.values[i]) || !std::isfinite(m.lower_bounds[i]) ||
          !std::isfinite(m.upper_bounds[i]) ||
          m.lower_bounds[i] > m.values[i] || m.values[i] > m.upper_bounds[i])
        return false;
    } else if (m.source_axis_ids[i] || m.target_axis_ids[i] || m.signs[i] ||
               m.axis_units[i] || m.values[i] != 0.0 ||
               m.lower_bounds[i] != 0.0 || m.upper_bounds[i] != 0.0)
      return false;
  }
  return true;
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
      !c.live_state_identity || c.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS)
    return false;
  if (c.status == WM_ROBUST_CALIBRATION_VALID) {
    if (c.valid != 1 || c.abstained || !c.candidate_id || !c.channel_count)
      return false;
  } else if (c.valid || c.abstained != 1 || c.candidate_id || c.control_mode ||
             c.channel_count)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i) {
    if (i < c.channel_count) {
      if (!c.target_axis_ids[i] ||
          (i && c.target_axis_ids[i - 1] >= c.target_axis_ids[i]) ||
          !c.source_units[i] || !c.target_units[i] ||
          !std::isfinite(c.gains[i]) || c.gains[i] <= 0.0 ||
          !std::isfinite(c.offsets[i]) || !std::isfinite(c.values[i]) ||
          !std::isfinite(c.lower_bounds[i]) ||
          !std::isfinite(c.upper_bounds[i]) ||
          c.lower_bounds[i] > c.values[i] || c.values[i] > c.upper_bounds[i])
        return false;
    } else if (c.target_axis_ids[i] || c.source_units[i] || c.target_units[i] ||
               c.gains[i] != 0.0 || c.offsets[i] != 0.0 || c.values[i] != 0.0 ||
               c.lower_bounds[i] != 0.0 || c.upper_bounds[i] != 0.0)
      return false;
  }
  return true;
}
} // namespace

extern "C" uint32_t wm_replay_timestamp_derived_temporal_slew(
    const wm_timestamp_derived_temporal_replay_request *request,
    wm_timestamp_derived_temporal_replay_certificate *output,
    wm_timestamp_derived_temporal_replay_summary *summary) {
  if (!request || !output || !summary || !request->previous ||
      !request->calibration || !request->mapping || !request->revalidation)
    return INVALID;
  const void *parents[] = {request->previous, request->calibration,
                           request->mapping, request->revalidation};
  const size_t sizes[] = {
      sizeof(*request->previous), sizeof(*request->calibration),
      sizeof(*request->mapping), sizeof(*request->revalidation)};
  if (overlaps(output, sizeof(*output), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(summary, sizeof(*summary), request, sizeof(*request)))
    return ALIAS;
  for (size_t i = 0; i < 4; ++i)
    if (overlaps(output, sizeof(*output), parents[i], sizes[i]) ||
        overlaps(summary, sizeof(*summary), parents[i], sizes[i]))
      return ALIAS;
  if (request->struct_size != sizeof(*request) || request->abi_version != 110 ||
      request->proposal_only != 1 || !request->replay_revision ||
      request->channel_count > WM_MAX_ROBUST_ACTION_CHANNELS ||
      request->reserved0 || request->reserved1 || request->reserved2 ||
      !request->replay_evidence_hash || !request->replay_id ||
      !request->replay_provenance_hash ||
      !request->expected_previous_identity ||
      !request->expected_calibration_identity ||
      !request->expected_mapping_identity ||
      !request->expected_revalidation_identity ||
      !valid_previous(*request->previous) ||
      !valid_calibration(*request->calibration) ||
      !valid_mapping(*request->mapping) || !valid_live(*request->revalidation))
    return INVALID;

  const auto &p = *request->previous;
  const auto &c0 = *request->calibration;
  const auto &m = *request->mapping;
  const auto &r = *request->revalidation;
  const uint64_t pi = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&p), sizeof(p));
  const uint64_t ci = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&c0), sizeof(c0));
  const uint64_t mi = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&m), sizeof(m));
  const uint64_t ri = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&r), sizeof(r));
  if (!pi || !ci || !mi || !ri || pi != request->expected_previous_identity ||
      ci != request->expected_calibration_identity ||
      mi != request->expected_mapping_identity ||
      ri != request->expected_revalidation_identity ||
      c0.mapping_identity != mi || c0.mapping_id != m.mapping_id ||
      c0.context_identity != m.context_identity ||
      c0.embodiment_id != m.target_embodiment_id ||
      c0.action_space_id != m.target_action_space_id ||
      c0.live_state_identity != m.live_state_identity ||
      m.context_identity != r.context_identity ||
      m.source_embodiment_id != r.embodiment_id ||
      m.source_action_space_id != r.action_space_id ||
      m.live_state_identity != r.live_state_identity ||
      p.embodiment_id != c0.embodiment_id ||
      p.action_space_id != c0.action_space_id ||
      p.clock_domain_id != r.live_clock_domain_id ||
      r.live_sample_time <= p.sample_time)
    return INVALID;
  const bool upstream = c0.valid && m.valid && r.revalidated;
  if (upstream) {
    if (!c0.candidate_id || c0.candidate_id != m.candidate_id ||
        m.candidate_id != r.candidate_id ||
        request->channel_count != c0.channel_count ||
        p.channel_count != c0.channel_count)
      return INVALID;
  } else if (c0.candidate_id || m.candidate_id || r.candidate_id ||
             request->channel_count || p.channel_count)
    return INVALID;

  const uint64_t ticks = r.live_sample_time - p.sample_time;
  const double duration = static_cast<double>(ticks) * p.seconds_per_tick;
  if (!std::isfinite(duration) || duration <= 0.0)
    return INVALID;
  double reach_lo[WM_MAX_ROBUST_ACTION_CHANNELS]{},
      reach_hi[WM_MAX_ROBUST_ACTION_CHANNELS]{};
  double feasible_lo[WM_MAX_ROBUST_ACTION_CHANNELS]{},
      feasible_hi[WM_MAX_ROBUST_ACTION_CHANNELS]{};
  bool feasible = upstream;
  for (uint32_t i = 0; i < request->channel_count; ++i) {
    if (p.axis_ids[i] != c0.target_axis_ids[i] ||
        p.axis_units[i] != c0.target_units[i] ||
        !std::isfinite(request->maximum_slew_rates[i]) ||
        request->maximum_slew_rates[i] < 0.0)
      return INVALID;
    const double delta = request->maximum_slew_rates[i] * duration;
    reach_lo[i] = p.values[i] - delta;
    reach_hi[i] = p.values[i] + delta;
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
    if (request->maximum_slew_rates[i] != 0.0)
      return INVALID;

  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 110;
  c.accepted = 1;
  c.status =
      feasible ? WM_TIMESTAMP_REPLAY_FEASIBLE : WM_TIMESTAMP_REPLAY_ABSTAINED;
  c.feasible = feasible ? 1U : 0U;
  c.abstained = feasible ? 0U : 1U;
  c.replay_revision = request->replay_revision;
  c.control_mode = c0.control_mode;
  c.channel_count = upstream ? c0.channel_count : 0;
  c.time_unit = p.time_unit;
  c.mapping_verified = c.clock_verified = c.time_monotonic = 1;
  c.replay_evidence_hash = request->replay_evidence_hash;
  c.replay_id = request->replay_id;
  c.replay_provenance_hash = request->replay_provenance_hash;
  c.previous_identity = pi;
  c.previous_state_id = p.state_id;
  c.calibration_identity = ci;
  c.calibration_id = c0.calibration_id;
  c.mapping_identity = mi;
  c.mapping_id = m.mapping_id;
  c.revalidation_identity = ri;
  c.revalidation_id = r.revalidation_id;
  c.context_identity = c0.context_identity;
  c.source_embodiment_id = m.source_embodiment_id;
  c.source_action_space_id = m.source_action_space_id;
  c.target_embodiment_id = c0.embodiment_id;
  c.target_action_space_id = c0.action_space_id;
  c.live_state_identity = c0.live_state_identity;
  c.clock_domain_id = r.live_clock_domain_id;
  c.previous_sample_time = p.sample_time;
  c.live_sample_time = r.live_sample_time;
  c.elapsed_ticks = ticks;
  c.seconds_per_tick = p.seconds_per_tick;
  c.duration_seconds = duration;
  if (upstream) {
    c.candidate_id = c0.candidate_id;
    std::memcpy(c.axis_ids, p.axis_ids, sizeof(c.axis_ids));
    std::memcpy(c.axis_units, p.axis_units, sizeof(c.axis_units));
    std::memcpy(c.proposed_values, c0.values, sizeof(c.proposed_values));
    std::memcpy(c.previous_values, p.values, sizeof(c.previous_values));
    std::memcpy(c.maximum_slew_rates, request->maximum_slew_rates,
                sizeof(c.maximum_slew_rates));
    std::memcpy(c.reachable_lower, reach_lo, sizeof(c.reachable_lower));
    std::memcpy(c.reachable_upper, reach_hi, sizeof(c.reachable_upper));
    std::memcpy(c.feasible_lower, feasible_lo, sizeof(c.feasible_lower));
    std::memcpy(c.feasible_upper, feasible_hi, sizeof(c.feasible_upper));
  }
  wm_timestamp_derived_temporal_replay_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 110;
  s.status = c.status;
  s.accepted = 1;
  s.feasible = c.feasible;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.control_mode = c.control_mode;
  s.channel_count = c.channel_count;
  s.replay_id = c.replay_id;
  s.candidate_id = c.candidate_id;
  s.live_state_identity = c.live_state_identity;
  s.clock_domain_id = c.clock_domain_id;
  *output = c;
  *summary = s;
  return 0;
}
