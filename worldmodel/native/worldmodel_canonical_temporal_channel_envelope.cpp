#include "worldmodel_canonical_temporal_channel_envelope.h"
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>
#include <limits>
namespace {
constexpr uint32_t INVALID = 1, CAPACITY = 2;
thread_local unsigned char
    scratch[WM_MAX_CANONICAL_TEMPORAL_CHANNEL_ENVELOPE_BYTES];
thread_local wm_canonical_temporal_channel_envelope_certificate decoded;
thread_local wm_temporal_channel_envelope_certificate resolved;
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
double absmax(double a, double b) {
  return std::max(std::fabs(a), std::fabs(b));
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
size_t size(uint32_t d) { return 128 + (size_t)d * 104; }
bool axis(double xl, double xu, double vl, double vu, double tl, double tu,
          double yl, double yu, double rv, double ra, double vlim, double alim,
          double duration, bool &feasible) {
  if (!std::isfinite(xl) || !std::isfinite(xu) || !std::isfinite(vl) ||
      !std::isfinite(vu) || !std::isfinite(tl) || !std::isfinite(tu) ||
      !std::isfinite(yl) || !std::isfinite(yu) || !std::isfinite(rv) ||
      !std::isfinite(ra) || !std::isfinite(vlim) || !std::isfinite(alim) ||
      xl > xu || vl > vu || tl > tu || yl > yu || rv < 0 || ra < 0 ||
      vlim < 0 || alim < 0)
    return false;
  double dlo = yl - xu, dhi = yu - xl;
  if (!std::isfinite(dlo) || !std::isfinite(dhi))
    return false;
  double ql = dlo / duration, qh = dhi / duration;
  if (!std::isfinite(ql) || !std::isfinite(qh))
    return false;
  double wantv = up(absmax(ql, qh));
  double di = std::max(absmax(ql - vu, qh - vl), absmax(ql - vl, qh - vu));
  double dt = std::max(absmax(ql - tu, qh - tl), absmax(ql - tl, qh - tu));
  double wanta = up(std::max(di, dt) / duration);
  if (!std::isfinite(wanta) || bits(rv) != bits(wantv) ||
      bits(ra) != bits(wanta))
    return false;
  if (ql < tl || qh > tu || rv > vlim || ra > alim)
    feasible = false;
  return true;
}
bool arrays(uint32_t d,
            const wm_canonical_temporal_channel_envelope_certificate &c,
            bool inactive, bool &feasible) {
  feasible = true;
  for (uint32_t k = 0; k < d; ++k) {
    if (!c.channel_ids[k] ||
        !axis(c.initial_lower[k], c.initial_upper[k], c.initial_rate_lower[k],
              c.initial_rate_upper[k], c.terminal_rate_lower[k],
              c.terminal_rate_upper[k], c.target_lower[k], c.target_upper[k],
              c.required_rate_upper[k], c.required_acceleration_upper[k],
              c.rate_limits[k], c.acceleration_limits[k], c.duration, feasible))
      return false;
    for (uint32_t j = 0; j < k; ++j)
      if (c.channel_ids[j] == c.channel_ids[k])
        return false;
  }
  if (inactive)
    for (uint32_t k = d; k < 32; ++k)
      if (c.channel_ids[k] || bits(c.initial_lower[k]) ||
          bits(c.initial_upper[k]) || bits(c.initial_rate_lower[k]) ||
          bits(c.initial_rate_upper[k]) || bits(c.terminal_rate_lower[k]) ||
          bits(c.terminal_rate_upper[k]) || bits(c.target_lower[k]) ||
          bits(c.target_upper[k]) || bits(c.required_rate_upper[k]) ||
          bits(c.required_acceleration_upper[k]) || bits(c.rate_limits[k]) ||
          bits(c.acceleration_limits[k]))
        return false;
  return true;
}
bool state(uint32_t s, uint32_t valid, uint32_t abst, uint32_t d,
           uint64_t candidate, bool feasible, bool childvalid) {
  if (s == WM_TEMPORAL_ENVELOPE_VALID)
    return valid == 1 && !abst && d && candidate && feasible && childvalid;
  if (s == WM_TEMPORAL_ENVELOPE_ABSTAINED) {
    if (valid || abst != 1 || candidate)
      return false;
    return childvalid ? d && !feasible : d == 0;
  }
  return false;
}
void copyin(const wm_temporal_channel_envelope_certificate &n,
            wm_canonical_temporal_channel_envelope_certificate &c) {
  c.duration = n.duration;
  std::memcpy(c.channel_ids, n.channel_ids, sizeof(c.channel_ids));
  std::memcpy(c.initial_lower, n.initial_lower, sizeof(c.initial_lower));
  std::memcpy(c.initial_upper, n.initial_upper, sizeof(c.initial_upper));
  std::memcpy(c.initial_rate_lower, n.initial_rate_lower,
              sizeof(c.initial_rate_lower));
  std::memcpy(c.initial_rate_upper, n.initial_rate_upper,
              sizeof(c.initial_rate_upper));
  std::memcpy(c.terminal_rate_lower, n.terminal_rate_lower,
              sizeof(c.terminal_rate_lower));
  std::memcpy(c.terminal_rate_upper, n.terminal_rate_upper,
              sizeof(c.terminal_rate_upper));
  std::memcpy(c.target_lower, n.target_lower, sizeof(c.target_lower));
  std::memcpy(c.target_upper, n.target_upper, sizeof(c.target_upper));
  std::memcpy(c.required_rate_upper, n.required_rate_upper,
              sizeof(c.required_rate_upper));
  std::memcpy(c.required_acceleration_upper, n.required_acceleration_upper,
              sizeof(c.required_acceleration_upper));
  std::memcpy(c.rate_limits, n.rate_limits, sizeof(c.rate_limits));
  std::memcpy(c.acceleration_limits, n.acceleration_limits,
              sizeof(c.acceleration_limits));
}
bool native(const wm_temporal_channel_envelope_certificate &n,
            uint64_t &digest) {
  wm_canonical_temporal_channel_envelope_certificate c{};
  copyin(n, c);
  bool feasible = false;
  if (n.struct_size != sizeof(n) || n.abi_version != 58 || n.accepted != 1 ||
      n.duration_unit != WM_DURATION_UNIT_SECOND ||
      !std::isfinite(n.duration) || n.duration <= 0 ||
      !n.envelope_evidence_hash || !n.envelope_id ||
      !n.envelope_provenance_hash || !n.clock_domain_id || !n.state_sample_id ||
      !n.action_space_id || n.dimension > 32 ||
      !arrays(n.dimension, c, true, feasible) ||
      wm_digest_canonical_calibrated_axis_transform(&n.calibration, &digest))
    return false;
  if (n.accepted != n.calibration.accepted ||
      n.dimension != n.calibration.dimension ||
      n.action_space_id != n.calibration.action_space_id)
    return false;
  for (uint32_t k = 0; k < n.dimension; ++k)
    if (n.channel_ids[k] != n.calibration.channel_ids[k] ||
        bits(n.target_lower[k]) != bits(n.calibration.calibrated_lower[k]) ||
        bits(n.target_upper[k]) != bits(n.calibration.calibrated_upper[k]))
      return false;
  return state(n.status, n.valid, n.abstained, n.dimension, n.candidate_id,
               feasible, n.calibration.valid != 0) &&
         (!n.valid || n.candidate_id == n.calibration.candidate_id);
}
bool portable(const wm_canonical_temporal_channel_envelope_certificate &c) {
  bool feasible = false;
  if (c.struct_size != sizeof(c) || c.abi_version != 78 || c.accepted != 1 ||
      c.duration_unit != 1 || !std::isfinite(c.duration) || c.duration <= 0 ||
      c.reserved0 || c.child_kind != 8 || c.child_logical_abi != 57 ||
      c.child_canonical_abi != 77 || !c.child_digest ||
      !c.envelope_evidence_hash || !c.envelope_id ||
      !c.envelope_provenance_hash || !c.clock_domain_id || !c.state_sample_id ||
      !c.action_space_id || c.dimension > 32 ||
      !arrays(c.dimension, c, true, feasible))
    return false;
  return c.status == WM_TEMPORAL_ENVELOPE_VALID
             ? c.valid == 1 && !c.abstained && c.dimension && c.candidate_id &&
                   feasible
             : c.status == WM_TEMPORAL_ENVELOPE_ABSTAINED && !c.valid &&
                   c.abstained == 1 && !c.candidate_id;
}
void encode(const wm_temporal_channel_envelope_certificate &c, uint64_t child,
            unsigned char *out) {
  auto *p = out;
  *p++ = 'W';
  *p++ = 'M';
  *p++ = 'T';
  *p++ = 'E';
  u32(p, 1);
  u32(p, WM_CANONICAL_BYTE_ORDER_MARKER);
  u32(p, (uint32_t)size(c.dimension));
  u32(p, c.accepted);
  u32(p, c.status);
  u32(p, c.valid);
  u32(p, c.abstained);
  u32(p, c.dimension);
  u32(p, c.duration_unit);
  u64(p, c.envelope_evidence_hash);
  u64(p, c.envelope_id);
  u64(p, c.envelope_provenance_hash);
  u64(p, c.clock_domain_id);
  u64(p, c.state_sample_id);
  u64(p, c.candidate_id);
  u64(p, c.action_space_id);
  u64(p, bits(c.duration));
  u32(p, 8);
  u32(p, 57);
  u32(p, 77);
  u32(p, 0);
  u64(p, child);
  for (uint32_t k = 0; k < c.dimension; ++k) {
    u64(p, c.channel_ids[k]);
    const double *x[] = {
        &c.initial_lower[k],       &c.initial_upper[k],
        &c.initial_rate_lower[k],  &c.initial_rate_upper[k],
        &c.terminal_rate_lower[k], &c.terminal_rate_upper[k],
        &c.target_lower[k],        &c.target_upper[k],
        &c.required_rate_upper[k], &c.required_acceleration_upper[k],
        &c.rate_limits[k],         &c.acceleration_limits[k]};
    for (auto q : x)
      u64(p, bits(*q));
  }
}
} // namespace
extern "C" uint32_t wm_canonical_temporal_channel_envelope_size(
    const wm_temporal_channel_envelope_certificate *c, size_t *out) {
  uint64_t d = 0;
  if (!c || !out || !native(*c, d))
    return INVALID;
  *out = size(c->dimension);
  return 0;
}
extern "C" uint32_t wm_encode_canonical_temporal_channel_envelope(
    const wm_temporal_channel_envelope_certificate *c, unsigned char *out,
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
extern "C" uint32_t wm_decode_canonical_temporal_channel_envelope(
    const unsigned char *in, size_t n,
    wm_canonical_temporal_channel_envelope_certificate *out) {
  if (!in || !out || n < 128 || n > 3456)
    return INVALID;
  const auto *p = in, *e = in + n;
  if (*p++ != 'W' || *p++ != 'M' || *p++ != 'T' || *p++ != 'E')
    return INVALID;
  uint32_t schema = 0, order = 0, length = 0;
  if (!r32(p, e, schema) || !r32(p, e, order) || !r32(p, e, length) ||
      schema != 1 || order != WM_CANONICAL_BYTE_ORDER_MARKER || length != n)
    return INVALID;
  auto &c = decoded;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 78;
  uint64_t duration = 0;
  if (!r32(p, e, c.accepted) || !r32(p, e, c.status) || !r32(p, e, c.valid) ||
      !r32(p, e, c.abstained) || !r32(p, e, c.dimension) ||
      !r32(p, e, c.duration_unit) || !r64(p, e, c.envelope_evidence_hash) ||
      !r64(p, e, c.envelope_id) || !r64(p, e, c.envelope_provenance_hash) ||
      !r64(p, e, c.clock_domain_id) || !r64(p, e, c.state_sample_id) ||
      !r64(p, e, c.candidate_id) || !r64(p, e, c.action_space_id) ||
      !r64(p, e, duration) || !r32(p, e, c.child_kind) ||
      !r32(p, e, c.child_logical_abi) || !r32(p, e, c.child_canonical_abi) ||
      !r32(p, e, c.reserved0) || !r64(p, e, c.child_digest) ||
      n != size(c.dimension))
    return INVALID;
  c.duration = dbl(duration);
  for (uint32_t k = 0; k < c.dimension; ++k) {
    uint64_t x[12]{};
    if (!r64(p, e, c.channel_ids[k]))
      return INVALID;
    for (auto &v : x)
      if (!r64(p, e, v))
        return INVALID;
    c.initial_lower[k] = dbl(x[0]);
    c.initial_upper[k] = dbl(x[1]);
    c.initial_rate_lower[k] = dbl(x[2]);
    c.initial_rate_upper[k] = dbl(x[3]);
    c.terminal_rate_lower[k] = dbl(x[4]);
    c.terminal_rate_upper[k] = dbl(x[5]);
    c.target_lower[k] = dbl(x[6]);
    c.target_upper[k] = dbl(x[7]);
    c.required_rate_upper[k] = dbl(x[8]);
    c.required_acceleration_upper[k] = dbl(x[9]);
    c.rate_limits[k] = dbl(x[10]);
    c.acceleration_limits[k] = dbl(x[11]);
  }
  if (p != e || !portable(c))
    return INVALID;
  *out = c;
  return 0;
}
extern "C" uint32_t wm_digest_canonical_temporal_channel_envelope(
    const wm_temporal_channel_envelope_certificate *c, uint64_t *out) {
  uint64_t child = 0;
  if (!c || !out || !native(*c, child))
    return INVALID;
  size_t n = size(c->dimension);
  encode(*c, child, scratch);
  *out = wm_certificate_content_id(scratch, n);
  return 0;
}
extern "C" uint32_t wm_resolve_canonical_temporal_channel_envelope(
    const wm_canonical_temporal_channel_envelope_certificate *c,
    const wm_calibrated_axis_transform_certificate *child,
    wm_temporal_channel_envelope_certificate *out) {
  if (!c || !child || !out || !portable(*c))
    return INVALID;
  uint64_t digest = 0;
  if (wm_digest_canonical_calibrated_axis_transform(child, &digest) ||
      digest != c->child_digest || c->accepted != child->accepted ||
      c->dimension != child->dimension ||
      c->action_space_id != child->action_space_id)
    return INVALID;
  for (uint32_t k = 0; k < c->dimension; ++k)
    if (c->channel_ids[k] != child->channel_ids[k] ||
        bits(c->target_lower[k]) != bits(child->calibrated_lower[k]) ||
        bits(c->target_upper[k]) != bits(child->calibrated_upper[k]))
      return INVALID;
  bool feasible = false;
  if (!arrays(c->dimension, *c, true, feasible) ||
      !state(c->status, c->valid, c->abstained, c->dimension, c->candidate_id,
             feasible, child->valid != 0) ||
      (c->valid && c->candidate_id != child->candidate_id))
    return INVALID;
  auto &r = resolved;
  std::memset(&r, 0, sizeof(r));
  r.struct_size = sizeof(r);
  r.abi_version = 58;
  r.accepted = c->accepted;
  r.status = c->status;
  r.valid = c->valid;
  r.abstained = c->abstained;
  r.dimension = c->dimension;
  r.duration_unit = c->duration_unit;
  r.envelope_evidence_hash = c->envelope_evidence_hash;
  r.envelope_id = c->envelope_id;
  r.envelope_provenance_hash = c->envelope_provenance_hash;
  r.clock_domain_id = c->clock_domain_id;
  r.state_sample_id = c->state_sample_id;
  r.candidate_id = c->candidate_id;
  r.action_space_id = c->action_space_id;
  r.duration = c->duration;
  r.channel_ids[0] = 0;
  std::memcpy(r.channel_ids, c->channel_ids, sizeof(r.channel_ids));
  std::memcpy(r.initial_lower, c->initial_lower, sizeof(r.initial_lower));
  std::memcpy(r.initial_upper, c->initial_upper, sizeof(r.initial_upper));
  std::memcpy(r.initial_rate_lower, c->initial_rate_lower,
              sizeof(r.initial_rate_lower));
  std::memcpy(r.initial_rate_upper, c->initial_rate_upper,
              sizeof(r.initial_rate_upper));
  std::memcpy(r.terminal_rate_lower, c->terminal_rate_lower,
              sizeof(r.terminal_rate_lower));
  std::memcpy(r.terminal_rate_upper, c->terminal_rate_upper,
              sizeof(r.terminal_rate_upper));
  std::memcpy(r.target_lower, c->target_lower, sizeof(r.target_lower));
  std::memcpy(r.target_upper, c->target_upper, sizeof(r.target_upper));
  std::memcpy(r.required_rate_upper, c->required_rate_upper,
              sizeof(r.required_rate_upper));
  std::memcpy(r.required_acceleration_upper, c->required_acceleration_upper,
              sizeof(r.required_acceleration_upper));
  std::memcpy(r.rate_limits, c->rate_limits, sizeof(r.rate_limits));
  std::memcpy(r.acceleration_limits, c->acceleration_limits,
              sizeof(r.acceleration_limits));
  r.calibration = *child;
  *out = r;
  return 0;
}
