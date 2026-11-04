#include "worldmodel_exact_scenario_measure.h"
#include <algorithm>
#include <cstddef>
#include <cstring>
#include <limits>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_exact_scenario_measure_certificate cert_scratch;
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
uint64_t gcd(uint64_t a, uint64_t b) {
  while (b) {
    uint64_t t = a % b;
    a = b;
    b = t;
  }
  return a;
}
int edge_index(const wm_hybrid_scenario_tree_certificate &t, uint64_t id) {
  for (uint32_t k = 0; k < t.edge_count; ++k)
    if (t.edge_transition_ids[k] == id)
      return (int)k;
  return -1;
}
int node_index(const wm_hybrid_scenario_tree_certificate &t, uint64_t id) {
  for (uint32_t k = 0; k < t.node_count; ++k)
    if (t.node_ids[k] == id)
      return (int)k;
  return -1;
}
int owner_index(const wm_hybrid_scenario_tree_certificate &t, uint64_t edge) {
  for (uint32_t k = 0; k < t.node_count; ++k)
    for (uint32_t q = 0; q < t.nodes[k].branch_count; ++q)
      if (t.nodes[k].transition_ids[q] == edge)
        return (int)k;
  return -1;
}
} // namespace
extern "C" uint32_t
wm_validate_exact_scenario_measure(const wm_exact_scenario_measure_request *r,
                                   const wm_exact_scenario_measure_inputs *i,
                                   wm_exact_scenario_measure_certificate *out,
                                   wm_exact_scenario_measure_summary *sum) {
  if (!r || !i || !out || !sum || !r->tree || !i->edge_transition_ids ||
      !i->edge_mass_numerators)
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(out, sizeof(*out), r, sizeof(*r)) ||
      ov(out, sizeof(*out), i, sizeof(*i)) ||
      ov(out, sizeof(*out), r->tree, sizeof(*r->tree)) ||
      ov(out, sizeof(*out), i->edge_transition_ids,
         sizeof(uint64_t) * i->edge_count) ||
      ov(out, sizeof(*out), i->edge_mass_numerators,
         sizeof(uint64_t) * i->edge_count))
    return ALIAS;
  const auto &t = *r->tree;
  if (r->struct_size != sizeof(*r) || r->abi_version != 88 ||
      r->proposal_only != 1 || !r->measure_revision ||
      !r->measure_evidence_hash || !r->measure_id ||
      !r->measure_provenance_hash || !r->denominator || r->denominator > 7131 ||
      i->struct_size != sizeof(*i) || i->abi_version != 88 || i->reserved0 ||
      i->edge_count != t.edge_count || t.struct_size != sizeof(t) ||
      t.abi_version != 67 || t.accepted != 1 || !t.node_count ||
      !t.edge_count || !t.leaf_count)
    return INVALID;
  uint64_t tree_digest = 0;
  if (wm_digest_canonical_hybrid_scenario_tree(&t, &tree_digest))
    return INVALID;
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 88;
  c.accepted = 1;
  c.measure_revision = r->measure_revision;
  c.node_count = t.node_count;
  c.edge_count = t.edge_count;
  c.leaf_count = t.leaf_count;
  c.maximum_depth = t.maximum_depth;
  c.measure_evidence_hash = r->measure_evidence_hash;
  c.measure_id = r->measure_id;
  c.measure_provenance_hash = r->measure_provenance_hash;
  c.denominator = r->denominator;
  c.tree_id = t.tree_id;
  c.tree_provenance_hash = t.tree_provenance_hash;
  c.tree_digest = tree_digest;
  for (uint32_t k = 0; k < i->edge_count; ++k) {
    uint64_t id = i->edge_transition_ids[k], m = i->edge_mass_numerators[k];
    if (!id || !m || m > r->denominator || edge_index(t, id) < 0)
      return INVALID;
    for (uint32_t q = 0; q < k; ++q)
      if (i->edge_transition_ids[q] == id)
        return INVALID;
    c.edge_transition_ids[k] = id;
    c.edge_mass_numerators[k] = m;
  }
  for (uint32_t a = 0; a < c.edge_count; ++a)
    for (uint32_t b = a + 1; b < c.edge_count; ++b)
      if (c.edge_transition_ids[b] < c.edge_transition_ids[a]) {
        std::swap(c.edge_transition_ids[a], c.edge_transition_ids[b]);
        std::swap(c.edge_mass_numerators[a], c.edge_mass_numerators[b]);
      }
  for (uint32_t n = 0; n < t.node_count; ++n) {
    uint64_t s = 0;
    for (uint32_t q = 0; q < t.nodes[n].branch_count; ++q) {
      int e = edge_index(t, t.nodes[n].transition_ids[q]);
      if (e < 0)
        return INVALID;
      uint64_t m = 0;
      for (uint32_t k = 0; k < c.edge_count; ++k)
        if (c.edge_transition_ids[k] == t.edge_transition_ids[e])
          m = c.edge_mass_numerators[k];
      if (!m || s > r->denominator - m)
        return INVALID;
      s += m;
    }
    if (s != r->denominator)
      return INVALID;
  }
  for (uint32_t l = 0; l < t.leaf_count; ++l) {
    uint64_t edge = t.leaf_transition_ids[l], num = 1, den = 1;
    uint32_t depth = 0;
    int owner = owner_index(t, edge);
    if (owner < 0)
      return INVALID;
    while (true) {
      uint64_t m = 0;
      for (uint32_t k = 0; k < c.edge_count; ++k)
        if (c.edge_transition_ids[k] == edge)
          m = c.edge_mass_numerators[k];
      uint64_t z = 0;
      if (!m || !mul(num, m, z))
        return INVALID;
      num = z;
      if (!mul(den, r->denominator, z))
        return INVALID;
      den = z;
      ++depth;
      if (owner == 0)
        break;
      edge = t.parent_transition_ids[owner];
      owner = node_index(t, t.parent_node_ids[owner]);
      if (owner < 0)
        return INVALID;
    }
    uint64_t g = gcd(num, den);
    c.leaf_transition_ids[l] = t.leaf_transition_ids[l];
    c.leaf_mass_numerators[l] = num / g;
    c.leaf_mass_denominators[l] = den / g;
    c.leaf_path_lengths[l] = depth;
  }
  for (uint32_t a = 0; a < c.leaf_count; ++a)
    for (uint32_t b = a + 1; b < c.leaf_count; ++b)
      if (c.leaf_transition_ids[b] < c.leaf_transition_ids[a]) {
        std::swap(c.leaf_transition_ids[a], c.leaf_transition_ids[b]);
        std::swap(c.leaf_mass_numerators[a], c.leaf_mass_numerators[b]);
        std::swap(c.leaf_mass_denominators[a], c.leaf_mass_denominators[b]);
        std::swap(c.leaf_path_lengths[a], c.leaf_path_lengths[b]);
      }
  if (t.valid) {
    c.status = WM_SCENARIO_MEASURE_VALID;
    c.valid = 1;
  } else if (t.abstained) {
    c.status = WM_SCENARIO_MEASURE_ABSTAINED;
    c.abstained = 1;
  } else
    return INVALID;
  wm_exact_scenario_measure_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 88;
  s.status = c.status;
  s.accepted = 1;
  s.valid = c.valid;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.node_count = c.node_count;
  s.edge_count = c.edge_count;
  s.leaf_count = c.leaf_count;
  s.maximum_depth = c.maximum_depth;
  s.measure_id = c.measure_id;
  s.denominator = c.denominator;
  s.tree_id = c.tree_id;
  s.tree_digest = c.tree_digest;
  *out = c;
  *sum = s;
  return 0;
}
