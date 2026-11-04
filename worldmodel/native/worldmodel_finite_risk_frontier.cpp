#include "worldmodel_finite_risk_frontier.h"
#include "worldmodel_risk_comparison_internal.h"

#include <algorithm>
#include <cstddef>
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1;
constexpr uint32_t ALIAS = 7;
thread_local wm_finite_risk_frontier_certificate cert_scratch;

struct Candidate {
  wm_risk_candidate_bundle bundle;
  uint64_t candidate_id;
  uint64_t context_identity;
};

bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}

uint32_t inverse_relation(uint32_t relation) {
  if (relation == WM_RISK_A_DOMINATES)
    return WM_RISK_B_DOMINATES;
  if (relation == WM_RISK_B_DOMINATES)
    return WM_RISK_A_DOMINATES;
  if (relation == WM_RISK_A_INADMISSIBLE)
    return WM_RISK_B_INADMISSIBLE;
  if (relation == WM_RISK_B_INADMISSIBLE)
    return WM_RISK_A_INADMISSIBLE;
  return relation;
}
} // namespace

extern "C" uint32_t wm_construct_finite_risk_frontier(
    const wm_finite_risk_frontier_request *request,
    wm_finite_risk_frontier_certificate *output,
    wm_finite_risk_frontier_summary *summary) {
  if (!request || !output || !summary)
    return INVALID;
  if (overlaps(output, sizeof(*output), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(summary, sizeof(*summary), request, sizeof(*request)))
    return ALIAS;
  if (request->struct_size != sizeof(*request) || request->abi_version != 94 ||
      request->proposal_only != 1 || request->frontier_revision == 0 ||
      request->candidate_count == 0 ||
      request->candidate_count > WM_MAX_RISK_FRONTIER_CANDIDATES ||
      request->chance_quantity_kind == 0 ||
      request->chance_quantity_kind > WM_EXPECTED_COST_QUANTITY_COUNT ||
      request->reserved0 != 0 || request->reserved1 != 0 ||
      request->frontier_evidence_hash == 0 || request->frontier_id == 0 ||
      request->frontier_provenance_hash == 0 ||
      request->chance_limit_denominator == 0 ||
      request->chance_limit_numerator > request->chance_limit_denominator)
    return INVALID;
  for (uint32_t i = request->candidate_count;
       i < WM_MAX_RISK_FRONTIER_CANDIDATES; ++i) {
    if (request->candidates[i].context || request->candidates[i].risk ||
        request->candidates[i].aggregation)
      return INVALID;
  }

  Candidate candidates[WM_MAX_RISK_FRONTIER_CANDIDATES]{};
  for (uint32_t i = 0; i < request->candidate_count; ++i) {
    uint64_t identity = 0;
    if (!wm_internal::validate_risk_bundle(request->candidates[i], identity))
      return INVALID;
    candidates[i] = {request->candidates[i],
                     request->candidates[i].context->candidate_id, identity};
  }
  std::sort(candidates, candidates + request->candidate_count,
            [](const Candidate &a, const Candidate &b) {
              return a.candidate_id < b.candidate_id;
            });

  const auto &first = *candidates[0].bundle.context;
  const uint64_t common_denominator =
      candidates[0].bundle.aggregation->chance_common_denominator;
  for (uint32_t i = 0; i < request->candidate_count; ++i) {
    const auto &c = *candidates[i].bundle.context;
    const auto &g = *candidates[i].bundle.aggregation;
    if ((i != 0 &&
         (candidates[i - 1].candidate_id == candidates[i].candidate_id ||
          candidates[i - 1].context_identity ==
              candidates[i].context_identity)) ||
        c.objective_id != first.objective_id ||
        c.constraint_semantics_id != first.constraint_semantics_id ||
        c.embodiment_id != first.embodiment_id ||
        c.action_space_id != first.action_space_id ||
        c.clock_domain_id != first.clock_domain_id ||
        c.alpha_numerator != first.alpha_numerator ||
        c.alpha_denominator != first.alpha_denominator ||
        g.chance_common_denominator != common_denominator ||
        common_denominator == 0)
      return INVALID;
    for (uint32_t j = 0; j < i; ++j) {
      if (c.tree_id == candidates[j].bundle.context->tree_id)
        return INVALID;
    }
  }

  auto &certificate = cert_scratch;
  std::memset(&certificate, 0, sizeof(certificate));
  certificate.struct_size = sizeof(certificate);
  certificate.abi_version = 94;
  certificate.accepted = 1;
  certificate.valid = 1;
  certificate.frontier_revision = request->frontier_revision;
  certificate.candidate_count = request->candidate_count;
  certificate.chance_quantity_kind = request->chance_quantity_kind;
  certificate.frontier_evidence_hash = request->frontier_evidence_hash;
  certificate.frontier_id = request->frontier_id;
  certificate.frontier_provenance_hash = request->frontier_provenance_hash;
  certificate.chance_limit_numerator = request->chance_limit_numerator;
  certificate.chance_limit_denominator = request->chance_limit_denominator;
  certificate.objective_id = first.objective_id;
  certificate.constraint_semantics_id = first.constraint_semantics_id;
  certificate.embodiment_id = first.embodiment_id;
  certificate.action_space_id = first.action_space_id;
  certificate.clock_domain_id = first.clock_domain_id;
  certificate.alpha_numerator = first.alpha_numerator;
  certificate.alpha_denominator = first.alpha_denominator;

  const uint32_t q = request->chance_quantity_kind - 1;
  for (uint32_t i = 0; i < request->candidate_count; ++i) {
    const auto &g = *candidates[i].bundle.aggregation;
    const uint64_t possible = g.possible_violation_numerators[q];
    if (possible > common_denominator ||
        g.certain_violation_numerators[q] > possible)
      return INVALID;
    bool admissible = false;
    if (!wm_internal::exact_probability_leq(
            possible, common_denominator, request->chance_limit_numerator,
            request->chance_limit_denominator, admissible))
      return INVALID;
    certificate.candidate_ids[i] = candidates[i].candidate_id;
    certificate.context_identities[i] = candidates[i].context_identity;
    certificate.admissible[i] = admissible ? 1U : 0U;
    if (admissible)
      ++certificate.admissible_count;
  }

  for (uint32_t i = 0; i < request->candidate_count; ++i) {
    for (uint32_t j = i + 1; j < request->candidate_count; ++j) {
      wm_risk_dominance_comparison_request pair{};
      pair.struct_size = sizeof(pair);
      pair.abi_version = 93;
      pair.proposal_only = 1;
      pair.comparison_revision = request->frontier_revision;
      pair.chance_quantity_kind = request->chance_quantity_kind;
      pair.comparison_evidence_hash = request->frontier_evidence_hash;
      pair.comparison_id =
          static_cast<uint64_t>(i) * WM_MAX_RISK_FRONTIER_CANDIDATES + j + 1;
      pair.comparison_provenance_hash = request->frontier_provenance_hash;
      pair.chance_limit_numerator = request->chance_limit_numerator;
      pair.chance_limit_denominator = request->chance_limit_denominator;
      pair.a = candidates[i].bundle;
      pair.b = candidates[j].bundle;
      wm_risk_dominance_comparison_certificate relation{};
      wm_risk_dominance_comparison_summary pair_summary{};
      if (wm_compare_candidate_risks(&pair, &relation, &pair_summary) != 0)
        return INVALID;
      certificate.relation[i * WM_MAX_RISK_FRONTIER_CANDIDATES + j] =
          static_cast<uint8_t>(relation.status);
      certificate.relation[j * WM_MAX_RISK_FRONTIER_CANDIDATES + i] =
          static_cast<uint8_t>(inverse_relation(relation.status));
      if (relation.status == WM_RISK_A_DOMINATES &&
          certificate.dominating_witness_ids[j] == 0)
        certificate.dominating_witness_ids[j] = candidates[i].candidate_id;
      else if (relation.status == WM_RISK_B_DOMINATES &&
               certificate.dominating_witness_ids[i] == 0)
        certificate.dominating_witness_ids[i] = candidates[j].candidate_id;
    }
  }

  for (uint32_t i = 0; i < request->candidate_count; ++i) {
    if (certificate.admissible[i] &&
        certificate.dominating_witness_ids[i] == 0) {
      certificate.on_frontier[i] = 1;
      ++certificate.frontier_count;
    }
  }
  certificate.status = certificate.frontier_count ? WM_RISK_FRONTIER_VALID
                                                  : WM_RISK_FRONTIER_EMPTY;

  wm_finite_risk_frontier_summary result{};
  result.struct_size = sizeof(result);
  result.abi_version = 94;
  result.status = certificate.status;
  result.accepted = 1;
  result.valid = 1;
  result.proposal_only = 1;
  result.candidate_count = certificate.candidate_count;
  result.admissible_count = certificate.admissible_count;
  result.frontier_count = certificate.frontier_count;
  result.frontier_id = certificate.frontier_id;
  *output = certificate;
  *summary = result;
  return 0;
}
