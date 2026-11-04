#include "worldmodel_coverage_gate_context_reconstruction.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>
#include <limits>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_coverage_gate_context_reconstruction_certificate cert_scratch;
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
bool valid_audit(const wm_multiaxis_coverage_audit_join_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 119 || c.accepted != 1 ||
      (c.status != WM_MULTIAXIS_COVERAGE_JOINED &&
       c.status != WM_MULTIAXIS_COVERAGE_ABSTAINED) ||
      !c.join_revision || !c.axis_count ||
      c.axis_count > WM_MAX_ROBUST_ACTION_CHANNELS || c.source_type < 1 ||
      c.source_type > 3 || c.complete_axis_join != 1 ||
      c.common_audit_context != 1 || c.reserved0 || c.reserved1 || !c.join_id ||
      !c.conformal_join_identity || !c.conformal_join_id ||
      !c.audit_dataset_id || !c.audit_split_id || !c.audit_partition_id ||
      !c.sensor_id || !c.embodiment_id || !c.action_space_id)
    return false;
  bool any_empty = false;
  uint32_t weakest = 0;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (i < c.axis_count) {
      if (!c.audit_identities[i] || !c.audit_ids[i] || !c.bound_identities[i] ||
          !c.axis_ids[i] || !c.axis_units[i] ||
          c.covered_counts[i] > c.trial_counts[i])
        return false;
      if (!c.trial_counts[i]) {
        if (c.covered_counts[i] || c.coverage_numerators[i] ||
            c.coverage_denominators[i])
          return false;
        any_empty = true;
      } else {
        const uint64_t g = std::gcd(c.covered_counts[i], c.trial_counts[i]);
        if (c.coverage_numerators[i] != c.covered_counts[i] / g ||
            c.coverage_denominators[i] != c.trial_counts[i] / g)
          return false;
        if (!any_empty) {
          const uint64_t left = c.coverage_numerators[i] *
                                c.coverage_denominators[weakest],
                         right = c.coverage_numerators[weakest] *
                                 c.coverage_denominators[i];
          if (i && (left < right ||
                    (left == right && c.axis_ids[i] < c.axis_ids[weakest])))
            weakest = i;
        }
      }
    } else if (c.audit_identities[i] || c.audit_ids[i] ||
               c.bound_identities[i] || c.axis_ids[i] || c.axis_units[i] ||
               c.covered_counts[i] || c.trial_counts[i] ||
               c.coverage_numerators[i] || c.coverage_denominators[i])
      return false;
  if (c.joined) {
    if (c.status != WM_MULTIAXIS_COVERAGE_JOINED || c.abstained || any_empty ||
        c.weakest_axis_defined != 1 ||
        c.weakest_axis_id != c.axis_ids[weakest] ||
        c.weakest_audit_id != c.audit_ids[weakest] ||
        c.weakest_coverage_numerator != c.coverage_numerators[weakest] ||
        c.weakest_coverage_denominator != c.coverage_denominators[weakest])
      return false;
  } else if (c.status != WM_MULTIAXIS_COVERAGE_ABSTAINED || c.abstained != 1 ||
             c.weakest_axis_defined || c.weakest_axis_id ||
             c.weakest_audit_id || c.weakest_coverage_numerator ||
             c.weakest_coverage_denominator || !any_empty)
    return false;
  return true;
}
bool valid_bound(const wm_simultaneous_coverage_lower_bound_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 120 || c.accepted != 1 ||
      (c.status != WM_SIMULTANEOUS_COVERAGE_BOUNDED &&
       c.status != WM_SIMULTANEOUS_COVERAGE_ABSTAINED) ||
      !c.bound_revision || !c.axis_count ||
      c.axis_count > WM_MAX_ROBUST_ACTION_CHANNELS || c.source_type < 1 ||
      c.source_type > 3 || c.method != WM_COVERAGE_BOUND_HOEFFDING_BONFERRONI ||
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
  bool empty = false;
  const double log_term =
      std::log(static_cast<double>(c.axis_count)) +
      std::log(static_cast<double>(c.family_delta_denominator)) -
      std::log(static_cast<double>(c.family_delta_numerator));
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (i < c.axis_count) {
      if (!c.axis_ids[i] || c.covered_counts[i] > c.trial_counts[i])
        return false;
      if (!c.trial_counts[i])
        empty = true;
      if (c.bounded) {
        if (!c.trial_counts[i])
          return false;
        const double empirical = static_cast<double>(c.covered_counts[i]) /
                                 static_cast<double>(c.trial_counts[i]);
        const double radius = std::sqrt(
            log_term / (2.0 * static_cast<double>(c.trial_counts[i])));
        const double lower = empirical > radius ? empirical - radius : 0;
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
    if (c.status != WM_SIMULTANEOUS_COVERAGE_BOUNDED || c.abstained || empty ||
        c.simultaneous_conditional_bound != 1 ||
        c.weakest_axis_id != c.axis_ids[weakest] ||
        !close(c.weakest_lower_bound, c.lower_bounds[weakest]))
      return false;
  } else if (c.status != WM_SIMULTANEOUS_COVERAGE_ABSTAINED ||
             c.abstained != 1 || c.simultaneous_conditional_bound ||
             c.weakest_axis_id || c.weakest_lower_bound != 0)
    return false;
  return true;
}
bool valid_gate(const wm_coverage_evidence_sufficiency_gate_certificate &g,
                const wm_simultaneous_coverage_lower_bound_certificate &b) {
  if (g.struct_size != sizeof(g) || g.abi_version != 121 || g.accepted != 1 ||
      g.status < WM_COVERAGE_EVIDENCE_SUFFICIENT ||
      g.status > WM_COVERAGE_EVIDENCE_ABSTAINED || !g.gate_revision ||
      g.axis_count != b.axis_count || g.source_type != b.source_type ||
      g.iid_proven || g.threshold_policy_valid != 1 || g.reserved0 ||
      !g.gate_id || !g.threshold_policy_id || !g.coverage_bound_identity ||
      g.coverage_bound_id != b.bound_id ||
      g.assumption_declaration_id != b.assumption_declaration_id ||
      g.family_delta_numerator != b.family_delta_numerator ||
      g.family_delta_denominator != b.family_delta_denominator ||
      !g.threshold_numerator || !g.threshold_denominator ||
      g.threshold_numerator >= g.threshold_denominator ||
      std::gcd(g.threshold_numerator, g.threshold_denominator) != 1)
    return false;
  const double threshold = static_cast<double>(g.threshold_numerator) /
                           static_cast<double>(g.threshold_denominator);
  if (!close(g.threshold, threshold) ||
      !close(g.comparison_tolerance,
             WM_COVERAGE_THRESHOLD_COMPARISON_TOLERANCE))
    return false;
  if (b.bounded) {
    const double margin = b.weakest_lower_bound - threshold;
    const bool sufficient =
        margin >= -WM_COVERAGE_THRESHOLD_COMPARISON_TOLERANCE;
    if (!g.evaluated || g.abstained || g.conditional_on_iid != 1 ||
        g.all_axes_meet_threshold != (sufficient ? 1U : 0U) ||
        g.status != (sufficient ? WM_COVERAGE_EVIDENCE_SUFFICIENT
                                : WM_COVERAGE_EVIDENCE_INSUFFICIENT) ||
        g.limiting_axis_id != b.weakest_axis_id ||
        !close(g.weakest_lower_bound, b.weakest_lower_bound) ||
        !close(g.signed_margin, margin))
      return false;
  } else if (g.status != WM_COVERAGE_EVIDENCE_ABSTAINED || g.evaluated ||
             g.abstained != 1 || g.all_axes_meet_threshold ||
             g.conditional_on_iid || g.limiting_axis_id ||
             g.weakest_lower_bound != 0 || g.signed_margin != 0)
    return false;
  return true;
}
} // namespace
extern "C" uint32_t wm_reconstruct_coverage_gate_context(
    const wm_coverage_gate_context_reconstruction_request *q,
    wm_coverage_gate_context_reconstruction_certificate *out,
    wm_coverage_gate_context_reconstruction_summary *summary) {
  if (!q || !out || !summary || !q->gate || !q->bound || !q->audit_join)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)))
    return ALIAS;
  const void *inputs[] = {q->gate, q->bound, q->audit_join};
  const size_t sizes[] = {sizeof(*q->gate), sizeof(*q->bound),
                          sizeof(*q->audit_join)};
  for (int i = 0; i < 3; ++i)
    if (overlaps(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlaps(summary, sizeof(*summary), inputs[i], sizes[i]))
      return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 122 ||
      q->proposal_only != 1 || !q->reconstruction_revision || q->reserved0 ||
      q->reserved1 || q->reserved2 || q->reserved3 ||
      !q->reconstruction_evidence_hash || !q->reconstruction_id ||
      !q->reconstruction_provenance_hash || !q->expected_gate_identity ||
      !q->expected_bound_identity || !q->expected_audit_join_identity ||
      !valid_audit(*q->audit_join) || !valid_bound(*q->bound) ||
      !valid_gate(*q->gate, *q->bound))
    return INVALID;
  const auto &g = *q->gate;
  const auto &b = *q->bound;
  const auto &a = *q->audit_join;
  const uint64_t gi = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&g), sizeof(g)),
                 bi = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&b), sizeof(b)),
                 ai = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&a), sizeof(a));
  if (!gi || !bi || !ai || gi != q->expected_gate_identity ||
      bi != q->expected_bound_identity ||
      ai != q->expected_audit_join_identity ||
      g.coverage_bound_identity != bi || b.audit_join_identity != ai ||
      b.audit_join_id != a.join_id || b.axis_count != a.axis_count ||
      b.source_type != a.source_type)
    return INVALID;
  for (uint32_t i = 0; i < a.axis_count; ++i)
    if (b.axis_ids[i] != a.axis_ids[i] ||
        b.covered_counts[i] != a.covered_counts[i] ||
        b.trial_counts[i] != a.trial_counts[i])
      return INVALID;
  const bool abstained = g.status == WM_COVERAGE_EVIDENCE_ABSTAINED;
  const bool sufficient = g.status == WM_COVERAGE_EVIDENCE_SUFFICIENT;
  const uint32_t status = abstained
                              ? WM_COVERAGE_CONTEXT_ABSTAINED
                              : (sufficient ? WM_COVERAGE_CONTEXT_SUFFICIENT
                                            : WM_COVERAGE_CONTEXT_INSUFFICIENT);
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 122;
  c.accepted = 1;
  c.status = status;
  c.reconstructed = 1;
  c.abstained = abstained ? 1U : 0U;
  c.reconstruction_revision = q->reconstruction_revision;
  c.axis_count = a.axis_count;
  c.source_type = a.source_type;
  c.evidence_sufficient = sufficient ? 1U : 0U;
  c.complete_identity_chain = 1;
  c.complete_physical_context = 1;
  c.reconstruction_evidence_hash = q->reconstruction_evidence_hash;
  c.reconstruction_id = q->reconstruction_id;
  c.reconstruction_provenance_hash = q->reconstruction_provenance_hash;
  c.gate_identity = gi;
  c.gate_id = g.gate_id;
  c.bound_identity = bi;
  c.bound_id = b.bound_id;
  c.audit_join_identity = ai;
  c.audit_join_id = a.join_id;
  c.audit_dataset_id = a.audit_dataset_id;
  c.audit_split_id = a.audit_split_id;
  c.audit_partition_id = a.audit_partition_id;
  c.sensor_id = a.sensor_id;
  c.embodiment_id = a.embodiment_id;
  c.action_space_id = a.action_space_id;
  c.assumption_declaration_id = b.assumption_declaration_id;
  c.family_delta_numerator = b.family_delta_numerator;
  c.family_delta_denominator = b.family_delta_denominator;
  c.threshold_numerator = g.threshold_numerator;
  c.threshold_denominator = g.threshold_denominator;
  c.limiting_axis_id = g.limiting_axis_id;
  std::memcpy(c.axis_ids, a.axis_ids, sizeof(c.axis_ids));
  std::memcpy(c.axis_units, a.axis_units, sizeof(c.axis_units));
  c.threshold = g.threshold;
  c.weakest_lower_bound = g.weakest_lower_bound;
  c.signed_margin = g.signed_margin;
  wm_coverage_gate_context_reconstruction_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 122;
  s.status = c.status;
  s.accepted = 1;
  s.reconstructed = 1;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.axis_count = c.axis_count;
  s.source_type = c.source_type;
  s.evidence_sufficient = c.evidence_sufficient;
  s.complete_identity_chain = 1;
  s.complete_physical_context = 1;
  s.reconstruction_id = c.reconstruction_id;
  s.gate_id = c.gate_id;
  s.embodiment_id = c.embodiment_id;
  s.action_space_id = c.action_space_id;
  s.limiting_axis_id = c.limiting_axis_id;
  *out = c;
  *summary = s;
  return 0;
}
