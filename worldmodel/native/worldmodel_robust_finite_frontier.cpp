#include "worldmodel_robust_finite_frontier.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>
#include <limits>

namespace {
constexpr uint32_t INVALID = 1;
constexpr uint32_t ALIAS = 7;
thread_local wm_robust_finite_frontier_certificate cert_scratch;

struct Candidate {
  const wm_robust_candidate_risk_context_certificate *context;
  uint64_t identity;
};

bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}

bool interval(double lower, double upper) {
  return std::isfinite(lower) && std::isfinite(upper) && lower <= upper;
}

bool valid_context(const wm_robust_candidate_risk_context_certificate *p,
                   uint64_t expected, uint64_t &identity) {
  if (!p)
    return false;
  const auto &c = *p;
  if (c.struct_size != sizeof(c) || c.abi_version != 99 || c.accepted != 1 ||
      c.status != WM_ROBUST_CANDIDATE_RISK_CONTEXT_VALID || c.valid != 1 ||
      !c.context_revision || !c.leaf_count ||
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
        c.certain_lower_numerators[q] > c.possible_lower_numerators[q] ||
        c.possible_lower_numerators[q] > c.possible_upper_numerators[q] ||
        c.possible_upper_numerators[q] > c.common_denominator)
      return false;
  }
  identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(p), sizeof(*p));
  return identity && identity == expected;
}

bool probability_leq(uint64_t a, uint64_t b, uint64_t c, uint64_t d,
                     bool &result) {
  const uint64_t max = std::numeric_limits<uint64_t>::max();
  if (!b || !d || (a && d > max / a) || (c && b > max / c))
    return false;
  result = a * d <= c * b;
  return true;
}

uint8_t inverse(uint32_t status) {
  if (status == WM_ROBUST_RISK_A_DOMINATES)
    return WM_ROBUST_RISK_B_DOMINATES;
  if (status == WM_ROBUST_RISK_B_DOMINATES)
    return WM_ROBUST_RISK_A_DOMINATES;
  if (status == WM_ROBUST_RISK_A_INADMISSIBLE)
    return WM_ROBUST_RISK_B_INADMISSIBLE;
  if (status == WM_ROBUST_RISK_B_INADMISSIBLE)
    return WM_ROBUST_RISK_A_INADMISSIBLE;
  return static_cast<uint8_t>(status);
}
} // namespace

extern "C" uint32_t wm_construct_robust_finite_frontier(
    const wm_robust_finite_frontier_request *request,
    wm_robust_finite_frontier_certificate *output,
    wm_robust_finite_frontier_summary *summary) {
  if (!request || !output || !summary)
    return INVALID;
  if (overlaps(output, sizeof(*output), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(summary, sizeof(*summary), request, sizeof(*request)))
    return ALIAS;
  if (request->struct_size != sizeof(*request) || request->abi_version != 101 ||
      request->proposal_only != 1 || !request->frontier_revision ||
      !request->candidate_count ||
      request->candidate_count > WM_MAX_ROBUST_FRONTIER_CANDIDATES ||
      !request->chance_quantity_kind ||
      request->chance_quantity_kind > WM_LEAF_OUTCOME_QUANTITY_COUNT ||
      request->reserved0 || request->reserved1 ||
      !request->frontier_evidence_hash || !request->frontier_id ||
      !request->frontier_provenance_hash ||
      !request->chance_limit_denominator ||
      request->chance_limit_numerator > request->chance_limit_denominator)
    return INVALID;
  for (uint32_t i = request->candidate_count;
       i < WM_MAX_ROBUST_FRONTIER_CANDIDATES; ++i)
    if (request->candidates[i] || request->expected_context_identities[i])
      return INVALID;

  Candidate items[WM_MAX_ROBUST_FRONTIER_CANDIDATES]{};
  for (uint32_t i = 0; i < request->candidate_count; ++i) {
    uint64_t identity = 0;
    if (!valid_context(request->candidates[i],
                       request->expected_context_identities[i], identity))
      return INVALID;
    items[i] = {request->candidates[i], identity};
  }
  std::sort(items, items + request->candidate_count,
            [](const Candidate &a, const Candidate &b) {
              return a.context->candidate_id < b.context->candidate_id;
            });
  const auto &first = *items[0].context;
  for (uint32_t i = 0; i < request->candidate_count; ++i) {
    const auto &c = *items[i].context;
    if ((i && (items[i - 1].context->candidate_id == c.candidate_id ||
               items[i - 1].identity == items[i].identity)) ||
        c.objective_id != first.objective_id ||
        c.constraint_semantics_id != first.constraint_semantics_id ||
        c.embodiment_id != first.embodiment_id ||
        c.action_space_id != first.action_space_id ||
        c.clock_domain_id != first.clock_domain_id ||
        c.alpha_numerator != first.alpha_numerator ||
        c.alpha_denominator != first.alpha_denominator ||
        c.common_denominator != first.common_denominator)
      return INVALID;
    for (uint32_t j = 0; j < i; ++j)
      if (items[j].context->tree_id == c.tree_id ||
          items[j].context->context_id == c.context_id)
        return INVALID;
  }

  auto &cert = cert_scratch;
  std::memset(&cert, 0, sizeof(cert));
  cert.struct_size = sizeof(cert);
  cert.abi_version = 101;
  cert.accepted = 1;
  cert.valid = 1;
  cert.frontier_revision = request->frontier_revision;
  cert.candidate_count = request->candidate_count;
  cert.chance_quantity_kind = request->chance_quantity_kind;
  cert.frontier_evidence_hash = request->frontier_evidence_hash;
  cert.frontier_id = request->frontier_id;
  cert.frontier_provenance_hash = request->frontier_provenance_hash;
  cert.chance_limit_numerator = request->chance_limit_numerator;
  cert.chance_limit_denominator = request->chance_limit_denominator;
  cert.objective_id = first.objective_id;
  cert.constraint_semantics_id = first.constraint_semantics_id;
  cert.embodiment_id = first.embodiment_id;
  cert.action_space_id = first.action_space_id;
  cert.clock_domain_id = first.clock_domain_id;
  cert.alpha_numerator = first.alpha_numerator;
  cert.alpha_denominator = first.alpha_denominator;
  cert.chance_common_denominator = first.common_denominator;
  const uint32_t q = request->chance_quantity_kind - 1;
  for (uint32_t i = 0; i < request->candidate_count; ++i) {
    const auto &c = *items[i].context;
    bool admissible = false;
    if (!probability_leq(c.possible_upper_numerators[q], c.common_denominator,
                         request->chance_limit_numerator,
                         request->chance_limit_denominator, admissible))
      return INVALID;
    cert.candidate_ids[i] = c.candidate_id;
    cert.context_identities[i] = items[i].identity;
    cert.possible_upper_numerators[i] = c.possible_upper_numerators[q];
    cert.admissible[i] = admissible ? 1U : 0U;
    if (admissible)
      ++cert.admissible_count;
  }

  for (uint32_t i = 0; i < request->candidate_count; ++i) {
    for (uint32_t j = i + 1; j < request->candidate_count; ++j) {
      wm_robust_risk_dominance_request pair{};
      pair.struct_size = sizeof(pair);
      pair.abi_version = 100;
      pair.proposal_only = 1;
      pair.comparison_revision = request->frontier_revision;
      pair.chance_quantity_kind = request->chance_quantity_kind;
      pair.comparison_evidence_hash = request->frontier_evidence_hash;
      pair.comparison_id =
          static_cast<uint64_t>(i) * WM_MAX_ROBUST_FRONTIER_CANDIDATES + j + 1;
      pair.comparison_provenance_hash = request->frontier_provenance_hash;
      pair.chance_limit_numerator = request->chance_limit_numerator;
      pair.chance_limit_denominator = request->chance_limit_denominator;
      pair.expected_a_context_identity = items[i].identity;
      pair.expected_b_context_identity = items[j].identity;
      pair.a = items[i].context;
      pair.b = items[j].context;
      wm_robust_risk_dominance_certificate relation{};
      wm_robust_risk_dominance_summary pair_summary{};
      if (wm_compare_robust_candidate_risks(&pair, &relation, &pair_summary))
        return INVALID;
      cert.relation[i * WM_MAX_ROBUST_FRONTIER_CANDIDATES + j] =
          static_cast<uint8_t>(relation.status);
      cert.relation[j * WM_MAX_ROBUST_FRONTIER_CANDIDATES + i] =
          inverse(relation.status);
      if (relation.status == WM_ROBUST_RISK_A_DOMINATES &&
          !cert.dominating_witness_ids[j])
        cert.dominating_witness_ids[j] = items[i].context->candidate_id;
      else if (relation.status == WM_ROBUST_RISK_B_DOMINATES &&
               !cert.dominating_witness_ids[i])
        cert.dominating_witness_ids[i] = items[j].context->candidate_id;
    }
  }
  for (uint32_t i = 0; i < request->candidate_count; ++i)
    if (cert.admissible[i] && !cert.dominating_witness_ids[i]) {
      cert.on_frontier[i] = 1;
      ++cert.frontier_count;
    }
  cert.status =
      cert.frontier_count ? WM_ROBUST_FRONTIER_VALID : WM_ROBUST_FRONTIER_EMPTY;

  wm_robust_finite_frontier_summary result{};
  result.struct_size = sizeof(result);
  result.abi_version = 101;
  result.status = cert.status;
  result.accepted = 1;
  result.valid = 1;
  result.proposal_only = 1;
  result.candidate_count = cert.candidate_count;
  result.admissible_count = cert.admissible_count;
  result.frontier_count = cert.frontier_count;
  result.frontier_id = cert.frontier_id;
  *output = cert;
  *summary = result;
  return 0;
}
