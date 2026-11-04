#include "worldmodel_canonical_hybrid_sequence.h"
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, CAPACITY = 2;
thread_local unsigned char scratch[WM_MAX_CANONICAL_HYBRID_SEQUENCE_BYTES];
thread_local wm_canonical_hybrid_sequence_certificate decoded;
thread_local wm_hybrid_sequence_certificate resolved;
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
size_t size(uint32_t n) { return 152 + (size_t)n * 40; }
bool state(const wm_canonical_hybrid_sequence_certificate &c, bool allvalid) {
  if (c.status == WM_HYBRID_SEQUENCE_VALID)
    return c.valid == 1 && !c.abstained && c.candidate_id && allvalid;
  if (c.status == WM_HYBRID_SEQUENCE_ABSTAINED)
    return !c.valid && c.abstained == 1 && !c.candidate_id && !allvalid;
  return false;
}
bool evidence(const wm_canonical_hybrid_sequence_certificate &c,
              const wm_hybrid_mode_reset_certificate *children, size_t count,
              bool &allvalid) {
  if (!c.transition_count || c.transition_count > 8 ||
      c.transition_count != count ||
      (c.cycle_policy != 1 && c.cycle_policy != 2))
    return false;
  allvalid = true;
  uint64_t common_candidate =
      children ? children[0].source.candidate_id : c.candidate_id;
  for (uint32_t k = 0; k < c.transition_count; ++k) {
    if (!c.transition_ids[k] || !c.source_modes[k] || !c.target_modes[k] ||
        !c.event_times[k] || !c.child_digests[k] ||
        c.source_modes[k] == c.target_modes[k])
      return false;
    for (uint32_t q = 0; q < k; ++q)
      if (c.transition_ids[q] == c.transition_ids[k])
        return false;
    if (k && c.event_times[k] <= c.event_times[k - 1])
      return false;
    if (k && c.source_modes[k] != c.target_modes[k - 1])
      return false;
    if (c.cycle_policy == 1)
      for (uint32_t q = 0; q <= k; ++q) {
        uint64_t seen = q == 0 ? c.source_modes[0] : c.target_modes[q - 1];
        if (c.target_modes[k] == seen)
          return false;
      }
    if (children) {
      const auto &t = children[k];
      uint64_t d = 0;
      if (!common_candidate || wm_digest_canonical_hybrid_mode_reset(&t, &d) ||
          d != c.child_digests[k] || t.transition_id != c.transition_ids[k] ||
          t.source_mode_id != c.source_modes[k] ||
          t.target_mode_id != c.target_modes[k] ||
          t.event_time != c.event_times[k] ||
          t.clock_domain_id != c.clock_domain_id ||
          t.embodiment_id != c.embodiment_id ||
          t.state_sample_id != c.state_sample_id ||
          t.source.candidate_id != common_candidate ||
          t.source.action_space_id != c.action_space_id ||
          t.target.candidate_id != common_candidate ||
          t.target.action_space_id != c.action_space_id)
        return false;
      if (k &&
          std::memcmp(&children[k - 1].target, &t.source, sizeof(t.source)))
        return false;
      for (uint32_t q = 0; q < k; ++q)
        if (children[q].event_sample_id == t.event_sample_id)
          return false;
      if (!t.valid)
        allvalid = false;
    }
  }
  return c.first_event_time == c.event_times[0] &&
         c.last_event_time == c.event_times[c.transition_count - 1] &&
         c.total_horizon == c.last_event_time - c.first_event_time;
}
bool native_ok(const wm_hybrid_sequence_certificate &n, uint64_t digests[8]) {
  wm_canonical_hybrid_sequence_certificate c{};
  c.transition_count = n.transition_count;
  c.cycle_policy = n.cycle_policy;
  c.status = n.status;
  c.valid = n.valid;
  c.abstained = n.abstained;
  c.candidate_id = n.candidate_id;
  c.action_space_id = n.action_space_id;
  c.clock_domain_id = n.clock_domain_id;
  c.embodiment_id = n.embodiment_id;
  c.state_sample_id = n.state_sample_id;
  c.first_event_time = n.first_event_time;
  c.last_event_time = n.last_event_time;
  c.total_horizon = n.total_horizon;
  for (uint32_t k = 0; k < n.transition_count; ++k) {
    c.transition_ids[k] = n.transition_ids[k];
    c.source_modes[k] = n.source_modes[k];
    c.target_modes[k] = n.target_modes[k];
    c.event_times[k] = n.event_times[k];
    if (wm_digest_canonical_hybrid_mode_reset(&n.transitions[k], &digests[k]))
      return false;
    c.child_digests[k] = digests[k];
  }
  bool allvalid = false;
  if (n.struct_size != sizeof(n) || n.abi_version != 65 || n.accepted != 1 ||
      n.reserved0 || !n.sequence_revision || !n.sequence_evidence_hash ||
      !n.sequence_id || !n.sequence_provenance_hash || !n.clock_domain_id ||
      !n.embodiment_id || !n.state_sample_id || !n.action_space_id ||
      !evidence(c, n.transitions, n.transition_count, allvalid) ||
      !state(c, allvalid))
    return false;
  const wm_hybrid_mode_reset_certificate zero{};
  for (uint32_t k = n.transition_count; k < 8; ++k)
    if (n.transition_ids[k] || n.source_modes[k] || n.target_modes[k] ||
        n.event_times[k] ||
        std::memcmp(&n.transitions[k], &zero, sizeof(n.transitions[k])))
      return false;
  return true;
}
bool portable(const wm_canonical_hybrid_sequence_certificate &c) {
  bool allvalid = false;
  if (c.struct_size != sizeof(c) || c.abi_version != 85 || c.accepted != 1 ||
      c.reserved0 || c.reserved1 || !c.sequence_revision ||
      !c.sequence_evidence_hash || !c.sequence_id ||
      !c.sequence_provenance_hash || !c.clock_domain_id || !c.embodiment_id ||
      !c.state_sample_id || !c.action_space_id || c.child_kind != 15 ||
      c.child_logical_abi != 64 || c.child_canonical_abi != 84 ||
      !evidence(c, nullptr, c.transition_count, allvalid))
    return false;
  for (uint32_t k = c.transition_count; k < 8; ++k)
    if (c.transition_ids[k] || c.source_modes[k] || c.target_modes[k] ||
        c.event_times[k] || c.child_digests[k])
      return false;
  return c.status == WM_HYBRID_SEQUENCE_VALID
             ? c.valid == 1 && !c.abstained && c.candidate_id
             : c.status == WM_HYBRID_SEQUENCE_ABSTAINED && !c.valid &&
                   c.abstained == 1 && !c.candidate_id;
}
void encode(const wm_hybrid_sequence_certificate &n, const uint64_t d[8],
            unsigned char *out) {
  auto *p = out;
  *p++ = 'W';
  *p++ = 'M';
  *p++ = 'H';
  *p++ = 'S';
  u32(p, 1);
  u32(p, WM_CANONICAL_BYTE_ORDER_MARKER);
  u32(p, (uint32_t)size(n.transition_count));
  u32(p, n.accepted);
  u32(p, n.status);
  u32(p, n.valid);
  u32(p, n.abstained);
  u32(p, n.sequence_revision);
  u32(p, n.cycle_policy);
  u32(p, n.transition_count);
  u32(p, 0);
  u64(p, n.sequence_evidence_hash);
  u64(p, n.sequence_id);
  u64(p, n.sequence_provenance_hash);
  u64(p, n.clock_domain_id);
  u64(p, n.embodiment_id);
  u64(p, n.state_sample_id);
  u64(p, n.candidate_id);
  u64(p, n.action_space_id);
  u64(p, n.first_event_time);
  u64(p, n.last_event_time);
  u64(p, n.total_horizon);
  u32(p, 15);
  u32(p, 64);
  u32(p, 84);
  u32(p, 0);
  for (uint32_t k = 0; k < n.transition_count; ++k) {
    u64(p, n.transition_ids[k]);
    u64(p, n.source_modes[k]);
    u64(p, n.target_modes[k]);
    u64(p, n.event_times[k]);
    u64(p, d[k]);
  }
}
} // namespace
extern "C" uint32_t
wm_canonical_hybrid_sequence_size(const wm_hybrid_sequence_certificate *c,
                                  size_t *out) {
  uint64_t d[8]{};
  if (!c || !out || !native_ok(*c, d))
    return INVALID;
  *out = size(c->transition_count);
  return 0;
}
extern "C" uint32_t
wm_encode_canonical_hybrid_sequence(const wm_hybrid_sequence_certificate *c,
                                    unsigned char *out, size_t cap,
                                    size_t *written) {
  uint64_t d[8]{};
  if (!c || !out || !written || !native_ok(*c, d))
    return INVALID;
  size_t n = size(c->transition_count);
  if (cap < n)
    return CAPACITY;
  encode(*c, d, scratch);
  std::memcpy(out, scratch, n);
  *written = n;
  return 0;
}
extern "C" uint32_t wm_decode_canonical_hybrid_sequence(
    const unsigned char *in, size_t n,
    wm_canonical_hybrid_sequence_certificate *out) {
  if (!in || !out || n < 192 || n > 472)
    return INVALID;
  const auto *p = in, *e = in + n;
  if (*p++ != 'W' || *p++ != 'M' || *p++ != 'H' || *p++ != 'S')
    return INVALID;
  uint32_t schema = 0, order = 0, length = 0;
  if (!r32(p, e, schema) || !r32(p, e, order) || !r32(p, e, length) ||
      schema != 1 || order != WM_CANONICAL_BYTE_ORDER_MARKER || length != n)
    return INVALID;
  auto &c = decoded;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 85;
  if (!r32(p, e, c.accepted) || !r32(p, e, c.status) || !r32(p, e, c.valid) ||
      !r32(p, e, c.abstained) || !r32(p, e, c.sequence_revision) ||
      !r32(p, e, c.cycle_policy) || !r32(p, e, c.transition_count) ||
      !r32(p, e, c.reserved0) || !r64(p, e, c.sequence_evidence_hash) ||
      !r64(p, e, c.sequence_id) || !r64(p, e, c.sequence_provenance_hash) ||
      !r64(p, e, c.clock_domain_id) || !r64(p, e, c.embodiment_id) ||
      !r64(p, e, c.state_sample_id) || !r64(p, e, c.candidate_id) ||
      !r64(p, e, c.action_space_id) || !r64(p, e, c.first_event_time) ||
      !r64(p, e, c.last_event_time) || !r64(p, e, c.total_horizon) ||
      !r32(p, e, c.child_kind) || !r32(p, e, c.child_logical_abi) ||
      !r32(p, e, c.child_canonical_abi) || !r32(p, e, c.reserved1) ||
      n != size(c.transition_count))
    return INVALID;
  for (uint32_t k = 0; k < c.transition_count; ++k)
    if (!r64(p, e, c.transition_ids[k]) || !r64(p, e, c.source_modes[k]) ||
        !r64(p, e, c.target_modes[k]) || !r64(p, e, c.event_times[k]) ||
        !r64(p, e, c.child_digests[k]))
      return INVALID;
  if (p != e || !portable(c))
    return INVALID;
  *out = c;
  return 0;
}
extern "C" uint32_t
wm_digest_canonical_hybrid_sequence(const wm_hybrid_sequence_certificate *c,
                                    uint64_t *out) {
  uint64_t d[8]{};
  if (!c || !out || !native_ok(*c, d))
    return INVALID;
  size_t n = size(c->transition_count);
  encode(*c, d, scratch);
  *out = wm_certificate_content_id(scratch, n);
  return 0;
}
extern "C" uint32_t wm_resolve_canonical_hybrid_sequence(
    const wm_canonical_hybrid_sequence_certificate *c,
    const wm_hybrid_mode_reset_certificate *children, size_t count,
    wm_hybrid_sequence_certificate *out) {
  if (!c || !children || !out || !portable(*c))
    return INVALID;
  bool allvalid = false;
  if (!evidence(*c, children, count, allvalid) || !state(*c, allvalid))
    return INVALID;
  auto &r = resolved;
  std::memset(&r, 0, sizeof(r));
  r.struct_size = sizeof(r);
  r.abi_version = 65;
  r.accepted = c->accepted;
  r.status = c->status;
  r.valid = c->valid;
  r.abstained = c->abstained;
  r.sequence_revision = c->sequence_revision;
  r.cycle_policy = c->cycle_policy;
  r.transition_count = c->transition_count;
  r.sequence_evidence_hash = c->sequence_evidence_hash;
  r.sequence_id = c->sequence_id;
  r.sequence_provenance_hash = c->sequence_provenance_hash;
  r.clock_domain_id = c->clock_domain_id;
  r.embodiment_id = c->embodiment_id;
  r.state_sample_id = c->state_sample_id;
  r.candidate_id = c->candidate_id;
  r.action_space_id = c->action_space_id;
  r.first_event_time = c->first_event_time;
  r.last_event_time = c->last_event_time;
  r.total_horizon = c->total_horizon;
  for (uint32_t k = 0; k < c->transition_count; ++k) {
    r.transition_ids[k] = c->transition_ids[k];
    r.source_modes[k] = c->source_modes[k];
    r.target_modes[k] = c->target_modes[k];
    r.event_times[k] = c->event_times[k];
    r.transitions[k] = children[k];
  }
  *out = r;
  return 0;
}
