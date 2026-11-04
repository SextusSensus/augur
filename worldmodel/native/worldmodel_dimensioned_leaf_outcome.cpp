#include "worldmodel_dimensioned_leaf_outcome.h"
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_dimensioned_leaf_outcome_certificate cert_scratch;
thread_local wm_dimensioned_outcome_row sorted_rows[WM_MAX_LEAF_OUTCOME_ROWS];
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
bool less(const wm_dimensioned_outcome_row &a,
          const wm_dimensioned_outcome_row &b) {
  if (a.leaf_transition_id != b.leaf_transition_id)
    return a.leaf_transition_id < b.leaf_transition_id;
  if (a.quantity_kind != b.quantity_kind)
    return a.quantity_kind < b.quantity_kind;
  return a.quantity_id < b.quantity_id;
}
bool dims(uint32_t k, const int8_t *x) {
  static const int8_t d[6][7] = {{1, 0, 0, 0, 0, 0, 0},  {1, 0, -1, 0, 0, 0, 0},
                                 {1, 1, -2, 0, 0, 0, 0}, {1, 1, -1, 0, 0, 0, 0},
                                 {2, 1, -2, 0, 0, 0, 0}, {0, 0, 0, 0, 0, 0, 0}};
  return k >= 1 && k <= 6 && !std::memcmp(x, d[k - 1], 7);
}
bool leaf(const wm_exact_scenario_measure_certificate &m, uint64_t id) {
  for (uint32_t k = 0; k < m.leaf_count; ++k)
    if (m.leaf_transition_ids[k] == id)
      return true;
  return false;
}
} // namespace
extern "C" uint32_t wm_validate_dimensioned_leaf_outcomes(
    const wm_dimensioned_leaf_outcome_request *r,
    const wm_dimensioned_leaf_outcome_inputs *i,
    wm_dimensioned_leaf_outcome_certificate *out,
    wm_dimensioned_leaf_outcome_summary *sum) {
  if (!r || !i || !out || !sum || !r->measure || !i->rows)
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(out, sizeof(*out), r, sizeof(*r)) ||
      ov(out, sizeof(*out), i, sizeof(*i)) ||
      ov(out, sizeof(*out), r->measure, sizeof(*r->measure)) ||
      ov(out, sizeof(*out), i->rows, sizeof(*i->rows) * i->row_count))
    return ALIAS;
  const auto &m = *r->measure;
  if (r->struct_size != sizeof(*r) || r->abi_version != 89 ||
      r->proposal_only != 1 || !r->outcome_revision ||
      !r->outcome_evidence_hash || !r->outcome_id ||
      !r->outcome_provenance_hash || !r->expected_measure_identity ||
      i->struct_size != sizeof(*i) || i->abi_version != 89 || i->reserved0 ||
      m.struct_size != sizeof(m) || m.abi_version != 88 || m.accepted != 1 ||
      !m.leaf_count || m.leaf_count > 32 || i->row_count != m.leaf_count * 6 ||
      i->row_count > 192)
    return INVALID;
  for (uint32_t k = 0; k < i->row_count; ++k) {
    const auto &z = i->rows[k];
    if (z.struct_size != sizeof(z) || z.abi_version != 89 || !z.quantity_id ||
        !z.provenance_hash || !leaf(m, z.leaf_transition_id) ||
        !dims(z.quantity_kind, z.si_exponents) ||
        (z.cost_direction != 1 && z.cost_direction != 2) || z.reserved0 ||
        !std::isfinite(z.lower) || !std::isfinite(z.upper) ||
        !std::isfinite(z.upper_limit) || z.lower < 0 || z.lower > z.upper ||
        z.upper_limit < 0)
      return INVALID;
    sorted_rows[k] = z;
  }
  std::sort(sorted_rows, sorted_rows + i->row_count, less);
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 89;
  c.accepted = 1;
  c.outcome_revision = r->outcome_revision;
  c.leaf_count = m.leaf_count;
  c.row_count = i->row_count;
  c.quantity_count = 6;
  c.outcome_evidence_hash = r->outcome_evidence_hash;
  c.outcome_id = r->outcome_id;
  c.outcome_provenance_hash = r->outcome_provenance_hash;
  c.measure_id = m.measure_id;
  c.tree_id = m.tree_id;
  c.measure_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&m), sizeof(m));
  if (!c.measure_identity || c.measure_identity != r->expected_measure_identity)
    return INVALID;
  for (uint32_t k = 0; k < c.row_count; ++k) {
    const auto &z = sorted_rows[k];
    if (k && z.leaf_transition_id == sorted_rows[k - 1].leaf_transition_id &&
        z.quantity_kind == sorted_rows[k - 1].quantity_kind)
      return INVALID;
    if (k % 6 != (z.quantity_kind - 1) || k / 6 >= m.leaf_count)
      return INVALID;
    uint32_t rank = 0;
    for (uint32_t q = 0; q < m.leaf_count; ++q)
      if (m.leaf_transition_ids[q] < z.leaf_transition_id)
        ++rank;
    if (rank != k / 6)
      return INVALID;
    c.leaf_transition_ids[k] = z.leaf_transition_id;
    c.quantity_ids[k] = z.quantity_id;
    c.row_provenance_hashes[k] = z.provenance_hash;
    c.quantity_kinds[k] = z.quantity_kind;
    c.cost_directions[k] = z.cost_direction;
    std::memcpy(c.si_exponents[k], z.si_exponents, 7);
    c.outcome_lowers[k] = z.lower;
    c.outcome_uppers[k] = z.upper;
    c.upper_limits[k] = z.upper_limit;
    if (z.cost_direction == 1) {
      c.cost_lowers[k] = z.lower;
      c.cost_uppers[k] = z.upper;
    } else {
      c.cost_lowers[k] = -z.upper;
      c.cost_uppers[k] = -z.lower;
    }
    c.violation_possible[k] = z.upper > z.upper_limit;
    c.violation_certain[k] = z.lower > z.upper_limit;
    c.violation_possible_count += c.violation_possible[k];
    c.violation_certain_count += c.violation_certain[k];
  }
  if (m.valid) {
    c.status = WM_LEAF_OUTCOME_VALID;
    c.valid = 1;
  } else if (m.abstained) {
    c.status = WM_LEAF_OUTCOME_ABSTAINED;
    c.abstained = 1;
  } else
    return INVALID;
  wm_dimensioned_leaf_outcome_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 89;
  s.status = c.status;
  s.accepted = 1;
  s.valid = c.valid;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.leaf_count = c.leaf_count;
  s.row_count = c.row_count;
  s.violation_possible_count = c.violation_possible_count;
  s.violation_certain_count = c.violation_certain_count;
  s.outcome_id = c.outcome_id;
  s.measure_id = c.measure_id;
  s.tree_id = c.tree_id;
  s.measure_identity = c.measure_identity;
  *out = c;
  *sum = s;
  return 0;
}
