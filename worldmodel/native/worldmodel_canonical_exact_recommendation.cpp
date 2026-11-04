#include "worldmodel_canonical_exact_recommendation.h"
#include <cmath>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, CAPACITY = 2;
thread_local unsigned char scratch[WM_CANONICAL_EXACT_RECOMMENDATION_BYTES];
thread_local wm_canonical_exact_recommendation_certificate decoded;
thread_local wm_exact_recommendation_certificate resolved;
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
bool state(uint32_t status, uint32_t rec, uint32_t abst, uint64_t candidate,
           double cost) {
  if (status == WM_RECOMMENDATION_RECOMMENDED)
    return rec == 1 && !abst && candidate && std::isfinite(cost);
  if (status == WM_RECOMMENDATION_ABSTAINED)
    return !rec && abst == 1 && !candidate && bits(cost) == 0;
  return false;
}
bool childmatch(const wm_exact_recommendation_certificate &c) {
  if (c.ranking.struct_size != sizeof(c.ranking) ||
      c.ranking.abi_version != 51 || c.accepted != c.ranking.accepted ||
      c.cost_unit != c.ranking.cost_unit ||
      c.objective_id != c.ranking.objective_id ||
      c.action_space_id != c.ranking.action_space_id ||
      c.provenance_hash != c.ranking.provenance_hash)
    return false;
  if (c.status == WM_RECOMMENDATION_RECOMMENDED)
    return c.ranking.exact_ranked_count &&
           c.candidate_id == c.ranking.exact_ranking[0].candidate_id &&
           bits(c.cost) == bits(c.ranking.exact_ranking[0].cost);
  return !c.ranking.exact_ranked_count;
}
bool native(const wm_exact_recommendation_certificate &c, uint64_t &digest) {
  return c.struct_size == sizeof(c) && c.abi_version == 52 && c.accepted == 1 &&
         c.reserved0 == 0 && c.recommendation_evidence_hash && c.objective_id &&
         c.action_space_id && c.provenance_hash && c.cost_unit &&
         state(c.status, c.recommended, c.abstained, c.candidate_id, c.cost) &&
         childmatch(c) &&
         !wm_digest_canonical_admissible_ranking(&c.ranking, &digest);
}
bool portable(const wm_canonical_exact_recommendation_certificate &c) {
  return c.struct_size == sizeof(c) && c.abi_version == 72 && c.accepted == 1 &&
         c.cost_unit && c.child_kind == WM_CANONICAL_KIND_ADMISSIBLE_RANKING &&
         c.child_logical_abi == 51 && c.child_canonical_abi == 71 &&
         !c.reserved0 && !c.reserved1 && c.recommendation_evidence_hash &&
         c.objective_id && c.action_space_id && c.provenance_hash &&
         c.child_digest &&
         state(c.status, c.recommended, c.abstained, c.candidate_id, c.cost);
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
void encode(const wm_exact_recommendation_certificate &c, uint64_t child,
            unsigned char *out) {
  auto *p = out;
  *p++ = 'W';
  *p++ = 'M';
  *p++ = 'E';
  *p++ = 'R';
  u32(p, 1);
  u32(p, WM_CANONICAL_BYTE_ORDER_MARKER);
  u32(p, WM_CANONICAL_EXACT_RECOMMENDATION_BYTES);
  u32(p, c.accepted);
  u32(p, c.status);
  u32(p, c.recommended);
  u32(p, c.abstained);
  u32(p, c.cost_unit);
  u64(p, c.recommendation_evidence_hash);
  u64(p, c.candidate_id);
  u64(p, c.objective_id);
  u64(p, c.action_space_id);
  u64(p, c.provenance_hash);
  u64(p, bits(c.cost));
  u32(p, 2);
  u32(p, 51);
  u32(p, 71);
  u32(p, 0);
  u64(p, child);
}
} // namespace
extern "C" uint32_t wm_encode_canonical_exact_recommendation(
    const wm_exact_recommendation_certificate *c, unsigned char *out,
    size_t cap, size_t *written) {
  uint64_t child = 0;
  if (!c || !out || !written || !native(*c, child))
    return INVALID;
  if (cap < WM_CANONICAL_EXACT_RECOMMENDATION_BYTES)
    return CAPACITY;
  encode(*c, child, scratch);
  std::memcpy(out, scratch, sizeof(scratch));
  *written = sizeof(scratch);
  return 0;
}
extern "C" uint32_t wm_decode_canonical_exact_recommendation(
    const unsigned char *in, size_t n,
    wm_canonical_exact_recommendation_certificate *out) {
  if (!in || !out || n != WM_CANONICAL_EXACT_RECOMMENDATION_BYTES)
    return INVALID;
  const auto *p = in, *e = in + n;
  if (*p++ != 'W' || *p++ != 'M' || *p++ != 'E' || *p++ != 'R')
    return INVALID;
  uint32_t schema = 0, order = 0, length = 0;
  if (!r32(p, e, schema) || !r32(p, e, order) || !r32(p, e, length) ||
      schema != 1 || order != WM_CANONICAL_BYTE_ORDER_MARKER || length != n)
    return INVALID;
  auto &c = decoded;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 72;
  uint64_t cost = 0;
  if (!r32(p, e, c.accepted) || !r32(p, e, c.status) ||
      !r32(p, e, c.recommended) || !r32(p, e, c.abstained) ||
      !r32(p, e, c.cost_unit) || !r64(p, e, c.recommendation_evidence_hash) ||
      !r64(p, e, c.candidate_id) || !r64(p, e, c.objective_id) ||
      !r64(p, e, c.action_space_id) || !r64(p, e, c.provenance_hash) ||
      !r64(p, e, cost) || !r32(p, e, c.child_kind) ||
      !r32(p, e, c.child_logical_abi) || !r32(p, e, c.child_canonical_abi) ||
      !r32(p, e, c.reserved0) || !r64(p, e, c.child_digest) || p != e)
    return INVALID;
  c.cost = dbl(cost);
  if (!portable(c))
    return INVALID;
  *out = c;
  return 0;
}
extern "C" uint32_t wm_digest_canonical_exact_recommendation(
    const wm_exact_recommendation_certificate *c, uint64_t *out) {
  uint64_t child = 0;
  if (!c || !out || !native(*c, child))
    return INVALID;
  encode(*c, child, scratch);
  *out = wm_certificate_content_id(scratch, sizeof(scratch));
  return 0;
}
extern "C" uint32_t wm_resolve_canonical_exact_recommendation(
    const wm_canonical_exact_recommendation_certificate *c,
    const wm_admissible_ranking_certificate *child,
    wm_exact_recommendation_certificate *out) {
  if (!c || !child || !out || !portable(*c))
    return INVALID;
  uint64_t digest = 0;
  if (wm_digest_canonical_admissible_ranking(child, &digest) ||
      digest != c->child_digest || c->accepted != child->accepted ||
      c->cost_unit != child->cost_unit ||
      c->objective_id != child->objective_id ||
      c->action_space_id != child->action_space_id ||
      c->provenance_hash != child->provenance_hash)
    return INVALID;
  if (c->status == WM_RECOMMENDATION_RECOMMENDED) {
    if (!child->exact_ranked_count ||
        c->candidate_id != child->exact_ranking[0].candidate_id ||
        bits(c->cost) != bits(child->exact_ranking[0].cost))
      return INVALID;
  } else if (child->exact_ranked_count)
    return INVALID;
  auto &r = resolved;
  std::memset(&r, 0, sizeof(r));
  r.struct_size = sizeof(r);
  r.abi_version = 52;
  r.accepted = c->accepted;
  r.status = c->status;
  r.recommended = c->recommended;
  r.abstained = c->abstained;
  r.cost_unit = c->cost_unit;
  r.recommendation_evidence_hash = c->recommendation_evidence_hash;
  r.candidate_id = c->candidate_id;
  r.objective_id = c->objective_id;
  r.action_space_id = c->action_space_id;
  r.provenance_hash = c->provenance_hash;
  r.cost = c->cost;
  r.ranking = *child;
  *out = r;
  return 0;
}
