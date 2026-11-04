#include "worldmodel_distributionally_robust_chance.h"

#include <algorithm>
#include <cstddef>
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1;
constexpr uint32_t ALIAS = 7;
thread_local wm_distributionally_robust_chance_certificate cert_scratch;

struct Atom {
  uint32_t indicator;
  uint64_t leaf;
  uint32_t index;
};

bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}

int outcome_row(const wm_dimensioned_leaf_outcome_certificate &outcomes,
                uint64_t leaf, uint32_t kind) {
  for (uint32_t i = 0; i < outcomes.row_count; ++i)
    if (outcomes.leaf_transition_ids[i] == leaf &&
        outcomes.quantity_kinds[i] == kind)
      return static_cast<int>(i);
  return -1;
}

bool optimize(const wm_probability_ambiguity_envelope_certificate &ambiguity,
              const wm_dimensioned_leaf_outcome_certificate &outcomes,
              uint32_t kind, bool possible, bool maximize, uint64_t *masses,
              uint64_t &violation) {
  Atom atoms[WM_MAX_HYBRID_TREE_EDGES]{};
  uint64_t assigned = 0;
  for (uint32_t i = 0; i < ambiguity.leaf_count; ++i) {
    const int row =
        outcome_row(outcomes, ambiguity.leaf_transition_ids[i], kind);
    if (row < 0)
      return false;
    const uint32_t indicator = possible ? outcomes.violation_possible[row]
                                        : outcomes.violation_certain[row];
    if (indicator > 1 ||
        outcomes.violation_certain[row] > outcomes.violation_possible[row])
      return false;
    masses[i] = ambiguity.lower_mass_numerators[i];
    if (masses[i] > ambiguity.upper_mass_numerators[i] ||
        assigned > ambiguity.common_denominator - masses[i])
      return false;
    assigned += masses[i];
    atoms[i] = {indicator, ambiguity.leaf_transition_ids[i], i};
  }
  if (assigned > ambiguity.common_denominator)
    return false;
  uint64_t remaining = ambiguity.common_denominator - assigned;
  std::sort(atoms, atoms + ambiguity.leaf_count,
            [maximize](const Atom &a, const Atom &b) {
              if (a.indicator != b.indicator)
                return maximize ? a.indicator > b.indicator
                                : a.indicator < b.indicator;
              return a.leaf < b.leaf;
            });
  for (uint32_t i = 0; i < ambiguity.leaf_count && remaining; ++i) {
    const uint32_t index = atoms[i].index;
    const uint64_t capacity =
        ambiguity.upper_mass_numerators[index] - masses[index];
    const uint64_t take = std::min(capacity, remaining);
    masses[index] += take;
    remaining -= take;
  }
  if (remaining)
    return false;
  violation = 0;
  for (uint32_t i = 0; i < ambiguity.leaf_count; ++i) {
    const int row =
        outcome_row(outcomes, ambiguity.leaf_transition_ids[i], kind);
    const uint32_t indicator = possible ? outcomes.violation_possible[row]
                                        : outcomes.violation_certain[row];
    if (indicator && violation > ambiguity.common_denominator - masses[i])
      return false;
    if (indicator)
      violation += masses[i];
  }
  return violation <= ambiguity.common_denominator;
}
} // namespace

extern "C" uint32_t wm_compute_distributionally_robust_chance(
    const wm_distributionally_robust_chance_request *request,
    wm_distributionally_robust_chance_certificate *output,
    wm_distributionally_robust_chance_summary *summary) {
  if (!request || !output || !summary || !request->ambiguity ||
      !request->outcomes)
    return INVALID;
  if (overlaps(output, sizeof(*output), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(summary, sizeof(*summary), request, sizeof(*request)))
    return ALIAS;
  if (request->struct_size != sizeof(*request) || request->abi_version != 97 ||
      request->proposal_only != 1 || request->chance_revision == 0 ||
      request->chance_evidence_hash == 0 || request->chance_id == 0 ||
      request->chance_provenance_hash == 0 ||
      request->expected_ambiguity_identity == 0 ||
      request->expected_outcome_identity == 0)
    return INVALID;
  const auto &ambiguity = *request->ambiguity;
  const auto &outcomes = *request->outcomes;
  if (ambiguity.struct_size != sizeof(ambiguity) ||
      ambiguity.abi_version != 95 || ambiguity.accepted != 1 ||
      ambiguity.valid != 1 ||
      ambiguity.status != WM_PROBABILITY_AMBIGUITY_VALID ||
      ambiguity.reserved0 != 0 || ambiguity.reserved1 != 0 ||
      ambiguity.leaf_count == 0 ||
      ambiguity.leaf_count > WM_MAX_HYBRID_TREE_EDGES ||
      ambiguity.common_denominator == 0 ||
      ambiguity.lower_sum_numerator > ambiguity.common_denominator ||
      ambiguity.upper_sum_numerator < ambiguity.common_denominator ||
      outcomes.struct_size != sizeof(outcomes) || outcomes.abi_version != 89 ||
      outcomes.accepted != 1 || outcomes.valid != 1 ||
      outcomes.abstained != 0 || outcomes.status != WM_LEAF_OUTCOME_VALID ||
      outcomes.leaf_count != ambiguity.leaf_count ||
      outcomes.quantity_count != WM_LEAF_OUTCOME_QUANTITY_COUNT ||
      outcomes.row_count !=
          ambiguity.leaf_count * WM_LEAF_OUTCOME_QUANTITY_COUNT)
    return INVALID;
  const uint64_t ambiguity_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&ambiguity), sizeof(ambiguity));
  const uint64_t outcome_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&outcomes), sizeof(outcomes));
  if (!ambiguity_identity || !outcome_identity ||
      ambiguity_identity != request->expected_ambiguity_identity ||
      outcome_identity != request->expected_outcome_identity ||
      outcomes.measure_id != ambiguity.measure_id ||
      outcomes.measure_identity != ambiguity.measure_identity ||
      outcomes.tree_id != ambiguity.tree_id)
    return INVALID;

  auto &certificate = cert_scratch;
  std::memset(&certificate, 0, sizeof(certificate));
  certificate.struct_size = sizeof(certificate);
  certificate.abi_version = 97;
  certificate.accepted = 1;
  certificate.status = WM_ROBUST_CHANCE_VALID;
  certificate.valid = 1;
  certificate.chance_revision = request->chance_revision;
  certificate.leaf_count = ambiguity.leaf_count;
  certificate.quantity_count = WM_LEAF_OUTCOME_QUANTITY_COUNT;
  certificate.chance_evidence_hash = request->chance_evidence_hash;
  certificate.chance_id = request->chance_id;
  certificate.chance_provenance_hash = request->chance_provenance_hash;
  certificate.ambiguity_id = ambiguity.ambiguity_id;
  certificate.ambiguity_identity = ambiguity_identity;
  certificate.outcome_id = outcomes.outcome_id;
  certificate.outcome_identity = outcome_identity;
  certificate.measure_id = ambiguity.measure_id;
  certificate.measure_identity = ambiguity.measure_identity;
  certificate.tree_id = ambiguity.tree_id;
  certificate.common_denominator = ambiguity.common_denominator;
  for (uint32_t q = 0; q < WM_LEAF_OUTCOME_QUANTITY_COUNT; ++q) {
    const int base =
        outcome_row(outcomes, ambiguity.leaf_transition_ids[0], q + 1);
    if (base < 0 || outcomes.quantity_ids[base] == 0)
      return INVALID;
    certificate.quantity_kinds[q] = q + 1;
    certificate.quantity_ids[q] = outcomes.quantity_ids[base];
    for (uint32_t i = 0; i < ambiguity.leaf_count; ++i) {
      const int row =
          outcome_row(outcomes, ambiguity.leaf_transition_ids[i], q + 1);
      if (row < 0 ||
          outcomes.quantity_ids[row] != certificate.quantity_ids[q] ||
          outcomes.violation_possible[row] > 1 ||
          outcomes.violation_certain[row] > 1 ||
          outcomes.violation_certain[row] > outcomes.violation_possible[row])
        return INVALID;
    }
    if (!optimize(ambiguity, outcomes, q + 1, false, false,
                  certificate.certain_minimizing_masses[q],
                  certificate.certain_lower_numerators[q]) ||
        !optimize(ambiguity, outcomes, q + 1, false, true,
                  certificate.certain_maximizing_masses[q],
                  certificate.certain_upper_numerators[q]) ||
        !optimize(ambiguity, outcomes, q + 1, true, false,
                  certificate.possible_minimizing_masses[q],
                  certificate.possible_lower_numerators[q]) ||
        !optimize(ambiguity, outcomes, q + 1, true, true,
                  certificate.possible_maximizing_masses[q],
                  certificate.possible_upper_numerators[q]) ||
        certificate.certain_lower_numerators[q] >
            certificate.certain_upper_numerators[q] ||
        certificate.possible_lower_numerators[q] >
            certificate.possible_upper_numerators[q] ||
        certificate.certain_lower_numerators[q] >
            certificate.possible_lower_numerators[q] ||
        certificate.certain_upper_numerators[q] >
            certificate.possible_upper_numerators[q])
      return INVALID;
  }

  wm_distributionally_robust_chance_summary result{};
  result.struct_size = sizeof(result);
  result.abi_version = 97;
  result.status = certificate.status;
  result.accepted = 1;
  result.valid = 1;
  result.proposal_only = 1;
  result.leaf_count = certificate.leaf_count;
  result.quantity_count = certificate.quantity_count;
  result.chance_id = certificate.chance_id;
  result.ambiguity_id = certificate.ambiguity_id;
  result.outcome_id = certificate.outcome_id;
  result.tree_id = certificate.tree_id;
  result.common_denominator = certificate.common_denominator;
  *output = certificate;
  *summary = result;
  return 0;
}
