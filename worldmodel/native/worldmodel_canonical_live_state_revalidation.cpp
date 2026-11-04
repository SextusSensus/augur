#include "worldmodel_canonical_live_state_revalidation.h"
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, CAPACITY = 2;
thread_local unsigned char scratch[WM_CANONICAL_LIVE_STATE_REVALIDATION_BYTES];
thread_local wm_canonical_live_state_revalidation_certificate decoded;
thread_local wm_live_state_revalidation_certificate resolved;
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
bool booleans(uint32_t a, uint32_t b, uint32_t c, uint32_t d) {
  return a <= 1 && b <= 1 && c <= 1 && d <= 1;
}
bool decision(uint32_t s, uint32_t reval, uint32_t abst, uint64_t candidate,
              bool pass, uint64_t child_candidate) {
  if (s == WM_LIVE_STATE_REVALIDATED)
    return reval == 1 && !abst && pass && candidate &&
           candidate == child_candidate;
  if (s == WM_LIVE_STATE_ABSTAINED)
    return !reval && abst == 1 && !candidate && !pass;
  return false;
}
bool native(const wm_live_state_revalidation_certificate &c, uint64_t &digest) {
  if (c.struct_size != sizeof(c) || c.abi_version != 54 || c.accepted != 1 ||
      c.reserved0 || c.reserved1 || !c.revalidation_evidence_hash ||
      !c.sample_id || !c.episode_id || !c.state_hash || !c.observation_id ||
      !c.clock_domain_id || !c.objective_id || !c.action_space_id ||
      !c.provenance_hash ||
      !booleans(c.episode_match, c.state_match, c.observation_nondecreasing,
                c.time_match) ||
      wm_digest_canonical_fresh_recommendation(&c.fresh, &digest))
    return false;
  if (c.accepted != c.fresh.accepted ||
      c.clock_domain_id != c.fresh.clock_domain_id ||
      c.objective_id != c.fresh.objective_id ||
      c.action_space_id != c.fresh.action_space_id ||
      c.provenance_hash != c.fresh.provenance_hash)
    return false;
  uint32_t ep = c.episode_id == c.fresh.episode_id ? 1U : 0U,
           st = c.state_hash == c.fresh.state_hash ? 1U : 0U,
           obs = c.observation_id >= c.fresh.observation_id ? 1U : 0U,
           tm = c.sample_time == c.fresh.evaluation_time ? 1U : 0U;
  if (c.episode_match != ep || c.state_match != st ||
      c.observation_nondecreasing != obs || c.time_match != tm)
    return false;
  bool pass = c.fresh.current && ep && st && obs && tm;
  return decision(c.status, c.revalidated, c.abstained, c.candidate_id, pass,
                  c.fresh.candidate_id);
}
bool portable(const wm_canonical_live_state_revalidation_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 74 || c.accepted != 1 ||
      c.reserved0 || c.child_kind != WM_CANONICAL_KIND_FRESH_RECOMMENDATION ||
      c.child_logical_abi != 53 || c.child_canonical_abi != 73 ||
      !c.child_digest || !c.revalidation_evidence_hash || !c.sample_id ||
      !c.episode_id || !c.state_hash || !c.observation_id ||
      !c.clock_domain_id || !c.objective_id || !c.action_space_id ||
      !c.provenance_hash ||
      !booleans(c.episode_match, c.state_match, c.observation_nondecreasing,
                c.time_match))
    return false;
  bool asserted = c.episode_match && c.state_match &&
                  c.observation_nondecreasing && c.time_match;
  return c.status == WM_LIVE_STATE_REVALIDATED
             ? c.revalidated == 1 && !c.abstained && c.candidate_id && asserted
             : c.status == WM_LIVE_STATE_ABSTAINED && !c.revalidated &&
                   c.abstained == 1 && !c.candidate_id;
}
void encode(const wm_live_state_revalidation_certificate &c, uint64_t child,
            unsigned char *out) {
  auto *p = out;
  *p++ = 'W';
  *p++ = 'M';
  *p++ = 'L';
  *p++ = 'R';
  u32(p, 1);
  u32(p, WM_CANONICAL_BYTE_ORDER_MARKER);
  u32(p, WM_CANONICAL_LIVE_STATE_REVALIDATION_BYTES);
  u32(p, c.accepted);
  u32(p, c.status);
  u32(p, c.revalidated);
  u32(p, c.abstained);
  u32(p, c.episode_match);
  u32(p, c.state_match);
  u32(p, c.observation_nondecreasing);
  u32(p, c.time_match);
  u64(p, c.revalidation_evidence_hash);
  u64(p, c.sample_id);
  u64(p, c.episode_id);
  u64(p, c.state_hash);
  u64(p, c.observation_id);
  u64(p, c.clock_domain_id);
  u64(p, c.sample_time);
  u64(p, c.candidate_id);
  u64(p, c.objective_id);
  u64(p, c.action_space_id);
  u64(p, c.provenance_hash);
  u32(p, 4);
  u32(p, 53);
  u32(p, 73);
  u32(p, 0);
  u64(p, child);
}
} // namespace
extern "C" uint32_t wm_encode_canonical_live_state_revalidation(
    const wm_live_state_revalidation_certificate *c, unsigned char *out,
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
extern "C" uint32_t wm_decode_canonical_live_state_revalidation(
    const unsigned char *in, size_t n,
    wm_canonical_live_state_revalidation_certificate *out) {
  if (!in || !out || n != sizeof(scratch))
    return INVALID;
  const auto *p = in, *e = in + n;
  if (*p++ != 'W' || *p++ != 'M' || *p++ != 'L' || *p++ != 'R')
    return INVALID;
  uint32_t schema = 0, order = 0, length = 0;
  if (!r32(p, e, schema) || !r32(p, e, order) || !r32(p, e, length) ||
      schema != 1 || order != WM_CANONICAL_BYTE_ORDER_MARKER || length != n)
    return INVALID;
  auto &c = decoded;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 74;
  if (!r32(p, e, c.accepted) || !r32(p, e, c.status) ||
      !r32(p, e, c.revalidated) || !r32(p, e, c.abstained) ||
      !r32(p, e, c.episode_match) || !r32(p, e, c.state_match) ||
      !r32(p, e, c.observation_nondecreasing) || !r32(p, e, c.time_match) ||
      !r64(p, e, c.revalidation_evidence_hash) || !r64(p, e, c.sample_id) ||
      !r64(p, e, c.episode_id) || !r64(p, e, c.state_hash) ||
      !r64(p, e, c.observation_id) || !r64(p, e, c.clock_domain_id) ||
      !r64(p, e, c.sample_time) || !r64(p, e, c.candidate_id) ||
      !r64(p, e, c.objective_id) || !r64(p, e, c.action_space_id) ||
      !r64(p, e, c.provenance_hash) || !r32(p, e, c.child_kind) ||
      !r32(p, e, c.child_logical_abi) || !r32(p, e, c.child_canonical_abi) ||
      !r32(p, e, c.reserved0) || !r64(p, e, c.child_digest) || p != e ||
      !portable(c))
    return INVALID;
  *out = c;
  return 0;
}
extern "C" uint32_t wm_digest_canonical_live_state_revalidation(
    const wm_live_state_revalidation_certificate *c, uint64_t *out) {
  uint64_t child = 0;
  if (!c || !out || !native(*c, child))
    return INVALID;
  encode(*c, child, scratch);
  *out = wm_certificate_content_id(scratch, sizeof(scratch));
  return 0;
}
extern "C" uint32_t wm_resolve_canonical_live_state_revalidation(
    const wm_canonical_live_state_revalidation_certificate *c,
    const wm_fresh_recommendation_certificate *child,
    wm_live_state_revalidation_certificate *out) {
  if (!c || !child || !out || !portable(*c))
    return INVALID;
  uint64_t digest = 0;
  if (wm_digest_canonical_fresh_recommendation(child, &digest) ||
      digest != c->child_digest || c->accepted != child->accepted ||
      c->clock_domain_id != child->clock_domain_id ||
      c->objective_id != child->objective_id ||
      c->action_space_id != child->action_space_id ||
      c->provenance_hash != child->provenance_hash)
    return INVALID;
  uint32_t ep = c->episode_id == child->episode_id ? 1U : 0U,
           st = c->state_hash == child->state_hash ? 1U : 0U,
           obs = c->observation_id >= child->observation_id ? 1U : 0U,
           tm = c->sample_time == child->evaluation_time ? 1U : 0U;
  if (c->episode_match != ep || c->state_match != st ||
      c->observation_nondecreasing != obs || c->time_match != tm)
    return INVALID;
  bool pass = child->current && ep && st && obs && tm;
  if (!decision(c->status, c->revalidated, c->abstained, c->candidate_id, pass,
                child->candidate_id))
    return INVALID;
  auto &r = resolved;
  std::memset(&r, 0, sizeof(r));
  r.struct_size = sizeof(r);
  r.abi_version = 54;
  r.accepted = c->accepted;
  r.status = c->status;
  r.revalidated = c->revalidated;
  r.abstained = c->abstained;
  r.episode_match = c->episode_match;
  r.state_match = c->state_match;
  r.observation_nondecreasing = c->observation_nondecreasing;
  r.time_match = c->time_match;
  r.revalidation_evidence_hash = c->revalidation_evidence_hash;
  r.sample_id = c->sample_id;
  r.episode_id = c->episode_id;
  r.state_hash = c->state_hash;
  r.observation_id = c->observation_id;
  r.clock_domain_id = c->clock_domain_id;
  r.sample_time = c->sample_time;
  r.candidate_id = c->candidate_id;
  r.objective_id = c->objective_id;
  r.action_space_id = c->action_space_id;
  r.provenance_hash = c->provenance_hash;
  r.fresh = *child;
  *out = r;
  return 0;
}
