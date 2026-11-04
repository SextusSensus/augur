#include "worldmodel_canonical_hybrid_scenario_tree.h"
#include <algorithm>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, CAPACITY = 2;
thread_local unsigned char scratch[WM_MAX_CANONICAL_HYBRID_SCENARIO_TREE_BYTES];
thread_local wm_canonical_hybrid_scenario_tree_certificate decoded;
thread_local wm_hybrid_scenario_tree_certificate resolved;
thread_local wm_hybrid_branch_coverage_certificate
    sorted_children[WM_MAX_HYBRID_TREE_NODES];
void u32(unsigned char *&p, uint32_t v) {
  for (unsigned k = 0; k < 4; ++k)
    *p++ = (unsigned char)(v >> (8 * k));
}
void u64(unsigned char *&p, uint64_t v) {
  for (unsigned k = 0; k < 8; ++k)
    *p++ = (unsigned char)(v >> (8 * k));
}
bool r32(const unsigned char *&p, const unsigned char *e, uint32_t &v) {
  if ((size_t)(e - p) < 4)
    return false;
  v = 0;
  for (unsigned k = 0; k < 4; ++k)
    v |= (uint32_t)*p++ << (8 * k);
  return true;
}
bool r64(const unsigned char *&p, const unsigned char *e, uint64_t &v) {
  if ((size_t)(e - p) < 8)
    return false;
  v = 0;
  for (unsigned k = 0; k < 8; ++k)
    v |= (uint64_t)*p++ << (8 * k);
  return true;
}
size_t size(uint32_t n, uint32_t e, uint32_t l) {
  return 160 + (size_t)n * 40 + (size_t)e * 8 + (size_t)l * 8;
}
struct Row {
  uint64_t node, parent, transition, digest;
  uint32_t depth;
  const wm_hybrid_branch_coverage_certificate *child;
};
bool less(const Row &a, const Row &b) {
  if (a.depth != b.depth)
    return a.depth < b.depth;
  if (a.parent != b.parent)
    return a.parent < b.parent;
  if (a.transition != b.transition)
    return a.transition < b.transition;
  return a.node < b.node;
}
bool state(const wm_canonical_hybrid_scenario_tree_certificate &c,
           bool allvalid) {
  if (c.status == WM_HYBRID_TREE_VALID)
    return c.valid == 1 && !c.abstained && c.candidate_id && allvalid;
  if (c.status == WM_HYBRID_TREE_ABSTAINED)
    return !c.valid && c.abstained == 1 && !c.candidate_id && !allvalid;
  return false;
}
bool evidence(const wm_canonical_hybrid_scenario_tree_certificate &c,
              const wm_hybrid_branch_coverage_certificate *children,
              size_t count, bool &allvalid) {
  if (!c.node_count || c.node_count > 8 || c.edge_count > 32 ||
      c.leaf_count > 32 || count != c.node_count || !c.maximum_depth ||
      c.maximum_depth > 4 || c.observed_depth > c.maximum_depth)
    return false;
  allvalid = true;
  uint64_t common_candidate = 0;
  uint32_t observed = 0;
  uint64_t first = 0, last = 0;
  for (uint32_t k = 0; k < c.node_count; ++k) {
    if (!c.node_ids[k] || !c.child_digests[k] ||
        c.depths[k] > c.maximum_depth || c.node_reserved[k])
      return false;
    if (k &&
        (!c.parent_node_ids[k] || !c.parent_transition_ids[k] || !c.depths[k]))
      return false;
    if (!k && (c.node_ids[k] != c.root_node_id || c.parent_node_ids[k] ||
               c.parent_transition_ids[k] || c.depths[k]))
      return false;
    if (k) {
      Row a{c.node_ids[k - 1],
            c.parent_node_ids[k - 1],
            c.parent_transition_ids[k - 1],
            0,
            c.depths[k - 1],
            nullptr},
          b{c.node_ids[k],
            c.parent_node_ids[k],
            c.parent_transition_ids[k],
            0,
            c.depths[k],
            nullptr};
      if (!less(a, b))
        return false;
    }
    for (uint32_t q = 0; q < k; ++q)
      if (c.node_ids[q] == c.node_ids[k])
        return false;
    observed = std::max(observed, c.depths[k]);
    if (children) {
      const auto &n = children[k];
      uint64_t d = 0;
      if (wm_digest_canonical_hybrid_branch_coverage(&n, &d) ||
          d != c.child_digests[k] || n.clock_domain_id != c.clock_domain_id ||
          n.embodiment_id != c.embodiment_id || !n.branch_count)
        return false;
      uint64_t candidate = n.transitions[0].source.candidate_id,
               space = n.transitions[0].source.action_space_id;
      if (!candidate || space != c.action_space_id)
        return false;
      if (!common_candidate)
        common_candidate = candidate;
      else if (candidate != common_candidate)
        return false;
      if (!k)
        first = n.event_time;
      last = std::max(last, n.event_time);
      if (n.event_time < first)
        return false;
      if (!n.valid)
        allvalid = false;
      if (k) {
        uint32_t p = c.node_count;
        for (uint32_t q = 0; q < k; ++q)
          if (c.node_ids[q] == c.parent_node_ids[k]) {
            p = q;
            break;
          }
        if (p == c.node_count || c.depths[k] != c.depths[p] + 1 ||
            n.event_time <= children[p].event_time)
          return false;
        uint32_t e = children[p].branch_count;
        for (uint32_t q = 0; q < children[p].branch_count; ++q)
          if (children[p].transition_ids[q] == c.parent_transition_ids[k]) {
            e = q;
            break;
          }
        if (e == children[p].branch_count ||
            children[p].target_modes[e] != n.source_mode_id ||
            std::memcmp(&children[p].transitions[e].target,
                        &n.transitions[0].source,
                        sizeof(n.transitions[0].source)))
          return false;
      }
    }
  }
  if (observed != c.observed_depth)
    return false;
  for (uint32_t k = 0; k < c.edge_count; ++k) {
    if (!c.edge_transition_ids[k] ||
        (k && c.edge_transition_ids[k] <= c.edge_transition_ids[k - 1]))
      return false;
  }
  for (uint32_t k = 0; k < c.leaf_count; ++k) {
    if (!c.leaf_transition_ids[k] ||
        (k && c.leaf_transition_ids[k] <= c.leaf_transition_ids[k - 1]))
      return false;
    bool found = false;
    for (uint32_t e = 0; e < c.edge_count; ++e)
      found |= c.leaf_transition_ids[k] == c.edge_transition_ids[e];
    if (!found)
      return false;
  }
  for (uint32_t e = 0; e < c.edge_count; ++e) {
    uint32_t uses = 0;
    for (uint32_t k = 1; k < c.node_count; ++k)
      uses += c.parent_transition_ids[k] == c.edge_transition_ids[e];
    for (uint32_t k = 0; k < c.leaf_count; ++k)
      uses += c.leaf_transition_ids[k] == c.edge_transition_ids[e];
    if (uses != 1)
      return false;
  }
  if (children && (first != c.first_event_time || last != c.last_event_time ||
                   last - first != c.total_horizon))
    return false;
  return true;
}
bool build(const wm_hybrid_scenario_tree_certificate &n,
           wm_canonical_hybrid_scenario_tree_certificate &c, Row rows[8]) {
  if (n.node_count > 8 || n.edge_count > 32 || n.leaf_count > 32)
    return false;
  for (uint32_t k = 0; k < n.node_count; ++k) {
    uint64_t d = 0;
    if (wm_digest_canonical_hybrid_branch_coverage(&n.nodes[k], &d))
      return false;
    rows[k] = {
        n.node_ids[k], n.parent_node_ids[k], n.parent_transition_ids[k], d,
        n.depths[k],   &n.nodes[k]};
  }
  std::sort(rows, rows + n.node_count, less);
  for (uint32_t k = 0; k < n.node_count; ++k) {
    c.node_ids[k] = rows[k].node;
    c.parent_node_ids[k] = rows[k].parent;
    c.parent_transition_ids[k] = rows[k].transition;
    c.depths[k] = rows[k].depth;
    c.child_digests[k] = rows[k].digest;
  }
  for (uint32_t k = 0; k < n.edge_count; ++k)
    c.edge_transition_ids[k] = n.edge_transition_ids[k];
  for (uint32_t k = 0; k < n.leaf_count; ++k)
    c.leaf_transition_ids[k] = n.leaf_transition_ids[k];
  std::sort(c.edge_transition_ids, c.edge_transition_ids + n.edge_count);
  std::sort(c.leaf_transition_ids, c.leaf_transition_ids + n.leaf_count);
  return true;
}
bool native_ok(const wm_hybrid_scenario_tree_certificate &n,
               wm_canonical_hybrid_scenario_tree_certificate &c, Row rows[8]) {
  if (n.struct_size != sizeof(n) || n.abi_version != 67 || n.accepted != 1 ||
      !n.tree_revision || !n.tree_evidence_hash || !n.tree_id ||
      !n.tree_provenance_hash || !n.root_node_id || !n.clock_domain_id ||
      !n.embodiment_id || !n.action_space_id)
    return false;
  c.struct_size = sizeof(c);
  c.abi_version = 87;
  c.accepted = n.accepted;
  c.status = n.status;
  c.valid = n.valid;
  c.abstained = n.abstained;
  c.tree_revision = n.tree_revision;
  c.node_count = n.node_count;
  c.edge_count = n.edge_count;
  c.leaf_count = n.leaf_count;
  c.maximum_depth = n.maximum_depth;
  c.observed_depth = n.observed_depth;
  c.tree_evidence_hash = n.tree_evidence_hash;
  c.tree_id = n.tree_id;
  c.tree_provenance_hash = n.tree_provenance_hash;
  c.root_node_id = n.root_node_id;
  c.clock_domain_id = n.clock_domain_id;
  c.embodiment_id = n.embodiment_id;
  c.candidate_id = n.candidate_id;
  c.action_space_id = n.action_space_id;
  c.first_event_time = n.first_event_time;
  c.last_event_time = n.last_event_time;
  c.total_horizon = n.total_horizon;
  c.child_kind = 16;
  c.child_logical_abi = 66;
  c.child_canonical_abi = 86;
  if (!build(n, c, rows))
    return false;
  for (uint32_t k = 0; k < n.node_count; ++k)
    sorted_children[k] = *rows[k].child;
  bool all = false;
  return evidence(c, sorted_children, n.node_count, all) && state(c, all);
}
bool portable(const wm_canonical_hybrid_scenario_tree_certificate &c) {
  bool all = false;
  if (c.struct_size != sizeof(c) || c.abi_version != 87 || c.accepted != 1 ||
      !c.tree_revision || !c.tree_evidence_hash || !c.tree_id ||
      !c.tree_provenance_hash || !c.root_node_id || !c.clock_domain_id ||
      !c.embodiment_id || !c.action_space_id || c.child_kind != 16 ||
      c.child_logical_abi != 66 || c.child_canonical_abi != 86 || c.reserved0 ||
      !evidence(c, nullptr, c.node_count, all))
    return false;
  for (uint32_t k = c.node_count; k < 8; ++k)
    if (c.node_ids[k] || c.parent_node_ids[k] || c.parent_transition_ids[k] ||
        c.depths[k] || c.node_reserved[k] || c.child_digests[k])
      return false;
  for (uint32_t k = c.edge_count; k < 32; ++k)
    if (c.edge_transition_ids[k])
      return false;
  for (uint32_t k = c.leaf_count; k < 32; ++k)
    if (c.leaf_transition_ids[k])
      return false;
  return c.status == 1
             ? c.valid == 1 && !c.abstained && c.candidate_id
             : c.status == 2 && !c.valid && c.abstained == 1 && !c.candidate_id;
}
void encode(const wm_canonical_hybrid_scenario_tree_certificate &c,
            unsigned char *out) {
  auto *p = out;
  *p++ = 'W';
  *p++ = 'M';
  *p++ = 'H';
  *p++ = 'T';
  u32(p, 1);
  u32(p, WM_CANONICAL_BYTE_ORDER_MARKER);
  u32(p, (uint32_t)size(c.node_count, c.edge_count, c.leaf_count));
  for (uint32_t x : {c.accepted, c.status, c.valid, c.abstained,
                     c.tree_revision, c.node_count, c.edge_count, c.leaf_count,
                     c.maximum_depth, c.observed_depth})
    u32(p, x);
  for (uint64_t x :
       {c.tree_evidence_hash, c.tree_id, c.tree_provenance_hash, c.root_node_id,
        c.clock_domain_id, c.embodiment_id, c.candidate_id, c.action_space_id,
        c.first_event_time, c.last_event_time, c.total_horizon})
    u64(p, x);
  u32(p, 16);
  u32(p, 66);
  u32(p, 86);
  u32(p, 0);
  for (uint32_t k = 0; k < c.node_count; ++k) {
    u64(p, c.node_ids[k]);
    u64(p, c.parent_node_ids[k]);
    u64(p, c.parent_transition_ids[k]);
    u32(p, c.depths[k]);
    u32(p, 0);
    u64(p, c.child_digests[k]);
  }
  for (uint32_t k = 0; k < c.edge_count; ++k)
    u64(p, c.edge_transition_ids[k]);
  for (uint32_t k = 0; k < c.leaf_count; ++k)
    u64(p, c.leaf_transition_ids[k]);
}
} // namespace
extern "C" uint32_t wm_canonical_hybrid_scenario_tree_size(
    const wm_hybrid_scenario_tree_certificate *c, size_t *out) {
  wm_canonical_hybrid_scenario_tree_certificate p{};
  Row r[8]{};
  if (!c || !out || !native_ok(*c, p, r))
    return INVALID;
  *out = size(p.node_count, p.edge_count, p.leaf_count);
  return 0;
}
extern "C" uint32_t wm_encode_canonical_hybrid_scenario_tree(
    const wm_hybrid_scenario_tree_certificate *c, unsigned char *out,
    size_t cap, size_t *written) {
  wm_canonical_hybrid_scenario_tree_certificate p{};
  Row r[8]{};
  if (!c || !out || !written || !native_ok(*c, p, r))
    return INVALID;
  size_t n = size(p.node_count, p.edge_count, p.leaf_count);
  if (cap < n)
    return CAPACITY;
  encode(p, scratch);
  std::memcpy(out, scratch, n);
  *written = n;
  return 0;
}
extern "C" uint32_t wm_decode_canonical_hybrid_scenario_tree(
    const unsigned char *in, size_t n,
    wm_canonical_hybrid_scenario_tree_certificate *out) {
  if (!in || !out || n < 216 || n > 992)
    return INVALID;
  const auto *p = in, *e = in + n;
  if (*p++ != 'W' || *p++ != 'M' || *p++ != 'H' || *p++ != 'T')
    return INVALID;
  uint32_t schema = 0, order = 0, length = 0;
  if (!r32(p, e, schema) || !r32(p, e, order) || !r32(p, e, length) ||
      schema != 1 || order != WM_CANONICAL_BYTE_ORDER_MARKER || length != n)
    return INVALID;
  auto &c = decoded;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 87;
  if (!r32(p, e, c.accepted) || !r32(p, e, c.status) || !r32(p, e, c.valid) ||
      !r32(p, e, c.abstained) || !r32(p, e, c.tree_revision) ||
      !r32(p, e, c.node_count) || !r32(p, e, c.edge_count) ||
      !r32(p, e, c.leaf_count) || !r32(p, e, c.maximum_depth) ||
      !r32(p, e, c.observed_depth))
    return INVALID;
  uint64_t *fields[] = {
      &c.tree_evidence_hash, &c.tree_id,         &c.tree_provenance_hash,
      &c.root_node_id,       &c.clock_domain_id, &c.embodiment_id,
      &c.candidate_id,       &c.action_space_id, &c.first_event_time,
      &c.last_event_time,    &c.total_horizon};
  for (auto z : fields)
    if (!r64(p, e, *z))
      return INVALID;
  if (!r32(p, e, c.child_kind) || !r32(p, e, c.child_logical_abi) ||
      !r32(p, e, c.child_canonical_abi) || !r32(p, e, c.reserved0) ||
      n != size(c.node_count, c.edge_count, c.leaf_count))
    return INVALID;
  for (uint32_t k = 0; k < c.node_count; ++k)
    if (!r64(p, e, c.node_ids[k]) || !r64(p, e, c.parent_node_ids[k]) ||
        !r64(p, e, c.parent_transition_ids[k]) || !r32(p, e, c.depths[k]) ||
        !r32(p, e, c.node_reserved[k]) || !r64(p, e, c.child_digests[k]))
      return INVALID;
  for (uint32_t k = 0; k < c.edge_count; ++k)
    if (!r64(p, e, c.edge_transition_ids[k]))
      return INVALID;
  for (uint32_t k = 0; k < c.leaf_count; ++k)
    if (!r64(p, e, c.leaf_transition_ids[k]))
      return INVALID;
  if (p != e || !portable(c))
    return INVALID;
  *out = c;
  return 0;
}
extern "C" uint32_t wm_digest_canonical_hybrid_scenario_tree(
    const wm_hybrid_scenario_tree_certificate *c, uint64_t *out) {
  wm_canonical_hybrid_scenario_tree_certificate p{};
  Row r[8]{};
  if (!c || !out || !native_ok(*c, p, r))
    return INVALID;
  size_t n = size(p.node_count, p.edge_count, p.leaf_count);
  encode(p, scratch);
  *out = wm_certificate_content_id(scratch, n);
  return 0;
}
extern "C" uint32_t wm_resolve_canonical_hybrid_scenario_tree(
    const wm_canonical_hybrid_scenario_tree_certificate *c,
    const wm_hybrid_branch_coverage_certificate *children, size_t count,
    wm_hybrid_scenario_tree_certificate *out) {
  if (!c || !children || !out || !portable(*c))
    return INVALID;
  bool all = false;
  if (!evidence(*c, children, count, all) || !state(*c, all))
    return INVALID;
  auto &r = resolved;
  std::memset(&r, 0, sizeof(r));
  r.struct_size = sizeof(r);
  r.abi_version = 67;
  r.accepted = c->accepted;
  r.status = c->status;
  r.valid = c->valid;
  r.abstained = c->abstained;
  r.tree_revision = c->tree_revision;
  r.node_count = c->node_count;
  r.edge_count = c->edge_count;
  r.leaf_count = c->leaf_count;
  r.maximum_depth = c->maximum_depth;
  r.observed_depth = c->observed_depth;
  r.tree_evidence_hash = c->tree_evidence_hash;
  r.tree_id = c->tree_id;
  r.tree_provenance_hash = c->tree_provenance_hash;
  r.root_node_id = c->root_node_id;
  r.clock_domain_id = c->clock_domain_id;
  r.embodiment_id = c->embodiment_id;
  r.candidate_id = c->candidate_id;
  r.action_space_id = c->action_space_id;
  r.first_event_time = c->first_event_time;
  r.last_event_time = c->last_event_time;
  r.total_horizon = c->total_horizon;
  for (uint32_t k = 0; k < c->node_count; ++k) {
    r.node_ids[k] = c->node_ids[k];
    r.parent_node_ids[k] = c->parent_node_ids[k];
    r.parent_transition_ids[k] = c->parent_transition_ids[k];
    r.depths[k] = c->depths[k];
    r.nodes[k] = children[k];
  }
  for (uint32_t k = 0; k < c->edge_count; ++k)
    r.edge_transition_ids[k] = c->edge_transition_ids[k];
  for (uint32_t k = 0; k < c->leaf_count; ++k)
    r.leaf_transition_ids[k] = c->leaf_transition_ids[k];
  *out = r;
  return 0;
}
