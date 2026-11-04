#include "worldmodel_canonical_fresh_recommendation.h"
#include <cstddef>
#include <cstring>
#include <limits>
namespace {
constexpr uint32_t INVALID = 1, CAPACITY = 2;
thread_local unsigned char scratch[WM_CANONICAL_FRESH_RECOMMENDATION_BYTES];
thread_local wm_canonical_fresh_recommendation_certificate decoded;
thread_local wm_fresh_recommendation_certificate resolved;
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
bool timing(uint64_t observed, uint64_t evaluated, uint64_t horizon,
            uint64_t age, bool &inside) {
  if (horizon > std::numeric_limits<uint64_t>::max() - observed)
    return false;
  inside = evaluated >= observed && evaluated - observed <= horizon;
  return age == (evaluated >= observed ? evaluated - observed : 0);
}
bool status(uint32_t s, uint32_t cur, uint32_t abst, uint64_t candidate,
            bool child_rec, bool inside) {
  if (s == WM_FRESH_RECOMMENDATION_CURRENT)
    return cur == 1 && !abst && candidate && child_rec && inside;
  if (s == WM_FRESH_RECOMMENDATION_ABSTAINED)
    return !cur && abst == 1 && !candidate && (!child_rec || !inside);
  return false;
}
bool native(const wm_fresh_recommendation_certificate &c, uint64_t &digest) {
  bool inside = false;
  if (c.struct_size != sizeof(c) || c.abi_version != 53 || c.accepted != 1 ||
      c.reserved0 || c.time_unit != WM_FRESHNESS_TIME_UNIT_TICK ||
      !c.freshness_evidence_hash || !c.episode_id || !c.state_hash ||
      !c.observation_id || !c.clock_domain_id || !c.objective_id ||
      !c.action_space_id || !c.provenance_hash ||
      !timing(c.observation_time, c.evaluation_time, c.validity_horizon, c.age,
              inside) ||
      wm_digest_canonical_exact_recommendation(&c.recommendation, &digest))
    return false;
  bool child = c.recommendation.status == WM_RECOMMENDATION_RECOMMENDED &&
               c.recommendation.recommended == 1;
  if (c.accepted != c.recommendation.accepted ||
      c.objective_id != c.recommendation.objective_id ||
      c.action_space_id != c.recommendation.action_space_id ||
      c.provenance_hash != c.recommendation.provenance_hash ||
      !status(c.status, c.current, c.abstained, c.candidate_id, child, inside))
    return false;
  return !c.current || c.candidate_id == c.recommendation.candidate_id;
}
bool portable(const wm_canonical_fresh_recommendation_certificate &c) {
  bool inside = false;
  if (c.struct_size != sizeof(c) || c.abi_version != 73 || c.accepted != 1 ||
      c.reserved0 || c.reserved1 ||
      c.time_unit != WM_FRESHNESS_TIME_UNIT_TICK ||
      c.child_kind != WM_CANONICAL_KIND_EXACT_RECOMMENDATION ||
      c.child_logical_abi != 52 || c.child_canonical_abi != 72 ||
      !c.child_digest || !c.freshness_evidence_hash || !c.episode_id ||
      !c.state_hash || !c.observation_id || !c.clock_domain_id ||
      !c.objective_id || !c.action_space_id || !c.provenance_hash ||
      !timing(c.observation_time, c.evaluation_time, c.validity_horizon, c.age,
              inside))
    return false;
  return c.status == WM_FRESH_RECOMMENDATION_CURRENT
             ? c.current == 1 && !c.abstained && c.candidate_id && inside
             : c.status == WM_FRESH_RECOMMENDATION_ABSTAINED && !c.current &&
                   c.abstained == 1 && !c.candidate_id;
}
void encode(const wm_fresh_recommendation_certificate &c, uint64_t child,
            unsigned char *out) {
  auto *p = out;
  *p++ = 'W';
  *p++ = 'M';
  *p++ = 'F';
  *p++ = 'R';
  u32(p, 1);
  u32(p, WM_CANONICAL_BYTE_ORDER_MARKER);
  u32(p, WM_CANONICAL_FRESH_RECOMMENDATION_BYTES);
  u32(p, c.accepted);
  u32(p, c.status);
  u32(p, c.current);
  u32(p, c.abstained);
  u32(p, c.time_unit);
  u32(p, 0);
  u64(p, c.freshness_evidence_hash);
  u64(p, c.episode_id);
  u64(p, c.state_hash);
  u64(p, c.observation_id);
  u64(p, c.clock_domain_id);
  u64(p, c.observation_time);
  u64(p, c.evaluation_time);
  u64(p, c.validity_horizon);
  u64(p, c.age);
  u64(p, c.candidate_id);
  u64(p, c.objective_id);
  u64(p, c.action_space_id);
  u64(p, c.provenance_hash);
  u32(p, 3);
  u32(p, 52);
  u32(p, 72);
  u32(p, 0);
  u64(p, child);
}
} // namespace
extern "C" uint32_t wm_encode_canonical_fresh_recommendation(
    const wm_fresh_recommendation_certificate *c, unsigned char *out,
    size_t cap, size_t *written) {
  uint64_t child = 0;
  if (!c || !out || !written || !native(*c, child))
    return INVALID;
  if (cap < sizeof(scratch))
    return CAPACITY;
  encode(*c, child, scratch);
  std::memcpy(out, scratch, sizeof(scratch));
  *written = sizeof(scratch);
  return 0;
}
extern "C" uint32_t wm_decode_canonical_fresh_recommendation(
    const unsigned char *in, size_t n,
    wm_canonical_fresh_recommendation_certificate *out) {
  if (!in || !out || n != sizeof(scratch))
    return INVALID;
  const auto *p = in, *e = in + n;
  if (*p++ != 'W' || *p++ != 'M' || *p++ != 'F' || *p++ != 'R')
    return INVALID;
  uint32_t schema = 0, order = 0, length = 0;
  if (!r32(p, e, schema) || !r32(p, e, order) || !r32(p, e, length) ||
      schema != 1 || order != WM_CANONICAL_BYTE_ORDER_MARKER || length != n)
    return INVALID;
  auto &c = decoded;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 73;
  if (!r32(p, e, c.accepted) || !r32(p, e, c.status) || !r32(p, e, c.current) ||
      !r32(p, e, c.abstained) || !r32(p, e, c.time_unit) ||
      !r32(p, e, c.reserved0) || !r64(p, e, c.freshness_evidence_hash) ||
      !r64(p, e, c.episode_id) || !r64(p, e, c.state_hash) ||
      !r64(p, e, c.observation_id) || !r64(p, e, c.clock_domain_id) ||
      !r64(p, e, c.observation_time) || !r64(p, e, c.evaluation_time) ||
      !r64(p, e, c.validity_horizon) || !r64(p, e, c.age) ||
      !r64(p, e, c.candidate_id) || !r64(p, e, c.objective_id) ||
      !r64(p, e, c.action_space_id) || !r64(p, e, c.provenance_hash) ||
      !r32(p, e, c.child_kind) || !r32(p, e, c.child_logical_abi) ||
      !r32(p, e, c.child_canonical_abi) || !r32(p, e, c.reserved1) ||
      !r64(p, e, c.child_digest) || p != e || !portable(c))
    return INVALID;
  *out = c;
  return 0;
}
extern "C" uint32_t wm_digest_canonical_fresh_recommendation(
    const wm_fresh_recommendation_certificate *c, uint64_t *out) {
  uint64_t child = 0;
  if (!c || !out || !native(*c, child))
    return INVALID;
  encode(*c, child, scratch);
  *out = wm_certificate_content_id(scratch, sizeof(scratch));
  return 0;
}
extern "C" uint32_t wm_resolve_canonical_fresh_recommendation(
    const wm_canonical_fresh_recommendation_certificate *c,
    const wm_exact_recommendation_certificate *child,
    wm_fresh_recommendation_certificate *out) {
  if (!c || !child || !out || !portable(*c))
    return INVALID;
  uint64_t digest = 0;
  if (wm_digest_canonical_exact_recommendation(child, &digest) ||
      digest != c->child_digest || c->accepted != child->accepted ||
      c->objective_id != child->objective_id ||
      c->action_space_id != child->action_space_id ||
      c->provenance_hash != child->provenance_hash)
    return INVALID;
  bool inside = c->evaluation_time >= c->observation_time &&
                c->evaluation_time - c->observation_time <= c->validity_horizon;
  bool childrec =
      child->status == WM_RECOMMENDATION_RECOMMENDED && child->recommended == 1;
  if (!status(c->status, c->current, c->abstained, c->candidate_id, childrec,
              inside) ||
      (c->current && c->candidate_id != child->candidate_id))
    return INVALID;
  auto &r = resolved;
  std::memset(&r, 0, sizeof(r));
  r.struct_size = sizeof(r);
  r.abi_version = 53;
  r.accepted = c->accepted;
  r.status = c->status;
  r.current = c->current;
  r.abstained = c->abstained;
  r.time_unit = c->time_unit;
  r.freshness_evidence_hash = c->freshness_evidence_hash;
  r.episode_id = c->episode_id;
  r.state_hash = c->state_hash;
  r.observation_id = c->observation_id;
  r.clock_domain_id = c->clock_domain_id;
  r.observation_time = c->observation_time;
  r.evaluation_time = c->evaluation_time;
  r.validity_horizon = c->validity_horizon;
  r.age = c->age;
  r.candidate_id = c->candidate_id;
  r.objective_id = c->objective_id;
  r.action_space_id = c->action_space_id;
  r.provenance_hash = c->provenance_hash;
  r.recommendation = *child;
  *out = r;
  return 0;
}
