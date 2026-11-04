#include "worldmodel_probability_ambiguity_envelope.h"

#include <algorithm>
#include <cstddef>
#include <cstring>
#include <limits>

namespace {
constexpr uint32_t INVALID = 1;
constexpr uint32_t ALIAS = 7;
thread_local wm_probability_ambiguity_envelope_certificate cert_scratch;

struct Bound {
  uint64_t leaf, lower_num, lower_den, upper_num, upper_den;
};

bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}

uint64_t gcd(uint64_t a, uint64_t b) {
  while (b) {
    const uint64_t t = a % b;
    a = b;
    b = t;
  }
  return a;
}

bool multiply(uint64_t a, uint64_t b, uint64_t &result) {
  if (a != 0 && b > std::numeric_limits<uint64_t>::max() / a)
    return false;
  result = a * b;
  return true;
}

bool add(uint64_t a, uint64_t b, uint64_t &result) {
  if (b > std::numeric_limits<uint64_t>::max() - a)
    return false;
  result = a + b;
  return true;
}

bool lcm(uint64_t a, uint64_t b, uint64_t &result) {
  if (!a || !b)
    return false;
  return multiply(a / gcd(a, b), b, result);
}

bool rational_leq(uint64_t an, uint64_t ad, uint64_t bn, uint64_t bd,
                  bool &result) {
  uint64_t left = 0, right = 0;
  if (!multiply(an, bd, left) || !multiply(bn, ad, right))
    return false;
  result = left <= right;
  return true;
}

int parent_leaf(const wm_exact_scenario_measure_certificate &measure,
                uint64_t id) {
  for (uint32_t i = 0; i < measure.leaf_count; ++i)
    if (measure.leaf_transition_ids[i] == id)
      return static_cast<int>(i);
  return -1;
}

bool validate_parent(const wm_exact_scenario_measure_certificate &measure) {
  if (measure.struct_size != sizeof(measure) || measure.abi_version != 88 ||
      measure.accepted != 1 || measure.valid != 1 || measure.abstained != 0 ||
      measure.status != WM_SCENARIO_MEASURE_VALID || measure.leaf_count == 0 ||
      measure.leaf_count > WM_MAX_HYBRID_TREE_EDGES ||
      measure.measure_id == 0 || measure.tree_id == 0)
    return false;
  uint64_t common = 1;
  for (uint32_t i = 0; i < measure.leaf_count; ++i) {
    if (!measure.leaf_transition_ids[i] || !measure.leaf_mass_denominators[i] ||
        measure.leaf_mass_numerators[i] > measure.leaf_mass_denominators[i] ||
        (i && measure.leaf_transition_ids[i - 1] >=
                  measure.leaf_transition_ids[i]) ||
        !lcm(common, measure.leaf_mass_denominators[i], common))
      return false;
  }
  uint64_t sum = 0;
  for (uint32_t i = 0; i < measure.leaf_count; ++i) {
    const uint64_t scale = common / measure.leaf_mass_denominators[i];
    uint64_t lifted = 0;
    if (!multiply(measure.leaf_mass_numerators[i], scale, lifted) ||
        !add(sum, lifted, sum))
      return false;
  }
  if (sum != common)
    return false;
  for (uint32_t i = measure.leaf_count; i < WM_MAX_HYBRID_TREE_EDGES; ++i) {
    if (measure.leaf_transition_ids[i] || measure.leaf_mass_numerators[i] ||
        measure.leaf_mass_denominators[i] || measure.leaf_path_lengths[i] ||
        measure.leaf_reserved[i])
      return false;
  }
  return true;
}
} // namespace

extern "C" uint32_t wm_validate_probability_ambiguity_envelope(
    const wm_probability_ambiguity_envelope_request *request,
    const wm_probability_ambiguity_envelope_inputs *inputs,
    wm_probability_ambiguity_envelope_certificate *output,
    wm_probability_ambiguity_envelope_summary *summary) {
  if (!request || !inputs || !output || !summary || !request->measure)
    return INVALID;
  if (overlaps(output, sizeof(*output), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(output, sizeof(*output), inputs, sizeof(*inputs)) ||
      overlaps(summary, sizeof(*summary), request, sizeof(*request)) ||
      overlaps(summary, sizeof(*summary), inputs, sizeof(*inputs)))
    return ALIAS;
  if (request->struct_size != sizeof(*request) || request->abi_version != 95 ||
      request->proposal_only != 1 || request->ambiguity_revision == 0 ||
      request->ambiguity_evidence_hash == 0 || request->ambiguity_id == 0 ||
      request->ambiguity_provenance_hash == 0 ||
      request->expected_measure_identity == 0 ||
      inputs->struct_size != sizeof(*inputs) || inputs->abi_version != 95 ||
      inputs->reserved0 != 0 || inputs->leaf_count == 0 ||
      inputs->leaf_count > WM_MAX_HYBRID_TREE_EDGES)
    return INVALID;
  for (uint32_t i = inputs->leaf_count; i < WM_MAX_HYBRID_TREE_EDGES; ++i) {
    if (inputs->leaf_transition_ids[i] || inputs->lower_numerators[i] ||
        inputs->lower_denominators[i] || inputs->upper_numerators[i] ||
        inputs->upper_denominators[i])
      return INVALID;
  }
  const auto &measure = *request->measure;
  if (!validate_parent(measure) || inputs->leaf_count != measure.leaf_count)
    return INVALID;
  const uint64_t measure_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&measure), sizeof(measure));
  if (!measure_identity ||
      measure_identity != request->expected_measure_identity)
    return INVALID;

  Bound bounds[WM_MAX_HYBRID_TREE_EDGES]{};
  for (uint32_t i = 0; i < inputs->leaf_count; ++i) {
    bounds[i] = {inputs->leaf_transition_ids[i], inputs->lower_numerators[i],
                 inputs->lower_denominators[i], inputs->upper_numerators[i],
                 inputs->upper_denominators[i]};
    if (!bounds[i].leaf || !bounds[i].lower_den || !bounds[i].upper_den ||
        bounds[i].lower_num > bounds[i].lower_den ||
        bounds[i].upper_num > bounds[i].upper_den ||
        parent_leaf(measure, bounds[i].leaf) < 0)
      return INVALID;
    bool ordered = false;
    if (!rational_leq(bounds[i].lower_num, bounds[i].lower_den,
                      bounds[i].upper_num, bounds[i].upper_den, ordered) ||
        !ordered)
      return INVALID;
  }
  std::sort(bounds, bounds + inputs->leaf_count,
            [](const Bound &a, const Bound &b) { return a.leaf < b.leaf; });
  for (uint32_t i = 1; i < inputs->leaf_count; ++i)
    if (bounds[i - 1].leaf == bounds[i].leaf)
      return INVALID;

  uint64_t common = 1;
  for (uint32_t i = 0; i < inputs->leaf_count; ++i) {
    if (!lcm(common, bounds[i].lower_den, common) ||
        !lcm(common, bounds[i].upper_den, common))
      return INVALID;
  }
  auto &certificate = cert_scratch;
  std::memset(&certificate, 0, sizeof(certificate));
  certificate.struct_size = sizeof(certificate);
  certificate.abi_version = 95;
  certificate.accepted = 1;
  certificate.status = WM_PROBABILITY_AMBIGUITY_VALID;
  certificate.valid = 1;
  certificate.ambiguity_revision = request->ambiguity_revision;
  certificate.leaf_count = inputs->leaf_count;
  certificate.ambiguity_evidence_hash = request->ambiguity_evidence_hash;
  certificate.ambiguity_id = request->ambiguity_id;
  certificate.ambiguity_provenance_hash = request->ambiguity_provenance_hash;
  certificate.measure_id = measure.measure_id;
  certificate.measure_identity = measure_identity;
  certificate.tree_id = measure.tree_id;
  certificate.common_denominator = common;
  bool point = true;
  for (uint32_t i = 0; i < inputs->leaf_count; ++i) {
    const int p = parent_leaf(measure, bounds[i].leaf);
    bool lower_ok = false, upper_ok = false;
    if (p < 0 ||
        !rational_leq(bounds[i].lower_num, bounds[i].lower_den,
                      measure.leaf_mass_numerators[p],
                      measure.leaf_mass_denominators[p], lower_ok) ||
        !rational_leq(measure.leaf_mass_numerators[p],
                      measure.leaf_mass_denominators[p], bounds[i].upper_num,
                      bounds[i].upper_den, upper_ok) ||
        !lower_ok || !upper_ok)
      return INVALID;
    uint64_t lower = 0, upper = 0;
    if (!multiply(bounds[i].lower_num, common / bounds[i].lower_den, lower) ||
        !multiply(bounds[i].upper_num, common / bounds[i].upper_den, upper) ||
        !add(certificate.lower_sum_numerator, lower,
             certificate.lower_sum_numerator) ||
        !add(certificate.upper_sum_numerator, upper,
             certificate.upper_sum_numerator))
      return INVALID;
    certificate.leaf_transition_ids[i] = bounds[i].leaf;
    certificate.lower_mass_numerators[i] = lower;
    certificate.upper_mass_numerators[i] = upper;
    certificate.parent_mass_numerators[i] = measure.leaf_mass_numerators[p];
    certificate.parent_mass_denominators[i] = measure.leaf_mass_denominators[p];
    point = point && lower == upper;
  }
  if (certificate.lower_sum_numerator > common ||
      certificate.upper_sum_numerator < common)
    return INVALID;
  certificate.point_envelope =
      (point || certificate.lower_sum_numerator == common ||
       certificate.upper_sum_numerator == common)
          ? 1U
          : 0U;

  wm_probability_ambiguity_envelope_summary result{};
  result.struct_size = sizeof(result);
  result.abi_version = 95;
  result.status = certificate.status;
  result.accepted = 1;
  result.valid = 1;
  result.proposal_only = 1;
  result.leaf_count = certificate.leaf_count;
  result.point_envelope = certificate.point_envelope;
  result.ambiguity_id = certificate.ambiguity_id;
  result.measure_id = certificate.measure_id;
  result.tree_id = certificate.tree_id;
  result.common_denominator = common;
  *output = certificate;
  *summary = result;
  return 0;
}
