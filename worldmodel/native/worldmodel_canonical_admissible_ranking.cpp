#include "worldmodel_canonical_admissible_ranking.h"
#include <cmath>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, CAPACITY = 2;
thread_local unsigned char scratch[WM_MAX_CANONICAL_ADMISSIBLE_RANKING_BYTES];
thread_local wm_canonical_admissible_ranking_certificate decoded;
thread_local wm_admissible_ranking_certificate resolved;
bool rankok(const wm_ranked_candidate *x, uint32_t n) {
  for (uint32_t k = 0; k < n; ++k) {
    if (!x[k].candidate_id || !std::isfinite(x[k].cost))
      return false;
    if (k && (x[k].cost < x[k - 1].cost ||
              (x[k].cost == x[k - 1].cost &&
               x[k].candidate_id <= x[k - 1].candidate_id)))
      return false;
  }
  return true;
}
bool portable(const wm_canonical_admissible_ranking_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 71 || c.accepted != 1 ||
      c.exact_ranked_count + c.geometric_ranked_count >
          WM_MAX_PARTITION_CANDIDATES ||
      !c.cost_unit || !c.ranking_evidence_hash || !c.objective_id ||
      !c.action_space_id || !c.provenance_hash ||
      c.child_kind != WM_CANONICAL_KIND_CANDIDATE_PARTITION ||
      c.child_logical_abi != 50 || c.child_canonical_abi != 70 || c.reserved0 ||
      !c.child_digest || !rankok(c.exact_ranking, c.exact_ranked_count) ||
      !rankok(c.geometric_ranking, c.geometric_ranked_count))
    return false;
  for (uint32_t a = 0; a < c.exact_ranked_count; ++a)
    for (uint32_t b = 0; b < c.geometric_ranked_count; ++b)
      if (c.exact_ranking[a].candidate_id ==
          c.geometric_ranking[b].candidate_id)
        return false;
  return true;
}
bool native(const wm_admissible_ranking_certificate &c, uint64_t &child) {
  if (c.struct_size != sizeof(c) || c.abi_version != 51 || c.accepted != 1 ||
      c.exact_ranked_count != c.partition.exact_admissible_count ||
      c.geometric_ranked_count != c.partition.geometric_admissible_count ||
      c.exact_ranked_count + c.geometric_ranked_count >
          WM_MAX_PARTITION_CANDIDATES ||
      !c.cost_unit || !c.ranking_evidence_hash || !c.objective_id ||
      c.action_space_id != c.partition.action_space_id ||
      c.provenance_hash != c.partition.provenance_hash ||
      !rankok(c.exact_ranking, c.exact_ranked_count) ||
      !rankok(c.geometric_ranking, c.geometric_ranked_count) ||
      wm_digest_canonical_candidate_partition(&c.partition, &child))
    return false;
  for (uint32_t a = 0; a < c.exact_ranked_count; ++a) {
    bool found = false;
    for (uint32_t b = 0; b < c.partition.exact_admissible_count; ++b)
      found |= c.exact_ranking[a].candidate_id ==
               c.partition.exact_admissible_ids[b];
    if (!found)
      return false;
  }
  for (uint32_t a = 0; a < c.geometric_ranked_count; ++a) {
    bool found = false;
    for (uint32_t b = 0; b < c.partition.geometric_admissible_count; ++b)
      found |= c.geometric_ranking[a].candidate_id ==
               c.partition.geometric_admissible_ids[b];
    if (!found)
      return false;
  }
  return true;
}
size_t bytes(uint32_t a, uint32_t b) { return 88u + 16u * (a + b); }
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
uint64_t bits(double x) {
  uint64_t v;
  std::memcpy(&v, &x, 8);
  return v;
}
double dbl(uint64_t v) {
  double x;
  std::memcpy(&x, &v, 8);
  return x;
}
void encode_fields(uint32_t accepted, uint32_t ex, uint32_t ge, uint32_t unit,
                   uint64_t evidence, uint64_t objective, uint64_t space,
                   uint64_t provenance, uint64_t child,
                   const wm_ranked_candidate *er, const wm_ranked_candidate *gr,
                   unsigned char *out) {
  auto *p = out;
  *p++ = 'W';
  *p++ = 'M';
  *p++ = 'A';
  *p++ = 'R';
  u32(p, 1);
  u32(p, WM_CANONICAL_BYTE_ORDER_MARKER);
  u32(p, (uint32_t)bytes(ex, ge));
  u32(p, accepted);
  u32(p, ex);
  u32(p, ge);
  u32(p, unit);
  u64(p, evidence);
  u64(p, objective);
  u64(p, space);
  u64(p, provenance);
  u32(p, 1);
  u32(p, 50);
  u32(p, 70);
  u32(p, 0);
  u64(p, child);
  for (uint32_t k = 0; k < ex; ++k) {
    u64(p, er[k].candidate_id);
    u64(p, bits(er[k].cost));
  }
  for (uint32_t k = 0; k < ge; ++k) {
    u64(p, gr[k].candidate_id);
    u64(p, bits(gr[k].cost));
  }
}
} // namespace
extern "C" uint32_t
wm_canonical_admissible_ranking_size(const wm_admissible_ranking_certificate *c,
                                     size_t *out) {
  uint64_t child = 0;
  if (!c || !out || !native(*c, child))
    return INVALID;
  *out = bytes(c->exact_ranked_count, c->geometric_ranked_count);
  return 0;
}
extern "C" uint32_t wm_encode_canonical_admissible_ranking(
    const wm_admissible_ranking_certificate *c, unsigned char *out, size_t cap,
    size_t *written) {
  uint64_t child = 0;
  if (!c || !out || !written || !native(*c, child))
    return INVALID;
  size_t n = bytes(c->exact_ranked_count, c->geometric_ranked_count);
  if (cap < n)
    return CAPACITY;
  encode_fields(c->accepted, c->exact_ranked_count, c->geometric_ranked_count,
                c->cost_unit, c->ranking_evidence_hash, c->objective_id,
                c->action_space_id, c->provenance_hash, child, c->exact_ranking,
                c->geometric_ranking, scratch);
  std::memcpy(out, scratch, n);
  *written = n;
  return 0;
}
extern "C" uint32_t wm_decode_canonical_admissible_ranking(
    const unsigned char *in, size_t n,
    wm_canonical_admissible_ranking_certificate *out) {
  if (!in || !out || n < 88 || n > WM_MAX_CANONICAL_ADMISSIBLE_RANKING_BYTES)
    return INVALID;
  const auto *p = in, *e = in + n;
  if (*p++ != 'W' || *p++ != 'M' || *p++ != 'A' || *p++ != 'R')
    return INVALID;
  uint32_t schema = 0, order = 0, length = 0;
  if (!r32(p, e, schema) || !r32(p, e, order) || !r32(p, e, length) ||
      schema != 1 || order != WM_CANONICAL_BYTE_ORDER_MARKER || length != n)
    return INVALID;
  auto &c = decoded;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 71;
  if (!r32(p, e, c.accepted) || !r32(p, e, c.exact_ranked_count) ||
      !r32(p, e, c.geometric_ranked_count) || !r32(p, e, c.cost_unit) ||
      !r64(p, e, c.ranking_evidence_hash) || !r64(p, e, c.objective_id) ||
      !r64(p, e, c.action_space_id) || !r64(p, e, c.provenance_hash) ||
      !r32(p, e, c.child_kind) || !r32(p, e, c.child_logical_abi) ||
      !r32(p, e, c.child_canonical_abi) || !r32(p, e, c.reserved0) ||
      !r64(p, e, c.child_digest) ||
      bytes(c.exact_ranked_count, c.geometric_ranked_count) != n)
    return INVALID;
  for (uint32_t k = 0; k < c.exact_ranked_count; ++k) {
    uint64_t b;
    if (!r64(p, e, c.exact_ranking[k].candidate_id) || !r64(p, e, b))
      return INVALID;
    c.exact_ranking[k].cost = dbl(b);
  }
  for (uint32_t k = 0; k < c.geometric_ranked_count; ++k) {
    uint64_t b;
    if (!r64(p, e, c.geometric_ranking[k].candidate_id) || !r64(p, e, b))
      return INVALID;
    c.geometric_ranking[k].cost = dbl(b);
  }
  if (p != e || !portable(c))
    return INVALID;
  *out = c;
  return 0;
}
extern "C" uint32_t wm_digest_canonical_admissible_ranking(
    const wm_admissible_ranking_certificate *c, uint64_t *out) {
  uint64_t child = 0;
  if (!c || !out || !native(*c, child))
    return INVALID;
  size_t n = bytes(c->exact_ranked_count, c->geometric_ranked_count);
  encode_fields(c->accepted, c->exact_ranked_count, c->geometric_ranked_count,
                c->cost_unit, c->ranking_evidence_hash, c->objective_id,
                c->action_space_id, c->provenance_hash, child, c->exact_ranking,
                c->geometric_ranking, scratch);
  *out = wm_certificate_content_id(scratch, n);
  return 0;
}
extern "C" uint32_t wm_resolve_canonical_admissible_ranking(
    const wm_canonical_admissible_ranking_certificate *c,
    const wm_candidate_partition_certificate *child,
    wm_admissible_ranking_certificate *out) {
  if (!c || !child || !out || !portable(*c))
    return INVALID;
  uint64_t digest = 0;
  if (wm_digest_canonical_candidate_partition(child, &digest) ||
      digest != c->child_digest ||
      c->exact_ranked_count != child->exact_admissible_count ||
      c->geometric_ranked_count != child->geometric_admissible_count ||
      c->action_space_id != child->action_space_id ||
      c->provenance_hash != child->provenance_hash)
    return INVALID;
  for (uint32_t a = 0; a < c->exact_ranked_count; ++a) {
    bool found = false;
    for (uint32_t b = 0; b < child->exact_admissible_count; ++b)
      found |=
          c->exact_ranking[a].candidate_id == child->exact_admissible_ids[b];
    if (!found)
      return INVALID;
  }
  for (uint32_t a = 0; a < c->geometric_ranked_count; ++a) {
    bool found = false;
    for (uint32_t b = 0; b < child->geometric_admissible_count; ++b)
      found |= c->geometric_ranking[a].candidate_id ==
               child->geometric_admissible_ids[b];
    if (!found)
      return INVALID;
  }
  auto &r = resolved;
  std::memset(&r, 0, sizeof(r));
  r.struct_size = sizeof(r);
  r.abi_version = 51;
  r.accepted = c->accepted;
  r.exact_ranked_count = c->exact_ranked_count;
  r.geometric_ranked_count = c->geometric_ranked_count;
  r.cost_unit = c->cost_unit;
  r.ranking_evidence_hash = c->ranking_evidence_hash;
  r.objective_id = c->objective_id;
  r.action_space_id = c->action_space_id;
  r.provenance_hash = c->provenance_hash;
  for (uint32_t k = 0; k < r.exact_ranked_count; ++k)
    r.exact_ranking[k] = c->exact_ranking[k];
  for (uint32_t k = 0; k < r.geometric_ranked_count; ++k)
    r.geometric_ranking[k] = c->geometric_ranking[k];
  r.partition = *child;
  *out = r;
  return 0;
}
