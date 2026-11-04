#include "worldmodel_canonical_certificate.h"
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, CAPACITY = 2;
thread_local unsigned char encode_scratch[WM_MAX_CANONICAL_ARENA_BYTES];
thread_local wm_certificate_arena_certificate decode_scratch;
bool semantic(const wm_certificate_arena_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 68 || c.accepted > 1 ||
      c.valid > 1 || c.abstained > 1 || !c.arena_revision || !c.entry_count ||
      c.entry_count > WM_MAX_HYBRID_TREE_NODES || !c.node_count ||
      c.node_count > WM_MAX_HYBRID_TREE_NODES || c.entry_count > c.node_count ||
      c.edge_count > WM_MAX_HYBRID_TREE_EDGES ||
      c.leaf_count > WM_MAX_HYBRID_TREE_EDGES ||
      c.observed_depth > WM_MAX_HYBRID_TREE_DEPTH || !c.arena_evidence_hash ||
      !c.arena_id || !c.arena_provenance_hash || !c.tree_id ||
      !c.root_node_id || !c.clock_domain_id || !c.embodiment_id ||
      !c.action_space_id || c.last_event_time < c.first_event_time ||
      c.total_horizon != c.last_event_time - c.first_event_time)
    return false;
  if (c.status == WM_ARENA_TREE_VALID) {
    if (c.valid != 1 || c.abstained || c.accepted != 1 || !c.candidate_id)
      return false;
  } else if (c.status == WM_ARENA_TREE_ABSTAINED) {
    if (c.valid || c.abstained != 1 || c.candidate_id)
      return false;
  } else
    return false;
  for (uint32_t k = 0; k < c.node_count; ++k)
    if (!c.content_ids[k] || !c.node_ids[k] || c.depths[k] > c.observed_depth)
      return false;
  for (uint32_t k = 0; k < c.edge_count; ++k)
    if (!c.edge_transition_ids[k])
      return false;
  for (uint32_t k = 0; k < c.leaf_count; ++k)
    if (!c.leaf_transition_ids[k])
      return false;
  return true;
}
size_t bytes(const wm_certificate_arena_certificate &c) {
  return 152u + 36u * c.node_count + 8u * c.edge_count + 8u * c.leaf_count;
}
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
void encode(const wm_certificate_arena_certificate &c, unsigned char *out) {
  auto *p = out;
  *p++ = 'W';
  *p++ = 'M';
  *p++ = 'C';
  *p++ = 'A';
  u32(p, WM_CANONICAL_ARENA_SCHEMA);
  u32(p, WM_CANONICAL_BYTE_ORDER_MARKER);
  u32(p, (uint32_t)bytes(c));
  const uint32_t us[] = {c.accepted,      c.status,         c.valid,
                         c.abstained,     c.arena_revision, c.entry_count,
                         c.node_count,    c.edge_count,     c.leaf_count,
                         c.observed_depth};
  for (auto v : us)
    u32(p, v);
  const uint64_t ls[] = {c.arena_evidence_hash,   c.arena_id,
                         c.arena_provenance_hash, c.tree_id,
                         c.root_node_id,          c.clock_domain_id,
                         c.embodiment_id,         c.candidate_id,
                         c.action_space_id,       c.first_event_time,
                         c.last_event_time,       c.total_horizon};
  for (auto v : ls)
    u64(p, v);
  for (uint32_t k = 0; k < c.node_count; ++k) {
    u64(p, c.content_ids[k]);
    u64(p, c.node_ids[k]);
    u64(p, c.parent_node_ids[k]);
    u64(p, c.parent_transition_ids[k]);
    u32(p, c.depths[k]);
  }
  for (uint32_t k = 0; k < c.edge_count; ++k)
    u64(p, c.edge_transition_ids[k]);
  for (uint32_t k = 0; k < c.leaf_count; ++k)
    u64(p, c.leaf_transition_ids[k]);
}
} // namespace
extern "C" uint32_t
wm_canonical_arena_size(const wm_certificate_arena_certificate *c,
                        size_t *out) {
  if (!c || !out || !semantic(*c))
    return INVALID;
  *out = bytes(*c);
  return 0;
}
extern "C" uint32_t
wm_encode_canonical_arena(const wm_certificate_arena_certificate *c,
                          unsigned char *out, size_t cap, size_t *written) {
  if (!c || !out || !written || !semantic(*c))
    return INVALID;
  size_t n = bytes(*c);
  if (cap < n)
    return CAPACITY;
  encode(*c, encode_scratch);
  std::memcpy(out, encode_scratch, n);
  *written = n;
  return 0;
}
extern "C" uint32_t
wm_decode_canonical_arena(const unsigned char *in, size_t n,
                          wm_certificate_arena_certificate *out) {
  if (!in || !out || n < 16 || n > WM_MAX_CANONICAL_ARENA_BYTES)
    return INVALID;
  const auto *p = in, *e = in + n;
  if (*p++ != 'W' || *p++ != 'M' || *p++ != 'C' || *p++ != 'A')
    return INVALID;
  uint32_t schema = 0, order = 0, length = 0;
  if (!r32(p, e, schema) || !r32(p, e, order) || !r32(p, e, length) ||
      schema != WM_CANONICAL_ARENA_SCHEMA ||
      order != WM_CANONICAL_BYTE_ORDER_MARKER || length != n)
    return INVALID;
  auto &c = decode_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 68;
  uint32_t *us[] = {&c.accepted,      &c.status,         &c.valid,
                    &c.abstained,     &c.arena_revision, &c.entry_count,
                    &c.node_count,    &c.edge_count,     &c.leaf_count,
                    &c.observed_depth};
  for (auto z : us)
    if (!r32(p, e, *z))
      return INVALID;
  if (c.node_count > WM_MAX_HYBRID_TREE_NODES ||
      c.edge_count > WM_MAX_HYBRID_TREE_EDGES ||
      c.leaf_count > WM_MAX_HYBRID_TREE_EDGES || bytes(c) != n)
    return INVALID;
  uint64_t *ls[] = {&c.arena_evidence_hash,   &c.arena_id,
                    &c.arena_provenance_hash, &c.tree_id,
                    &c.root_node_id,          &c.clock_domain_id,
                    &c.embodiment_id,         &c.candidate_id,
                    &c.action_space_id,       &c.first_event_time,
                    &c.last_event_time,       &c.total_horizon};
  for (auto z : ls)
    if (!r64(p, e, *z))
      return INVALID;
  for (uint32_t k = 0; k < c.node_count; ++k)
    if (!r64(p, e, c.content_ids[k]) || !r64(p, e, c.node_ids[k]) ||
        !r64(p, e, c.parent_node_ids[k]) ||
        !r64(p, e, c.parent_transition_ids[k]) || !r32(p, e, c.depths[k]))
      return INVALID;
  for (uint32_t k = 0; k < c.edge_count; ++k)
    if (!r64(p, e, c.edge_transition_ids[k]))
      return INVALID;
  for (uint32_t k = 0; k < c.leaf_count; ++k)
    if (!r64(p, e, c.leaf_transition_ids[k]))
      return INVALID;
  if (p != e || !semantic(c))
    return INVALID;
  *out = c;
  return 0;
}
extern "C" uint32_t
wm_digest_canonical_arena(const wm_certificate_arena_certificate *c,
                          uint64_t *out) {
  if (!c || !out || !semantic(*c))
    return INVALID;
  size_t n = bytes(*c);
  encode(*c, encode_scratch);
  *out = wm_certificate_content_id(encode_scratch, n);
  return 0;
}
