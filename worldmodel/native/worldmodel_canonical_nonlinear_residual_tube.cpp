#include "worldmodel_canonical_nonlinear_residual_tube.h"
#include <algorithm>
#include <cmath>
#include <cstring>
#include <limits>
namespace {
constexpr uint32_t INVALID = 1, CAPACITY = 2;
thread_local unsigned char
    scratch[WM_MAX_CANONICAL_NONLINEAR_RESIDUAL_TUBE_BYTES];
thread_local wm_canonical_nonlinear_residual_tube_certificate decoded;
thread_local wm_nonlinear_residual_tube_certificate resolved;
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
size_t size(uint32_t d) { return 160 + (size_t)d * 200; }
double source(const wm_canonical_nonlinear_residual_tube_certificate &c,
              uint32_t a, uint32_t domain) {
  const double *arrays[3][5] = {
      {c.nonlinear_position_radius, c.linearization_position_radius,
       c.discretization_position_radius, c.saturation_position_radius,
       c.contact_position_radius},
      {c.nonlinear_rate_radius, c.linearization_rate_radius,
       c.discretization_rate_radius, c.saturation_rate_radius,
       c.contact_rate_radius},
      {c.nonlinear_force_radius, c.linearization_force_radius,
       c.discretization_force_radius, c.saturation_force_radius,
       c.contact_force_radius}};
  double x = up(arrays[domain][0][a] + arrays[domain][1][a]);
  for (uint32_t k = 2; k < 5; ++k)
    x = up(x + arrays[domain][k][a]);
  return x;
}
void copy(const wm_nonlinear_residual_tube_certificate &n,
          wm_canonical_nonlinear_residual_tube_certificate &c) {
  c.dimension = n.dimension;
  for (uint32_t a = 0; a < 32; ++a) {
    c.channel_ids[a] = n.channel_ids[a];
    c.presence_masks[a] = n.presence_masks[a];
    c.residual_reserved[a] = n.residual_reserved[a];
    c.residual_contact_mode_ids[a] = n.residual_contact_mode_ids[a];
    double *dst[22] = {c.nonlinear_position_radius,
                       c.linearization_position_radius,
                       c.discretization_position_radius,
                       c.saturation_position_radius,
                       c.contact_position_radius,
                       c.nonlinear_rate_radius,
                       c.linearization_rate_radius,
                       c.discretization_rate_radius,
                       c.saturation_rate_radius,
                       c.contact_rate_radius,
                       c.nonlinear_force_radius,
                       c.linearization_force_radius,
                       c.discretization_force_radius,
                       c.saturation_force_radius,
                       c.contact_force_radius,
                       c.maximum_position_radius,
                       c.maximum_rate_radius,
                       c.maximum_force_radius,
                       c.position_domain_radius,
                       c.rate_domain_radius,
                       c.force_domain_radius,
                       c.input_domain_radius};
    const double *src[22] = {n.nonlinear_position_radius,
                             n.linearization_position_radius,
                             n.discretization_position_radius,
                             n.saturation_position_radius,
                             n.contact_position_radius,
                             n.nonlinear_rate_radius,
                             n.linearization_rate_radius,
                             n.discretization_rate_radius,
                             n.saturation_rate_radius,
                             n.contact_rate_radius,
                             n.nonlinear_force_radius,
                             n.linearization_force_radius,
                             n.discretization_force_radius,
                             n.saturation_force_radius,
                             n.contact_force_radius,
                             n.maximum_position_radius,
                             n.maximum_rate_radius,
                             n.maximum_force_radius,
                             n.position_domain_radius,
                             n.rate_domain_radius,
                             n.force_domain_radius,
                             n.input_domain_radius};
    for (uint32_t q = 0; q < 22; ++q)
      dst[q][a] = src[q][a];
  }
}
bool evidence(const wm_canonical_nonlinear_residual_tube_certificate &c,
              const wm_closed_loop_error_tube_certificate *child,
              bool &feasible) {
  if (c.dimension > 32 || !std::isfinite(c.timestep) || c.timestep <= 0 ||
      !c.horizon_steps || c.horizon_steps > 64)
    return false;
  const double *all[22] = {c.nonlinear_position_radius,
                           c.linearization_position_radius,
                           c.discretization_position_radius,
                           c.saturation_position_radius,
                           c.contact_position_radius,
                           c.nonlinear_rate_radius,
                           c.linearization_rate_radius,
                           c.discretization_rate_radius,
                           c.saturation_rate_radius,
                           c.contact_rate_radius,
                           c.nonlinear_force_radius,
                           c.linearization_force_radius,
                           c.discretization_force_radius,
                           c.saturation_force_radius,
                           c.contact_force_radius,
                           c.maximum_position_radius,
                           c.maximum_rate_radius,
                           c.maximum_force_radius,
                           c.position_domain_radius,
                           c.rate_domain_radius,
                           c.force_domain_radius,
                           c.input_domain_radius};
  for (uint32_t a = 0; a < c.dimension; ++a) {
    if (!c.channel_ids[a] || (a && c.channel_ids[a - 1] >= c.channel_ids[a]) ||
        c.presence_masks[a] != 31 || c.residual_reserved[a] ||
        c.residual_contact_mode_ids[a] != c.contact_mode_id)
      return false;
    for (auto x : all)
      if (!std::isfinite(x[a]) || x[a] < 0)
        return false;
  }
  feasible = true;
  double p[32]{}, v[32]{}, f[32]{}, mp[32]{}, mv[32]{}, mf[32]{};
  for (uint32_t a = 0; a < c.dimension; ++a) {
    if (!child)
      return true;
    if (c.channel_ids[a] != child->channel_ids[a])
      return false;
    p[a] = mp[a] = child->initial_position_radius[a];
    v[a] = mv[a] = child->initial_rate_radius[a];
    f[a] = mf[a] = child->initial_force_radius[a];
    double input =
        child->energy.actuator.dynamics.temporal.required_rate_upper[a];
    if (p[a] > c.position_domain_radius[a] || v[a] > c.rate_domain_radius[a] ||
        f[a] > c.force_domain_radius[a] || input > c.input_domain_radius[a])
      feasible = false;
  }
  for (uint32_t step = 0; step < c.horizon_steps; ++step) {
    double np[32]{}, nv[32]{}, nf[32]{};
    for (uint32_t a = 0; a < c.dimension; ++a) {
      for (uint32_t b = 0; b < c.dimension; ++b) {
        double m = mag(child->matrix_lower[a][b], child->matrix_upper[a][b]);
        np[a] = up(np[a] + m * p[b]);
        nv[a] = up(nv[a] + m * v[b]);
        nf[a] = up(nf[a] + m * f[b]);
      }
      np[a] = up(up(np[a] + child->disturbance_position_radius[a]) +
                 source(c, a, 0));
      nv[a] =
          up(up(nv[a] + child->disturbance_rate_radius[a]) + source(c, a, 1));
      nf[a] =
          up(up(nf[a] + child->disturbance_force_radius[a]) + source(c, a, 2));
      mp[a] = std::max(mp[a], np[a]);
      mv[a] = std::max(mv[a], nv[a]);
      mf[a] = std::max(mf[a], nf[a]);
      if (np[a] > c.position_domain_radius[a] ||
          nv[a] > c.rate_domain_radius[a] || nf[a] > c.force_domain_radius[a] ||
          np[a] > child->position_margin[a] || nv[a] > child->rate_margin[a] ||
          nf[a] > child->force_margin[a])
        feasible = false;
    }
    std::memcpy(p, np, sizeof(p));
    std::memcpy(v, nv, sizeof(v));
    std::memcpy(f, nf, sizeof(f));
  }
  for (uint32_t a = 0; a < c.dimension; ++a)
    if (bits(mp[a]) != bits(c.maximum_position_radius[a]) ||
        bits(mv[a]) != bits(c.maximum_rate_radius[a]) ||
        bits(mf[a]) != bits(c.maximum_force_radius[a]))
      return false;
  return true;
}
bool state(const wm_canonical_nonlinear_residual_tube_certificate &c,
           bool feasible, bool childvalid) {
  if (c.status == WM_NONLINEAR_RESIDUAL_VALID)
    return c.valid == 1 && !c.abstained && c.dimension && c.candidate_id &&
           feasible && childvalid;
  if (c.status == WM_NONLINEAR_RESIDUAL_ABSTAINED) {
    if (c.valid || c.abstained != 1 || c.candidate_id)
      return false;
    return childvalid ? c.dimension && !feasible : c.dimension == 0;
  }
  return false;
}
bool native_ok(const wm_nonlinear_residual_tube_certificate &n,
               uint64_t &digest) {
  wm_canonical_nonlinear_residual_tube_certificate c{};
  copy(n, c);
  c.horizon_steps = n.horizon_steps;
  c.timestep = n.timestep;
  c.contact_mode_id = n.contact_mode_id;
  c.status = n.status;
  c.valid = n.valid;
  c.abstained = n.abstained;
  c.candidate_id = n.candidate_id;
  bool feasible = false;
  if (n.struct_size != sizeof(n) || n.abi_version != 63 || n.accepted != 1 ||
      n.reserved0 || !n.residual_revision || !n.residual_evidence_hash ||
      !n.residual_model_id || !n.residual_provenance_hash ||
      !n.residual_sample_id || !n.embodiment_id || !n.state_sample_id ||
      !n.contact_mode_id || !n.action_space_id ||
      wm_digest_canonical_closed_loop_error_tube(&n.closed_loop, &digest) ||
      !evidence(c, &n.closed_loop, feasible) ||
      !state(c, feasible, n.closed_loop.valid != 0))
    return false;
  return n.dimension == n.closed_loop.dimension &&
         n.embodiment_id == n.closed_loop.embodiment_id &&
         n.state_sample_id == n.closed_loop.state_sample_id &&
         n.action_space_id == n.closed_loop.action_space_id &&
         bits(n.timestep) == bits(n.closed_loop.timestep) &&
         bits(n.contraction_upper) == bits(n.closed_loop.contraction_upper) &&
         (!n.valid || n.candidate_id == n.closed_loop.candidate_id);
}
bool portable(const wm_canonical_nonlinear_residual_tube_certificate &c) {
  bool feasible = false;
  if (c.struct_size != sizeof(c) || c.abi_version != 83 || c.accepted != 1 ||
      c.reserved0 || c.reserved1 || !c.residual_revision ||
      !c.residual_evidence_hash || !c.residual_model_id ||
      !c.residual_provenance_hash || !c.residual_sample_id ||
      !c.embodiment_id || !c.state_sample_id || !c.contact_mode_id ||
      !c.action_space_id || c.child_kind != 13 || c.child_logical_abi != 62 ||
      c.child_canonical_abi != 82 || !c.child_digest ||
      !evidence(c, nullptr, feasible))
    return false;
  return c.status == WM_NONLINEAR_RESIDUAL_VALID
             ? c.valid == 1 && !c.abstained && c.dimension && c.candidate_id
             : c.status == WM_NONLINEAR_RESIDUAL_ABSTAINED && !c.valid &&
                   c.abstained == 1 && !c.candidate_id;
}
void encode(const wm_nonlinear_residual_tube_certificate &n, uint64_t child,
            unsigned char *out) {
  auto *p = out;
  *p++ = 'W';
  *p++ = 'M';
  *p++ = 'N';
  *p++ = 'R';
  u32(p, 1);
  u32(p, WM_CANONICAL_BYTE_ORDER_MARKER);
  u32(p, (uint32_t)size(n.dimension));
  u32(p, n.accepted);
  u32(p, n.status);
  u32(p, n.valid);
  u32(p, n.abstained);
  u32(p, n.dimension);
  u32(p, n.residual_revision);
  u32(p, n.horizon_steps);
  u32(p, 0);
  u64(p, n.residual_evidence_hash);
  u64(p, n.residual_model_id);
  u64(p, n.residual_provenance_hash);
  u64(p, n.residual_sample_id);
  u64(p, n.embodiment_id);
  u64(p, n.state_sample_id);
  u64(p, n.contact_mode_id);
  u64(p, n.candidate_id);
  u64(p, n.action_space_id);
  u64(p, bits(n.timestep));
  u64(p, bits(n.contraction_upper));
  u32(p, 13);
  u32(p, 62);
  u32(p, 82);
  u32(p, 0);
  u64(p, child);
  const double *all[22] = {n.nonlinear_position_radius,
                           n.linearization_position_radius,
                           n.discretization_position_radius,
                           n.saturation_position_radius,
                           n.contact_position_radius,
                           n.nonlinear_rate_radius,
                           n.linearization_rate_radius,
                           n.discretization_rate_radius,
                           n.saturation_rate_radius,
                           n.contact_rate_radius,
                           n.nonlinear_force_radius,
                           n.linearization_force_radius,
                           n.discretization_force_radius,
                           n.saturation_force_radius,
                           n.contact_force_radius,
                           n.maximum_position_radius,
                           n.maximum_rate_radius,
                           n.maximum_force_radius,
                           n.position_domain_radius,
                           n.rate_domain_radius,
                           n.force_domain_radius,
                           n.input_domain_radius};
  for (uint32_t a = 0; a < n.dimension; ++a) {
    u64(p, n.channel_ids[a]);
    u32(p, n.presence_masks[a]);
    u32(p, n.residual_reserved[a]);
    u64(p, n.residual_contact_mode_ids[a]);
    for (auto x : all)
      u64(p, bits(x[a]));
  }
}
} // namespace
extern "C" uint32_t wm_canonical_nonlinear_residual_tube_size(
    const wm_nonlinear_residual_tube_certificate *c, size_t *out) {
  uint64_t d = 0;
  if (!c || !out || !native_ok(*c, d))
    return INVALID;
  *out = size(c->dimension);
  return 0;
}
extern "C" uint32_t wm_encode_canonical_nonlinear_residual_tube(
    const wm_nonlinear_residual_tube_certificate *c, unsigned char *out,
    size_t cap, size_t *written) {
  uint64_t d = 0;
  if (!c || !out || !written || !native_ok(*c, d))
    return INVALID;
  size_t n = size(c->dimension);
  if (cap < n)
    return CAPACITY;
  encode(*c, d, scratch);
  std::memcpy(out, scratch, n);
  *written = n;
  return 0;
}
extern "C" uint32_t wm_decode_canonical_nonlinear_residual_tube(
    const unsigned char *in, size_t n,
    wm_canonical_nonlinear_residual_tube_certificate *out) {
  if (!in || !out || n < 160 || n > 6560)
    return INVALID;
  const auto *p = in, *e = in + n;
  if (*p++ != 'W' || *p++ != 'M' || *p++ != 'N' || *p++ != 'R')
    return INVALID;
  uint32_t schema = 0, order = 0, length = 0;
  if (!r32(p, e, schema) || !r32(p, e, order) || !r32(p, e, length) ||
      schema != 1 || order != WM_CANONICAL_BYTE_ORDER_MARKER || length != n)
    return INVALID;
  auto &c = decoded;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 83;
  uint64_t dt = 0, rho = 0;
  if (!r32(p, e, c.accepted) || !r32(p, e, c.status) || !r32(p, e, c.valid) ||
      !r32(p, e, c.abstained) || !r32(p, e, c.dimension) ||
      !r32(p, e, c.residual_revision) || !r32(p, e, c.horizon_steps) ||
      !r32(p, e, c.reserved0) || !r64(p, e, c.residual_evidence_hash) ||
      !r64(p, e, c.residual_model_id) ||
      !r64(p, e, c.residual_provenance_hash) ||
      !r64(p, e, c.residual_sample_id) || !r64(p, e, c.embodiment_id) ||
      !r64(p, e, c.state_sample_id) || !r64(p, e, c.contact_mode_id) ||
      !r64(p, e, c.candidate_id) || !r64(p, e, c.action_space_id) ||
      !r64(p, e, dt) || !r64(p, e, rho) || !r32(p, e, c.child_kind) ||
      !r32(p, e, c.child_logical_abi) || !r32(p, e, c.child_canonical_abi) ||
      !r32(p, e, c.reserved1) || !r64(p, e, c.child_digest) ||
      n != size(c.dimension))
    return INVALID;
  c.timestep = dbl(dt);
  c.contraction_upper = dbl(rho);
  double *all[22] = {c.nonlinear_position_radius,
                     c.linearization_position_radius,
                     c.discretization_position_radius,
                     c.saturation_position_radius,
                     c.contact_position_radius,
                     c.nonlinear_rate_radius,
                     c.linearization_rate_radius,
                     c.discretization_rate_radius,
                     c.saturation_rate_radius,
                     c.contact_rate_radius,
                     c.nonlinear_force_radius,
                     c.linearization_force_radius,
                     c.discretization_force_radius,
                     c.saturation_force_radius,
                     c.contact_force_radius,
                     c.maximum_position_radius,
                     c.maximum_rate_radius,
                     c.maximum_force_radius,
                     c.position_domain_radius,
                     c.rate_domain_radius,
                     c.force_domain_radius,
                     c.input_domain_radius};
  for (uint32_t a = 0; a < c.dimension; ++a) {
    if (!r64(p, e, c.channel_ids[a]) || !r32(p, e, c.presence_masks[a]) ||
        !r32(p, e, c.residual_reserved[a]) ||
        !r64(p, e, c.residual_contact_mode_ids[a]))
      return INVALID;
    for (auto x : all) {
      uint64_t z = 0;
      if (!r64(p, e, z))
        return INVALID;
      x[a] = dbl(z);
    }
  }
  if (p != e || !portable(c))
    return INVALID;
  *out = c;
  return 0;
}
extern "C" uint32_t wm_digest_canonical_nonlinear_residual_tube(
    const wm_nonlinear_residual_tube_certificate *c, uint64_t *out) {
  uint64_t d = 0;
  if (!c || !out || !native_ok(*c, d))
    return INVALID;
  size_t n = size(c->dimension);
  encode(*c, d, scratch);
  *out = wm_certificate_content_id(scratch, n);
  return 0;
}
extern "C" uint32_t wm_resolve_canonical_nonlinear_residual_tube(
    const wm_canonical_nonlinear_residual_tube_certificate *c,
    const wm_closed_loop_error_tube_certificate *child,
    wm_nonlinear_residual_tube_certificate *out) {
  if (!c || !child || !out || !portable(*c))
    return INVALID;
  uint64_t d = 0;
  if (wm_digest_canonical_closed_loop_error_tube(child, &d) ||
      d != c->child_digest || c->dimension != child->dimension ||
      c->embodiment_id != child->embodiment_id ||
      c->state_sample_id != child->state_sample_id ||
      c->action_space_id != child->action_space_id ||
      bits(c->timestep) != bits(child->timestep) ||
      bits(c->contraction_upper) != bits(child->contraction_upper))
    return INVALID;
  bool feasible = false;
  if (!evidence(*c, child, feasible) ||
      !state(*c, feasible, child->valid != 0) ||
      (c->valid && c->candidate_id != child->candidate_id))
    return INVALID;
  auto &r = resolved;
  std::memset(&r, 0, sizeof(r));
  r.struct_size = sizeof(r);
  r.abi_version = 63;
  r.accepted = c->accepted;
  r.status = c->status;
  r.valid = c->valid;
  r.abstained = c->abstained;
  r.dimension = c->dimension;
  r.residual_revision = c->residual_revision;
  r.horizon_steps = c->horizon_steps;
  r.residual_evidence_hash = c->residual_evidence_hash;
  r.residual_model_id = c->residual_model_id;
  r.residual_provenance_hash = c->residual_provenance_hash;
  r.residual_sample_id = c->residual_sample_id;
  r.embodiment_id = c->embodiment_id;
  r.state_sample_id = c->state_sample_id;
  r.contact_mode_id = c->contact_mode_id;
  r.candidate_id = c->candidate_id;
  r.action_space_id = c->action_space_id;
  r.timestep = c->timestep;
  r.contraction_upper = c->contraction_upper;
  for (uint32_t a = 0; a < 32; ++a) {
    r.channel_ids[a] = c->channel_ids[a];
    r.presence_masks[a] = c->presence_masks[a];
    r.residual_reserved[a] = c->residual_reserved[a];
    r.residual_contact_mode_ids[a] = c->residual_contact_mode_ids[a];
    double *dst[22] = {r.nonlinear_position_radius,
                       r.linearization_position_radius,
                       r.discretization_position_radius,
                       r.saturation_position_radius,
                       r.contact_position_radius,
                       r.nonlinear_rate_radius,
                       r.linearization_rate_radius,
                       r.discretization_rate_radius,
                       r.saturation_rate_radius,
                       r.contact_rate_radius,
                       r.nonlinear_force_radius,
                       r.linearization_force_radius,
                       r.discretization_force_radius,
                       r.saturation_force_radius,
                       r.contact_force_radius,
                       r.maximum_position_radius,
                       r.maximum_rate_radius,
                       r.maximum_force_radius,
                       r.position_domain_radius,
                       r.rate_domain_radius,
                       r.force_domain_radius,
                       r.input_domain_radius};
    const double *src[22] = {c->nonlinear_position_radius,
                             c->linearization_position_radius,
                             c->discretization_position_radius,
                             c->saturation_position_radius,
                             c->contact_position_radius,
                             c->nonlinear_rate_radius,
                             c->linearization_rate_radius,
                             c->discretization_rate_radius,
                             c->saturation_rate_radius,
                             c->contact_rate_radius,
                             c->nonlinear_force_radius,
                             c->linearization_force_radius,
                             c->discretization_force_radius,
                             c->saturation_force_radius,
                             c->contact_force_radius,
                             c->maximum_position_radius,
                             c->maximum_rate_radius,
                             c->maximum_force_radius,
                             c->position_domain_radius,
                             c->rate_domain_radius,
                             c->force_domain_radius,
                             c->input_domain_radius};
    for (uint32_t q = 0; q < 22; ++q)
      dst[q][a] = src[q][a];
  }
  r.closed_loop = *child;
  *out = r;
  return 0;
}
