#include "worldmodel_exact_expected_cost.h"
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>
#include <limits>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_exact_expected_cost_certificate cert_scratch;
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
bool mul(uint64_t a, uint64_t b, uint64_t &z) {
  if (a && b > std::numeric_limits<uint64_t>::max() / a)
    return false;
  z = a * b;
  return true;
}
double down(double x) {
  return std::nextafter(x, -std::numeric_limits<double>::infinity());
}
double up(double x) {
  return std::nextafter(x, std::numeric_limits<double>::infinity());
}
int leaf_index(const wm_exact_scenario_measure_certificate &m, uint64_t id) {
  for (uint32_t k = 0; k < m.leaf_count; ++k)
    if (m.leaf_transition_ids[k] == id)
      return (int)k;
  return -1;
}
} // namespace
extern "C" uint32_t
wm_validate_exact_expected_cost(const wm_exact_expected_cost_request *r,
                                wm_exact_expected_cost_certificate *out,
                                wm_exact_expected_cost_summary *sum) {
  if (!r || !out || !sum || !r->measure || !r->outcomes)
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(out, sizeof(*out), r, sizeof(*r)) ||
      ov(out, sizeof(*out), r->measure, sizeof(*r->measure)) ||
      ov(out, sizeof(*out), r->outcomes, sizeof(*r->outcomes)))
    return ALIAS;
  const auto &m = *r->measure;
  const auto &o = *r->outcomes;
  if (r->struct_size != sizeof(*r) || r->abi_version != 90 ||
      r->proposal_only != 1 || !r->aggregation_revision ||
      !r->aggregation_evidence_hash || !r->aggregation_id ||
      !r->aggregation_provenance_hash || !r->expected_measure_identity ||
      !r->expected_outcome_identity || m.struct_size != sizeof(m) ||
      m.abi_version != 88 || m.accepted != 1 || !m.valid || m.abstained ||
      !m.leaf_count || m.leaf_count > 32 || o.struct_size != sizeof(o) ||
      o.abi_version != 89 || o.accepted != 1 || !o.valid || o.abstained ||
      o.leaf_count != m.leaf_count || o.row_count != m.leaf_count * 6 ||
      o.quantity_count != 6)
    return INVALID;
  uint64_t mid = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&m), sizeof(m)),
           oid = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&o), sizeof(o));
  if (!mid || !oid || mid != r->expected_measure_identity ||
      oid != r->expected_outcome_identity || o.measure_identity != mid ||
      o.measure_id != m.measure_id || o.tree_id != m.tree_id)
    return INVALID;
  uint32_t maxpath = 0;
  for (uint32_t l = 0; l < m.leaf_count; ++l) {
    if (!m.leaf_mass_numerators[l] || !m.leaf_mass_denominators[l] ||
        !m.leaf_path_lengths[l] || m.leaf_path_lengths[l] > 5)
      return INVALID;
    maxpath = std::max(maxpath, m.leaf_path_lengths[l]);
  }
  uint64_t common = 1;
  for (uint32_t k = 0; k < maxpath; ++k)
    if (!mul(common, m.denominator, common))
      return INVALID;
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 90;
  c.accepted = 1;
  c.status = WM_EXPECTED_COST_VALID;
  c.valid = 1;
  c.aggregation_revision = r->aggregation_revision;
  c.quantity_count = 6;
  c.leaf_count = m.leaf_count;
  c.aggregation_evidence_hash = r->aggregation_evidence_hash;
  c.aggregation_id = r->aggregation_id;
  c.aggregation_provenance_hash = r->aggregation_provenance_hash;
  c.measure_id = m.measure_id;
  c.outcome_id = o.outcome_id;
  c.tree_id = m.tree_id;
  c.measure_identity = mid;
  c.outcome_identity = oid;
  c.chance_common_denominator = common;
  for (uint32_t q = 0; q < 6; ++q) {
    double lo = 0, hi = 0;
    uint64_t pn = 0, cn = 0;
    bool first = true;
    for (uint32_t k = 0; k < o.row_count; ++k)
      if (o.quantity_kinds[k] == q + 1) {
        int l = leaf_index(m, o.leaf_transition_ids[k]);
        if (l < 0 || !std::isfinite(o.cost_lowers[k]) ||
            !std::isfinite(o.cost_uppers[k]) ||
            o.cost_lowers[k] > o.cost_uppers[k])
          return INVALID;
        uint64_t scale = common / m.leaf_mass_denominators[l], lift = 0;
        if (common % m.leaf_mass_denominators[l] ||
            !mul(m.leaf_mass_numerators[l], scale, lift))
          return INVALID;
        if (o.violation_possible[k]) {
          if (pn > common - lift)
            return INVALID;
          pn += lift;
        }
        if (o.violation_certain[k]) {
          if (cn > common - lift)
            return INVALID;
          cn += lift;
        }
        double p = (double)m.leaf_mass_numerators[l] /
                   (double)m.leaf_mass_denominators[l];
        double tl = down(down(o.cost_lowers[k] * p)),
               th = up(up(o.cost_uppers[k] * p));
        if (!std::isfinite(tl) || !std::isfinite(th))
          return INVALID;
        if (first) {
          lo = tl;
          hi = th;
          first = false;
        } else {
          lo = down(lo + tl);
          hi = up(hi + th);
        }
      }
    if (first || cn > pn || pn > common || !std::isfinite(lo) ||
        !std::isfinite(hi) || lo > hi)
      return INVALID;
    uint32_t base = q;
    c.quantity_kinds[q] = o.quantity_kinds[base];
    c.cost_directions[q] = o.cost_directions[base];
    c.quantity_ids[q] = o.quantity_ids[base];
    std::memcpy(c.si_exponents[q], o.si_exponents[base], 7);
    c.expected_cost_lowers[q] = lo;
    c.expected_cost_uppers[q] = hi;
    c.possible_violation_numerators[q] = pn;
    c.certain_violation_numerators[q] = cn;
  }
  wm_exact_expected_cost_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 90;
  s.status = c.status;
  s.accepted = 1;
  s.valid = 1;
  s.proposal_only = 1;
  s.quantity_count = 6;
  s.leaf_count = m.leaf_count;
  s.aggregation_id = c.aggregation_id;
  s.measure_id = c.measure_id;
  s.outcome_id = c.outcome_id;
  s.tree_id = c.tree_id;
  *out = c;
  *sum = s;
  return 0;
}
