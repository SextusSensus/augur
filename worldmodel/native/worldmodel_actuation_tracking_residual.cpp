#include "worldmodel_actuation_tracking_residual.h"

#include <cmath>
#include <cstddef>
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_actuation_tracking_residual_certificate cert_scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}
bool valid_telemetry(const wm_actuation_telemetry_record &t) {
  if (t.struct_size != sizeof(t) || t.abi_version != 113 ||
      t.proposal_only != 1 || !t.telemetry_revision || t.source_type < 1 ||
      t.source_type > 3 || t.transmitted > 1 || t.accepted_by_device > 1 ||
      t.attempted > 1 || t.measured > 1 ||
      t.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS || t.reserved0 ||
      t.reserved1 || !t.telemetry_id || !t.device_id || !t.session_id ||
      !t.command_sequence_id || !t.clock_domain_id || !t.embodiment_id ||
      !t.action_space_id || t.accepted_by_device > t.transmitted ||
      t.attempted > t.accepted_by_device || t.measured > t.attempted)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (i < t.channel_count) {
      if (!t.axis_ids[i] || !t.axis_units[i] ||
          !std::isfinite(t.commanded_values[i]) ||
          (t.measured && !std::isfinite(t.measured_values[i])))
        return false;
    } else if (t.axis_ids[i] || t.axis_units[i] || t.commanded_values[i] != 0 ||
               t.measured_values[i] != 0)
      return false;
  return true;
}
bool valid_evidence(const wm_actuation_telemetry_evidence_certificate &e) {
  return e.struct_size == sizeof(e) && e.abi_version == 113 &&
         e.accepted == 1 &&
         (e.status == WM_TELEMETRY_EVIDENCE_COMPLETE ||
          e.status == WM_TELEMETRY_EVIDENCE_PARTIAL) &&
         !e.reserved0 && e.stage_order_valid == 1 && e.command_match == 1 &&
         e.source_preserved == 1 && e.telemetry_identity && e.telemetry_id &&
         e.command_provenance_identity && e.previous_identity &&
         e.prior_proposal_identity && e.device_id && e.session_id &&
         e.command_sequence_id && e.clock_domain_id && e.embodiment_id &&
         e.action_space_id &&
         ((e.complete == 1 && e.status == WM_TELEMETRY_EVIDENCE_COMPLETE &&
           !e.abstained && e.measured == 1 && e.candidate_id) ||
          (e.complete == 0 && e.status == WM_TELEMETRY_EVIDENCE_PARTIAL &&
           e.abstained == 1));
}
} // namespace
extern "C" uint32_t wm_evaluate_actuation_tracking_residual(
    const wm_actuation_tracking_residual_request *q,
    wm_actuation_tracking_residual_certificate *out,
    wm_actuation_tracking_residual_summary *summary) {
  if (!q || !out || !summary || !q->telemetry || !q->evidence)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->telemetry, sizeof(*q->telemetry)) ||
      overlaps(summary, sizeof(*summary), q->telemetry,
               sizeof(*q->telemetry)) ||
      overlaps(out, sizeof(*out), q->evidence, sizeof(*q->evidence)) ||
      overlaps(summary, sizeof(*summary), q->evidence, sizeof(*q->evidence)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 114 ||
      q->proposal_only != 1 || !q->residual_revision ||
      q->channel_count > WM_MAX_ROBUST_ACTION_CHANNELS || q->reserved0 ||
      q->reserved1 || q->reserved2 || !q->residual_evidence_hash ||
      !q->residual_id || !q->residual_provenance_hash ||
      !q->expected_telemetry_identity || !q->expected_evidence_identity ||
      !valid_telemetry(*q->telemetry) || !valid_evidence(*q->evidence))
    return INVALID;
  const auto &t = *q->telemetry;
  const auto &e = *q->evidence;
  const uint64_t ti = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&t), sizeof(t)),
                 ei = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&e), sizeof(e));
  if (!ti || !ei || ti != q->expected_telemetry_identity ||
      ei != q->expected_evidence_identity || e.telemetry_identity != ti ||
      e.telemetry_id != t.telemetry_id || e.source_type != t.source_type ||
      e.device_id != t.device_id || e.session_id != t.session_id ||
      e.command_sequence_id != t.command_sequence_id ||
      e.clock_domain_id != t.clock_domain_id ||
      e.embodiment_id != t.embodiment_id ||
      e.action_space_id != t.action_space_id)
    return INVALID;
  if (e.complete) {
    if (q->channel_count != t.channel_count || !t.measured ||
        !t.channel_count || e.candidate_id != t.candidate_id)
      return INVALID;
  } else if (q->channel_count)
    return INVALID;
  double residuals[WM_MAX_ROBUST_ACTION_CHANNELS]{},
      normalized[WM_MAX_ROBUST_ACTION_CHANNELS]{};
  bool within = e.complete != 0;
  for (uint32_t i = 0; i < q->channel_count; ++i) {
    if (!std::isfinite(q->tolerances[i]) || q->tolerances[i] <= 0)
      return INVALID;
    residuals[i] = t.measured_values[i] - t.commanded_values[i];
    normalized[i] = std::abs(residuals[i]) / q->tolerances[i];
    if (!std::isfinite(residuals[i]) || !std::isfinite(normalized[i]))
      return INVALID;
    if (std::abs(residuals[i]) > q->tolerances[i])
      within = false;
  }
  for (uint32_t i = q->channel_count; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (q->tolerances[i] != 0)
      return INVALID;
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 114;
  c.accepted = 1;
  c.status = !e.complete ? WM_TRACKING_RESIDUAL_ABSTAINED
                         : (within ? WM_TRACKING_WITHIN_TOLERANCE
                                   : WM_TRACKING_OUTSIDE_TOLERANCE);
  c.evaluated = e.complete ? 1U : 0U;
  c.within_tolerance = within ? 1U : 0U;
  c.abstained = e.complete ? 0U : 1U;
  c.residual_revision = q->residual_revision;
  c.source_type = t.source_type;
  c.channel_count = e.complete ? t.channel_count : 0;
  c.residual_evidence_hash = q->residual_evidence_hash;
  c.residual_id = q->residual_id;
  c.residual_provenance_hash = q->residual_provenance_hash;
  c.telemetry_identity = ti;
  c.telemetry_id = t.telemetry_id;
  c.evidence_identity = ei;
  c.evidence_id = e.evidence_id;
  c.device_id = t.device_id;
  c.session_id = t.session_id;
  c.command_sequence_id = t.command_sequence_id;
  c.embodiment_id = t.embodiment_id;
  c.action_space_id = t.action_space_id;
  c.clock_domain_id = t.clock_domain_id;
  c.measured_time = t.measured_time;
  if (e.complete) {
    c.candidate_id = t.candidate_id;
    std::memcpy(c.axis_ids, t.axis_ids, sizeof(c.axis_ids));
    std::memcpy(c.axis_units, t.axis_units, sizeof(c.axis_units));
    std::memcpy(c.commanded_values, t.commanded_values,
                sizeof(c.commanded_values));
    std::memcpy(c.measured_values, t.measured_values,
                sizeof(c.measured_values));
    std::memcpy(c.tolerances, q->tolerances, sizeof(c.tolerances));
    std::memcpy(c.signed_residuals, residuals, sizeof(c.signed_residuals));
    std::memcpy(c.normalized_residuals, normalized,
                sizeof(c.normalized_residuals));
  }
  wm_actuation_tracking_residual_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 114;
  s.status = c.status;
  s.accepted = 1;
  s.evaluated = c.evaluated;
  s.within_tolerance = c.within_tolerance;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.source_type = c.source_type;
  s.channel_count = c.channel_count;
  s.residual_id = c.residual_id;
  s.device_id = c.device_id;
  s.session_id = c.session_id;
  s.command_sequence_id = c.command_sequence_id;
  s.candidate_id = c.candidate_id;
  *out = c;
  *summary = s;
  return 0;
}
