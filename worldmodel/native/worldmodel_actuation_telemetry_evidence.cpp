#include "worldmodel_actuation_telemetry_evidence.h"

#include <cmath>
#include <cstddef>
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_actuation_telemetry_evidence_certificate cert_scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}
bool valid_previous(const wm_timestamped_previous_command_state &p) {
  if (p.struct_size != sizeof(p) || p.abi_version != 110 ||
      p.proposal_only != 1 || !p.state_revision ||
      p.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS || p.reserved0 ||
      p.reserved1 || !p.state_id || !p.clock_domain_id || !p.embodiment_id ||
      !p.action_space_id)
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
      c.reserved0 || !c.calibration_id || !c.context_identity ||
      !c.embodiment_id || !c.action_space_id || !c.live_state_identity ||
      c.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS)
    return false;
  if (c.valid) {
    if (c.status != WM_ROBUST_CALIBRATION_VALID || c.abstained ||
        !c.candidate_id || !c.channel_count)
      return false;
  } else if (c.status != WM_ROBUST_CALIBRATION_ABSTAINED || c.abstained != 1 ||
             c.candidate_id || c.channel_count)
    return false;
  return true;
}
bool valid_command(const wm_previous_command_provenance_certificate &c) {
  return c.struct_size == sizeof(c) && c.abi_version == 112 &&
         c.accepted == 1 &&
         (c.status == WM_PREVIOUS_COMMAND_PROVENANCE_VERIFIED ||
          c.status == WM_PREVIOUS_COMMAND_PROVENANCE_ABSTAINED) &&
         !c.reserved0 && c.provenance_id && c.previous_identity &&
         c.prior_proposal_identity && c.replay_identity &&
         c.exact_time_identity && c.context_identity && c.embodiment_id &&
         c.action_space_id && c.live_state_identity && c.clock_domain_id &&
         c.live_sample_time > c.previous_sample_time &&
         ((c.verified == 1 &&
           c.status == WM_PREVIOUS_COMMAND_PROVENANCE_VERIFIED &&
           !c.abstained && c.prior_candidate_id && c.current_candidate_id) ||
          (c.verified == 0 &&
           c.status == WM_PREVIOUS_COMMAND_PROVENANCE_ABSTAINED &&
           c.abstained == 1));
}
bool valid_telemetry(const wm_actuation_telemetry_record &t) {
  if (t.struct_size != sizeof(t) || t.abi_version != 113 ||
      t.proposal_only != 1 || !t.telemetry_revision ||
      t.source_type < WM_TELEMETRY_SOURCE_HARDWARE ||
      t.source_type > WM_TELEMETRY_SOURCE_VIRTUAL_EXPERIENCE ||
      t.transmitted > 1 || t.accepted_by_device > 1 || t.attempted > 1 ||
      t.measured > 1 || t.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS ||
      t.reserved0 || t.reserved1 || !t.telemetry_evidence_hash ||
      !t.telemetry_id || !t.telemetry_provenance_hash || !t.device_id ||
      !t.session_id || !t.command_sequence_id || !t.clock_domain_id ||
      !t.embodiment_id || !t.action_space_id)
    return false;
  if (t.accepted_by_device > t.transmitted ||
      t.attempted > t.accepted_by_device || t.measured > t.attempted)
    return false;
  if ((t.transmitted && !t.transmitted_time) ||
      (!t.transmitted && t.transmitted_time) ||
      (t.accepted_by_device && !t.accepted_time) ||
      (!t.accepted_by_device && t.accepted_time) ||
      (t.attempted && !t.attempted_time) ||
      (!t.attempted && t.attempted_time) || (t.measured && !t.measured_time) ||
      (!t.measured && t.measured_time))
    return false;
  if ((t.accepted_by_device && t.accepted_time < t.transmitted_time) ||
      (t.attempted && t.attempted_time < t.accepted_time) ||
      (t.measured && t.measured_time < t.attempted_time))
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (i < t.channel_count) {
      if (!t.axis_ids[i] || !t.axis_units[i] ||
          !std::isfinite(t.commanded_values[i]) ||
          (t.measured && !std::isfinite(t.measured_values[i])) ||
          (!t.measured && t.measured_values[i] != 0))
        return false;
    } else if (t.axis_ids[i] || t.axis_units[i] || t.commanded_values[i] != 0 ||
               t.measured_values[i] != 0)
      return false;
  return true;
}
} // namespace
extern "C" uint32_t wm_ingest_actuation_telemetry_evidence(
    const wm_actuation_telemetry_evidence_request *q,
    wm_actuation_telemetry_evidence_certificate *out,
    wm_actuation_telemetry_evidence_summary *summary) {
  if (!q || !out || !summary || !q->telemetry || !q->command_provenance ||
      !q->previous || !q->prior_proposal)
    return INVALID;
  const void *ps[] = {q->telemetry, q->command_provenance, q->previous,
                      q->prior_proposal};
  const size_t ns[] = {sizeof(*q->telemetry), sizeof(*q->command_provenance),
                       sizeof(*q->previous), sizeof(*q->prior_proposal)};
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)))
    return ALIAS;
  for (size_t i = 0; i < 4; ++i)
    if (overlaps(out, sizeof(*out), ps[i], ns[i]) ||
        overlaps(summary, sizeof(*summary), ps[i], ns[i]))
      return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 113 ||
      q->proposal_only != 1 || !q->evidence_revision || q->reserved0 ||
      q->reserved1 || !q->evidence_hash || !q->evidence_id ||
      !q->evidence_provenance_hash || !q->expected_telemetry_identity ||
      !q->expected_command_provenance_identity ||
      !q->expected_previous_identity || !q->expected_prior_proposal_identity ||
      !valid_telemetry(*q->telemetry) ||
      !valid_command(*q->command_provenance) || !valid_previous(*q->previous) ||
      !valid_proposal(*q->prior_proposal))
    return INVALID;
  const auto &t = *q->telemetry;
  const auto &c0 = *q->command_provenance;
  const auto &p = *q->previous;
  const auto &prior = *q->prior_proposal;
  const uint64_t ti = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&t), sizeof(t)),
                 ci = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&c0), sizeof(c0)),
                 pi = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&p), sizeof(p)),
                 pri = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&prior),
                     sizeof(prior));
  if (!ti || !ci || !pi || !pri || ti != q->expected_telemetry_identity ||
      ci != q->expected_command_provenance_identity ||
      pi != q->expected_previous_identity ||
      pri != q->expected_prior_proposal_identity ||
      c0.previous_identity != pi || c0.prior_proposal_identity != pri ||
      t.clock_domain_id != p.clock_domain_id ||
      t.clock_domain_id != c0.clock_domain_id ||
      t.embodiment_id != p.embodiment_id ||
      t.action_space_id != p.action_space_id ||
      t.embodiment_id != prior.embodiment_id ||
      t.action_space_id != prior.action_space_id)
    return INVALID;
  const bool has_command = c0.prior_candidate_id != 0;
  if (has_command) {
    if (!prior.valid || t.candidate_id != c0.prior_candidate_id ||
        t.candidate_id != prior.candidate_id ||
        t.channel_count != p.channel_count ||
        t.channel_count != prior.channel_count)
      return INVALID;
    if (t.transmitted && t.transmitted_time < p.sample_time)
      return INVALID;
  } else if (t.candidate_id || t.channel_count || t.transmitted ||
             t.accepted_by_device || t.attempted || t.measured)
    return INVALID;
  for (uint32_t i = 0; i < t.channel_count; ++i)
    if (t.axis_ids[i] != p.axis_ids[i] ||
        t.axis_ids[i] != prior.target_axis_ids[i] ||
        t.axis_units[i] != p.axis_units[i] ||
        t.axis_units[i] != prior.target_units[i] ||
        t.commanded_values[i] != p.values[i] ||
        t.commanded_values[i] != prior.values[i])
      return INVALID;
  const bool complete = has_command && t.measured;
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 113;
  c.accepted = 1;
  c.status =
      complete ? WM_TELEMETRY_EVIDENCE_COMPLETE : WM_TELEMETRY_EVIDENCE_PARTIAL;
  c.complete = complete ? 1U : 0U;
  c.abstained = complete ? 0U : 1U;
  c.evidence_revision = q->evidence_revision;
  c.source_type = t.source_type;
  c.transmitted = t.transmitted;
  c.accepted_by_device = t.accepted_by_device;
  c.attempted = t.attempted;
  c.measured = t.measured;
  c.stage_order_valid = c.command_match = c.source_preserved = 1;
  c.evidence_hash = q->evidence_hash;
  c.evidence_id = q->evidence_id;
  c.evidence_provenance_hash = q->evidence_provenance_hash;
  c.telemetry_identity = ti;
  c.telemetry_id = t.telemetry_id;
  c.command_provenance_identity = ci;
  c.command_provenance_id = c0.provenance_id;
  c.previous_identity = pi;
  c.previous_state_id = p.state_id;
  c.prior_proposal_identity = pri;
  c.prior_proposal_id = prior.calibration_id;
  c.device_id = t.device_id;
  c.session_id = t.session_id;
  c.command_sequence_id = t.command_sequence_id;
  c.clock_domain_id = t.clock_domain_id;
  c.embodiment_id = t.embodiment_id;
  c.action_space_id = t.action_space_id;
  c.live_state_identity = c0.live_state_identity;
  c.transmitted_time = t.transmitted_time;
  c.accepted_time = t.accepted_time;
  c.attempted_time = t.attempted_time;
  c.measured_time = t.measured_time;
  if (has_command)
    c.candidate_id = t.candidate_id;
  wm_actuation_telemetry_evidence_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 113;
  s.status = c.status;
  s.accepted = 1;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.source_type = c.source_type;
  s.transmitted_reported = c.transmitted;
  s.device_acceptance_reported = c.accepted_by_device;
  s.attempt_reported = c.attempted;
  s.measurement_reported = c.measured;
  s.evidence_id = c.evidence_id;
  s.device_id = c.device_id;
  s.session_id = c.session_id;
  s.command_sequence_id = c.command_sequence_id;
  s.candidate_id = c.candidate_id;
  *out = c;
  *summary = s;
  return 0;
}
