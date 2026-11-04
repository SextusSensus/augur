#include "worldmodel_hybrid_scenario_tree.h"
#include <algorithm>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
thread_local wm_hybrid_branch_coverage_certificate node_scratch;
thread_local wm_hybrid_scenario_tree_certificate certificate_scratch;
} // namespace
extern "C" uint32_t
wm_validate_hybrid_scenario_tree(const wm_hybrid_scenario_tree_request *r,
                                 const wm_hybrid_scenario_tree_inputs *i,
                                 wm_hybrid_scenario_tree_certificate *out,
                                 wm_hybrid_scenario_tree_summary *sum) {
  if (!r || !i || !out || !sum || !i->nodes ||
      (!i->leaf_transition_ids && i->leaf_count))
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(out, sizeof(*out), r, sizeof(*r)) ||
      ov(out, sizeof(*out), i, sizeof(*i)) ||
      ov(out, sizeof(*out), i->nodes, sizeof(*i->nodes) * i->node_count) ||
      ov(out, sizeof(*out), i->leaf_transition_ids,
         sizeof(*i->leaf_transition_ids) * i->leaf_count))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 67 ||
      r->proposal_only != 1 || !r->tree_revision || !r->node_count ||
      r->node_count > WM_MAX_HYBRID_TREE_NODES ||
      r->leaf_count > WM_MAX_HYBRID_TREE_EDGES || !r->maximum_depth ||
      r->maximum_depth > WM_MAX_HYBRID_TREE_DEPTH || !r->tree_evidence_hash ||
      !r->tree_id || !r->tree_provenance_hash || !r->root_node_id ||
      !r->clock_domain_id || !r->embodiment_id || !r->maximum_horizon ||
      i->struct_size != sizeof(*i) || i->abi_version != 67 ||
      i->node_count != r->node_count || i->leaf_count != r->leaf_count)
    return INVALID;
  auto &c = certificate_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 67;
  c.accepted = 1;
  c.tree_revision = r->tree_revision;
  c.node_count = r->node_count;
  c.leaf_count = r->leaf_count;
  c.maximum_depth = r->maximum_depth;
  c.tree_evidence_hash = r->tree_evidence_hash;
  c.tree_id = r->tree_id;
  c.tree_provenance_hash = r->tree_provenance_hash;
  c.root_node_id = r->root_node_id;
  c.clock_domain_id = r->clock_domain_id;
  c.embodiment_id = r->embodiment_id;
  bool components_valid = true;
  for (uint32_t k = 0; k < r->node_count; ++k) {
    const auto &x = i->nodes[k];
    if (!x.request || !x.inputs || !x.certificate || !x.node_id ||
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
    auto &n = node_scratch;
    std::memset(&n, 0, sizeof(n));
    wm_hybrid_branch_coverage_summary ns{};
    uint32_t rc =
        wm_validate_hybrid_branch_coverage(x.request, x.inputs, &n, &ns);
    if (rc || std::memcmp(&n, x.certificate, sizeof(n)) ||
        n.clock_domain_id != r->clock_domain_id ||
        n.embodiment_id != r->embodiment_id)
      return INVALID;
    const uint64_t candidate = n.transitions[0].source.candidate_id,
                   space = n.transitions[0].source.action_space_id;
    if (!candidate || !space)
      return INVALID;
    if (k == 0) {
      c.candidate_id = candidate;
      c.action_space_id = space;
      c.first_event_time = n.event_time;
    } else if (candidate != c.candidate_id || space != c.action_space_id)
      return INVALID;
    if (n.event_time < c.first_event_time)
      return INVALID;
    c.last_event_time = std::max(c.last_event_time, n.event_time);
    if (!n.valid)
      components_valid = false;
    c.accepted &= n.accepted;
    c.node_ids[k] = x.node_id;
    c.parent_node_ids[k] = x.parent_node_id;
    c.parent_transition_ids[k] = x.parent_transition_id;
    c.depths[k] = x.depth;
    c.observed_depth = std::max(c.observed_depth, x.depth);
    c.nodes[k] = n;
    for (uint32_t e = 0; e < n.branch_count; ++e) {
      if (c.edge_count >= WM_MAX_HYBRID_TREE_EDGES)
        return INVALID;
      for (uint32_t q = 0; q < c.edge_count; ++q)
        if (c.edge_transition_ids[q] == n.transition_ids[e])
          return INVALID;
      c.edge_transition_ids[c.edge_count++] = n.transition_ids[e];
    }
  }
  for (uint32_t k = 1; k < r->node_count; ++k) {
    uint32_t p = r->node_count;
    for (uint32_t q = 0; q < k; ++q)
      if (c.node_ids[q] == c.parent_node_ids[k]) {
        p = q;
        break;
      }
    if (p == r->node_count || c.depths[k] != c.depths[p] + 1 ||
        c.nodes[k].event_time <= c.nodes[p].event_time)
      return INVALID;
    uint32_t e = c.nodes[p].branch_count;
    for (uint32_t q = 0; q < c.nodes[p].branch_count; ++q)
      if (c.nodes[p].transition_ids[q] == c.parent_transition_ids[k]) {
        e = q;
        break;
      }
    if (e == c.nodes[p].branch_count ||
        c.nodes[p].target_modes[e] != c.nodes[k].source_mode_id ||
        std::memcmp(&c.nodes[p].transitions[e].target,
                    &c.nodes[k].transitions[0].source,
                    sizeof(c.nodes[k].transitions[0].source)))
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
  wm_hybrid_scenario_tree_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 67;
  s.accepted = c.accepted;
  s.proposal_only = 1;
  s.tree_revision = c.tree_revision;
  s.node_count = c.node_count;
  s.edge_count = c.edge_count;
  s.leaf_count = c.leaf_count;
  s.observed_depth = c.observed_depth;
  s.tree_evidence_hash = c.tree_evidence_hash;
  s.tree_id = c.tree_id;
  s.root_node_id = c.root_node_id;
  s.clock_domain_id = c.clock_domain_id;
  s.embodiment_id = c.embodiment_id;
  s.candidate_id = c.candidate_id;
  s.action_space_id = c.action_space_id;
  s.first_event_time = c.first_event_time;
  s.last_event_time = c.last_event_time;
  s.total_horizon = c.total_horizon;
  if (components_valid) {
    c.status = WM_HYBRID_TREE_VALID;
    c.valid = 1;
    s.status = c.status;
    s.valid = 1;
  } else {
    c.status = WM_HYBRID_TREE_ABSTAINED;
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
