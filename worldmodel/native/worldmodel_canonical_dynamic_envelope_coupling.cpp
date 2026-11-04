#include "worldmodel_canonical_dynamic_envelope_coupling.h"
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>
#include <limits>
namespace {
constexpr uint32_t INVALID = 1, CAPACITY = 2;
thread_local unsigned char
    scratch[WM_MAX_CANONICAL_DYNAMIC_ENVELOPE_COUPLING_BYTES];
thread_local wm_canonical_dynamic_envelope_coupling_certificate decoded;
thread_local wm_dynamic_envelope_coupling_certificate resolved;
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
double down(double x) {
  return std::nextafter(x, -std::numeric_limits<double>::infinity());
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
size_t size(uint32_t d) { return 128 + (size_t)d * 104 + (size_t)d * d * 16; }
bool state(uint32_t s, uint32_t valid, uint32_t abst, uint32_t d,
           uint64_t candidate, bool feasible, bool childvalid) {
  if (s == WM_DYNAMIC_ENVELOPE_VALID)
    return valid == 1 && !abst && d && candidate && feasible && childvalid;
  if (s == WM_DYNAMIC_ENVELOPE_ABSTAINED) {
    if (valid || abst != 1 || candidate)
      return false;
    return childvalid ? d && !feasible : d == 0;
  }
  return false;
}
bool evidence(const wm_canonical_dynamic_envelope_coupling_certificate &c,
              const wm_temporal_channel_envelope_certificate *child,
              bool inactive, bool &feasible) {
  feasible = true;
  uint32_t d = c.dimension;
  for (uint32_t a = 0; a < d; ++a) {
    if (!c.channel_ids[a])
      return false;
    for (uint32_t q = 0; q < a; ++q)
      if (c.channel_ids[q] == c.channel_ids[a])
        return false;
    const double vals[] = {
        c.bias_lower[a],        c.bias_upper[a],        c.gravity_lower[a],
        c.gravity_upper[a],     c.contact_lower[a],     c.contact_upper[a],
        c.disturbance_lower[a], c.disturbance_upper[a], c.force_lower[a],
        c.force_upper[a],       c.force_limit_lower[a], c.force_limit_upper[a]};
    for (double v : vals)
      if (!std::isfinite(v))
        return false;
    if (c.bias_lower[a] > c.bias_upper[a] ||
        c.gravity_lower[a] > c.gravity_upper[a] ||
        c.contact_lower[a] > c.contact_upper[a] ||
        c.disturbance_lower[a] > c.disturbance_upper[a] ||
        c.force_lower[a] > c.force_upper[a] ||
        c.force_limit_lower[a] > c.force_limit_upper[a])
      return false;
    double off = 0, radius = 0;
    for (uint32_t b = 0; b < d; ++b) {
      double lo = c.mass_lower[a][b], hi = c.mass_upper[a][b];
      if (!std::isfinite(lo) || !std::isfinite(hi) || lo > hi ||
          bits(lo) != bits(c.mass_lower[b][a]) ||
          bits(hi) != bits(c.mass_upper[b][a]))
        return false;
      if (a != b)
        off = up(off + mag(lo, hi));
      if (child) {
        double term = mag(lo, hi) * child->required_acceleration_upper[b];
        if (!std::isfinite(term))
          return false;
        radius = up(radius + term);
      }
    }
    if (!(c.mass_lower[a][a] > off))
      return false;
    if (child) {
      double lo = down(-radius + c.bias_lower[a] + c.gravity_lower[a] +
                       c.contact_lower[a] + c.disturbance_lower[a]);
      double hi = up(radius + c.bias_upper[a] + c.gravity_upper[a] +
                     c.contact_upper[a] + c.disturbance_upper[a]);
      if (!std::isfinite(lo) || !std::isfinite(hi) ||
          bits(lo) != bits(c.force_lower[a]) ||
          bits(hi) != bits(c.force_upper[a]) ||
          c.channel_ids[a] != child->channel_ids[a])
        return false;
    }
    if (c.force_lower[a] < c.force_limit_lower[a] ||
        c.force_upper[a] > c.force_limit_upper[a])
      feasible = false;
  }
  if (inactive) {
    for (uint32_t a = d; a < 32; ++a) {
      if (c.channel_ids[a] || bits(c.bias_lower[a]) || bits(c.bias_upper[a]) ||
          bits(c.gravity_lower[a]) || bits(c.gravity_upper[a]) ||
          bits(c.contact_lower[a]) || bits(c.contact_upper[a]) ||
          bits(c.disturbance_lower[a]) || bits(c.disturbance_upper[a]) ||
          bits(c.force_lower[a]) || bits(c.force_upper[a]) ||
          bits(c.force_limit_lower[a]) || bits(c.force_limit_upper[a]))
        return false;
    }
    for (uint32_t a = 0; a < 32; ++a)
      for (uint32_t b = 0; b < 32; ++b)
        if ((a >= d || b >= d) &&
            (bits(c.mass_lower[a][b]) || bits(c.mass_upper[a][b])))
          return false;
  }
  return true;
}
void from_native(const wm_dynamic_envelope_coupling_certificate &n,
                 wm_canonical_dynamic_envelope_coupling_certificate &c) {
  c.dimension = n.dimension;
  std::memcpy(c.channel_ids, n.channel_ids, sizeof(c.channel_ids));
  std::memcpy(c.mass_lower, n.mass_lower, sizeof(c.mass_lower));
  std::memcpy(c.mass_upper, n.mass_upper, sizeof(c.mass_upper));
  std::memcpy(c.bias_lower, n.bias_lower, sizeof(c.bias_lower));
  std::memcpy(c.bias_upper, n.bias_upper, sizeof(c.bias_upper));
  std::memcpy(c.gravity_lower, n.gravity_lower, sizeof(c.gravity_lower));
  std::memcpy(c.gravity_upper, n.gravity_upper, sizeof(c.gravity_upper));
  std::memcpy(c.contact_lower, n.contact_lower, sizeof(c.contact_lower));
  std::memcpy(c.contact_upper, n.contact_upper, sizeof(c.contact_upper));
  std::memcpy(c.disturbance_lower, n.disturbance_lower,
              sizeof(c.disturbance_lower));
  std::memcpy(c.disturbance_upper, n.disturbance_upper,
              sizeof(c.disturbance_upper));
  std::memcpy(c.force_lower, n.force_lower, sizeof(c.force_lower));
  std::memcpy(c.force_upper, n.force_upper, sizeof(c.force_upper));
  std::memcpy(c.force_limit_lower, n.force_limit_lower,
              sizeof(c.force_limit_lower));
  std::memcpy(c.force_limit_upper, n.force_limit_upper,
              sizeof(c.force_limit_upper));
}
bool native(const wm_dynamic_envelope_coupling_certificate &n,
            uint64_t &digest) {
  wm_canonical_dynamic_envelope_coupling_certificate c{};
  from_native(n, c);
  bool feasible = false;
  if (n.struct_size != sizeof(n) || n.abi_version != 59 || n.accepted != 1 ||
      n.force_unit != 1 || !n.dynamics_evidence_hash || !n.dynamics_model_id ||
      !n.parameter_set_id || !n.dynamics_provenance_hash || !n.embodiment_id ||
      !n.state_sample_id || !n.action_space_id || n.dimension > 32 ||
      wm_digest_canonical_temporal_channel_envelope(&n.temporal, &digest) ||
      !evidence(c, &n.temporal, true, feasible))
    return false;
  if (n.accepted != n.temporal.accepted ||
      n.dimension != n.temporal.dimension ||
      n.state_sample_id != n.temporal.state_sample_id ||
      n.action_space_id != n.temporal.action_space_id)
    return false;
  return state(n.status, n.valid, n.abstained, n.dimension, n.candidate_id,
               feasible, n.temporal.valid != 0) &&
         (!n.valid || n.candidate_id == n.temporal.candidate_id);
}
bool portable(const wm_canonical_dynamic_envelope_coupling_certificate &c) {
  bool feasible = false;
  if (c.struct_size != sizeof(c) || c.abi_version != 79 || c.accepted != 1 ||
      c.force_unit != 1 || c.reserved0 || c.child_kind != 9 ||
      c.child_logical_abi != 58 || c.child_canonical_abi != 78 ||
      !c.child_digest || !c.dynamics_evidence_hash || !c.dynamics_model_id ||
      !c.parameter_set_id || !c.dynamics_provenance_hash || !c.embodiment_id ||
      !c.state_sample_id || !c.action_space_id || c.dimension > 32 ||
      !evidence(c, nullptr, true, feasible))
    return false;
  return c.status == WM_DYNAMIC_ENVELOPE_VALID
             ? c.valid == 1 && !c.abstained && c.dimension && c.candidate_id
             : c.status == WM_DYNAMIC_ENVELOPE_ABSTAINED && !c.valid &&
                   c.abstained == 1 && !c.candidate_id;
}
void encode(const wm_dynamic_envelope_coupling_certificate &c, uint64_t child,
            unsigned char *out) {
  auto *p = out;
  *p++ = 'W';
  *p++ = 'M';
  *p++ = 'D';
  *p++ = 'C';
  u32(p, 1);
  u32(p, WM_CANONICAL_BYTE_ORDER_MARKER);
  u32(p, (uint32_t)size(c.dimension));
  u32(p, c.accepted);
  u32(p, c.status);
  u32(p, c.valid);
  u32(p, c.abstained);
  u32(p, c.dimension);
  u32(p, c.force_unit);
  u64(p, c.dynamics_evidence_hash);
  u64(p, c.dynamics_model_id);
  u64(p, c.parameter_set_id);
  u64(p, c.dynamics_provenance_hash);
  u64(p, c.embodiment_id);
  u64(p, c.state_sample_id);
  u64(p, c.candidate_id);
  u64(p, c.action_space_id);
  u32(p, 9);
  u32(p, 58);
  u32(p, 78);
  u32(p, 0);
  u64(p, child);
  for (uint32_t a = 0; a < c.dimension; ++a) {
    u64(p, c.channel_ids[a]);
    const double *x[] = {&c.bias_lower[a],        &c.bias_upper[a],
                         &c.gravity_lower[a],     &c.gravity_upper[a],
                         &c.contact_lower[a],     &c.contact_upper[a],
                         &c.disturbance_lower[a], &c.disturbance_upper[a],
                         &c.force_lower[a],       &c.force_upper[a],
                         &c.force_limit_lower[a], &c.force_limit_upper[a]};
    for (auto q : x)
      u64(p, bits(*q));
  }
  for (uint32_t a = 0; a < c.dimension; ++a)
    for (uint32_t b = 0; b < c.dimension; ++b) {
      u64(p, bits(c.mass_lower[a][b]));
      u64(p, bits(c.mass_upper[a][b]));
    }
}
} // namespace
extern "C" uint32_t wm_canonical_dynamic_envelope_coupling_size(
    const wm_dynamic_envelope_coupling_certificate *c, size_t *out) {
  uint64_t d = 0;
  if (!c || !out || !native(*c, d))
    return INVALID;
  *out = size(c->dimension);
  return 0;
}
extern "C" uint32_t wm_encode_canonical_dynamic_envelope_coupling(
    const wm_dynamic_envelope_coupling_certificate *c, unsigned char *out,
    size_t cap, size_t *written) {
  uint64_t child = 0;
  if (!c || !out || !written || !native(*c, child))
    return INVALID;
  size_t n = size(c->dimension);
  if (cap < n)
    return CAPACITY;
  encode(*c, child, scratch);
  std::memcpy(out, scratch, n);
  *written = n;
  return 0;
}
extern "C" uint32_t wm_decode_canonical_dynamic_envelope_coupling(
    const unsigned char *in, size_t n,
    wm_canonical_dynamic_envelope_coupling_certificate *out) {
  if (!in || !out || n < 128 || n > 19840)
    return INVALID;
  const auto *p = in, *e = in + n;
  if (*p++ != 'W' || *p++ != 'M' || *p++ != 'D' || *p++ != 'C')
    return INVALID;
  uint32_t schema = 0, order = 0, length = 0;
  if (!r32(p, e, schema) || !r32(p, e, order) || !r32(p, e, length) ||
      schema != 1 || order != WM_CANONICAL_BYTE_ORDER_MARKER || length != n)
    return INVALID;
  auto &c = decoded;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 79;
  if (!r32(p, e, c.accepted) || !r32(p, e, c.status) || !r32(p, e, c.valid) ||
      !r32(p, e, c.abstained) || !r32(p, e, c.dimension) ||
      !r32(p, e, c.force_unit) || !r64(p, e, c.dynamics_evidence_hash) ||
      !r64(p, e, c.dynamics_model_id) || !r64(p, e, c.parameter_set_id) ||
      !r64(p, e, c.dynamics_provenance_hash) || !r64(p, e, c.embodiment_id) ||
      !r64(p, e, c.state_sample_id) || !r64(p, e, c.candidate_id) ||
      !r64(p, e, c.action_space_id) || !r32(p, e, c.child_kind) ||
      !r32(p, e, c.child_logical_abi) || !r32(p, e, c.child_canonical_abi) ||
      !r32(p, e, c.reserved0) || !r64(p, e, c.child_digest) ||
      n != size(c.dimension))
    return INVALID;
  for (uint32_t a = 0; a < c.dimension; ++a) {
    uint64_t x[12]{};
    if (!r64(p, e, c.channel_ids[a]))
      return INVALID;
    for (auto &v : x)
      if (!r64(p, e, v))
        return INVALID;
    c.bias_lower[a] = dbl(x[0]);
    c.bias_upper[a] = dbl(x[1]);
    c.gravity_lower[a] = dbl(x[2]);
    c.gravity_upper[a] = dbl(x[3]);
    c.contact_lower[a] = dbl(x[4]);
    c.contact_upper[a] = dbl(x[5]);
    c.disturbance_lower[a] = dbl(x[6]);
    c.disturbance_upper[a] = dbl(x[7]);
    c.force_lower[a] = dbl(x[8]);
    c.force_upper[a] = dbl(x[9]);
    c.force_limit_lower[a] = dbl(x[10]);
    c.force_limit_upper[a] = dbl(x[11]);
  }
  for (uint32_t a = 0; a < c.dimension; ++a)
    for (uint32_t b = 0; b < c.dimension; ++b) {
      uint64_t lo = 0, hi = 0;
      if (!r64(p, e, lo) || !r64(p, e, hi))
        return INVALID;
      c.mass_lower[a][b] = dbl(lo);
      c.mass_upper[a][b] = dbl(hi);
    }
  if (p != e || !portable(c))
    return INVALID;
  *out = c;
  return 0;
}
extern "C" uint32_t wm_digest_canonical_dynamic_envelope_coupling(
    const wm_dynamic_envelope_coupling_certificate *c, uint64_t *out) {
  uint64_t child = 0;
  if (!c || !out || !native(*c, child))
    return INVALID;
  size_t n = size(c->dimension);
  encode(*c, child, scratch);
  *out = wm_certificate_content_id(scratch, n);
  return 0;
}
extern "C" uint32_t wm_resolve_canonical_dynamic_envelope_coupling(
    const wm_canonical_dynamic_envelope_coupling_certificate *c,
    const wm_temporal_channel_envelope_certificate *child,
    wm_dynamic_envelope_coupling_certificate *out) {
  if (!c || !child || !out || !portable(*c))
    return INVALID;
  uint64_t digest = 0;
  if (wm_digest_canonical_temporal_channel_envelope(child, &digest) ||
      digest != c->child_digest || c->accepted != child->accepted ||
      c->dimension != child->dimension ||
      c->state_sample_id != child->state_sample_id ||
      c->action_space_id != child->action_space_id)
    return INVALID;
  bool feasible = false;
  if (!evidence(*c, child, true, feasible) ||
      !state(c->status, c->valid, c->abstained, c->dimension, c->candidate_id,
             feasible, child->valid != 0) ||
      (c->valid && c->candidate_id != child->candidate_id))
    return INVALID;
  auto &r = resolved;
  std::memset(&r, 0, sizeof(r));
  r.struct_size = sizeof(r);
  r.abi_version = 59;
  r.accepted = c->accepted;
  r.status = c->status;
  r.valid = c->valid;
  r.abstained = c->abstained;
  r.dimension = c->dimension;
  r.force_unit = c->force_unit;
  r.dynamics_evidence_hash = c->dynamics_evidence_hash;
  r.dynamics_model_id = c->dynamics_model_id;
  r.parameter_set_id = c->parameter_set_id;
  r.dynamics_provenance_hash = c->dynamics_provenance_hash;
  r.embodiment_id = c->embodiment_id;
  r.state_sample_id = c->state_sample_id;
  r.candidate_id = c->candidate_id;
  r.action_space_id = c->action_space_id;
  std::memcpy(r.channel_ids, c->channel_ids, sizeof(r.channel_ids));
  std::memcpy(r.mass_lower, c->mass_lower, sizeof(r.mass_lower));
  std::memcpy(r.mass_upper, c->mass_upper, sizeof(r.mass_upper));
  std::memcpy(r.bias_lower, c->bias_lower, sizeof(r.bias_lower));
  std::memcpy(r.bias_upper, c->bias_upper, sizeof(r.bias_upper));
  std::memcpy(r.gravity_lower, c->gravity_lower, sizeof(r.gravity_lower));
  std::memcpy(r.gravity_upper, c->gravity_upper, sizeof(r.gravity_upper));
  std::memcpy(r.contact_lower, c->contact_lower, sizeof(r.contact_lower));
  std::memcpy(r.contact_upper, c->contact_upper, sizeof(r.contact_upper));
  std::memcpy(r.disturbance_lower, c->disturbance_lower,
              sizeof(r.disturbance_lower));
  std::memcpy(r.disturbance_upper, c->disturbance_upper,
              sizeof(r.disturbance_upper));
  std::memcpy(r.force_lower, c->force_lower, sizeof(r.force_lower));
  std::memcpy(r.force_upper, c->force_upper, sizeof(r.force_upper));
  std::memcpy(r.force_limit_lower, c->force_limit_lower,
              sizeof(r.force_limit_lower));
  std::memcpy(r.force_limit_upper, c->force_limit_upper,
              sizeof(r.force_limit_upper));
  r.temporal = *child;
  *out = r;
  return 0;
}
