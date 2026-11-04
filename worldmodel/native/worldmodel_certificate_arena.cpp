#include "worldmodel_certificate_arena.h"
#include <algorithm>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
thread_local wm_hybrid_branch_coverage_certificate object_scratch;
thread_local wm_certificate_arena_certificate certificate_scratch;
} // namespace
extern "C" uint64_t wm_certificate_content_id(const void *p, size_t n) {
  if (!p && n)
    return 0;
  uint64_t h = UINT64_C(1469598103934665603);
  const auto *b = (const unsigned char *)p;
  for (size_t k = 0; k < n; ++k) {
    h ^= b[k];
    h *= UINT64_C(1099511628211);
  }
  return h ? h : UINT64_C(1);
}
extern "C" uint32_t wm_validate_certificate_arena(
    const wm_certificate_arena_request *r, const wm_certificate_arena_inputs *i,
    wm_certificate_arena_certificate *out, wm_certificate_arena_summary *sum) {
  if (!r || !i || !out || !sum || !i->entries || !i->nodes ||
      (!i->leaf_transition_ids && i->leaf_count))
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(out, sizeof(*out), r, sizeof(*r)) ||
      ov(out, sizeof(*out), i, sizeof(*i)) ||
      ov(out, sizeof(*out), i->entries, sizeof(*i->entries) * i->entry_count) ||
      ov(out, sizeof(*out), i->nodes, sizeof(*i->nodes) * i->node_count) ||
      ov(out, sizeof(*out), i->leaf_transition_ids,
         sizeof(*i->leaf_transition_ids) * i->leaf_count))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 68 ||
      r->proposal_only != 1 || !r->arena_revision || !r->entry_count ||
      r->entry_count > WM_MAX_HYBRID_TREE_NODES || !r->node_count ||
      r->node_count > WM_MAX_HYBRID_TREE_NODES ||
      r->leaf_count > WM_MAX_HYBRID_TREE_EDGES || !r->maximum_depth ||
      r->maximum_depth > WM_MAX_HYBRID_TREE_DEPTH || !r->arena_evidence_hash ||
      !r->arena_id || !r->arena_provenance_hash || !r->tree_id ||
      !r->root_node_id || !r->clock_domain_id || !r->embodiment_id ||
      !r->maximum_horizon || i->struct_size != sizeof(*i) ||
      i->abi_version != 68 || i->entry_count != r->entry_count ||
      i->node_count != r->node_count || i->leaf_count != r->leaf_count)
    return INVALID;
  auto &c = certificate_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 68;
  c.accepted = 1;
  c.arena_revision = r->arena_revision;
  c.entry_count = r->entry_count;
  c.node_count = r->node_count;
  c.leaf_count = r->leaf_count;
  c.arena_evidence_hash = r->arena_evidence_hash;
  c.arena_id = r->arena_id;
  c.arena_provenance_hash = r->arena_provenance_hash;
  c.tree_id = r->tree_id;
  c.root_node_id = r->root_node_id;
  c.clock_domain_id = r->clock_domain_id;
  c.embodiment_id = r->embodiment_id;
  bool objects_valid = true;
  uint64_t replay_bytes = 0;
  for (uint32_t e = 0; e < r->entry_count; ++e) {
    const auto &x = i->entries[e];
    if (x.struct_size != sizeof(x) || x.abi_version != 68 ||
        x.kind != WM_ARENA_KIND_HYBRID_BRANCH_FAMILY || x.object_abi != 66 ||
        !x.content_id || !x.request || !x.inputs || !x.certificate)
      return INVALID;
    for (uint32_t q = 0; q < e; ++q)
      if (i->entries[q].content_id == x.content_id) {
        if (std::memcmp(i->entries[q].certificate, x.certificate,
                        sizeof(*x.certificate)))
          return INVALID;
        return INVALID;
      }
    auto &o = object_scratch;
    std::memset(&o, 0, sizeof(o));
    wm_hybrid_branch_coverage_summary os{};
    uint32_t rc =
        wm_validate_hybrid_branch_coverage(x.request, x.inputs, &o, &os);
    if (rc || std::memcmp(&o, x.certificate, sizeof(o)) ||
        wm_certificate_content_id(&o, sizeof(o)) != x.content_id ||
        o.clock_domain_id != r->clock_domain_id ||
        o.embodiment_id != r->embodiment_id)
      return INVALID;
    if (!o.valid)
      objects_valid = false;
    replay_bytes += sizeof(o);
  }
  for (uint32_t k = 0; k < r->node_count; ++k) {
    const auto &x = i->nodes[k];
    if (!x.node_id || !x.content_id ||
        x.kind != WM_ARENA_KIND_HYBRID_BRANCH_FAMILY || x.object_abi != 66 ||
        x.depth > r->maximum_depth)
      return INVALID;
    if (k == 0) {
      if (x.node_id != r->root_node_id || x.parent_node_id ||
          x.parent_transition_id || x.depth)
        return INVALID;
    } else if (!x.parent_node_id || !x.parent_transition_id || !x.depth)
      return INVALID;
    for (uint32_t q = 0; q < k; ++q)
      if (c.node_ids[q] == x.node_id)
        return INVALID;
    uint32_t e = r->entry_count;
    for (uint32_t q = 0; q < r->entry_count; ++q)
      if (i->entries[q].content_id == x.content_id &&
          i->entries[q].kind == x.kind &&
          i->entries[q].object_abi == x.object_abi) {
        if (e != r->entry_count)
          return INVALID;
        e = q;
      }
    if (e == r->entry_count)
      return INVALID;
    const auto &o = *i->entries[e].certificate;
    const uint64_t candidate = o.transitions[0].source.candidate_id,
                   space = o.transitions[0].source.action_space_id;
    if (k == 0) {
      c.candidate_id = candidate;
      c.action_space_id = space;
      c.first_event_time = o.event_time;
    } else if (candidate != c.candidate_id || space != c.action_space_id)
      return INVALID;
    c.last_event_time = std::max(c.last_event_time, o.event_time);
    c.accepted &= o.accepted;
    c.content_ids[k] = x.content_id;
    c.node_ids[k] = x.node_id;
    c.parent_node_ids[k] = x.parent_node_id;
    c.parent_transition_ids[k] = x.parent_transition_id;
    c.depths[k] = x.depth;
    c.observed_depth = std::max(c.observed_depth, x.depth);
    for (uint32_t q = 0; q < o.branch_count; ++q) {
      if (c.edge_count >= WM_MAX_HYBRID_TREE_EDGES)
        return INVALID;
      for (uint32_t z = 0; z < c.edge_count; ++z)
        if (c.edge_transition_ids[z] == o.transition_ids[q])
          return INVALID;
      c.edge_transition_ids[c.edge_count++] = o.transition_ids[q];
    }
  }
  for (uint32_t e = 0; e < r->entry_count; ++e) {
    bool used = false;
    for (uint32_t k = 0; k < r->node_count; ++k)
      used |= c.content_ids[k] == i->entries[e].content_id;
    if (!used)
      return INVALID;
  }
  for (uint32_t k = 1; k < r->node_count; ++k) {
    uint32_t p = r->node_count;
    for (uint32_t q = 0; q < k; ++q)
      if (c.node_ids[q] == c.parent_node_ids[k]) {
        p = q;
        break;
      }
    if (p == r->node_count || c.depths[k] != c.depths[p] + 1)
      return INVALID;
    uint32_t pe = r->entry_count, ce = r->entry_count;
    for (uint32_t q = 0; q < r->entry_count; ++q) {
      if (i->entries[q].content_id == c.content_ids[p])
        pe = q;
      if (i->entries[q].content_id == c.content_ids[k])
        ce = q;
    }
    const auto &parent = *i->entries[pe].certificate;
    const auto &child = *i->entries[ce].certificate;
    if (child.event_time <= parent.event_time)
      return INVALID;
    uint32_t edge = parent.branch_count;
    for (uint32_t q = 0; q < parent.branch_count; ++q)
      if (parent.transition_ids[q] == c.parent_transition_ids[k]) {
        edge = q;
        break;
      }
    if (edge == parent.branch_count ||
        parent.target_modes[edge] != child.source_mode_id ||
        std::memcmp(&parent.transitions[edge].target,
                    &child.transitions[0].source,
                    sizeof(child.transitions[0].source)))
      return INVALID;
  }
  for (uint32_t k = 0; k < r->leaf_count; ++k) {
    uint64_t id = i->leaf_transition_ids[k];
    if (!id)
      return INVALID;
    for (uint32_t q = 0; q < k; ++q)
      if (c.leaf_transition_ids[q] == id)
        return INVALID;
    c.leaf_transition_ids[k] = id;
  }
  for (uint32_t e = 0; e < c.edge_count; ++e) {
    uint32_t uses = 0;
    for (uint32_t k = 1; k < r->node_count; ++k)
      uses += c.parent_transition_ids[k] == c.edge_transition_ids[e];
    for (uint32_t k = 0; k < r->leaf_count; ++k)
      uses += c.leaf_transition_ids[k] == c.edge_transition_ids[e];
    if (uses != 1)
      return INVALID;
  }
  for (uint32_t k = 0; k < r->leaf_count; ++k) {
    bool found = false;
    for (uint32_t e = 0; e < c.edge_count; ++e)
      found |= c.leaf_transition_ids[k] == c.edge_transition_ids[e];
    if (!found)
      return INVALID;
  }
  c.total_horizon = c.last_event_time - c.first_event_time;
  if (c.total_horizon > r->maximum_horizon)
    return INVALID;
  wm_certificate_arena_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 68;
  s.accepted = c.accepted;
  s.proposal_only = 1;
  s.arena_revision = c.arena_revision;
  s.entry_count = c.entry_count;
  s.node_count = c.node_count;
  s.edge_count = c.edge_count;
  s.leaf_count = c.leaf_count;
  s.observed_depth = c.observed_depth;
  s.arena_evidence_hash = c.arena_evidence_hash;
  s.arena_id = c.arena_id;
  s.tree_id = c.tree_id;
  s.root_node_id = c.root_node_id;
  s.candidate_id = c.candidate_id;
  s.action_space_id = c.action_space_id;
  s.total_horizon = c.total_horizon;
  s.compact_certificate_bytes = sizeof(c);
  s.arena_reference_bytes = sizeof(*i->entries) * i->entry_count +
                            sizeof(*i->nodes) * i->node_count +
                            sizeof(uint64_t) * i->leaf_count;
  s.external_replay_bytes = replay_bytes;
  if (objects_valid) {
    c.status = WM_ARENA_TREE_VALID;
    c.valid = 1;
    s.status = c.status;
    s.valid = 1;
  } else {
    c.status = WM_ARENA_TREE_ABSTAINED;
    c.abstained = 1;
    c.candidate_id = 0;
    s.status = c.status;
    s.abstained = 1;
    s.candidate_id = 0;
  }
  *out = c;
  *sum = s;
  return 0;
}
