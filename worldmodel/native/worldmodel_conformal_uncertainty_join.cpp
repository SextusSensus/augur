#include "worldmodel_conformal_uncertainty_join.h"

#include <cmath>
#include <cstddef>
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_conformal_uncertainty_join_certificate cert_scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}
bool valid_envelope(const wm_measurement_uncertainty_envelope_certificate &e) {
  if (e.struct_size != sizeof(e) || e.abi_version != 115 || e.accepted != 1 ||
      e.status < WM_UNCERTAINTY_ROBUST_WITHIN ||
      e.status > WM_UNCERTAINTY_ABSTAINED || e.reserved0 || !e.envelope_id ||
      !e.residual_identity || !e.residual_id || !e.telemetry_identity ||
      !e.evidence_identity || !e.device_id || !e.session_id ||
      !e.command_sequence_id || !e.embodiment_id || !e.action_space_id ||
      !e.clock_domain_id || e.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS)
    return false;
  if (e.evaluated) {
    if (e.abstained || !e.candidate_id || !e.channel_count ||
        e.status == WM_UNCERTAINTY_ABSTAINED)
      return false;
  } else if (e.status != WM_UNCERTAINTY_ABSTAINED || e.abstained != 1 ||
             e.candidate_id || e.channel_count)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (i < e.channel_count) {
      if (!e.axis_ids[i] || !e.axis_units[i] ||
          !std::isfinite(e.tolerances[i]) || e.tolerances[i] <= 0 ||
          !std::isfinite(e.observed_residuals[i]))
        return false;
    } else if (e.axis_ids[i] || e.axis_units[i] ||
               e.channel_classification[i] || e.tolerances[i] != 0 ||
               e.observed_residuals[i] != 0 ||
               e.measurement_error_lower[i] != 0 ||
               e.measurement_error_upper[i] != 0 ||
               e.true_residual_lower[i] != 0 || e.true_residual_upper[i] != 0)
      return false;
  return true;
}
bool valid_bound(const wm_split_conformal_measurement_bound_certificate &b) {
  if (b.struct_size != sizeof(b) || b.abi_version != 116 || b.accepted != 1 ||
      (b.status != WM_CONFORMAL_BOUND_CALIBRATED &&
       b.status != WM_CONFORMAL_BOUND_ABSTAINED) ||
      !b.calibration_revision || b.source_type < 1 || b.source_type > 3 ||
      !b.sample_count || b.sample_count > WM_MAX_CONFORMAL_CALIBRATION_SCORES ||
      !b.axis_unit || b.split_disjoint != 1 || b.scores_canonical != 1 ||
      b.reserved0 || !b.calibration_id || !b.dataset_id || !b.split_id ||
      !b.sensor_id || !b.embodiment_id || !b.action_space_id || !b.axis_id ||
      !b.alpha_numerator || !b.alpha_denominator || !b.selected_rank)
    return false;
  if (b.calibrated) {
    if (b.status != WM_CONFORMAL_BOUND_CALIBRATED || b.abstained ||
        b.rank_supported != 1 || b.selected_rank > b.sample_count ||
        !std::isfinite(b.symmetric_error_bound) || b.symmetric_error_bound < 0)
      return false;
  } else if (b.status != WM_CONFORMAL_BOUND_ABSTAINED || b.abstained != 1 ||
             b.rank_supported || b.selected_rank <= b.sample_count ||
             b.symmetric_error_bound != 0)
    return false;
  for (uint32_t i = 0; i < WM_MAX_CONFORMAL_CALIBRATION_SCORES; ++i)
    if (i < b.sample_count) {
      if (!std::isfinite(b.sorted_absolute_errors[i]) ||
          b.sorted_absolute_errors[i] < 0 ||
          (i && b.sorted_absolute_errors[i] < b.sorted_absolute_errors[i - 1]))
        return false;
    } else if (b.sorted_absolute_errors[i] != 0)
      return false;
  return true;
}
} // namespace
extern "C" uint32_t
wm_join_conformal_uncertainty(const wm_conformal_uncertainty_join_request *q,
                              wm_conformal_uncertainty_join_certificate *out,
                              wm_conformal_uncertainty_join_summary *summary) {
  if (!q || !out || !summary || !q->envelope || (q->bound_count && !q->bounds))
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->envelope, sizeof(*q->envelope)) ||
      overlaps(summary, sizeof(*summary), q->envelope, sizeof(*q->envelope)))
    return ALIAS;
  if (q->bound_count && (overlaps(out, sizeof(*out), q->bounds,
                                  sizeof(*q->bounds) * q->bound_count) ||
                         overlaps(summary, sizeof(*summary), q->bounds,
                                  sizeof(*q->bounds) * q->bound_count)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 117 ||
      q->proposal_only != 1 || !q->join_revision ||
      q->bound_count > WM_MAX_ROBUST_ACTION_CHANNELS || q->reserved0 ||
      q->reserved1 || q->reserved2 || !q->join_evidence_hash || !q->join_id ||
      !q->join_provenance_hash || !q->expected_envelope_identity ||
      !valid_envelope(*q->envelope))
    return INVALID;
  const auto &e = *q->envelope;
  const uint64_t ei = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&e), sizeof(e));
  if (!ei || ei != q->expected_envelope_identity)
    return INVALID;
  if (e.evaluated) {
    if (q->bound_count != e.channel_count)
      return INVALID;
  } else if (q->bound_count)
    return INVALID;
  for (uint32_t i = q->bound_count; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (q->expected_bound_identities[i])
      return INVALID;
  uint64_t bis[WM_MAX_ROBUST_ACTION_CHANNELS]{},
      bids[WM_MAX_ROBUST_ACTION_CHANNELS]{};
  double qs[WM_MAX_ROBUST_ACTION_CHANNELS]{},
      lo[WM_MAX_ROBUST_ACTION_CHANNELS]{}, hi[WM_MAX_ROBUST_ACTION_CHANNELS]{};
  uint32_t cls[WM_MAX_ROBUST_ACTION_CHANNELS]{};
  bool supported = e.evaluated != 0, all_within = e.evaluated != 0,
       ambiguous = false, outside = false;
  uint64_t dataset = 0, split = 0, sensor = 0;
  for (uint32_t i = 0; i < q->bound_count; ++i) {
    const auto &b = q->bounds[i];
    if (!valid_bound(b))
      return INVALID;
    bis[i] = wm_certificate_content_id(
        reinterpret_cast<const unsigned char *>(&b), sizeof(b));
    if (!bis[i] || bis[i] != q->expected_bound_identities[i] ||
        b.source_type != e.source_type || b.embodiment_id != e.embodiment_id ||
        b.action_space_id != e.action_space_id || b.axis_id != e.axis_ids[i] ||
        b.axis_unit != e.axis_units[i])
      return INVALID;
    if (i) {
      if (b.dataset_id != dataset || b.split_id != split ||
          b.sensor_id != sensor)
        return INVALID;
    } else {
      dataset = b.dataset_id;
      split = b.split_id;
      sensor = b.sensor_id;
    }
    bids[i] = b.calibration_id;
    if (!b.calibrated) {
      supported = false;
      continue;
    }
    qs[i] = b.symmetric_error_bound;
    lo[i] = e.observed_residuals[i] - qs[i];
    hi[i] = e.observed_residuals[i] + qs[i];
    if (!std::isfinite(lo[i]) || !std::isfinite(hi[i]))
      return INVALID;
    const double tau = e.tolerances[i];
    if (lo[i] >= -tau && hi[i] <= tau)
      cls[i] = WM_CONFORMAL_JOIN_ROBUST_WITHIN;
    else if (hi[i] < -tau || lo[i] > tau) {
      cls[i] = WM_CONFORMAL_JOIN_ROBUST_OUTSIDE;
      outside = true;
      all_within = false;
    } else {
      cls[i] = WM_CONFORMAL_JOIN_AMBIGUOUS;
      ambiguous = true;
      all_within = false;
    }
  }
  if (!supported) {
    all_within = ambiguous = outside = false;
    std::memset(cls, 0, sizeof(cls));
    std::memset(qs, 0, sizeof(qs));
    std::memset(lo, 0, sizeof(lo));
    std::memset(hi, 0, sizeof(hi));
  }
  const uint32_t status =
      !supported ? WM_CONFORMAL_JOIN_ABSTAINED
                 : (outside ? WM_CONFORMAL_JOIN_ROBUST_OUTSIDE
                            : (ambiguous ? WM_CONFORMAL_JOIN_AMBIGUOUS
                                         : WM_CONFORMAL_JOIN_ROBUST_WITHIN));
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 117;
  c.accepted = 1;
  c.status = status;
  c.evaluated = supported ? 1U : 0U;
  c.abstained = supported ? 0U : 1U;
  c.join_revision = q->join_revision;
  c.source_type = e.source_type;
  c.channel_count = supported ? e.channel_count : 0;
  c.bound_count = q->bound_count;
  c.all_robust_within = all_within ? 1U : 0U;
  c.any_ambiguous = ambiguous ? 1U : 0U;
  c.any_robust_outside = outside ? 1U : 0U;
  c.complete_axis_join = e.evaluated ? 1U : 0U;
  c.common_calibration_context = q->bound_count ? 1U : 0U;
  c.join_evidence_hash = q->join_evidence_hash;
  c.join_id = q->join_id;
  c.join_provenance_hash = q->join_provenance_hash;
  c.envelope_identity = ei;
  c.envelope_id = e.envelope_id;
  c.residual_identity = e.residual_identity;
  c.residual_id = e.residual_id;
  c.dataset_id = dataset;
  c.split_id = split;
  c.sensor_id = sensor;
  c.device_id = e.device_id;
  c.session_id = e.session_id;
  c.command_sequence_id = e.command_sequence_id;
  c.embodiment_id = e.embodiment_id;
  c.action_space_id = e.action_space_id;
  c.clock_domain_id = e.clock_domain_id;
  c.measured_time = e.measured_time;
  std::memcpy(c.bound_identities, bis, sizeof(c.bound_identities));
  std::memcpy(c.bound_ids, bids, sizeof(c.bound_ids));
  if (supported) {
    c.candidate_id = e.candidate_id;
    std::memcpy(c.axis_ids, e.axis_ids, sizeof(c.axis_ids));
    std::memcpy(c.axis_units, e.axis_units, sizeof(c.axis_units));
    std::memcpy(c.channel_classification, cls,
                sizeof(c.channel_classification));
    std::memcpy(c.observed_residuals, e.observed_residuals,
                sizeof(c.observed_residuals));
    std::memcpy(c.tolerances, e.tolerances, sizeof(c.tolerances));
    std::memcpy(c.conformal_bounds, qs, sizeof(c.conformal_bounds));
    std::memcpy(c.true_residual_lower, lo, sizeof(c.true_residual_lower));
    std::memcpy(c.true_residual_upper, hi, sizeof(c.true_residual_upper));
  }
  wm_conformal_uncertainty_join_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 117;
  s.status = c.status;
  s.accepted = 1;
  s.evaluated = c.evaluated;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.source_type = c.source_type;
  s.channel_count = c.channel_count;
  s.bound_count = c.bound_count;
  s.all_robust_within = c.all_robust_within;
  s.any_ambiguous = c.any_ambiguous;
  s.any_robust_outside = c.any_robust_outside;
  s.join_id = c.join_id;
  s.dataset_id = c.dataset_id;
  s.split_id = c.split_id;
  s.sensor_id = c.sensor_id;
  s.candidate_id = c.candidate_id;
  *out = c;
  *summary = s;
  return 0;
}
