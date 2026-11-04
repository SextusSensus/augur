#include "worldmodel_canonical_hybrid_branch_coverage.h"
#include <algorithm>
#include <cmath>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, CAPACITY = 2;
thread_local unsigned char
    scratch[WM_MAX_CANONICAL_HYBRID_BRANCH_COVERAGE_BYTES];
thread_local wm_canonical_hybrid_branch_coverage_certificate decoded;
thread_local wm_hybrid_branch_coverage_certificate resolved;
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
size_t size(uint32_t n) { return 192 + (size_t)n * 48; }
struct Row {
  uint64_t guard, transition, target, lo, hi, digest;
  const wm_hybrid_mode_reset_certificate *child;
};
bool less(const Row &a, const Row &b) {
  if (a.lo != b.lo)
    return a.lo < b.lo;
  if (a.hi != b.hi)
    return a.hi < b.hi;
  if (a.guard != b.guard)
    return a.guard < b.guard;
  return a.transition < b.transition;
}
bool classify(const wm_canonical_hybrid_branch_coverage_certificate &c,
              uint32_t &klass, uint32_t &pairs, double &covered) {
  pairs = 0;
  bool overlap = false;
  for (uint32_t k = 0; k < c.branch_count; ++k)
    for (uint32_t q = 0; q < k; ++q) {
      double lo = std::max(std::max(c.guard_lowers[q], c.guard_lowers[k]),
                           c.domain_lower),
             hi = std::min(std::min(c.guard_uppers[q], c.guard_uppers[k]),
                           c.domain_upper);
      if (lo < hi) {
        overlap = true;
        ++pairs;
      }
    }
  bool full = false;
  double frontier = c.domain_lower;
  if (c.domain_lower == c.domain_upper) {
    for (uint32_t k = 0; k < c.branch_count; ++k)
      if (c.guard_lowers[k] <= frontier && c.guard_uppers[k] >= frontier) {
        full = true;
        break;
      }
  } else {
    for (uint32_t step = 0; step < c.branch_count && frontier < c.domain_upper;
         ++step) {
      bool found = false;
      double next = frontier;
      for (uint32_t k = 0; k < c.branch_count; ++k)
        if (c.guard_lowers[k] <= frontier && c.guard_uppers[k] >= frontier &&
            c.guard_uppers[k] > next) {
          next = c.guard_uppers[k];
          found = true;
        }
      if (!found)
        break;
      frontier = next;
    }
    full = frontier >= c.domain_upper;
  }
  covered = std::min(frontier, c.domain_upper);
  klass = !full ? 3 : overlap ? 2 : 1;
  return full;
}
bool evidence(const wm_canonical_hybrid_branch_coverage_certificate &c,
              const wm_hybrid_mode_reset_certificate *children, size_t count,
              bool &components) {
  if (!c.branch_count || c.branch_count > 8 || c.branch_count != count ||
      !std::isfinite(c.domain_lower) || !std::isfinite(c.domain_upper) ||
      c.domain_lower > c.domain_upper)
    return false;
  components = true;
  uint64_t common = children ? children[0].source.candidate_id : c.candidate_id;
  for (uint32_t k = 0; k < c.branch_count; ++k) {
    if (!c.guard_ids[k] || !c.transition_ids[k] || !c.target_modes[k] ||
        !c.child_digests[k] || !std::isfinite(c.guard_lowers[k]) ||
        !std::isfinite(c.guard_uppers[k]) ||
        c.guard_lowers[k] > c.guard_uppers[k])
      return false;
    if (k) {
      Row a{c.guard_ids[k - 1],
            c.transition_ids[k - 1],
            c.target_modes[k - 1],
            bits(c.guard_lowers[k - 1]),
            bits(c.guard_uppers[k - 1]),
            c.child_digests[k - 1],
            nullptr},
          b{c.guard_ids[k],
            c.transition_ids[k],
            c.target_modes[k],
            bits(c.guard_lowers[k]),
            bits(c.guard_uppers[k]),
            c.child_digests[k],
            nullptr};
      if (!less(a, b))
        return false;
    }
    for (uint32_t q = 0; q < k; ++q)
      if (c.guard_ids[q] == c.guard_ids[k] ||
          c.transition_ids[q] == c.transition_ids[k] ||
          c.target_modes[q] == c.target_modes[k])
        return false;
    if (children) {
      const auto &t = children[k];
      uint64_t d = 0;
      if (!common || wm_digest_canonical_hybrid_mode_reset(&t, &d) ||
          d != c.child_digests[k] || t.transition_id != c.transition_ids[k] ||
          t.target_mode_id != c.target_modes[k] ||
          t.clock_domain_id != c.clock_domain_id ||
          t.event_sample_id != c.event_sample_id ||
          t.event_time != c.event_time || t.embodiment_id != c.embodiment_id ||
          t.state_sample_id != c.state_sample_id ||
          t.source_mode_id != c.source_mode_id ||
          t.source.candidate_id != common || t.target.candidate_id != common ||
          t.source.action_space_id != c.action_space_id ||
          t.target.action_space_id != c.action_space_id)
        return false;
      if (k && std::memcmp(&children[0].source, &t.source, sizeof(t.source)))
        return false;
      if (!t.valid)
        components = false;
    }
  }
  uint32_t klass = 0, pairs = 0;
  double covered = 0;
  bool full = classify(c, klass, pairs, covered);
  if (klass != c.coverage_class || pairs != c.overlap_pair_count ||
      bits(c.covered_lower) != bits(c.domain_lower) ||
      bits(covered) != bits(c.covered_upper))
    return false;
  components = components && full;
  return true;
}
bool state(const wm_canonical_hybrid_branch_coverage_certificate &c,
           bool feasible) {
  if (c.status == WM_HYBRID_BRANCH_VALID)
    return c.valid == 1 && !c.abstained && c.candidate_id && feasible;
  if (c.status == WM_HYBRID_BRANCH_ABSTAINED)
    return !c.valid && c.abstained == 1 && !c.candidate_id && !feasible;
  return false;
}
bool build(const wm_hybrid_branch_coverage_certificate &n,
           wm_canonical_hybrid_branch_coverage_certificate &c, Row rows[8]) {
  if (n.branch_count > 8)
    return false;
  for (uint32_t k = 0; k < n.branch_count; ++k) {
    uint64_t d = 0;
    if (wm_digest_canonical_hybrid_mode_reset(&n.transitions[k], &d))
      return false;
    rows[k] = {n.guard_ids[k],          n.transition_ids[k],
               n.target_modes[k],       bits(n.guard_lowers[k]),
               bits(n.guard_uppers[k]), d,
               &n.transitions[k]};
  }
  std::sort(rows, rows + n.branch_count, less);
  c.branch_count = n.branch_count;
  for (uint32_t k = 0; k < n.branch_count; ++k) {
    c.guard_ids[k] = rows[k].guard;
    c.transition_ids[k] = rows[k].transition;
    c.target_modes[k] = rows[k].target;
    c.guard_lowers[k] = dbl(rows[k].lo);
    c.guard_uppers[k] = dbl(rows[k].hi);
    c.child_digests[k] = rows[k].digest;
  }
  return true;
}
bool native_ok(const wm_hybrid_branch_coverage_certificate &n,
               wm_canonical_hybrid_branch_coverage_certificate &c,
               Row rows[8]) {
  c.status = n.status;
  c.valid = n.valid;
  c.abstained = n.abstained;
  c.coverage_revision = n.coverage_revision;
  c.coverage_class = n.coverage_class;
  c.overlap_pair_count = n.overlap_pair_count;
  c.coverage_evidence_hash = n.coverage_evidence_hash;
  c.branch_family_id = n.branch_family_id;
  c.coverage_provenance_hash = n.coverage_provenance_hash;
  c.guard_coordinate_id = n.guard_coordinate_id;
  c.clock_domain_id = n.clock_domain_id;
  c.event_sample_id = n.event_sample_id;
  c.event_time = n.event_time;
  c.embodiment_id = n.embodiment_id;
  c.state_sample_id = n.state_sample_id;
  c.source_mode_id = n.source_mode_id;
  c.candidate_id = n.candidate_id;
  c.action_space_id = n.action_space_id;
  c.domain_lower = n.domain_lower;
  c.domain_upper = n.domain_upper;
  c.covered_lower = n.covered_lower;
  c.covered_upper = n.covered_upper;
  if (n.struct_size != sizeof(n) || n.abi_version != 66 || n.accepted != 1 ||
      !n.coverage_revision || !n.coverage_evidence_hash ||
      !n.branch_family_id || !n.coverage_provenance_hash ||
      !n.guard_coordinate_id || !n.clock_domain_id || !n.event_sample_id ||
      !n.event_time || !n.embodiment_id || !n.state_sample_id ||
      !n.source_mode_id || !n.action_space_id || !build(n, c, rows))
    return false;
  wm_hybrid_mode_reset_certificate sorted[8]{};
  for (uint32_t k = 0; k < n.branch_count; ++k)
    sorted[k] = *rows[k].child;
  bool feasible = false;
  if (!evidence(c, sorted, n.branch_count, feasible) || !state(c, feasible))
    return false;
  return true;
}
bool portable(const wm_canonical_hybrid_branch_coverage_certificate &c) {
  bool feasible = false;
  if (c.struct_size != sizeof(c) || c.abi_version != 86 || c.accepted != 1 ||
      !c.coverage_revision || !c.coverage_evidence_hash ||
      !c.branch_family_id || !c.coverage_provenance_hash ||
      !c.guard_coordinate_id || !c.clock_domain_id || !c.event_sample_id ||
      !c.event_time || !c.embodiment_id || !c.state_sample_id ||
      !c.source_mode_id || !c.action_space_id || c.child_kind != 15 ||
      c.child_logical_abi != 64 || c.child_canonical_abi != 84 || c.reserved0 ||
      !evidence(c, nullptr, c.branch_count, feasible))
    return false;
  for (uint32_t k = c.branch_count; k < 8; ++k)
    if (c.guard_ids[k] || c.transition_ids[k] || c.target_modes[k] ||
        bits(c.guard_lowers[k]) || bits(c.guard_uppers[k]) ||
        c.child_digests[k])
      return false;
  return c.status == 1
             ? c.valid == 1 && !c.abstained && c.candidate_id
             : c.status == 2 && !c.valid && c.abstained == 1 && !c.candidate_id;
}
void encode(const wm_canonical_hybrid_branch_coverage_certificate &c,
            unsigned char *out) {
  auto *p = out;
  *p++ = 'W';
  *p++ = 'M';
  *p++ = 'H';
  *p++ = 'B';
  u32(p, 1);
  u32(p, WM_CANONICAL_BYTE_ORDER_MARKER);
  u32(p, (uint32_t)size(c.branch_count));
  u32(p, 1);
  u32(p, c.status);
  u32(p, c.valid);
  u32(p, c.abstained);
  u32(p, c.coverage_revision);
  u32(p, c.branch_count);
  u32(p, c.coverage_class);
  u32(p, c.overlap_pair_count);
  u64(p, c.coverage_evidence_hash);
  u64(p, c.branch_family_id);
  u64(p, c.coverage_provenance_hash);
  u64(p, c.guard_coordinate_id);
  u64(p, c.clock_domain_id);
  u64(p, c.event_sample_id);
  u64(p, c.event_time);
  u64(p, c.embodiment_id);
  u64(p, c.state_sample_id);
  u64(p, c.source_mode_id);
  u64(p, c.candidate_id);
  u64(p, c.action_space_id);
  u64(p, bits(c.domain_lower));
  u64(p, bits(c.domain_upper));
  u64(p, bits(c.covered_lower));
  u64(p, bits(c.covered_upper));
  u32(p, 15);
  u32(p, 64);
  u32(p, 84);
  u32(p, 0);
  for (uint32_t k = 0; k < c.branch_count; ++k) {
    u64(p, c.guard_ids[k]);
    u64(p, c.transition_ids[k]);
    u64(p, c.target_modes[k]);
    u64(p, bits(c.guard_lowers[k]));
    u64(p, bits(c.guard_uppers[k]));
    u64(p, c.child_digests[k]);
  }
}
} // namespace
extern "C" uint32_t wm_canonical_hybrid_branch_coverage_size(
    const wm_hybrid_branch_coverage_certificate *c, size_t *out) {
  wm_canonical_hybrid_branch_coverage_certificate p{};
  Row r[8]{};
  if (!c || !out || !native_ok(*c, p, r))
    return INVALID;
  *out = size(c->branch_count);
  return 0;
}
extern "C" uint32_t wm_encode_canonical_hybrid_branch_coverage(
    const wm_hybrid_branch_coverage_certificate *c, unsigned char *out,
    size_t cap, size_t *written) {
  wm_canonical_hybrid_branch_coverage_certificate p{};
  Row r[8]{};
  if (!c || !out || !written || !native_ok(*c, p, r))
    return INVALID;
  size_t n = size(c->branch_count);
  if (cap < n)
    return CAPACITY;
  encode(p, scratch);
  std::memcpy(out, scratch, n);
  *written = n;
  return 0;
}
extern "C" uint32_t wm_decode_canonical_hybrid_branch_coverage(
    const unsigned char *in, size_t n,
    wm_canonical_hybrid_branch_coverage_certificate *out) {
  if (!in || !out || n < 240 || n > 576)
    return INVALID;
  const auto *p = in, *e = in + n;
  if (*p++ != 'W' || *p++ != 'M' || *p++ != 'H' || *p++ != 'B')
    return INVALID;
  uint32_t schema = 0, order = 0, length = 0;
  if (!r32(p, e, schema) || !r32(p, e, order) || !r32(p, e, length) ||
      schema != 1 || order != WM_CANONICAL_BYTE_ORDER_MARKER || length != n)
    return INVALID;
  auto &c = decoded;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 86;
  uint64_t x[4]{};
  if (!r32(p, e, c.accepted) || !r32(p, e, c.status) || !r32(p, e, c.valid) ||
      !r32(p, e, c.abstained) || !r32(p, e, c.coverage_revision) ||
      !r32(p, e, c.branch_count) || !r32(p, e, c.coverage_class) ||
      !r32(p, e, c.overlap_pair_count) ||
      !r64(p, e, c.coverage_evidence_hash) || !r64(p, e, c.branch_family_id) ||
      !r64(p, e, c.coverage_provenance_hash) ||
      !r64(p, e, c.guard_coordinate_id) || !r64(p, e, c.clock_domain_id) ||
      !r64(p, e, c.event_sample_id) || !r64(p, e, c.event_time) ||
      !r64(p, e, c.embodiment_id) || !r64(p, e, c.state_sample_id) ||
      !r64(p, e, c.source_mode_id) || !r64(p, e, c.candidate_id) ||
      !r64(p, e, c.action_space_id))
    return INVALID;
  for (auto &z : x)
    if (!r64(p, e, z))
      return INVALID;
  c.domain_lower = dbl(x[0]);
  c.domain_upper = dbl(x[1]);
  c.covered_lower = dbl(x[2]);
  c.covered_upper = dbl(x[3]);
  if (!r32(p, e, c.child_kind) || !r32(p, e, c.child_logical_abi) ||
      !r32(p, e, c.child_canonical_abi) || !r32(p, e, c.reserved0) ||
      n != size(c.branch_count))
    return INVALID;
  for (uint32_t k = 0; k < c.branch_count; ++k) {
    uint64_t lo = 0, hi = 0;
    if (!r64(p, e, c.guard_ids[k]) || !r64(p, e, c.transition_ids[k]) ||
        !r64(p, e, c.target_modes[k]) || !r64(p, e, lo) || !r64(p, e, hi) ||
        !r64(p, e, c.child_digests[k]))
      return INVALID;
    c.guard_lowers[k] = dbl(lo);
    c.guard_uppers[k] = dbl(hi);
  }
  if (p != e || !portable(c))
    return INVALID;
  *out = c;
  return 0;
}
extern "C" uint32_t wm_digest_canonical_hybrid_branch_coverage(
    const wm_hybrid_branch_coverage_certificate *c, uint64_t *out) {
  wm_canonical_hybrid_branch_coverage_certificate p{};
  Row r[8]{};
  if (!c || !out || !native_ok(*c, p, r))
    return INVALID;
  size_t n = size(c->branch_count);
  encode(p, scratch);
  *out = wm_certificate_content_id(scratch, n);
  return 0;
}
extern "C" uint32_t wm_resolve_canonical_hybrid_branch_coverage(
    const wm_canonical_hybrid_branch_coverage_certificate *c,
    const wm_hybrid_mode_reset_certificate *children, size_t count,
    wm_hybrid_branch_coverage_certificate *out) {
  if (!c || !children || !out || !portable(*c))
    return INVALID;
  bool feasible = false;
  if (!evidence(*c, children, count, feasible) || !state(*c, feasible))
    return INVALID;
  auto &r = resolved;
  std::memset(&r, 0, sizeof(r));
  r.struct_size = sizeof(r);
  r.abi_version = 66;
  r.accepted = c->accepted;
  r.status = c->status;
  r.valid = c->valid;
  r.abstained = c->abstained;
  r.coverage_revision = c->coverage_revision;
  r.branch_count = c->branch_count;
  r.coverage_class = c->coverage_class;
  r.overlap_pair_count = c->overlap_pair_count;
  r.coverage_evidence_hash = c->coverage_evidence_hash;
  r.branch_family_id = c->branch_family_id;
  r.coverage_provenance_hash = c->coverage_provenance_hash;
  r.guard_coordinate_id = c->guard_coordinate_id;
  r.clock_domain_id = c->clock_domain_id;
  r.event_sample_id = c->event_sample_id;
  r.event_time = c->event_time;
  r.embodiment_id = c->embodiment_id;
  r.state_sample_id = c->state_sample_id;
  r.source_mode_id = c->source_mode_id;
  r.candidate_id = c->candidate_id;
  r.action_space_id = c->action_space_id;
  r.domain_lower = c->domain_lower;
  r.domain_upper = c->domain_upper;
  r.covered_lower = c->covered_lower;
  r.covered_upper = c->covered_upper;
  for (uint32_t k = 0; k < c->branch_count; ++k) {
    r.guard_ids[k] = c->guard_ids[k];
    r.transition_ids[k] = c->transition_ids[k];
    r.target_modes[k] = c->target_modes[k];
    r.guard_lowers[k] = c->guard_lowers[k];
    r.guard_uppers[k] = c->guard_uppers[k];
    r.transitions[k] = children[k];
  }
  *out = r;
  return 0;
}
