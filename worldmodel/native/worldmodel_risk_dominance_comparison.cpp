#include "worldmodel_risk_dominance_comparison.h"
#include "worldmodel_risk_comparison_internal.h"

#include <cmath>
#include <cstddef>
#include <cstring>
#include <limits>

namespace {
constexpr uint32_t INVALID = 1;
constexpr uint32_t ALIAS = 7;
constexpr uint32_t TERMINAL_LOSS_INDEX = 5;
thread_local wm_risk_dominance_comparison_certificate cert_scratch;

bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}

bool same_double(double a, double b) {
  return std::memcmp(&a, &b, sizeof(a)) == 0;
}

bool valid_interval(double lower, double upper) {
  return std::isfinite(lower) && std::isfinite(upper) && lower <= upper;
}
} // namespace

namespace wm_internal {
bool exact_probability_leq(uint64_t a, uint64_t b, uint64_t c, uint64_t d,
                           bool &result) {
  const uint64_t max = std::numeric_limits<uint64_t>::max();
  if ((a != 0 && d > max / a) || (c != 0 && b > max / c))
    return false;
  result = a * d <= c * b;
  return true;
}

bool validate_risk_bundle(const wm_risk_candidate_bundle &bundle,
                          uint64_t &context_identity) {
  if (!bundle.context || !bundle.risk || !bundle.aggregation)
    return false;
  const auto &c = *bundle.context;
  const auto &r = *bundle.risk;
  const auto &g = *bundle.aggregation;
  if (c.struct_size != sizeof(c) || c.abi_version != 92 || c.accepted != 1 ||
      c.valid != 1 || c.status != WM_CANDIDATE_RISK_CONTEXT_VALID ||
      c.reserved0 != 0 || r.struct_size != sizeof(r) || r.abi_version != 91 ||
      r.accepted != 1 || r.valid != 1 || r.status != WM_EXACT_CVAR_VALID ||
      g.struct_size != sizeof(g) || g.abi_version != 90 || g.accepted != 1 ||
      g.valid != 1 || g.status != WM_EXPECTED_COST_VALID ||
      g.quantity_count != WM_EXPECTED_COST_QUANTITY_COUNT)
    return false;

  const uint64_t risk_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&r), sizeof(r));
  const uint64_t aggregation_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&g), sizeof(g));
  context_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&c), sizeof(c));
  if (!context_identity || !risk_identity || !aggregation_identity ||
      c.risk_identity != risk_identity ||
      r.aggregation_identity != aggregation_identity ||
      c.risk_id != r.risk_id || r.aggregation_id != g.aggregation_id ||
      c.tree_id != r.tree_id || r.tree_id != g.tree_id ||
      c.alpha_numerator != r.alpha_numerator ||
      c.alpha_denominator != r.alpha_denominator ||
      c.quantity_kind != WM_OUTCOME_TERMINAL_LOSS ||
      r.quantity_kind != WM_OUTCOME_TERMINAL_LOSS ||
      g.quantity_kinds[TERMINAL_LOSS_INDEX] != WM_OUTCOME_TERMINAL_LOSS ||
      g.cost_directions[TERMINAL_LOSS_INDEX] != WM_COST_INCREASING)
    return false;

  if (!valid_interval(c.expected_loss_lower, c.expected_loss_upper) ||
      !valid_interval(c.cvar_lower, c.cvar_upper) ||
      !valid_interval(r.expected_loss_lower, r.expected_loss_upper) ||
      !valid_interval(r.cvar_lower, r.cvar_upper) ||
      !valid_interval(g.expected_cost_lowers[TERMINAL_LOSS_INDEX],
                      g.expected_cost_uppers[TERMINAL_LOSS_INDEX]))
    return false;
  return same_double(c.expected_loss_lower, r.expected_loss_lower) &&
         same_double(c.expected_loss_upper, r.expected_loss_upper) &&
         same_double(c.cvar_lower, r.cvar_lower) &&
         same_double(c.cvar_upper, r.cvar_upper) &&
         same_double(r.expected_loss_lower,
                     g.expected_cost_lowers[TERMINAL_LOSS_INDEX]) &&
         same_double(r.expected_loss_upper,
                     g.expected_cost_uppers[TERMINAL_LOSS_INDEX]);
}
} // namespace wm_internal

extern "C" uint32_t
wm_compare_candidate_risks(const wm_risk_dominance_comparison_request *request,
                           wm_risk_dominance_comparison_certificate *output,
                           wm_risk_dominance_comparison_summary *summary) {
  if (!request || !output || !summary)
    return INVALID;
  if (overlaps(output, sizeof(*output), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)))
    return ALIAS;
  if (request->struct_size != sizeof(*request) || request->abi_version != 93 ||
      request->proposal_only != 1 || request->comparison_revision == 0 ||
      request->chance_quantity_kind == 0 ||
      request->chance_quantity_kind > WM_EXPECTED_COST_QUANTITY_COUNT ||
      request->reserved0 != 0 || request->comparison_evidence_hash == 0 ||
      request->comparison_id == 0 || request->comparison_provenance_hash == 0 ||
      request->chance_limit_denominator == 0 ||
      request->chance_limit_numerator > request->chance_limit_denominator)
    return INVALID;

  uint64_t a_identity = 0;
  uint64_t b_identity = 0;
  if (!wm_internal::validate_risk_bundle(request->a, a_identity) ||
      !wm_internal::validate_risk_bundle(request->b, b_identity))
    return INVALID;
  const auto &a = *request->a.context;
  const auto &b = *request->b.context;
  const auto &ag = *request->a.aggregation;
  const auto &bg = *request->b.aggregation;
  if (a_identity == b_identity || a.candidate_id == b.candidate_id ||
      a.tree_id == b.tree_id || a.objective_id != b.objective_id ||
      a.constraint_semantics_id != b.constraint_semantics_id ||
      a.embodiment_id != b.embodiment_id ||
      a.action_space_id != b.action_space_id ||
      a.clock_domain_id != b.clock_domain_id ||
      a.alpha_numerator != b.alpha_numerator ||
      a.alpha_denominator != b.alpha_denominator ||
      ag.chance_common_denominator != bg.chance_common_denominator)
    return INVALID;

  const uint32_t quantity = request->chance_quantity_kind - 1;
  const uint64_t denominator = ag.chance_common_denominator;
  const uint64_t a_possible = ag.possible_violation_numerators[quantity];
  const uint64_t b_possible = bg.possible_violation_numerators[quantity];
  if (denominator == 0 || a_possible > denominator ||
      b_possible > denominator ||
      ag.certain_violation_numerators[quantity] > a_possible ||
      bg.certain_violation_numerators[quantity] > b_possible)
    return INVALID;
  bool a_admissible = false;
  bool b_admissible = false;
  if (!wm_internal::exact_probability_leq(
          a_possible, denominator, request->chance_limit_numerator,
          request->chance_limit_denominator, a_admissible) ||
      !wm_internal::exact_probability_leq(
          b_possible, denominator, request->chance_limit_numerator,
          request->chance_limit_denominator, b_admissible))
    return INVALID;

  uint32_t status = WM_RISK_INDETERMINATE;
  if (!a_admissible && !b_admissible)
    status = WM_RISK_BOTH_INADMISSIBLE;
  else if (!a_admissible)
    status = WM_RISK_A_INADMISSIBLE;
  else if (!b_admissible)
    status = WM_RISK_B_INADMISSIBLE;
  else if (a.expected_loss_upper < b.expected_loss_lower &&
           a.cvar_upper < b.cvar_lower)
    status = WM_RISK_A_DOMINATES;
  else if (b.expected_loss_upper < a.expected_loss_lower &&
           b.cvar_upper < a.cvar_lower)
    status = WM_RISK_B_DOMINATES;

  auto &certificate = cert_scratch;
  std::memset(&certificate, 0, sizeof(certificate));
  certificate.struct_size = sizeof(certificate);
  certificate.abi_version = 93;
  certificate.accepted = 1;
  certificate.status = status;
  certificate.comparison_revision = request->comparison_revision;
  certificate.chance_quantity_kind = request->chance_quantity_kind;
  certificate.a_admissible = a_admissible ? 1U : 0U;
  certificate.b_admissible = b_admissible ? 1U : 0U;
  certificate.comparison_evidence_hash = request->comparison_evidence_hash;
  certificate.comparison_id = request->comparison_id;
  certificate.comparison_provenance_hash = request->comparison_provenance_hash;
  certificate.chance_limit_numerator = request->chance_limit_numerator;
  certificate.chance_limit_denominator = request->chance_limit_denominator;
  certificate.objective_id = a.objective_id;
  certificate.constraint_semantics_id = a.constraint_semantics_id;
  certificate.embodiment_id = a.embodiment_id;
  certificate.action_space_id = a.action_space_id;
  certificate.clock_domain_id = a.clock_domain_id;
  certificate.alpha_numerator = a.alpha_numerator;
  certificate.alpha_denominator = a.alpha_denominator;
  certificate.a_candidate_id = a.candidate_id;
  certificate.b_candidate_id = b.candidate_id;
  certificate.a_context_identity = a_identity;
  certificate.b_context_identity = b_identity;
  certificate.a_possible_numerator = a_possible;
  certificate.b_possible_numerator = b_possible;
  certificate.chance_common_denominator = denominator;
  certificate.a_expected_lower = a.expected_loss_lower;
  certificate.a_expected_upper = a.expected_loss_upper;
  certificate.b_expected_lower = b.expected_loss_lower;
  certificate.b_expected_upper = b.expected_loss_upper;
  certificate.a_cvar_lower = a.cvar_lower;
  certificate.a_cvar_upper = a.cvar_upper;
  certificate.b_cvar_lower = b.cvar_lower;
  certificate.b_cvar_upper = b.cvar_upper;

  wm_risk_dominance_comparison_summary result{};
  result.struct_size = sizeof(result);
  result.abi_version = 93;
  result.status = status;
  result.accepted = 1;
  result.proposal_only = 1;
  result.comparison_id = certificate.comparison_id;
  result.a_candidate_id = certificate.a_candidate_id;
  result.b_candidate_id = certificate.b_candidate_id;
  *output = certificate;
  *summary = result;
  return 0;
}
