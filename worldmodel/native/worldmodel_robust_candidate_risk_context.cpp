#include "worldmodel_robust_candidate_risk_context.h"

#include <cmath>
#include <cstddef>
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1;
constexpr uint32_t ALIAS = 7;
thread_local wm_robust_candidate_risk_context_certificate cert_scratch;

bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}
bool interval(double lower, double upper) {
  return std::isfinite(lower) && std::isfinite(upper) && lower <= upper;
}
} // namespace

extern "C" uint32_t wm_validate_robust_candidate_risk_context(
    const wm_robust_candidate_risk_context_request *request,
    wm_robust_candidate_risk_context_certificate *output,
    wm_robust_candidate_risk_context_summary *summary) {
  if (!request || !output || !summary || !request->expectation ||
      !request->chance || !request->cvar || !request->tree)
    return INVALID;
  if (overlaps(output, sizeof(*output), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(summary, sizeof(*summary), request, sizeof(*request)))
    return ALIAS;
  if (request->struct_size != sizeof(*request) || request->abi_version != 99 ||
      request->proposal_only != 1 || request->context_revision == 0 ||
      request->context_evidence_hash == 0 || request->context_id == 0 ||
      request->context_provenance_hash == 0 || request->objective_id == 0 ||
      request->constraint_semantics_id == 0 ||
      request->objective_id == request->constraint_semantics_id ||
      request->expected_alpha_numerator == 0 ||
      request->expected_alpha_denominator == 0 ||
      request->expected_alpha_numerator >=
          request->expected_alpha_denominator ||
      request->expected_expectation_identity == 0 ||
      request->expected_chance_identity == 0 ||
      request->expected_cvar_identity == 0 ||
      request->expected_tree_identity == 0)
    return INVALID;
  const auto &expectation = *request->expectation;
  const auto &chance = *request->chance;
  const auto &cvar = *request->cvar;
  const auto &tree = *request->tree;
  if (expectation.struct_size != sizeof(expectation) ||
      expectation.abi_version != 96 || expectation.accepted != 1 ||
      expectation.valid != 1 ||
      expectation.status != WM_ROBUST_EXPECTATION_VALID ||
      expectation.reserved0 != 0 || expectation.reserved1 != 0 ||
      expectation.quantity_count != 6 || chance.struct_size != sizeof(chance) ||
      chance.abi_version != 97 || chance.accepted != 1 || chance.valid != 1 ||
      chance.status != WM_ROBUST_CHANCE_VALID || chance.reserved0 != 0 ||
      chance.reserved1 != 0 || chance.quantity_count != 6 ||
      cvar.struct_size != sizeof(cvar) || cvar.abi_version != 98 ||
      cvar.accepted != 1 || cvar.valid != 1 ||
      cvar.status != WM_ROBUST_CVAR_VALID || cvar.reserved0 != 0 ||
      cvar.reserved1 != 0 || cvar.quantity_kind != WM_OUTCOME_TERMINAL_LOSS ||
      tree.struct_size != sizeof(tree) || tree.abi_version != 67 ||
      tree.accepted != 1 || tree.valid != 1 || tree.abstained != 0 ||
      tree.tree_id == 0 || tree.candidate_id == 0 || tree.embodiment_id == 0 ||
      tree.action_space_id == 0 || tree.clock_domain_id == 0)
    return INVALID;
  const uint64_t expectation_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&expectation),
      sizeof(expectation));
  const uint64_t chance_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&chance), sizeof(chance));
  const uint64_t cvar_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&cvar), sizeof(cvar));
  uint64_t tree_identity = 0;
  if (!expectation_identity || !chance_identity || !cvar_identity ||
      wm_digest_canonical_hybrid_scenario_tree(&tree, &tree_identity) != 0 ||
      !tree_identity ||
      expectation_identity != request->expected_expectation_identity ||
      chance_identity != request->expected_chance_identity ||
      cvar_identity != request->expected_cvar_identity ||
      tree_identity != request->expected_tree_identity)
    return INVALID;
  if (expectation.ambiguity_id != chance.ambiguity_id ||
      expectation.ambiguity_id != cvar.ambiguity_id ||
      expectation.ambiguity_identity != chance.ambiguity_identity ||
      expectation.ambiguity_identity != cvar.ambiguity_identity ||
      expectation.outcome_id != chance.outcome_id ||
      expectation.outcome_id != cvar.outcome_id ||
      expectation.outcome_identity != chance.outcome_identity ||
      expectation.outcome_identity != cvar.outcome_identity ||
      expectation.measure_id != chance.measure_id ||
      expectation.measure_id != cvar.measure_id ||
      expectation.measure_identity != chance.measure_identity ||
      expectation.measure_identity != cvar.measure_identity ||
      expectation.tree_id != chance.tree_id ||
      expectation.tree_id != cvar.tree_id ||
      expectation.tree_id != tree.tree_id ||
      expectation.leaf_count != chance.leaf_count ||
      expectation.leaf_count != cvar.leaf_count ||
      expectation.common_denominator != chance.common_denominator ||
      expectation.common_denominator != cvar.common_denominator ||
      expectation.common_denominator == 0 ||
      expectation.quantity_kinds[5] != 6 ||
      !interval(expectation.robust_expected_lowers[5],
                expectation.robust_expected_uppers[5]) ||
      !interval(cvar.robust_cvar_lower, cvar.robust_cvar_upper) ||
      cvar.alpha_numerator != request->expected_alpha_numerator ||
      cvar.alpha_denominator != request->expected_alpha_denominator)
    return INVALID;
  for (uint32_t q = 0; q < 6; ++q) {
    if (chance.quantity_kinds[q] != q + 1 ||
        chance.certain_lower_numerators[q] >
            chance.certain_upper_numerators[q] ||
        chance.possible_lower_numerators[q] >
            chance.possible_upper_numerators[q] ||
        chance.certain_lower_numerators[q] >
            chance.possible_lower_numerators[q] ||
        chance.certain_upper_numerators[q] >
            chance.possible_upper_numerators[q] ||
        chance.possible_upper_numerators[q] > chance.common_denominator)
      return INVALID;
  }

  auto &certificate = cert_scratch;
  std::memset(&certificate, 0, sizeof(certificate));
  certificate.struct_size = sizeof(certificate);
  certificate.abi_version = 99;
  certificate.accepted = 1;
  certificate.status = WM_ROBUST_CANDIDATE_RISK_CONTEXT_VALID;
  certificate.valid = 1;
  certificate.context_revision = request->context_revision;
  certificate.leaf_count = expectation.leaf_count;
  certificate.quantity_count = 6;
  certificate.context_evidence_hash = request->context_evidence_hash;
  certificate.context_id = request->context_id;
  certificate.context_provenance_hash = request->context_provenance_hash;
  certificate.objective_id = request->objective_id;
  certificate.constraint_semantics_id = request->constraint_semantics_id;
  certificate.expectation_id = expectation.robust_id;
  certificate.expectation_identity = expectation_identity;
  certificate.chance_id = chance.chance_id;
  certificate.chance_identity = chance_identity;
  certificate.cvar_id = cvar.cvar_id;
  certificate.cvar_identity = cvar_identity;
  certificate.ambiguity_id = expectation.ambiguity_id;
  certificate.ambiguity_identity = expectation.ambiguity_identity;
  certificate.outcome_id = expectation.outcome_id;
  certificate.outcome_identity = expectation.outcome_identity;
  certificate.measure_id = expectation.measure_id;
  certificate.measure_identity = expectation.measure_identity;
  certificate.tree_id = tree.tree_id;
  certificate.tree_identity = tree_identity;
  certificate.tree_provenance_hash = tree.tree_provenance_hash;
  certificate.candidate_id = tree.candidate_id;
  certificate.embodiment_id = tree.embodiment_id;
  certificate.action_space_id = tree.action_space_id;
  certificate.clock_domain_id = tree.clock_domain_id;
  certificate.common_denominator = expectation.common_denominator;
  certificate.alpha_numerator = cvar.alpha_numerator;
  certificate.alpha_denominator = cvar.alpha_denominator;
  certificate.robust_expected_loss_lower =
      expectation.robust_expected_lowers[5];
  certificate.robust_expected_loss_upper =
      expectation.robust_expected_uppers[5];
  certificate.robust_cvar_lower = cvar.robust_cvar_lower;
  certificate.robust_cvar_upper = cvar.robust_cvar_upper;
  std::memcpy(certificate.certain_lower_numerators,
              chance.certain_lower_numerators,
              sizeof(certificate.certain_lower_numerators));
  std::memcpy(certificate.certain_upper_numerators,
              chance.certain_upper_numerators,
              sizeof(certificate.certain_upper_numerators));
  std::memcpy(certificate.possible_lower_numerators,
              chance.possible_lower_numerators,
              sizeof(certificate.possible_lower_numerators));
  std::memcpy(certificate.possible_upper_numerators,
              chance.possible_upper_numerators,
              sizeof(certificate.possible_upper_numerators));

  wm_robust_candidate_risk_context_summary result{};
  result.struct_size = sizeof(result);
  result.abi_version = 99;
  result.status = certificate.status;
  result.accepted = 1;
  result.valid = 1;
  result.proposal_only = 1;
  result.context_id = certificate.context_id;
  result.objective_id = certificate.objective_id;
  result.constraint_semantics_id = certificate.constraint_semantics_id;
  result.candidate_id = certificate.candidate_id;
  result.embodiment_id = certificate.embodiment_id;
  result.action_space_id = certificate.action_space_id;
  *output = certificate;
  *summary = result;
  return 0;
}
