#include "worldmodel_distributionally_robust_expectation.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>
#include <limits>

namespace {
constexpr uint32_t INVALID = 1;
constexpr uint32_t ALIAS = 7;
thread_local wm_distributionally_robust_expectation_certificate cert_scratch;

struct Atom {
  double cost;
  uint64_t leaf;
  uint32_t index;
};

bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}

double down(double value) {
  return std::nextafter(value, -std::numeric_limits<double>::infinity());
}
double up(double value) {
  return std::nextafter(value, std::numeric_limits<double>::infinity());
}

int outcome_row(const wm_dimensioned_leaf_outcome_certificate &outcomes,
                uint64_t leaf, uint32_t kind) {
  for (uint32_t i = 0; i < outcomes.row_count; ++i)
    if (outcomes.leaf_transition_ids[i] == leaf &&
        outcomes.quantity_kinds[i] == kind)
      return static_cast<int>(i);
  return -1;
}

bool allocate(const wm_probability_ambiguity_envelope_certificate &ambiguity,
              const wm_dimensioned_leaf_outcome_certificate &outcomes,
              uint32_t kind, bool maximize, uint64_t *masses,
              double &expected) {
  Atom atoms[WM_MAX_HYBRID_TREE_EDGES]{};
  uint64_t assigned = 0;
  for (uint32_t i = 0; i < ambiguity.leaf_count; ++i) {
    const int row =
        outcome_row(outcomes, ambiguity.leaf_transition_ids[i], kind);
    if (row < 0)
      return false;
    const double cost =
        maximize ? outcomes.cost_uppers[row] : outcomes.cost_lowers[row];
    if (!std::isfinite(cost))
      return false;
    masses[i] = ambiguity.lower_mass_numerators[i];
    if (masses[i] > ambiguity.upper_mass_numerators[i] ||
        assigned > ambiguity.common_denominator - masses[i])
      return false;
    assigned += masses[i];
    atoms[i] = {cost, ambiguity.leaf_transition_ids[i], i};
  }
  if (assigned > ambiguity.common_denominator)
    return false;
  uint64_t remaining = ambiguity.common_denominator - assigned;
  std::sort(atoms, atoms + ambiguity.leaf_count,
            [maximize](const Atom &a, const Atom &b) {
              if (a.cost != b.cost)
                return maximize ? a.cost > b.cost : a.cost < b.cost;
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
  expected = 0.0;
  bool first = true;
  for (uint32_t i = 0; i < ambiguity.leaf_count; ++i) {
    const int row =
        outcome_row(outcomes, ambiguity.leaf_transition_ids[i], kind);
    const double cost =
        maximize ? outcomes.cost_uppers[row] : outcomes.cost_lowers[row];
    const double probability =
        static_cast<double>(masses[i]) /
        static_cast<double>(ambiguity.common_denominator);
    const double term =
        maximize ? up(up(cost * probability)) : down(down(cost * probability));
    if (!std::isfinite(term))
      return false;
    if (first) {
      expected = term;
      first = false;
    } else
      expected = maximize ? up(expected + term) : down(expected + term);
  }
  return !first && std::isfinite(expected);
}
} // namespace

extern "C" uint32_t wm_compute_distributionally_robust_expectation(
    const wm_distributionally_robust_expectation_request *request,
    wm_distributionally_robust_expectation_certificate *output,
    wm_distributionally_robust_expectation_summary *summary) {
  if (!request || !output || !summary || !request->ambiguity ||
      !request->outcomes)
    return INVALID;
  if (overlaps(output, sizeof(*output), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(summary, sizeof(*summary), request, sizeof(*request)))
    return ALIAS;
  if (request->struct_size != sizeof(*request) || request->abi_version != 96 ||
      request->proposal_only != 1 || request->robust_revision == 0 ||
      request->robust_evidence_hash == 0 || request->robust_id == 0 ||
      request->robust_provenance_hash == 0 ||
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
  certificate.abi_version = 96;
  certificate.accepted = 1;
  certificate.status = WM_ROBUST_EXPECTATION_VALID;
  certificate.valid = 1;
  certificate.robust_revision = request->robust_revision;
  certificate.leaf_count = ambiguity.leaf_count;
  certificate.quantity_count = WM_LEAF_OUTCOME_QUANTITY_COUNT;
  certificate.robust_evidence_hash = request->robust_evidence_hash;
  certificate.robust_id = request->robust_id;
  certificate.robust_provenance_hash = request->robust_provenance_hash;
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
    if (base < 0 || outcomes.quantity_ids[base] == 0 ||
        (outcomes.cost_directions[base] != WM_COST_INCREASING &&
         outcomes.cost_directions[base] != WM_COST_DECREASING))
      return INVALID;
    certificate.quantity_kinds[q] = q + 1;
    certificate.cost_directions[q] = outcomes.cost_directions[base];
    certificate.quantity_ids[q] = outcomes.quantity_ids[base];
    std::memcpy(certificate.si_exponents[q], outcomes.si_exponents[base],
                WM_SI_BASE_DIMENSIONS);
    for (uint32_t i = 0; i < ambiguity.leaf_count; ++i) {
      const int row =
          outcome_row(outcomes, ambiguity.leaf_transition_ids[i], q + 1);
      if (row < 0 ||
          outcomes.quantity_ids[row] != certificate.quantity_ids[q] ||
          outcomes.cost_directions[row] != certificate.cost_directions[q] ||
          std::memcmp(outcomes.si_exponents[row], certificate.si_exponents[q],
                      WM_SI_BASE_DIMENSIONS) != 0 ||
          outcomes.row_reserved[row] != 0 ||
          !std::isfinite(outcomes.cost_lowers[row]) ||
          !std::isfinite(outcomes.cost_uppers[row]) ||
          outcomes.cost_lowers[row] > outcomes.cost_uppers[row])
        return INVALID;
    }
    if (!allocate(ambiguity, outcomes, q + 1, false,
                  certificate.minimizing_mass_numerators[q],
                  certificate.robust_expected_lowers[q]) ||
        !allocate(ambiguity, outcomes, q + 1, true,
                  certificate.maximizing_mass_numerators[q],
                  certificate.robust_expected_uppers[q]) ||
        certificate.robust_expected_lowers[q] >
            certificate.robust_expected_uppers[q])
      return INVALID;
  }

  wm_distributionally_robust_expectation_summary result{};
  result.struct_size = sizeof(result);
  result.abi_version = 96;
  result.status = certificate.status;
  result.accepted = 1;
  result.valid = 1;
  result.proposal_only = 1;
  result.leaf_count = certificate.leaf_count;
  result.quantity_count = certificate.quantity_count;
  result.robust_id = certificate.robust_id;
  result.ambiguity_id = certificate.ambiguity_id;
  result.outcome_id = certificate.outcome_id;
  result.tree_id = certificate.tree_id;
  *output = certificate;
  *summary = result;
  return 0;
}
