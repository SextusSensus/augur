#include "worldmodel_verified_clock_lineage_join.h"

#include <cmath>
#include <cstddef>
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1;
constexpr uint32_t ALIAS = 7;
thread_local wm_verified_clock_lineage_join_certificate cert_scratch;

bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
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
  const bool expected = r.upstream_current && r.episode_match &&
                        r.state_match && r.observation_nondecreasing &&
                        r.clock_match && r.time_match;
  return expected ? (r.status == WM_ROBUST_LIVE_STATE_REVALIDATED &&
                     r.revalidated == 1 && !r.abstained && r.candidate_id)
                  : (r.status == WM_ROBUST_LIVE_STATE_ABSTAINED &&
                     !r.revalidated && r.abstained == 1 && !r.candidate_id);
}

bool valid_slew(const wm_robust_temporal_slew_envelope_certificate &s) {
  if (s.struct_size != sizeof(s) || s.abi_version != 108 || s.accepted != 1 ||
      (s.status != WM_ROBUST_SLEW_FEASIBLE &&
       s.status != WM_ROBUST_SLEW_ABSTAINED) ||
      !s.envelope_revision || s.time_unit != WM_ROBUST_SLEW_TIME_UNIT_SECOND ||
      s.reserved0 || s.reserved1 || !s.envelope_evidence_hash ||
      !s.envelope_id || !s.envelope_provenance_hash ||
      !s.previous_command_state_id || !s.previous_command_identity ||
      !s.previous_clock_domain_id || !s.current_clock_domain_id ||
      s.previous_clock_domain_id != s.current_clock_domain_id ||
      !s.calibration_identity || !s.calibration_id || !s.context_identity ||
      !s.embodiment_id || !s.action_space_id || !s.live_state_identity ||
      !std::isfinite(s.duration_seconds) || s.duration_seconds <= 0.0 ||
      s.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS)
    return false;
  if (s.status == WM_ROBUST_SLEW_FEASIBLE) {
    if (s.feasible != 1 || s.abstained || !s.candidate_id || !s.channel_count)
      return false;
  } else if (s.feasible || s.abstained != 1 ||
             (s.channel_count && !s.candidate_id))
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i) {
    if (i >= s.channel_count) {
      if (s.axis_ids[i] || s.axis_units[i] || s.proposed_values[i] != 0.0 ||
          s.previous_values[i] != 0.0 || s.maximum_slew_rates[i] != 0.0 ||
          s.reachable_lower[i] != 0.0 || s.reachable_upper[i] != 0.0 ||
          s.feasible_lower[i] != 0.0 || s.feasible_upper[i] != 0.0)
        return false;
    } else if (!s.axis_ids[i] || !s.axis_units[i] ||
               !std::isfinite(s.proposed_values[i]) ||
               !std::isfinite(s.previous_values[i]) ||
               !std::isfinite(s.maximum_slew_rates[i]) ||
               !std::isfinite(s.reachable_lower[i]) ||
               !std::isfinite(s.reachable_upper[i]) ||
               !std::isfinite(s.feasible_lower[i]) ||
               !std::isfinite(s.feasible_upper[i]) ||
               s.maximum_slew_rates[i] < 0.0 ||
               s.reachable_lower[i] > s.reachable_upper[i])
      return false;
  }
  return true;
}
} // namespace

extern "C" uint32_t wm_join_verified_clock_lineage(
    const wm_verified_clock_lineage_join_request *request,
    wm_verified_clock_lineage_join_certificate *output,
    wm_verified_clock_lineage_join_summary *summary) {
  if (!request || !output || !summary || !request->slew ||
      !request->revalidation)
    return INVALID;
  if (overlaps(output, sizeof(*output), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(summary, sizeof(*summary), request, sizeof(*request)) ||
      overlaps(output, sizeof(*output), request->slew,
               sizeof(*request->slew)) ||
      overlaps(output, sizeof(*output), request->revalidation,
               sizeof(*request->revalidation)) ||
      overlaps(summary, sizeof(*summary), request->slew,
               sizeof(*request->slew)) ||
      overlaps(summary, sizeof(*summary), request->revalidation,
               sizeof(*request->revalidation)))
    return ALIAS;
  if (request->struct_size != sizeof(*request) || request->abi_version != 109 ||
      request->proposal_only != 1 || !request->join_revision ||
      request->reserved0 || request->reserved1 ||
      !request->join_evidence_hash || !request->join_id ||
      !request->join_provenance_hash || !request->expected_slew_identity ||
      !request->expected_revalidation_identity || !valid_slew(*request->slew) ||
      !valid_live(*request->revalidation))
    return INVALID;
  const auto &s0 = *request->slew;
  const auto &r = *request->revalidation;
  const uint64_t si = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&s0), sizeof(s0));
  const uint64_t ri = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&r), sizeof(r));
  if (!si || !ri || si != request->expected_slew_identity ||
      ri != request->expected_revalidation_identity)
    return INVALID;
  const bool candidate = s0.candidate_id == r.candidate_id;
  const bool context = s0.context_identity == r.context_identity;
  const bool embodiment = s0.embodiment_id == r.embodiment_id;
  const bool space = s0.action_space_id == r.action_space_id;
  const bool state = s0.live_state_identity == r.live_state_identity;
  const bool clock = s0.current_clock_domain_id == r.live_clock_domain_id;
  const bool time = request->declared_slew_sample_time == r.live_sample_time;
  if (!candidate || !context || !embodiment || !space || !state || !clock ||
      !time)
    return INVALID;
  const bool verified = s0.feasible && r.revalidated;

  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 109;
  c.accepted = 1;
  c.status = verified ? WM_CLOCK_LINEAGE_JOIN_VERIFIED
                      : WM_CLOCK_LINEAGE_JOIN_ABSTAINED;
  c.verified = verified ? 1U : 0U;
  c.abstained = verified ? 0U : 1U;
  c.join_revision = request->join_revision;
  c.slew_feasible = s0.feasible;
  c.live_revalidated = r.revalidated;
  c.candidate_match = c.context_match = 1;
  c.embodiment_match = c.action_space_match = c.live_state_match = 1;
  c.clock_match = c.sample_time_match = 1;
  c.join_evidence_hash = request->join_evidence_hash;
  c.join_id = request->join_id;
  c.join_provenance_hash = request->join_provenance_hash;
  c.slew_identity = si;
  c.slew_id = s0.envelope_id;
  c.revalidation_identity = ri;
  c.revalidation_id = r.revalidation_id;
  c.context_identity = s0.context_identity;
  c.embodiment_id = s0.embodiment_id;
  c.action_space_id = s0.action_space_id;
  c.live_state_identity = s0.live_state_identity;
  c.verified_clock_domain_id = r.live_clock_domain_id;
  c.verified_sample_time = r.live_sample_time;
  if (verified)
    c.candidate_id = s0.candidate_id;

  wm_verified_clock_lineage_join_summary out{};
  out.struct_size = sizeof(out);
  out.abi_version = 109;
  out.status = c.status;
  out.accepted = 1;
  out.verified = c.verified;
  out.abstained = c.abstained;
  out.proposal_only = 1;
  out.join_id = c.join_id;
  out.candidate_id = c.candidate_id;
  out.live_state_identity = c.live_state_identity;
  out.verified_clock_domain_id = c.verified_clock_domain_id;
  *output = c;
  *summary = out;
  return 0;
}
