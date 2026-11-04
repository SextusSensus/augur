#include "worldmodel_unique_robust_proposal.h"

#include <cstddef>
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1;
constexpr uint32_t ALIAS = 7;
thread_local wm_unique_robust_proposal_certificate cert_scratch;

bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}

uint8_t inverse(uint8_t status) {
  if (status == WM_ROBUST_RISK_A_DOMINATES)
    return WM_ROBUST_RISK_B_DOMINATES;
  if (status == WM_ROBUST_RISK_B_DOMINATES)
    return WM_ROBUST_RISK_A_DOMINATES;
  if (status == WM_ROBUST_RISK_A_INADMISSIBLE)
    return WM_ROBUST_RISK_B_INADMISSIBLE;
  if (status == WM_ROBUST_RISK_B_INADMISSIBLE)
    return WM_ROBUST_RISK_A_INADMISSIBLE;
  return status;
}

bool valid_frontier(const wm_robust_finite_frontier_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 101 || c.accepted != 1 ||
      c.valid != 1 ||
      (c.status != WM_ROBUST_FRONTIER_VALID &&
       c.status != WM_ROBUST_FRONTIER_EMPTY) ||
      !c.frontier_revision || !c.candidate_count ||
      c.candidate_count > WM_MAX_ROBUST_FRONTIER_CANDIDATES ||
      !c.chance_quantity_kind ||
      c.chance_quantity_kind > WM_LEAF_OUTCOME_QUANTITY_COUNT || c.reserved0 ||
      c.reserved1 || !c.frontier_evidence_hash || !c.frontier_id ||
      !c.frontier_provenance_hash || !c.chance_limit_denominator ||
      c.chance_limit_numerator > c.chance_limit_denominator ||
      !c.objective_id || !c.constraint_semantics_id || !c.embodiment_id ||
      !c.action_space_id || !c.clock_domain_id || !c.alpha_denominator ||
      c.alpha_numerator >= c.alpha_denominator || !c.chance_common_denominator)
    return false;
  uint32_t admissible_count = 0, frontier_count = 0;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_FRONTIER_CANDIDATES; ++i) {
    if (i >= c.candidate_count) {
      if (c.candidate_ids[i] || c.context_identities[i] ||
          c.dominating_witness_ids[i] || c.possible_upper_numerators[i] ||
          c.admissible[i] || c.on_frontier[i])
        return false;
      continue;
    }
    if (!c.candidate_ids[i] || !c.context_identities[i] ||
        (i && c.candidate_ids[i - 1] >= c.candidate_ids[i]) ||
        c.possible_upper_numerators[i] > c.chance_common_denominator ||
        c.admissible[i] > 1 || c.on_frontier[i] > 1 ||
        (c.on_frontier[i] &&
         (!c.admissible[i] || c.dominating_witness_ids[i])) ||
        (!c.admissible[i] && c.on_frontier[i]))
      return false;
    admissible_count += c.admissible[i];
    frontier_count += c.on_frontier[i];
  }
  for (uint32_t i = 0; i < WM_MAX_ROBUST_FRONTIER_CANDIDATES; ++i) {
    for (uint32_t j = 0; j < WM_MAX_ROBUST_FRONTIER_CANDIDATES; ++j) {
      const uint8_t relation =
          c.relation[i * WM_MAX_ROBUST_FRONTIER_CANDIDATES + j];
      if (i >= c.candidate_count || j >= c.candidate_count || i == j) {
        if (relation)
          return false;
      } else if (relation < WM_ROBUST_RISK_A_DOMINATES ||
                 relation > WM_ROBUST_RISK_BOTH_INADMISSIBLE ||
                 c.relation[j * WM_MAX_ROBUST_FRONTIER_CANDIDATES + i] !=
                     inverse(relation))
        return false;
    }
  }
  for (uint32_t i = 0; i < c.candidate_count; ++i) {
    if (c.admissible[i] && !c.on_frontier[i]) {
      bool witnessed = false;
      for (uint32_t j = 0; j < c.candidate_count; ++j)
        if (c.candidate_ids[j] == c.dominating_witness_ids[i] &&
            c.relation[j * WM_MAX_ROBUST_FRONTIER_CANDIDATES + i] ==
                WM_ROBUST_RISK_A_DOMINATES)
          witnessed = true;
      if (!witnessed)
        return false;
    }
  }
  return admissible_count == c.admissible_count &&
         frontier_count == c.frontier_count &&
         ((frontier_count && c.status == WM_ROBUST_FRONTIER_VALID) ||
          (!frontier_count && c.status == WM_ROBUST_FRONTIER_EMPTY));
}
} // namespace

extern "C" uint32_t wm_issue_unique_robust_proposal(
    const wm_unique_robust_proposal_request *request,
    wm_unique_robust_proposal_certificate *output,
    wm_unique_robust_proposal_summary *summary) {
  if (!request || !output || !summary || !request->frontier)
    return INVALID;
  if (overlaps(output, sizeof(*output), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(summary, sizeof(*summary), request, sizeof(*request)) ||
      overlaps(output, sizeof(*output), request->frontier,
               sizeof(*request->frontier)) ||
      overlaps(summary, sizeof(*summary), request->frontier,
               sizeof(*request->frontier)))
    return ALIAS;
  if (request->struct_size != sizeof(*request) || request->abi_version != 102 ||
      request->proposal_only != 1 || !request->proposal_revision ||
      !request->proposal_evidence_hash || !request->proposal_id ||
      !request->proposal_provenance_hash ||
      !request->expected_frontier_identity ||
      !valid_frontier(*request->frontier))
    return INVALID;
  const auto &f = *request->frontier;
  const uint64_t identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&f), sizeof(f));
  if (!identity || identity != request->expected_frontier_identity)
    return INVALID;

  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 102;
  c.accepted = 1;
  c.proposal_revision = request->proposal_revision;
  c.frontier_status = f.status;
  c.candidate_count = f.candidate_count;
  c.admissible_count = f.admissible_count;
  c.frontier_count = f.frontier_count;
  c.chance_quantity_kind = f.chance_quantity_kind;
  c.proposal_evidence_hash = request->proposal_evidence_hash;
  c.proposal_id = request->proposal_id;
  c.proposal_provenance_hash = request->proposal_provenance_hash;
  c.frontier_id = f.frontier_id;
  c.frontier_identity = identity;
  c.frontier_provenance_hash = f.frontier_provenance_hash;
  c.objective_id = f.objective_id;
  c.constraint_semantics_id = f.constraint_semantics_id;
  c.embodiment_id = f.embodiment_id;
  c.action_space_id = f.action_space_id;
  c.clock_domain_id = f.clock_domain_id;
  c.alpha_numerator = f.alpha_numerator;
  c.alpha_denominator = f.alpha_denominator;
  if (f.frontier_count == 1) {
    c.status = WM_UNIQUE_ROBUST_PROPOSED;
    c.proposed = 1;
    for (uint32_t i = 0; i < f.candidate_count; ++i)
      if (f.on_frontier[i]) {
        c.candidate_id = f.candidate_ids[i];
        c.context_identity = f.context_identities[i];
      }
  } else {
    c.status = WM_UNIQUE_ROBUST_ABSTAINED;
    c.abstained = 1;
  }

  wm_unique_robust_proposal_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 102;
  s.status = c.status;
  s.accepted = 1;
  s.proposed = c.proposed;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.proposal_id = c.proposal_id;
  s.frontier_id = c.frontier_id;
  s.candidate_id = c.candidate_id;
  *output = c;
  *summary = s;
  return 0;
}
