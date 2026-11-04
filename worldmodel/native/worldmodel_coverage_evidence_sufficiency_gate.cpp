#include "worldmodel_coverage_evidence_sufficiency_gate.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>
#include <limits>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_coverage_evidence_sufficiency_gate_certificate cert_scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}
bool close(double a, double b) {
  const double scale = std::max({1.0, std::fabs(a), std::fabs(b)});
  return std::isfinite(a) && std::isfinite(b) &&
         std::fabs(a - b) <=
             8.0 * std::numeric_limits<double>::epsilon() * scale;
}
bool valid_bound(const wm_simultaneous_coverage_lower_bound_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 120 || c.accepted != 1 ||
      (c.status != WM_SIMULTANEOUS_COVERAGE_BOUNDED &&
       c.status != WM_SIMULTANEOUS_COVERAGE_ABSTAINED) ||
      !c.bound_revision || c.axis_count > WM_MAX_ROBUST_ACTION_CHANNELS ||
      c.source_type < 1 || c.source_type > 3 ||
      c.method != WM_COVERAGE_BOUND_HOEFFDING_BONFERRONI ||
      c.iid_bernoulli_assumed != 1 || c.iid_proven ||
      c.cross_axis_independence_required || c.reserved0 || c.reserved1 ||
      !c.bound_id || !c.assumption_declaration_id || !c.audit_join_identity ||
      !c.audit_join_id || !c.family_delta_numerator ||
      !c.family_delta_denominator ||
      c.family_delta_numerator >= c.family_delta_denominator ||
      std::gcd(c.family_delta_numerator, c.family_delta_denominator) != 1)
    return false;
  const double delta = static_cast<double>(c.family_delta_numerator) /
                       static_cast<double>(c.family_delta_denominator);
  if (!close(c.family_delta, delta) || !close(c.confidence_level, 1.0 - delta))
    return false;
  uint32_t weakest = 0;
  bool any_empty = false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (i < c.axis_count) {
      if (!c.axis_ids[i] || c.covered_counts[i] > c.trial_counts[i])
        return false;
      if (!c.trial_counts[i])
        any_empty = true;
      if (c.bounded) {
        if (!c.trial_counts[i])
          return false;
        const double empirical = static_cast<double>(c.covered_counts[i]) /
                                 static_cast<double>(c.trial_counts[i]);
        const double log_term =
            std::log(static_cast<double>(c.axis_count)) +
            std::log(static_cast<double>(c.family_delta_denominator)) -
            std::log(static_cast<double>(c.family_delta_numerator));
        const double radius = std::sqrt(
            log_term / (2.0 * static_cast<double>(c.trial_counts[i])));
        const double lower = empirical > radius ? empirical - radius : 0.0;
        if (!close(c.empirical_coverages[i], empirical) ||
            !close(c.hoeffding_radii[i], radius) ||
            !close(c.lower_bounds[i], lower))
          return false;
        if (i && (lower < c.lower_bounds[weakest] ||
                  (lower == c.lower_bounds[weakest] &&
                   c.axis_ids[i] < c.axis_ids[weakest])))
          weakest = i;
      } else if (c.empirical_coverages[i] != 0 || c.hoeffding_radii[i] != 0 ||
                 c.lower_bounds[i] != 0)
        return false;
    } else if (c.axis_ids[i] || c.covered_counts[i] || c.trial_counts[i] ||
               c.empirical_coverages[i] != 0 || c.hoeffding_radii[i] != 0 ||
               c.lower_bounds[i] != 0)
      return false;
  if (c.bounded) {
    if (c.status != WM_SIMULTANEOUS_COVERAGE_BOUNDED || c.abstained ||
        !c.axis_count || any_empty || c.simultaneous_conditional_bound != 1 ||
        c.weakest_axis_id != c.axis_ids[weakest] ||
        !close(c.weakest_lower_bound, c.lower_bounds[weakest]))
      return false;
  } else if (c.status != WM_SIMULTANEOUS_COVERAGE_ABSTAINED ||
             c.abstained != 1 || c.simultaneous_conditional_bound ||
             c.weakest_axis_id || c.weakest_lower_bound != 0)
    return false;
  return true;
}
} // namespace
extern "C" uint32_t wm_gate_coverage_evidence_sufficiency(
    const wm_coverage_evidence_sufficiency_gate_request *q,
    wm_coverage_evidence_sufficiency_gate_certificate *out,
    wm_coverage_evidence_sufficiency_gate_summary *summary) {
  if (!q || !out || !summary || !q->coverage_bound)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->coverage_bound,
               sizeof(*q->coverage_bound)) ||
      overlaps(summary, sizeof(*summary), q->coverage_bound,
               sizeof(*q->coverage_bound)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 121 ||
      q->proposal_only != 1 || !q->gate_revision || q->reserved0 ||
      q->reserved1 || q->reserved2 || q->reserved3 || !q->gate_evidence_hash ||
      !q->gate_id || !q->gate_provenance_hash || !q->threshold_policy_id ||
      !q->threshold_evidence_hash || !q->threshold_numerator ||
      !q->threshold_denominator ||
      q->threshold_numerator >= q->threshold_denominator ||
      std::gcd(q->threshold_numerator, q->threshold_denominator) != 1 ||
      !q->expected_coverage_bound_identity || !valid_bound(*q->coverage_bound))
    return INVALID;
  const auto &b = *q->coverage_bound;
  const uint64_t bi = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&b), sizeof(b));
  if (!bi || bi != q->expected_coverage_bound_identity)
    return INVALID;
  const double threshold = static_cast<double>(q->threshold_numerator) /
                           static_cast<double>(q->threshold_denominator);
  if (!std::isfinite(threshold) || threshold <= 0 || threshold >= 1)
    return INVALID;
  const bool evaluated = b.bounded != 0;
  const double margin = evaluated ? b.weakest_lower_bound - threshold : 0.0;
  if (evaluated && !std::isfinite(margin))
    return INVALID;
  const bool sufficient =
      evaluated && margin >= -WM_COVERAGE_THRESHOLD_COMPARISON_TOLERANCE;
  const uint32_t status =
      !evaluated ? WM_COVERAGE_EVIDENCE_ABSTAINED
                 : (sufficient ? WM_COVERAGE_EVIDENCE_SUFFICIENT
                               : WM_COVERAGE_EVIDENCE_INSUFFICIENT);
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 121;
  c.accepted = 1;
  c.status = status;
  c.evaluated = evaluated ? 1U : 0U;
  c.abstained = evaluated ? 0U : 1U;
  c.gate_revision = q->gate_revision;
  c.axis_count = b.axis_count;
  c.source_type = b.source_type;
  c.all_axes_meet_threshold = sufficient ? 1U : 0U;
  c.conditional_on_iid = evaluated ? 1U : 0U;
  c.threshold_policy_valid = 1;
  c.gate_evidence_hash = q->gate_evidence_hash;
  c.gate_id = q->gate_id;
  c.gate_provenance_hash = q->gate_provenance_hash;
  c.threshold_policy_id = q->threshold_policy_id;
  c.threshold_evidence_hash = q->threshold_evidence_hash;
  c.coverage_bound_identity = bi;
  c.coverage_bound_id = b.bound_id;
  c.assumption_declaration_id = b.assumption_declaration_id;
  c.family_delta_numerator = b.family_delta_numerator;
  c.family_delta_denominator = b.family_delta_denominator;
  c.threshold_numerator = q->threshold_numerator;
  c.threshold_denominator = q->threshold_denominator;
  c.limiting_axis_id = evaluated ? b.weakest_axis_id : 0;
  c.threshold = threshold;
  c.comparison_tolerance = WM_COVERAGE_THRESHOLD_COMPARISON_TOLERANCE;
  c.weakest_lower_bound = evaluated ? b.weakest_lower_bound : 0;
  c.signed_margin = margin;
  wm_coverage_evidence_sufficiency_gate_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 121;
  s.status = c.status;
  s.accepted = 1;
  s.evaluated = c.evaluated;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.axis_count = c.axis_count;
  s.all_axes_meet_threshold = c.all_axes_meet_threshold;
  s.conditional_on_iid = c.conditional_on_iid;
  s.gate_id = c.gate_id;
  s.coverage_bound_id = c.coverage_bound_id;
  s.limiting_axis_id = c.limiting_axis_id;
  s.threshold = c.threshold;
  s.weakest_lower_bound = c.weakest_lower_bound;
  s.signed_margin = c.signed_margin;
  *out = c;
  *summary = s;
  return 0;
}
