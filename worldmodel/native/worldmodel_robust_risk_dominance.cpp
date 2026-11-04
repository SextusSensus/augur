#include "worldmodel_robust_risk_dominance.h"

#include <cmath>
#include <cstddef>
#include <cstring>
#include <limits>

namespace {
constexpr uint32_t INVALID = 1;
constexpr uint32_t ALIAS = 7;
thread_local wm_robust_risk_dominance_certificate cert_scratch;

bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}

bool interval(double lower, double upper) {
  return std::isfinite(lower) && std::isfinite(upper) && lower <= upper;
}

bool probability_leq(uint64_t a, uint64_t b, uint64_t c, uint64_t d,
                     bool &result) {
  const uint64_t max = std::numeric_limits<uint64_t>::max();
  if (!b || !d || (a && d > max / a) || (c && b > max / c))
    return false;
  result = a * d <= c * b;
  return true;
}

bool validate_context(
    const wm_robust_candidate_risk_context_certificate *context,
    uint64_t expected_identity, uint64_t &identity) {
  if (!context)
    return false;
  const auto &c = *context;
  if (c.struct_size != sizeof(c) || c.abi_version != 99 || c.accepted != 1 ||
      c.status != WM_ROBUST_CANDIDATE_RISK_CONTEXT_VALID || c.valid != 1 ||
      c.context_revision == 0 || c.leaf_count == 0 ||
      c.quantity_count != WM_LEAF_OUTCOME_QUANTITY_COUNT || c.reserved0 ||
      c.reserved1 || !c.context_evidence_hash || !c.context_id ||
      !c.context_provenance_hash || !c.objective_id ||
      !c.constraint_semantics_id || !c.expectation_id ||
      !c.expectation_identity || !c.chance_id || !c.chance_identity ||
      !c.cvar_id || !c.cvar_identity || !c.ambiguity_id ||
      !c.ambiguity_identity || !c.outcome_id || !c.outcome_identity ||
      !c.measure_id || !c.measure_identity || !c.tree_id || !c.tree_identity ||
      !c.tree_provenance_hash || !c.candidate_id || !c.embodiment_id ||
      !c.action_space_id || !c.clock_domain_id || !c.common_denominator ||
      !c.alpha_denominator || c.alpha_numerator >= c.alpha_denominator ||
      !interval(c.robust_expected_loss_lower, c.robust_expected_loss_upper) ||
      !interval(c.robust_cvar_lower, c.robust_cvar_upper))
    return false;
  for (uint32_t q = 0; q < WM_LEAF_OUTCOME_QUANTITY_COUNT; ++q) {
    if (c.certain_lower_numerators[q] > c.certain_upper_numerators[q] ||
        c.certain_upper_numerators[q] > c.possible_upper_numerators[q] ||
        c.possible_lower_numerators[q] > c.possible_upper_numerators[q] ||
        c.certain_lower_numerators[q] > c.possible_lower_numerators[q] ||
        c.possible_upper_numerators[q] > c.common_denominator)
      return false;
  }
  identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(context), sizeof(*context));
  return identity != 0 && identity == expected_identity;
}
} // namespace

extern "C" uint32_t wm_compare_robust_candidate_risks(
    const wm_robust_risk_dominance_request *request,
    wm_robust_risk_dominance_certificate *output,
    wm_robust_risk_dominance_summary *summary) {
  if (!request || !output || !summary)
    return INVALID;
  if (overlaps(output, sizeof(*output), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(summary, sizeof(*summary), request, sizeof(*request)))
    return ALIAS;
  if (request->struct_size != sizeof(*request) || request->abi_version != 100 ||
      request->proposal_only != 1 || !request->comparison_revision ||
      !request->chance_quantity_kind ||
      request->chance_quantity_kind > WM_LEAF_OUTCOME_QUANTITY_COUNT ||
      request->reserved0 || !request->comparison_evidence_hash ||
      !request->comparison_id || !request->comparison_provenance_hash ||
      !request->chance_limit_denominator ||
      request->chance_limit_numerator > request->chance_limit_denominator ||
      !request->expected_a_context_identity ||
      !request->expected_b_context_identity)
    return INVALID;

  uint64_t ai = 0, bi = 0;
  if (!validate_context(request->a, request->expected_a_context_identity, ai) ||
      !validate_context(request->b, request->expected_b_context_identity, bi))
    return INVALID;
  const auto &a = *request->a;
  const auto &b = *request->b;
  if (ai == bi || a.context_id == b.context_id ||
      a.candidate_id == b.candidate_id || a.tree_id == b.tree_id ||
      a.objective_id != b.objective_id ||
      a.constraint_semantics_id != b.constraint_semantics_id ||
      a.embodiment_id != b.embodiment_id ||
      a.action_space_id != b.action_space_id ||
      a.clock_domain_id != b.clock_domain_id ||
      a.alpha_numerator != b.alpha_numerator ||
      a.alpha_denominator != b.alpha_denominator ||
      a.common_denominator != b.common_denominator)
    return INVALID;

  const uint32_t q = request->chance_quantity_kind - 1;
  const uint64_t ap = a.possible_upper_numerators[q];
  const uint64_t bp = b.possible_upper_numerators[q];
  bool aa = false, ba = false;
  if (!probability_leq(ap, a.common_denominator,
                       request->chance_limit_numerator,
                       request->chance_limit_denominator, aa) ||
      !probability_leq(bp, b.common_denominator,
                       request->chance_limit_numerator,
                       request->chance_limit_denominator, ba))
    return INVALID;

  uint32_t status = WM_ROBUST_RISK_INDETERMINATE;
  if (!aa && !ba)
    status = WM_ROBUST_RISK_BOTH_INADMISSIBLE;
  else if (!aa)
    status = WM_ROBUST_RISK_A_INADMISSIBLE;
  else if (!ba)
    status = WM_ROBUST_RISK_B_INADMISSIBLE;
  else if (a.robust_expected_loss_upper < b.robust_expected_loss_lower &&
           a.robust_cvar_upper < b.robust_cvar_lower)
    status = WM_ROBUST_RISK_A_DOMINATES;
  else if (b.robust_expected_loss_upper < a.robust_expected_loss_lower &&
           b.robust_cvar_upper < a.robust_cvar_lower)
    status = WM_ROBUST_RISK_B_DOMINATES;

  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 100;
  c.accepted = 1;
  c.status = status;
  c.comparison_revision = request->comparison_revision;
  c.chance_quantity_kind = request->chance_quantity_kind;
  c.a_admissible = aa ? 1U : 0U;
  c.b_admissible = ba ? 1U : 0U;
  c.comparison_evidence_hash = request->comparison_evidence_hash;
  c.comparison_id = request->comparison_id;
  c.comparison_provenance_hash = request->comparison_provenance_hash;
  c.chance_limit_numerator = request->chance_limit_numerator;
  c.chance_limit_denominator = request->chance_limit_denominator;
  c.objective_id = a.objective_id;
  c.constraint_semantics_id = a.constraint_semantics_id;
  c.embodiment_id = a.embodiment_id;
  c.action_space_id = a.action_space_id;
  c.clock_domain_id = a.clock_domain_id;
  c.alpha_numerator = a.alpha_numerator;
  c.alpha_denominator = a.alpha_denominator;
  c.a_candidate_id = a.candidate_id;
  c.b_candidate_id = b.candidate_id;
  c.a_tree_id = a.tree_id;
  c.b_tree_id = b.tree_id;
  c.a_context_identity = ai;
  c.b_context_identity = bi;
  c.a_possible_upper_numerator = ap;
  c.b_possible_upper_numerator = bp;
  c.chance_common_denominator = a.common_denominator;
  c.a_robust_expected_lower = a.robust_expected_loss_lower;
  c.a_robust_expected_upper = a.robust_expected_loss_upper;
  c.b_robust_expected_lower = b.robust_expected_loss_lower;
  c.b_robust_expected_upper = b.robust_expected_loss_upper;
  c.a_robust_cvar_lower = a.robust_cvar_lower;
  c.a_robust_cvar_upper = a.robust_cvar_upper;
  c.b_robust_cvar_lower = b.robust_cvar_lower;
  c.b_robust_cvar_upper = b.robust_cvar_upper;

  wm_robust_risk_dominance_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 100;
  s.status = status;
  s.accepted = 1;
  s.proposal_only = 1;
  s.comparison_id = c.comparison_id;
  s.a_candidate_id = c.a_candidate_id;
  s.b_candidate_id = c.b_candidate_id;
  *output = c;
  *summary = s;
  return 0;
}
