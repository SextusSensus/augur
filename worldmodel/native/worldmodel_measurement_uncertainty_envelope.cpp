#include "worldmodel_measurement_uncertainty_envelope.h"

#include <cmath>
#include <cstddef>
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_measurement_uncertainty_envelope_certificate cert_scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}
bool valid_residual(const wm_actuation_tracking_residual_certificate &r) {
  if (r.struct_size != sizeof(r) || r.abi_version != 114 || r.accepted != 1 ||
      (r.status < WM_TRACKING_WITHIN_TOLERANCE ||
       r.status > WM_TRACKING_RESIDUAL_ABSTAINED) ||
      r.reserved0 || r.reserved1 || !r.residual_id || !r.telemetry_identity ||
      !r.evidence_identity || !r.device_id || !r.session_id ||
      !r.command_sequence_id || !r.embodiment_id || !r.action_space_id ||
      !r.clock_domain_id || r.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS)
    return false;
  if (r.evaluated) {
    if (r.abstained || !r.candidate_id || !r.channel_count ||
        r.status == WM_TRACKING_RESIDUAL_ABSTAINED)
      return false;
  } else if (r.status != WM_TRACKING_RESIDUAL_ABSTAINED || r.abstained != 1 ||
             r.candidate_id || r.channel_count)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (i < r.channel_count) {
      if (!r.axis_ids[i] || !r.axis_units[i] ||
          !std::isfinite(r.tolerances[i]) || r.tolerances[i] <= 0 ||
          !std::isfinite(r.signed_residuals[i]))
        return false;
    } else if (r.axis_ids[i] || r.axis_units[i] || r.commanded_values[i] != 0 ||
               r.measured_values[i] != 0 || r.tolerances[i] != 0 ||
               r.signed_residuals[i] != 0 || r.normalized_residuals[i] != 0)
      return false;
  return true;
}
} // namespace
extern "C" uint32_t wm_propagate_measurement_uncertainty_envelope(
    const wm_measurement_uncertainty_envelope_request *q,
    wm_measurement_uncertainty_envelope_certificate *out,
    wm_measurement_uncertainty_envelope_summary *summary) {
  if (!q || !out || !summary || !q->residual)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->residual, sizeof(*q->residual)) ||
      overlaps(summary, sizeof(*summary), q->residual, sizeof(*q->residual)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 115 ||
      q->proposal_only != 1 || !q->envelope_revision ||
      q->channel_count > WM_MAX_ROBUST_ACTION_CHANNELS || q->reserved0 ||
      q->reserved1 || q->reserved2 || !q->envelope_evidence_hash ||
      !q->envelope_id || !q->envelope_provenance_hash ||
      !q->expected_residual_identity || !valid_residual(*q->residual))
    return INVALID;
  const auto &r = *q->residual;
  const uint64_t ri = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&r), sizeof(r));
  if (!ri || ri != q->expected_residual_identity)
    return INVALID;
  if (r.evaluated) {
    if (q->channel_count != r.channel_count)
      return INVALID;
  } else if (q->channel_count)
    return INVALID;
  double lo[WM_MAX_ROBUST_ACTION_CHANNELS]{},
      hi[WM_MAX_ROBUST_ACTION_CHANNELS]{};
  uint32_t cls[WM_MAX_ROBUST_ACTION_CHANNELS]{};
  bool all_within = r.evaluated != 0, ambiguous = false, outside = false;
  for (uint32_t i = 0; i < q->channel_count; ++i) {
    const double bl = q->measurement_error_lower[i],
                 bu = q->measurement_error_upper[i];
    if (!std::isfinite(bl) || !std::isfinite(bu) || bl > bu)
      return INVALID;
    lo[i] = r.signed_residuals[i] - bu;
    hi[i] = r.signed_residuals[i] - bl;
    if (!std::isfinite(lo[i]) || !std::isfinite(hi[i]))
      return INVALID;
    const double tau = r.tolerances[i];
    if (lo[i] >= -tau && hi[i] <= tau)
      cls[i] = WM_UNCERTAINTY_ROBUST_WITHIN;
    else if (hi[i] < -tau || lo[i] > tau) {
      cls[i] = WM_UNCERTAINTY_ROBUST_OUTSIDE;
      outside = true;
      all_within = false;
    } else {
      cls[i] = WM_UNCERTAINTY_AMBIGUOUS;
      ambiguous = true;
      all_within = false;
    }
  }
  for (uint32_t i = q->channel_count; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (q->measurement_error_lower[i] != 0 ||
        q->measurement_error_upper[i] != 0)
      return INVALID;
  uint32_t status =
      !r.evaluated ? WM_UNCERTAINTY_ABSTAINED
                   : (outside ? WM_UNCERTAINTY_ROBUST_OUTSIDE
                              : (ambiguous ? WM_UNCERTAINTY_AMBIGUOUS
                                           : WM_UNCERTAINTY_ROBUST_WITHIN));
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 115;
  c.accepted = 1;
  c.status = status;
  c.evaluated = r.evaluated;
  c.abstained = r.evaluated ? 0U : 1U;
  c.envelope_revision = q->envelope_revision;
  c.source_type = r.source_type;
  c.channel_count = r.evaluated ? r.channel_count : 0;
  c.all_robust_within = all_within ? 1U : 0U;
  c.any_ambiguous = ambiguous ? 1U : 0U;
  c.any_robust_outside = outside ? 1U : 0U;
  c.envelope_evidence_hash = q->envelope_evidence_hash;
  c.envelope_id = q->envelope_id;
  c.envelope_provenance_hash = q->envelope_provenance_hash;
  c.residual_identity = ri;
  c.residual_id = r.residual_id;
  c.telemetry_identity = r.telemetry_identity;
  c.evidence_identity = r.evidence_identity;
  c.device_id = r.device_id;
  c.session_id = r.session_id;
  c.command_sequence_id = r.command_sequence_id;
  c.embodiment_id = r.embodiment_id;
  c.action_space_id = r.action_space_id;
  c.clock_domain_id = r.clock_domain_id;
  c.measured_time = r.measured_time;
  if (r.evaluated) {
    c.candidate_id = r.candidate_id;
    std::memcpy(c.axis_ids, r.axis_ids, sizeof(c.axis_ids));
    std::memcpy(c.axis_units, r.axis_units, sizeof(c.axis_units));
    std::memcpy(c.channel_classification, cls,
                sizeof(c.channel_classification));
    std::memcpy(c.tolerances, r.tolerances, sizeof(c.tolerances));
    std::memcpy(c.observed_residuals, r.signed_residuals,
                sizeof(c.observed_residuals));
    std::memcpy(c.measurement_error_lower, q->measurement_error_lower,
                sizeof(c.measurement_error_lower));
    std::memcpy(c.measurement_error_upper, q->measurement_error_upper,
                sizeof(c.measurement_error_upper));
    std::memcpy(c.true_residual_lower, lo, sizeof(c.true_residual_lower));
    std::memcpy(c.true_residual_upper, hi, sizeof(c.true_residual_upper));
  }
  wm_measurement_uncertainty_envelope_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 115;
  s.status = c.status;
  s.accepted = 1;
  s.evaluated = c.evaluated;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.source_type = c.source_type;
  s.channel_count = c.channel_count;
  s.all_robust_within = c.all_robust_within;
  s.any_ambiguous = c.any_ambiguous;
  s.any_robust_outside = c.any_robust_outside;
  s.envelope_id = c.envelope_id;
  s.device_id = c.device_id;
  s.session_id = c.session_id;
  s.command_sequence_id = c.command_sequence_id;
  s.candidate_id = c.candidate_id;
  *out = c;
  *summary = s;
  return 0;
}
