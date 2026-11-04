#include "worldmodel_previous_command_provenance.h"

#include <cmath>
#include <cstddef>
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_previous_command_provenance_certificate cert_scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}
bool valid_previous(const wm_timestamped_previous_command_state &p) {
  if (p.struct_size != sizeof(p) || p.abi_version != 110 ||
      p.proposal_only != 1 || !p.state_revision ||
      p.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS || !p.time_unit ||
      p.reserved0 || p.reserved1 || !p.state_evidence_hash || !p.state_id ||
      !p.state_provenance_hash || !p.clock_domain_id || !p.embodiment_id ||
      !p.action_space_id || !std::isfinite(p.seconds_per_tick) ||
      p.seconds_per_tick <= 0)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (i < p.channel_count) {
      if (!p.axis_ids[i] || !p.axis_units[i] || !std::isfinite(p.values[i]))
        return false;
    } else if (p.axis_ids[i] || p.axis_units[i] || p.values[i] != 0)
      return false;
  return true;
}
bool valid_proposal(const wm_robust_calibrated_axis_transform_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 107 || c.accepted != 1 ||
      (c.status != WM_ROBUST_CALIBRATION_VALID &&
       c.status != WM_ROBUST_CALIBRATION_ABSTAINED) ||
      !c.calibration_revision || c.reserved0 || !c.calibration_evidence_hash ||
      !c.calibration_id || !c.calibration_provenance_hash ||
      !c.calibration_schema_id || !c.mapping_identity || !c.mapping_id ||
      !c.context_identity || !c.embodiment_id || !c.action_space_id ||
      !c.live_state_identity || c.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS)
    return false;
  if (c.valid) {
    if (c.status != WM_ROBUST_CALIBRATION_VALID || c.abstained ||
        !c.candidate_id || !c.channel_count)
      return false;
  } else if (c.status != WM_ROBUST_CALIBRATION_ABSTAINED || c.abstained != 1 ||
             c.candidate_id || c.channel_count)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (i < c.channel_count) {
      if (!c.target_axis_ids[i] || !c.target_units[i] ||
          !std::isfinite(c.values[i]) || !std::isfinite(c.lower_bounds[i]) ||
          !std::isfinite(c.upper_bounds[i]) ||
          c.lower_bounds[i] > c.values[i] || c.values[i] > c.upper_bounds[i])
        return false;
    } else if (c.target_axis_ids[i] || c.source_units[i] || c.target_units[i] ||
               c.gains[i] != 0 || c.offsets[i] != 0 || c.values[i] != 0 ||
               c.lower_bounds[i] != 0 || c.upper_bounds[i] != 0)
      return false;
  return true;
}
bool valid_replay(const wm_timestamp_derived_temporal_replay_certificate &r) {
  return r.struct_size == sizeof(r) && r.abi_version == 110 &&
         r.accepted == 1 &&
         (r.status == WM_TIMESTAMP_REPLAY_FEASIBLE ||
          r.status == WM_TIMESTAMP_REPLAY_ABSTAINED) &&
         !r.reserved0 && r.replay_id && r.previous_identity &&
         r.context_identity && r.target_embodiment_id &&
         r.target_action_space_id && r.live_state_identity &&
         r.clock_domain_id && r.live_sample_time > r.previous_sample_time &&
         r.elapsed_ticks == r.live_sample_time - r.previous_sample_time &&
         ((r.feasible == 1 && r.status == WM_TIMESTAMP_REPLAY_FEASIBLE &&
           !r.abstained && r.candidate_id) ||
          (r.feasible == 0 && r.status == WM_TIMESTAMP_REPLAY_ABSTAINED &&
           r.abstained == 1));
}
bool valid_exact(const wm_exact_clock_scale_receipt_certificate &e) {
  return e.struct_size == sizeof(e) && e.abi_version == 111 &&
         e.accepted == 1 &&
         (e.status == WM_EXACT_CLOCK_SCALE_FEASIBLE ||
          e.status == WM_EXACT_CLOCK_SCALE_ABSTAINED) &&
         e.scale_canonical == 1 && e.clock_match == 1 &&
         e.duration_match == 1 && !e.reserved0 && e.receipt_id &&
         e.replay_identity && e.clock_domain_id &&
         e.elapsed_seconds_denominator &&
         ((e.feasible == 1 && e.status == WM_EXACT_CLOCK_SCALE_FEASIBLE &&
           !e.abstained && e.candidate_id) ||
          (e.feasible == 0 && e.status == WM_EXACT_CLOCK_SCALE_ABSTAINED &&
           e.abstained == 1));
}
} // namespace
extern "C" uint32_t wm_verify_previous_command_provenance(
    const wm_previous_command_provenance_request *q,
    wm_previous_command_provenance_certificate *out,
    wm_previous_command_provenance_summary *summary) {
  if (!q || !out || !summary || !q->previous || !q->prior_proposal ||
      !q->replay || !q->exact_time)
    return INVALID;
  const void *ps[] = {q->previous, q->prior_proposal, q->replay, q->exact_time};
  const size_t ns[] = {sizeof(*q->previous), sizeof(*q->prior_proposal),
                       sizeof(*q->replay), sizeof(*q->exact_time)};
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)))
    return ALIAS;
  for (size_t i = 0; i < 4; ++i)
    if (overlaps(out, sizeof(*out), ps[i], ns[i]) ||
        overlaps(summary, sizeof(*summary), ps[i], ns[i]))
      return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 112 ||
      q->proposal_only != 1 || !q->provenance_revision || q->reserved0 ||
      q->reserved1 || !q->provenance_evidence_hash || !q->provenance_id ||
      !q->provenance_source_hash || !q->expected_previous_identity ||
      !q->expected_prior_proposal_identity || !q->expected_replay_identity ||
      !q->expected_exact_time_identity || !valid_previous(*q->previous) ||
      !valid_proposal(*q->prior_proposal) || !valid_replay(*q->replay) ||
      !valid_exact(*q->exact_time))
    return INVALID;
  const auto &p = *q->previous;
  const auto &prior = *q->prior_proposal;
  const auto &r = *q->replay;
  const auto &e = *q->exact_time;
  const uint64_t pi = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&p), sizeof(p)),
                 pri = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&prior),
                     sizeof(prior)),
                 ri = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&r), sizeof(r)),
                 ei = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&e), sizeof(e));
  if (!pi || !pri || !ri || !ei || pi != q->expected_previous_identity ||
      pri != q->expected_prior_proposal_identity ||
      ri != q->expected_replay_identity ||
      ei != q->expected_exact_time_identity || r.previous_identity != pi ||
      e.replay_identity != ri || e.replay_id != r.replay_id ||
      e.clock_domain_id != r.clock_domain_id ||
      p.clock_domain_id != r.clock_domain_id ||
      p.sample_time != r.previous_sample_time ||
      p.sample_time >= r.live_sample_time ||
      p.embodiment_id != prior.embodiment_id ||
      p.action_space_id != prior.action_space_id ||
      r.target_embodiment_id != prior.embodiment_id ||
      r.target_action_space_id != prior.action_space_id ||
      prior.context_identity != r.context_identity ||
      prior.live_state_identity != r.live_state_identity)
    return INVALID;
  if (prior.valid) {
    if (p.channel_count != prior.channel_count || !prior.candidate_id ||
        (e.feasible && prior.candidate_id != e.candidate_id))
      return INVALID;
  } else if (p.channel_count || prior.channel_count || prior.candidate_id)
    return INVALID;
  const bool upstream = prior.valid && e.feasible;
  for (uint32_t i = 0; i < p.channel_count; ++i)
    if (p.axis_ids[i] != prior.target_axis_ids[i] ||
        p.axis_units[i] != prior.target_units[i] ||
        p.values[i] != prior.values[i])
      return INVALID;
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 112;
  c.accepted = 1;
  c.status = upstream ? WM_PREVIOUS_COMMAND_PROVENANCE_VERIFIED
                      : WM_PREVIOUS_COMMAND_PROVENANCE_ABSTAINED;
  c.verified = upstream ? 1U : 0U;
  c.abstained = upstream ? 0U : 1U;
  c.provenance_revision = q->provenance_revision;
  c.replay_link = c.exact_time_link = c.clock_match = c.time_match =
      c.embodiment_match = c.action_space_match = c.channel_match =
          c.axis_match = c.unit_match = c.value_match = 1;
  c.provenance_evidence_hash = q->provenance_evidence_hash;
  c.provenance_id = q->provenance_id;
  c.provenance_source_hash = q->provenance_source_hash;
  c.previous_identity = pi;
  c.previous_state_id = p.state_id;
  c.prior_proposal_identity = pri;
  c.prior_proposal_id = prior.calibration_id;
  c.replay_identity = ri;
  c.replay_id = r.replay_id;
  c.exact_time_identity = ei;
  c.exact_time_id = e.receipt_id;
  c.current_candidate_id = e.candidate_id;
  c.context_identity = r.context_identity;
  c.embodiment_id = p.embodiment_id;
  c.action_space_id = p.action_space_id;
  c.live_state_identity = r.live_state_identity;
  c.clock_domain_id = r.clock_domain_id;
  c.previous_sample_time = p.sample_time;
  c.live_sample_time = r.live_sample_time;
  if (upstream)
    c.prior_candidate_id = prior.candidate_id;
  if (prior.valid)
    c.prior_candidate_id = prior.candidate_id;
  wm_previous_command_provenance_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 112;
  s.status = c.status;
  s.accepted = 1;
  s.verified = c.verified;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.provenance_id = c.provenance_id;
  s.prior_candidate_id = c.prior_candidate_id;
  s.current_candidate_id = c.current_candidate_id;
  s.live_state_identity = c.live_state_identity;
  *out = c;
  *summary = s;
  return 0;
}
