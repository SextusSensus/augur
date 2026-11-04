#include "worldmodel_distributionally_robust_cvar.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>
#include <limits>

namespace {
constexpr uint32_t INVALID = 1;
constexpr uint32_t ALIAS = 7;
thread_local wm_distributionally_robust_cvar_certificate cert_scratch;

struct Atom {
  double excess;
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

int loss_row(const wm_dimensioned_leaf_outcome_certificate &outcomes,
             uint64_t leaf) {
  for (uint32_t i = 0; i < outcomes.row_count; ++i)
    if (outcomes.leaf_transition_ids[i] == leaf &&
        outcomes.quantity_kinds[i] == WM_OUTCOME_TERMINAL_LOSS)
      return static_cast<int>(i);
  return -1;
}

bool extreme_distribution(
    const wm_probability_ambiguity_envelope_certificate &ambiguity,
    const wm_dimensioned_leaf_outcome_certificate &outcomes, bool upper,
    uint64_t *masses) {
  Atom atoms[WM_MAX_HYBRID_TREE_EDGES]{};
  uint64_t assigned = 0;
  for (uint32_t i = 0; i < ambiguity.leaf_count; ++i) {
    const int row = loss_row(outcomes, ambiguity.leaf_transition_ids[i]);
    if (row < 0)
      return false;
    const double loss =
        upper ? outcomes.cost_uppers[row] : outcomes.cost_lowers[row];
    if (!std::isfinite(loss))
      return false;
    masses[i] = ambiguity.lower_mass_numerators[i];
    if (masses[i] > ambiguity.upper_mass_numerators[i] ||
        assigned > ambiguity.common_denominator - masses[i])
      return false;
    assigned += masses[i];
    atoms[i] = {loss, ambiguity.leaf_transition_ids[i], i};
  }
  if (assigned > ambiguity.common_denominator)
    return false;
  uint64_t remaining = ambiguity.common_denominator - assigned;
  std::sort(atoms, atoms + ambiguity.leaf_count,
            [upper](const Atom &a, const Atom &b) {
              if (a.excess != b.excess)
                return upper ? a.excess > b.excess : a.excess < b.excess;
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
  return remaining == 0;
}

bool fixed_excess_expectation(
    const wm_probability_ambiguity_envelope_certificate &ambiguity,
    const wm_dimensioned_leaf_outcome_certificate &outcomes, double eta,
    bool upper, const uint64_t *masses, double &expected) {
  expected = 0.0;
  bool first = true;
  for (uint32_t i = 0; i < ambiguity.leaf_count; ++i) {
    const int row = loss_row(outcomes, ambiguity.leaf_transition_ids[i]);
    const double loss =
        upper ? outcomes.cost_uppers[row] : outcomes.cost_lowers[row];
    const double excess = std::max(0.0, loss - eta);
    const double probability =
        static_cast<double>(masses[i]) /
        static_cast<double>(ambiguity.common_denominator);
    const double term =
        upper ? up(up(excess * probability)) : down(down(excess * probability));
    if (!std::isfinite(term))
      return false;
    if (first) {
      expected = term;
      first = false;
    } else
      expected = upper ? up(expected + term) : down(expected + term);
  }
  return !first && std::isfinite(expected);
}

bool endpoint(const wm_probability_ambiguity_envelope_certificate &ambiguity,
              const wm_dimensioned_leaf_outcome_certificate &outcomes,
              uint64_t alpha_num, uint64_t alpha_den, bool upper, double &best,
              double &eta_out, uint64_t &leaf_out, uint64_t *masses_out) {
  bool found = false;
  const double scale = static_cast<double>(alpha_den) /
                       static_cast<double>(alpha_den - alpha_num);
  uint64_t extreme_masses[WM_MAX_HYBRID_TREE_EDGES]{};
  if (!extreme_distribution(ambiguity, outcomes, upper, extreme_masses))
    return false;
  for (uint32_t k = 0; k < ambiguity.leaf_count; ++k) {
    const int row = loss_row(outcomes, ambiguity.leaf_transition_ids[k]);
    if (row < 0)
      return false;
    const double eta =
        upper ? outcomes.cost_uppers[row] : outcomes.cost_lowers[row];
    if (!std::isfinite(eta))
      return false;
    double excess = 0.0;
    if (!fixed_excess_expectation(ambiguity, outcomes, eta, upper,
                                  extreme_masses, excess))
      return false;
    double value =
        upper ? up(eta + up(scale * excess)) : down(eta + down(scale * excess));
    if (!std::isfinite(value))
      return false;
    if (!found || value < best ||
        (value == best && ambiguity.leaf_transition_ids[k] < leaf_out)) {
      found = true;
      best = value;
      eta_out = eta;
      leaf_out = ambiguity.leaf_transition_ids[k];
      std::memcpy(masses_out, extreme_masses, sizeof(extreme_masses));
    }
  }
  return found;
}
} // namespace

extern "C" uint32_t wm_compute_distributionally_robust_cvar(
    const wm_distributionally_robust_cvar_request *request,
    wm_distributionally_robust_cvar_certificate *output,
    wm_distributionally_robust_cvar_summary *summary) {
  if (!request || !output || !summary || !request->ambiguity ||
      !request->outcomes)
    return INVALID;
  if (overlaps(output, sizeof(*output), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(summary, sizeof(*summary), request, sizeof(*request)))
    return ALIAS;
  if (request->struct_size != sizeof(*request) || request->abi_version != 98 ||
      request->proposal_only != 1 || request->cvar_revision == 0 ||
      request->cvar_evidence_hash == 0 || request->cvar_id == 0 ||
      request->cvar_provenance_hash == 0 || request->alpha_numerator == 0 ||
      request->alpha_denominator == 0 ||
      request->alpha_numerator >= request->alpha_denominator ||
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
  for (uint32_t i = 0; i < ambiguity.leaf_count; ++i) {
    const int row = loss_row(outcomes, ambiguity.leaf_transition_ids[i]);
    if (row < 0 || outcomes.quantity_ids[row] == 0 ||
        outcomes.cost_directions[row] != WM_COST_INCREASING ||
        outcomes.row_reserved[row] != 0 ||
        std::memcmp(outcomes.si_exponents[row], "\0\0\0\0\0\0\0", 7) != 0 ||
        !std::isfinite(outcomes.cost_lowers[row]) ||
        !std::isfinite(outcomes.cost_uppers[row]) ||
        outcomes.cost_lowers[row] > outcomes.cost_uppers[row])
      return INVALID;
  }

  auto &certificate = cert_scratch;
  std::memset(&certificate, 0, sizeof(certificate));
  certificate.struct_size = sizeof(certificate);
  certificate.abi_version = 98;
  certificate.accepted = 1;
  certificate.status = WM_ROBUST_CVAR_VALID;
  certificate.valid = 1;
  certificate.cvar_revision = request->cvar_revision;
  certificate.leaf_count = ambiguity.leaf_count;
  certificate.quantity_kind = WM_OUTCOME_TERMINAL_LOSS;
  certificate.cvar_evidence_hash = request->cvar_evidence_hash;
  certificate.cvar_id = request->cvar_id;
  certificate.cvar_provenance_hash = request->cvar_provenance_hash;
  certificate.alpha_numerator = request->alpha_numerator;
  certificate.alpha_denominator = request->alpha_denominator;
  certificate.ambiguity_id = ambiguity.ambiguity_id;
  certificate.ambiguity_identity = ambiguity_identity;
  certificate.outcome_id = outcomes.outcome_id;
  certificate.outcome_identity = outcome_identity;
  certificate.measure_id = ambiguity.measure_id;
  certificate.measure_identity = ambiguity.measure_identity;
  certificate.tree_id = ambiguity.tree_id;
  certificate.common_denominator = ambiguity.common_denominator;
  if (!endpoint(ambiguity, outcomes, request->alpha_numerator,
                request->alpha_denominator, false,
                certificate.robust_cvar_lower, certificate.lower_threshold,
                certificate.lower_threshold_leaf_id,
                certificate.minimizing_mass_numerators) ||
      !endpoint(ambiguity, outcomes, request->alpha_numerator,
                request->alpha_denominator, true, certificate.robust_cvar_upper,
                certificate.upper_threshold,
                certificate.upper_threshold_leaf_id,
                certificate.maximizing_mass_numerators) ||
      certificate.robust_cvar_lower > certificate.robust_cvar_upper)
    return INVALID;
  for (uint32_t i = 0; i < 4; ++i) {
    certificate.robust_cvar_lower = down(certificate.robust_cvar_lower);
    certificate.robust_cvar_upper = up(certificate.robust_cvar_upper);
  }

  wm_distributionally_robust_cvar_summary result{};
  result.struct_size = sizeof(result);
  result.abi_version = 98;
  result.status = certificate.status;
  result.accepted = 1;
  result.valid = 1;
  result.proposal_only = 1;
  result.leaf_count = certificate.leaf_count;
  result.cvar_id = certificate.cvar_id;
  result.ambiguity_id = certificate.ambiguity_id;
  result.outcome_id = certificate.outcome_id;
  result.tree_id = certificate.tree_id;
  result.alpha_numerator = certificate.alpha_numerator;
  result.alpha_denominator = certificate.alpha_denominator;
  *output = certificate;
  *summary = result;
  return 0;
}
