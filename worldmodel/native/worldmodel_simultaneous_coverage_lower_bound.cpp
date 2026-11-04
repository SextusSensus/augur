#include "worldmodel_simultaneous_coverage_lower_bound.h"

#include <cmath>
#include <cstddef>
#include <cstring>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_simultaneous_coverage_lower_bound_certificate cert_scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}
bool valid_join(const wm_multiaxis_coverage_audit_join_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 119 || c.accepted != 1 ||
      (c.status != WM_MULTIAXIS_COVERAGE_JOINED &&
       c.status != WM_MULTIAXIS_COVERAGE_ABSTAINED) ||
      !c.join_revision || c.axis_count > WM_MAX_ROBUST_ACTION_CHANNELS ||
      c.source_type < 1 || c.source_type > 3 || c.complete_axis_join != 1 ||
      c.reserved0 || c.reserved1 || !c.join_id || !c.conformal_join_identity ||
      !c.conformal_join_id)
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
        if (i && !any_empty) {
          const uint64_t left = c.coverage_numerators[i] *
                                c.coverage_denominators[weakest],
                         right = c.coverage_numerators[weakest] *
                                 c.coverage_denominators[i];
          if (left < right ||
              (left == right && c.axis_ids[i] < c.axis_ids[weakest]))
            weakest = i;
        }
      }
    } else if (c.audit_identities[i] || c.audit_ids[i] ||
               c.bound_identities[i] || c.axis_ids[i] || c.axis_units[i] ||
               c.covered_counts[i] || c.trial_counts[i] ||
               c.coverage_numerators[i] || c.coverage_denominators[i])
      return false;
  if (c.joined) {
    if (c.status != WM_MULTIAXIS_COVERAGE_JOINED || c.abstained ||
        !c.axis_count || any_empty || c.weakest_axis_defined != 1 ||
        c.weakest_axis_id != c.axis_ids[weakest] ||
        c.weakest_audit_id != c.audit_ids[weakest] ||
        c.weakest_coverage_numerator != c.coverage_numerators[weakest] ||
        c.weakest_coverage_denominator != c.coverage_denominators[weakest])
      return false;
  } else if (c.status != WM_MULTIAXIS_COVERAGE_ABSTAINED || c.abstained != 1 ||
             c.weakest_axis_defined || c.weakest_axis_id ||
             c.weakest_audit_id || c.weakest_coverage_numerator ||
             c.weakest_coverage_denominator)
    return false;
  return true;
}
} // namespace
extern "C" uint32_t wm_bound_simultaneous_axis_coverage(
    const wm_simultaneous_coverage_lower_bound_request *q,
    wm_simultaneous_coverage_lower_bound_certificate *out,
    wm_simultaneous_coverage_lower_bound_summary *summary) {
  if (!q || !out || !summary || !q->audit_join)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->audit_join, sizeof(*q->audit_join)) ||
      overlaps(summary, sizeof(*summary), q->audit_join,
               sizeof(*q->audit_join)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 120 ||
      q->proposal_only != 1 || !q->bound_revision ||
      q->iid_bernoulli_assumed != 1 || q->reserved0 || q->reserved1 ||
      q->reserved2 || !q->bound_evidence_hash || !q->bound_id ||
      !q->bound_provenance_hash || !q->assumption_declaration_id ||
      !q->assumption_evidence_hash || !q->family_delta_numerator ||
      !q->family_delta_denominator ||
      q->family_delta_numerator >= q->family_delta_denominator ||
      std::gcd(q->family_delta_numerator, q->family_delta_denominator) != 1 ||
      !q->expected_audit_join_identity || !valid_join(*q->audit_join))
    return INVALID;
  const auto &j = *q->audit_join;
  const uint64_t ji = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&j), sizeof(j));
  if (!ji || ji != q->expected_audit_join_identity)
    return INVALID;
  const bool bounded = j.joined != 0;
  double empirical[WM_MAX_ROBUST_ACTION_CHANNELS]{},
      radius[WM_MAX_ROBUST_ACTION_CHANNELS]{},
      lower[WM_MAX_ROBUST_ACTION_CHANNELS]{};
  const double delta = static_cast<double>(q->family_delta_numerator) /
                       static_cast<double>(q->family_delta_denominator);
  if (!std::isfinite(delta) || delta <= 0 || delta >= 1)
    return INVALID;
  uint32_t weakest = 0;
  if (bounded) {
    const double log_term =
        std::log(static_cast<double>(j.axis_count)) +
        std::log(static_cast<double>(q->family_delta_denominator)) -
        std::log(static_cast<double>(q->family_delta_numerator));
    if (!std::isfinite(log_term) || log_term <= 0)
      return INVALID;
    for (uint32_t i = 0; i < j.axis_count; ++i) {
      empirical[i] = static_cast<double>(j.covered_counts[i]) /
                     static_cast<double>(j.trial_counts[i]);
      radius[i] =
          std::sqrt(log_term / (2.0 * static_cast<double>(j.trial_counts[i])));
      lower[i] = empirical[i] > radius[i] ? empirical[i] - radius[i] : 0.0;
      if (!std::isfinite(empirical[i]) || !std::isfinite(radius[i]) ||
          !std::isfinite(lower[i]))
        return INVALID;
      if (i &&
          (lower[i] < lower[weakest] ||
           (lower[i] == lower[weakest] && j.axis_ids[i] < j.axis_ids[weakest])))
        weakest = i;
    }
  }
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 120;
  c.accepted = 1;
  c.status = bounded ? WM_SIMULTANEOUS_COVERAGE_BOUNDED
                     : WM_SIMULTANEOUS_COVERAGE_ABSTAINED;
  c.bounded = bounded ? 1U : 0U;
  c.abstained = bounded ? 0U : 1U;
  c.bound_revision = q->bound_revision;
  c.axis_count = j.axis_count;
  c.source_type = j.source_type;
  c.method = WM_COVERAGE_BOUND_HOEFFDING_BONFERRONI;
  c.simultaneous_conditional_bound = bounded ? 1U : 0U;
  c.iid_bernoulli_assumed = 1;
  c.cross_axis_independence_required = 0;
  c.bound_evidence_hash = q->bound_evidence_hash;
  c.bound_id = q->bound_id;
  c.bound_provenance_hash = q->bound_provenance_hash;
  c.assumption_declaration_id = q->assumption_declaration_id;
  c.assumption_evidence_hash = q->assumption_evidence_hash;
  c.audit_join_identity = ji;
  c.audit_join_id = j.join_id;
  c.family_delta_numerator = q->family_delta_numerator;
  c.family_delta_denominator = q->family_delta_denominator;
  std::memcpy(c.axis_ids, j.axis_ids, sizeof(c.axis_ids));
  std::memcpy(c.covered_counts, j.covered_counts, sizeof(c.covered_counts));
  std::memcpy(c.trial_counts, j.trial_counts, sizeof(c.trial_counts));
  std::memcpy(c.empirical_coverages, empirical, sizeof(empirical));
  std::memcpy(c.hoeffding_radii, radius, sizeof(radius));
  std::memcpy(c.lower_bounds, lower, sizeof(lower));
  c.family_delta = delta;
  c.confidence_level = 1.0 - delta;
  if (bounded) {
    c.weakest_axis_id = j.axis_ids[weakest];
    c.weakest_lower_bound = lower[weakest];
  }
  wm_simultaneous_coverage_lower_bound_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 120;
  s.status = c.status;
  s.accepted = 1;
  s.bounded = c.bounded;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.axis_count = c.axis_count;
  s.method = c.method;
  s.simultaneous_conditional_bound = c.simultaneous_conditional_bound;
  s.iid_bernoulli_assumed = 1;
  s.cross_axis_independence_required = 0;
  s.bound_id = c.bound_id;
  s.assumption_declaration_id = c.assumption_declaration_id;
  s.weakest_axis_id = c.weakest_axis_id;
  s.family_delta = c.family_delta;
  s.confidence_level = c.confidence_level;
  s.weakest_lower_bound = c.weakest_lower_bound;
  *out = c;
  *summary = s;
  return 0;
}
