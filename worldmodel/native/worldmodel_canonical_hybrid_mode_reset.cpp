#include "worldmodel_canonical_hybrid_mode_reset.h"
#include <algorithm>
#include <cmath>
#include <cstring>
#include <limits>
namespace {
constexpr uint32_t INVALID = 1, CAPACITY = 2;
thread_local unsigned char scratch[WM_MAX_CANONICAL_HYBRID_MODE_RESET_BYTES];
thread_local wm_canonical_hybrid_mode_reset_certificate decoded;
thread_local wm_hybrid_mode_reset_certificate resolved;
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
double up(double x) {
  return std::nextafter(x, std::numeric_limits<double>::infinity());
}
double mag(double a, double b) { return std::max(std::fabs(a), std::fabs(b)); }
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
size_t size(uint32_t d) { return 192 + (size_t)d * 80 + (size_t)d * d * 16; }
void copy(const wm_hybrid_mode_reset_certificate &n,
          wm_canonical_hybrid_mode_reset_certificate &c) {
  c.dimension = n.dimension;
  std::memcpy(c.channel_ids, n.channel_ids, sizeof(n.channel_ids));
  std::memcpy(c.guard_position_radius, n.guard_position_radius,
              sizeof(n.guard_position_radius));
  std::memcpy(c.guard_rate_radius, n.guard_rate_radius,
              sizeof(n.guard_rate_radius));
  std::memcpy(c.guard_force_radius, n.guard_force_radius,
              sizeof(n.guard_force_radius));
  std::memcpy(c.reset_lower, n.reset_lower, sizeof(n.reset_lower));
  std::memcpy(c.reset_upper, n.reset_upper, sizeof(n.reset_upper));
  std::memcpy(c.position_reset_residual, n.position_reset_residual,
              sizeof(n.position_reset_residual));
  std::memcpy(c.rate_reset_residual, n.rate_reset_residual,
              sizeof(n.rate_reset_residual));
  std::memcpy(c.force_reset_residual, n.force_reset_residual,
              sizeof(n.force_reset_residual));
  std::memcpy(c.reset_position_radius, n.reset_position_radius,
              sizeof(n.reset_position_radius));
  std::memcpy(c.reset_rate_radius, n.reset_rate_radius,
              sizeof(n.reset_rate_radius));
  std::memcpy(c.reset_force_radius, n.reset_force_radius,
              sizeof(n.reset_force_radius));
}
bool evidence(const wm_canonical_hybrid_mode_reset_certificate &c,
              const wm_nonlinear_residual_tube_certificate *src,
              const wm_nonlinear_residual_tube_certificate *dst,
              bool &feasible) {
  if (c.dimension > 32 || c.source_mode_id == c.target_mode_id)
    return false;
  feasible = true;
  for (uint32_t a = 0; a < c.dimension; ++a) {
    if (!c.channel_ids[a] || (a && c.channel_ids[a - 1] >= c.channel_ids[a]))
      return false;
    const double v[] = {
        c.guard_position_radius[a], c.guard_rate_radius[a],
        c.guard_force_radius[a],    c.position_reset_residual[a],
        c.rate_reset_residual[a],   c.force_reset_residual[a],
        c.reset_position_radius[a], c.reset_rate_radius[a],
        c.reset_force_radius[a]};
    for (double x : v)
      if (!std::isfinite(x) || x < 0)
        return false;
    double p = 0, r = 0, f = 0;
    for (uint32_t b = 0; b < c.dimension; ++b) {
      double lo = c.reset_lower[a][b], hi = c.reset_upper[a][b];
      if (!std::isfinite(lo) || !std::isfinite(hi) || lo > hi)
        return false;
      if (src) {
        double m = mag(lo, hi);
        p = up(p + m * src->maximum_position_radius[b]);
        r = up(r + m * src->maximum_rate_radius[b]);
        f = up(f + m * src->maximum_force_radius[b]);
      }
    }
    if (src && dst) {
      if (c.channel_ids[a] != src->channel_ids[a] ||
          c.channel_ids[a] != dst->channel_ids[a])
        return false;
      if (src->maximum_position_radius[a] > c.guard_position_radius[a] ||
          src->maximum_rate_radius[a] > c.guard_rate_radius[a] ||
          src->maximum_force_radius[a] > c.guard_force_radius[a])
        feasible = false;
      p = up(p + c.position_reset_residual[a]);
      r = up(r + c.rate_reset_residual[a]);
      f = up(f + c.force_reset_residual[a]);
      if (bits(p) != bits(c.reset_position_radius[a]) ||
          bits(r) != bits(c.reset_rate_radius[a]) ||
          bits(f) != bits(c.reset_force_radius[a]))
        return false;
      if (p > dst->position_domain_radius[a] ||
          r > dst->rate_domain_radius[a] || f > dst->force_domain_radius[a] ||
          p > dst->closed_loop.position_margin[a] ||
          r > dst->closed_loop.rate_margin[a] ||
          f > dst->closed_loop.force_margin[a])
        feasible = false;
      if (bits(dst->closed_loop.initial_position_radius[a]) != bits(p) ||
          bits(dst->closed_loop.initial_rate_radius[a]) != bits(r) ||
          bits(dst->closed_loop.initial_force_radius[a]) != bits(f))
        feasible = false;
    }
  }
  for (uint32_t a = c.dimension; a < 32; ++a) {
    if (c.channel_ids[a])
      return false;
    const double *x[] = {c.guard_position_radius, c.guard_rate_radius,
                         c.guard_force_radius,    c.position_reset_residual,
                         c.rate_reset_residual,   c.force_reset_residual,
                         c.reset_position_radius, c.reset_rate_radius,
                         c.reset_force_radius};
    for (auto z : x)
      if (bits(z[a]))
        return false;
  }
  for (uint32_t a = 0; a < 32; ++a)
    for (uint32_t b = 0; b < 32; ++b)
      if ((a >= c.dimension || b >= c.dimension) &&
          (bits(c.reset_lower[a][b]) || bits(c.reset_upper[a][b])))
        return false;
  return true;
}
bool state(const wm_canonical_hybrid_mode_reset_certificate &c, bool feasible,
           bool children) {
  if (c.status == WM_HYBRID_RESET_VALID)
    return c.valid == 1 && !c.abstained && c.dimension && c.candidate_id &&
           feasible && children;
  if (c.status == WM_HYBRID_RESET_ABSTAINED) {
    if (c.valid || c.abstained != 1 || c.candidate_id)
      return false;
    return children ? c.dimension && !feasible : c.dimension == 0;
  }
  return false;
}
bool native_ok(const wm_hybrid_mode_reset_certificate &n, uint64_t &sd,
               uint64_t &td) {
  wm_canonical_hybrid_mode_reset_certificate c{};
  copy(n, c);
  c.source_mode_id = n.source_mode_id;
  c.target_mode_id = n.target_mode_id;
  c.status = n.status;
  c.valid = n.valid;
  c.abstained = n.abstained;
  c.candidate_id = n.candidate_id;
  bool feasible = false;
  if (n.struct_size != sizeof(n) || n.abi_version != 64 || n.accepted != 1 ||
      !n.reset_revision || !n.transition_evidence_hash || !n.transition_id ||
      !n.reset_model_id || !n.reset_provenance_hash || !n.event_sample_id ||
      !n.clock_domain_id || !n.event_time || !n.embodiment_id ||
      !n.state_sample_id || !n.action_space_id ||
      wm_digest_canonical_nonlinear_residual_tube(&n.source, &sd) ||
      wm_digest_canonical_nonlinear_residual_tube(&n.target, &td) ||
      !evidence(c, &n.source, &n.target, feasible) ||
      !state(c, feasible, n.source.valid && n.target.valid))
    return false;
  return n.dimension == n.source.dimension &&
         n.dimension == n.target.dimension &&
         n.source_mode_id == n.source.contact_mode_id &&
         n.target_mode_id == n.target.contact_mode_id &&
         n.embodiment_id == n.source.embodiment_id &&
         n.embodiment_id == n.target.embodiment_id &&
         n.state_sample_id == n.source.state_sample_id &&
         n.state_sample_id == n.target.state_sample_id &&
         n.action_space_id == n.source.action_space_id &&
         n.action_space_id == n.target.action_space_id &&
         (!n.valid || (n.candidate_id == n.source.candidate_id &&
                       n.candidate_id == n.target.candidate_id));
}
bool portable(const wm_canonical_hybrid_mode_reset_certificate &c) {
  bool feasible = false;
  if (c.struct_size != sizeof(c) || c.abi_version != 84 || c.accepted != 1 ||
      !c.reset_revision || !c.transition_evidence_hash || !c.transition_id ||
      !c.reset_model_id || !c.reset_provenance_hash || !c.event_sample_id ||
      !c.clock_domain_id || !c.event_time || !c.embodiment_id ||
      !c.state_sample_id || !c.action_space_id || c.source_kind != 14 ||
      c.source_logical_abi != 63 || c.source_canonical_abi != 83 ||
      c.reserved0 || !c.source_digest || c.target_kind != 14 ||
      c.target_logical_abi != 63 || c.target_canonical_abi != 83 ||
      c.reserved1 || !c.target_digest ||
      !evidence(c, nullptr, nullptr, feasible))
    return false;
  return c.status == WM_HYBRID_RESET_VALID
             ? c.valid == 1 && !c.abstained && c.dimension && c.candidate_id
             : c.status == WM_HYBRID_RESET_ABSTAINED && !c.valid &&
                   c.abstained == 1 && !c.candidate_id;
}
void encode(const wm_hybrid_mode_reset_certificate &n, uint64_t sd, uint64_t td,
            unsigned char *out) {
  auto *p = out;
  *p++ = 'W';
  *p++ = 'M';
  *p++ = 'H';
  *p++ = 'R';
  u32(p, 1);
  u32(p, WM_CANONICAL_BYTE_ORDER_MARKER);
  u32(p, (uint32_t)size(n.dimension));
  u32(p, n.accepted);
  u32(p, n.status);
  u32(p, n.valid);
  u32(p, n.abstained);
  u32(p, n.dimension);
  u32(p, n.reset_revision);
  u64(p, n.transition_evidence_hash);
  u64(p, n.transition_id);
  u64(p, n.reset_model_id);
  u64(p, n.reset_provenance_hash);
  u64(p, n.event_sample_id);
  u64(p, n.clock_domain_id);
  u64(p, n.event_time);
  u64(p, n.embodiment_id);
  u64(p, n.state_sample_id);
  u64(p, n.source_mode_id);
  u64(p, n.target_mode_id);
  u64(p, n.candidate_id);
  u64(p, n.action_space_id);
  u32(p, 14);
  u32(p, 63);
  u32(p, 83);
  u32(p, 0);
  u64(p, sd);
  u32(p, 14);
  u32(p, 63);
  u32(p, 83);
  u32(p, 0);
  u64(p, td);
  for (uint32_t a = 0; a < n.dimension; ++a) {
    u64(p, n.channel_ids[a]);
    u64(p, bits(n.guard_position_radius[a]));
    u64(p, bits(n.guard_rate_radius[a]));
    u64(p, bits(n.guard_force_radius[a]));
    for (uint32_t b = 0; b < n.dimension; ++b) {
      u64(p, bits(n.reset_lower[a][b]));
      u64(p, bits(n.reset_upper[a][b]));
    }
    const double v[] = {
        n.position_reset_residual[a], n.rate_reset_residual[a],
        n.force_reset_residual[a],    n.reset_position_radius[a],
        n.reset_rate_radius[a],       n.reset_force_radius[a]};
    for (double x : v)
      u64(p, bits(x));
  }
}
} // namespace
extern "C" uint32_t
wm_canonical_hybrid_mode_reset_size(const wm_hybrid_mode_reset_certificate *c,
                                    size_t *out) {
  uint64_t s = 0, t = 0;
  if (!c || !out || !native_ok(*c, s, t))
    return INVALID;
  *out = size(c->dimension);
  return 0;
}
extern "C" uint32_t
wm_encode_canonical_hybrid_mode_reset(const wm_hybrid_mode_reset_certificate *c,
                                      unsigned char *out, size_t cap,
                                      size_t *written) {
  uint64_t s = 0, t = 0;
  if (!c || !out || !written || !native_ok(*c, s, t))
    return INVALID;
  size_t n = size(c->dimension);
  if (cap < n)
    return CAPACITY;
  encode(*c, s, t, scratch);
  std::memcpy(out, scratch, n);
  *written = n;
  return 0;
}
extern "C" uint32_t wm_decode_canonical_hybrid_mode_reset(
    const unsigned char *in, size_t n,
    wm_canonical_hybrid_mode_reset_certificate *out) {
  if (!in || !out || n < 192 || n > 19136)
    return INVALID;
  const auto *p = in, *e = in + n;
  if (*p++ != 'W' || *p++ != 'M' || *p++ != 'H' || *p++ != 'R')
    return INVALID;
  uint32_t schema = 0, order = 0, length = 0;
  if (!r32(p, e, schema) || !r32(p, e, order) || !r32(p, e, length) ||
      schema != 1 || order != WM_CANONICAL_BYTE_ORDER_MARKER || length != n)
    return INVALID;
  auto &c = decoded;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 84;
  if (!r32(p, e, c.accepted) || !r32(p, e, c.status) || !r32(p, e, c.valid) ||
      !r32(p, e, c.abstained) || !r32(p, e, c.dimension) ||
      !r32(p, e, c.reset_revision) || !r64(p, e, c.transition_evidence_hash) ||
      !r64(p, e, c.transition_id) || !r64(p, e, c.reset_model_id) ||
      !r64(p, e, c.reset_provenance_hash) || !r64(p, e, c.event_sample_id) ||
      !r64(p, e, c.clock_domain_id) || !r64(p, e, c.event_time) ||
      !r64(p, e, c.embodiment_id) || !r64(p, e, c.state_sample_id) ||
      !r64(p, e, c.source_mode_id) || !r64(p, e, c.target_mode_id) ||
      !r64(p, e, c.candidate_id) || !r64(p, e, c.action_space_id) ||
      !r32(p, e, c.source_kind) || !r32(p, e, c.source_logical_abi) ||
      !r32(p, e, c.source_canonical_abi) || !r32(p, e, c.reserved0) ||
      !r64(p, e, c.source_digest) || !r32(p, e, c.target_kind) ||
      !r32(p, e, c.target_logical_abi) || !r32(p, e, c.target_canonical_abi) ||
      !r32(p, e, c.reserved1) || !r64(p, e, c.target_digest) ||
      n != size(c.dimension))
    return INVALID;
  for (uint32_t a = 0; a < c.dimension; ++a) {
    uint64_t x = 0;
    if (!r64(p, e, c.channel_ids[a]) || !r64(p, e, x))
      return INVALID;
    c.guard_position_radius[a] = dbl(x);
    if (!r64(p, e, x))
      return INVALID;
    c.guard_rate_radius[a] = dbl(x);
    if (!r64(p, e, x))
      return INVALID;
    c.guard_force_radius[a] = dbl(x);
    for (uint32_t b = 0; b < c.dimension; ++b) {
      uint64_t lo = 0, hi = 0;
      if (!r64(p, e, lo) || !r64(p, e, hi))
        return INVALID;
      c.reset_lower[a][b] = dbl(lo);
      c.reset_upper[a][b] = dbl(hi);
    }
    double *v[] = {&c.position_reset_residual[a], &c.rate_reset_residual[a],
                   &c.force_reset_residual[a],    &c.reset_position_radius[a],
                   &c.reset_rate_radius[a],       &c.reset_force_radius[a]};
    for (auto z : v) {
      if (!r64(p, e, x))
        return INVALID;
      *z = dbl(x);
    }
  }
  if (p != e || !portable(c))
    return INVALID;
  *out = c;
  return 0;
}
extern "C" uint32_t
wm_digest_canonical_hybrid_mode_reset(const wm_hybrid_mode_reset_certificate *c,
                                      uint64_t *out) {
  uint64_t s = 0, t = 0;
  if (!c || !out || !native_ok(*c, s, t))
    return INVALID;
  size_t n = size(c->dimension);
  encode(*c, s, t, scratch);
  *out = wm_certificate_content_id(scratch, n);
  return 0;
}
extern "C" uint32_t wm_resolve_canonical_hybrid_mode_reset(
    const wm_canonical_hybrid_mode_reset_certificate *c,
    const wm_nonlinear_residual_tube_certificate *src,
    const wm_nonlinear_residual_tube_certificate *dst,
    wm_hybrid_mode_reset_certificate *out) {
  if (!c || !src || !dst || !out || !portable(*c))
    return INVALID;
  uint64_t sd = 0, td = 0;
  if (wm_digest_canonical_nonlinear_residual_tube(src, &sd) ||
      wm_digest_canonical_nonlinear_residual_tube(dst, &td) ||
      sd != c->source_digest || td != c->target_digest)
    return INVALID;
  bool feasible = false;
  if (c->dimension != src->dimension || c->dimension != dst->dimension ||
      c->source_mode_id != src->contact_mode_id ||
      c->target_mode_id != dst->contact_mode_id ||
      c->embodiment_id != src->embodiment_id ||
      c->embodiment_id != dst->embodiment_id ||
      c->state_sample_id != src->state_sample_id ||
      c->state_sample_id != dst->state_sample_id ||
      c->action_space_id != src->action_space_id ||
      c->action_space_id != dst->action_space_id ||
      !evidence(*c, src, dst, feasible) ||
      !state(*c, feasible, src->valid && dst->valid) ||
      (c->valid && (c->candidate_id != src->candidate_id ||
                    c->candidate_id != dst->candidate_id)))
    return INVALID;
  auto &r = resolved;
  std::memset(&r, 0, sizeof(r));
  r.struct_size = sizeof(r);
  r.abi_version = 64;
  r.accepted = c->accepted;
  r.status = c->status;
  r.valid = c->valid;
  r.abstained = c->abstained;
  r.dimension = c->dimension;
  r.reset_revision = c->reset_revision;
  r.transition_evidence_hash = c->transition_evidence_hash;
  r.transition_id = c->transition_id;
  r.reset_model_id = c->reset_model_id;
  r.reset_provenance_hash = c->reset_provenance_hash;
  r.event_sample_id = c->event_sample_id;
  r.clock_domain_id = c->clock_domain_id;
  r.event_time = c->event_time;
  r.embodiment_id = c->embodiment_id;
  r.state_sample_id = c->state_sample_id;
  r.source_mode_id = c->source_mode_id;
  r.target_mode_id = c->target_mode_id;
  r.candidate_id = c->candidate_id;
  r.action_space_id = c->action_space_id;
  std::memcpy(r.channel_ids, c->channel_ids, sizeof(r.channel_ids));
  std::memcpy(r.guard_position_radius, c->guard_position_radius,
              sizeof(r.guard_position_radius));
  std::memcpy(r.guard_rate_radius, c->guard_rate_radius,
              sizeof(r.guard_rate_radius));
  std::memcpy(r.guard_force_radius, c->guard_force_radius,
              sizeof(r.guard_force_radius));
  std::memcpy(r.reset_lower, c->reset_lower, sizeof(r.reset_lower));
  std::memcpy(r.reset_upper, c->reset_upper, sizeof(r.reset_upper));
  std::memcpy(r.position_reset_residual, c->position_reset_residual,
              sizeof(r.position_reset_residual));
  std::memcpy(r.rate_reset_residual, c->rate_reset_residual,
              sizeof(r.rate_reset_residual));
  std::memcpy(r.force_reset_residual, c->force_reset_residual,
              sizeof(r.force_reset_residual));
  std::memcpy(r.reset_position_radius, c->reset_position_radius,
              sizeof(r.reset_position_radius));
  std::memcpy(r.reset_rate_radius, c->reset_rate_radius,
              sizeof(r.reset_rate_radius));
  std::memcpy(r.reset_force_radius, c->reset_force_radius,
              sizeof(r.reset_force_radius));
  r.source = *src;
  r.target = *dst;
  *out = r;
  return 0;
}
