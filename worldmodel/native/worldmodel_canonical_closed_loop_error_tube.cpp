#include "worldmodel_canonical_closed_loop_error_tube.h"
#include <algorithm>
#include <cmath>
#include <cstring>
#include <limits>
namespace {
constexpr uint32_t INVALID = 1, CAPACITY = 2;
thread_local unsigned char
    scratch[WM_MAX_CANONICAL_CLOSED_LOOP_ERROR_TUBE_BYTES];
thread_local wm_canonical_closed_loop_error_tube_certificate decoded;
thread_local wm_closed_loop_error_tube_certificate resolved;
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
size_t wire_size(uint32_t d) {
  return 152 + (size_t)d * 104 + (size_t)d * d * 16;
}
void copy_native(const wm_closed_loop_error_tube_certificate &n,
                 wm_canonical_closed_loop_error_tube_certificate &c) {
  c.dimension = n.dimension;
  std::memcpy(c.channel_ids, n.channel_ids, sizeof(n.channel_ids));
  std::memcpy(c.matrix_lower, n.matrix_lower, sizeof(n.matrix_lower));
  std::memcpy(c.matrix_upper, n.matrix_upper, sizeof(n.matrix_upper));
  std::memcpy(c.initial_position_radius, n.initial_position_radius,
              sizeof(n.initial_position_radius));
  std::memcpy(c.disturbance_position_radius, n.disturbance_position_radius,
              sizeof(n.disturbance_position_radius));
  std::memcpy(c.initial_rate_radius, n.initial_rate_radius,
              sizeof(n.initial_rate_radius));
  std::memcpy(c.disturbance_rate_radius, n.disturbance_rate_radius,
              sizeof(n.disturbance_rate_radius));
  std::memcpy(c.initial_force_radius, n.initial_force_radius,
              sizeof(n.initial_force_radius));
  std::memcpy(c.disturbance_force_radius, n.disturbance_force_radius,
              sizeof(n.disturbance_force_radius));
  std::memcpy(c.maximum_position_radius, n.maximum_position_radius,
              sizeof(n.maximum_position_radius));
  std::memcpy(c.maximum_rate_radius, n.maximum_rate_radius,
              sizeof(n.maximum_rate_radius));
  std::memcpy(c.maximum_force_radius, n.maximum_force_radius,
              sizeof(n.maximum_force_radius));
  std::memcpy(c.position_margin, n.position_margin, sizeof(n.position_margin));
  std::memcpy(c.rate_margin, n.rate_margin, sizeof(n.rate_margin));
  std::memcpy(c.force_margin, n.force_margin, sizeof(n.force_margin));
}
bool evidence(const wm_canonical_closed_loop_error_tube_certificate &c,
              const wm_transient_energy_budget_certificate *child,
              bool &feasible) {
  if (c.dimension > 32 || !std::isfinite(c.timestep) || c.timestep <= 0 ||
      !c.horizon_steps || c.horizon_steps > 64)
    return false;
  double rho = 0;
  for (uint32_t a = 0; a < c.dimension; ++a) {
    if (!c.channel_ids[a] || (a && c.channel_ids[a - 1] >= c.channel_ids[a]))
      return false;
    double row = 0;
    for (uint32_t b = 0; b < c.dimension; ++b) {
      double lo = c.matrix_lower[a][b], hi = c.matrix_upper[a][b];
      if (!std::isfinite(lo) || !std::isfinite(hi) || lo > hi)
        return false;
      row = up(row + mag(lo, hi));
    }
    rho = std::max(rho, row);
    const double v[] = {
        c.initial_position_radius[a], c.disturbance_position_radius[a],
        c.initial_rate_radius[a],     c.disturbance_rate_radius[a],
        c.initial_force_radius[a],    c.disturbance_force_radius[a]};
    for (double x : v)
      if (!std::isfinite(x) || x < 0)
        return false;
  }
  if (bits(rho) != bits(c.contraction_upper))
    return false;
  feasible = rho < 1;
  double p[32]{}, v[32]{}, f[32]{}, mp[32]{}, mv[32]{}, mf[32]{};
  for (uint32_t a = 0; a < c.dimension; ++a) {
    p[a] = mp[a] = c.initial_position_radius[a];
    v[a] = mv[a] = c.initial_rate_radius[a];
    f[a] = mf[a] = c.initial_force_radius[a];
    if (child) {
      if (c.channel_ids[a] != child->channel_ids[a])
        return false;
      const auto &m = child->actuator.dynamics.temporal.calibration.mapping;
      double pm = std::min(m.values[a] - m.lower_limits[a],
                           m.upper_limits[a] - m.values[a]);
      double vm = child->actuator.dynamics.temporal.rate_limits[a] -
                  child->actuator.dynamics.temporal.required_rate_upper[a];
      double fm =
          child->actuator.derated_force_capacity[a] -
          mag(child->actuator.demand_lower[a], child->actuator.demand_upper[a]);
      if (bits(pm) != bits(c.position_margin[a]) ||
          bits(vm) != bits(c.rate_margin[a]) ||
          bits(fm) != bits(c.force_margin[a]))
        return false;
    }
    if (c.position_margin[a] < 0 || c.rate_margin[a] < 0 ||
        c.force_margin[a] < 0 || p[a] > c.position_margin[a] ||
        v[a] > c.rate_margin[a] || f[a] > c.force_margin[a])
      feasible = false;
  }
  for (uint32_t step = 0; step < c.horizon_steps; ++step) {
    double np[32]{}, nv[32]{}, nf[32]{};
    for (uint32_t a = 0; a < c.dimension; ++a) {
      for (uint32_t b = 0; b < c.dimension; ++b) {
        double m = mag(c.matrix_lower[a][b], c.matrix_upper[a][b]);
        np[a] = up(np[a] + m * p[b]);
        nv[a] = up(nv[a] + m * v[b]);
        nf[a] = up(nf[a] + m * f[b]);
      }
      np[a] = up(np[a] + c.disturbance_position_radius[a]);
      nv[a] = up(nv[a] + c.disturbance_rate_radius[a]);
      nf[a] = up(nf[a] + c.disturbance_force_radius[a]);
      mp[a] = std::max(mp[a], np[a]);
      mv[a] = std::max(mv[a], nv[a]);
      mf[a] = std::max(mf[a], nf[a]);
      if (np[a] > c.position_margin[a] || nv[a] > c.rate_margin[a] ||
          nf[a] > c.force_margin[a])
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
  for (uint32_t a = c.dimension; a < 32; ++a) {
    if (c.channel_ids[a])
      return false;
    const double *z[] = {c.initial_position_radius,
                         c.disturbance_position_radius,
                         c.initial_rate_radius,
                         c.disturbance_rate_radius,
                         c.initial_force_radius,
                         c.disturbance_force_radius,
                         c.maximum_position_radius,
                         c.maximum_rate_radius,
                         c.maximum_force_radius,
                         c.position_margin,
                         c.rate_margin,
                         c.force_margin};
    for (auto x : z)
      if (bits(x[a]))
        return false;
  }
  for (uint32_t a = 0; a < 32; ++a)
    for (uint32_t b = 0; b < 32; ++b)
      if ((a >= c.dimension || b >= c.dimension) &&
          (bits(c.matrix_lower[a][b]) || bits(c.matrix_upper[a][b])))
        return false;
  return true;
}
bool state(const wm_canonical_closed_loop_error_tube_certificate &c,
           bool feasible, bool childvalid) {
  if (c.status == WM_CLOSED_LOOP_TUBE_VALID)
    return c.valid == 1 && !c.abstained && c.dimension && c.candidate_id &&
           feasible && childvalid;
  if (c.status == WM_CLOSED_LOOP_TUBE_ABSTAINED) {
    if (c.valid || c.abstained != 1 || c.candidate_id)
      return false;
    return childvalid ? c.dimension && !feasible : c.dimension == 0;
  }
  return false;
}
bool native_ok(const wm_closed_loop_error_tube_certificate &n,
               uint64_t &digest) {
  wm_canonical_closed_loop_error_tube_certificate c{};
  copy_native(n, c);
  c.timestep = n.timestep;
  c.horizon_steps = n.horizon_steps;
  c.contraction_upper = n.contraction_upper;
  c.status = n.status;
  c.valid = n.valid;
  c.abstained = n.abstained;
  c.candidate_id = n.candidate_id;
  bool feasible = false;
  if (n.struct_size != sizeof(n) || n.abi_version != 62 || n.accepted != 1 ||
      n.reserved0 || !n.controller_revision || !n.controller_evidence_hash ||
      !n.controller_model_id || !n.controller_provenance_hash ||
      !n.controller_sample_id || !n.embodiment_id || !n.state_sample_id ||
      !n.action_space_id ||
      wm_digest_canonical_transient_energy_budget(&n.energy, &digest) ||
      !evidence(c, &n.energy, feasible) ||
      !state(c, feasible, n.energy.valid != 0))
    return false;
  return n.dimension == n.energy.dimension && n.accepted == n.energy.accepted &&
         n.embodiment_id == n.energy.embodiment_id &&
         n.state_sample_id == n.energy.state_sample_id &&
         n.action_space_id == n.energy.action_space_id &&
         (!n.valid || n.candidate_id == n.energy.candidate_id);
}
bool portable_ok(const wm_canonical_closed_loop_error_tube_certificate &c) {
  bool feasible = false;
  if (c.struct_size != sizeof(c) || c.abi_version != 82 || c.accepted != 1 ||
      c.reserved0 || c.reserved1 || !c.controller_revision ||
      !c.controller_evidence_hash || !c.controller_model_id ||
      !c.controller_provenance_hash || !c.controller_sample_id ||
      !c.embodiment_id || !c.state_sample_id || !c.action_space_id ||
      c.child_kind != 12 || c.child_logical_abi != 61 ||
      c.child_canonical_abi != 81 || !c.child_digest ||
      !evidence(c, nullptr, feasible))
    return false;
  return c.status == WM_CLOSED_LOOP_TUBE_VALID
             ? c.valid == 1 && !c.abstained && c.dimension && c.candidate_id
             : c.status == WM_CLOSED_LOOP_TUBE_ABSTAINED && !c.valid &&
                   c.abstained == 1 && !c.candidate_id;
}
void encode(const wm_closed_loop_error_tube_certificate &n, uint64_t child,
            unsigned char *out) {
  auto *p = out;
  *p++ = 'W';
  *p++ = 'M';
  *p++ = 'E';
  *p++ = 'T';
  u32(p, 1);
  u32(p, WM_CANONICAL_BYTE_ORDER_MARKER);
  u32(p, (uint32_t)wire_size(n.dimension));
  u32(p, n.accepted);
  u32(p, n.status);
  u32(p, n.valid);
  u32(p, n.abstained);
  u32(p, n.dimension);
  u32(p, n.controller_revision);
  u32(p, n.horizon_steps);
  u32(p, 0);
  u64(p, n.controller_evidence_hash);
  u64(p, n.controller_model_id);
  u64(p, n.controller_provenance_hash);
  u64(p, n.controller_sample_id);
  u64(p, n.embodiment_id);
  u64(p, n.state_sample_id);
  u64(p, n.candidate_id);
  u64(p, n.action_space_id);
  u64(p, bits(n.timestep));
  u64(p, bits(n.contraction_upper));
  u32(p, 12);
  u32(p, 61);
  u32(p, 81);
  u32(p, 0);
  u64(p, child);
  for (uint32_t a = 0; a < n.dimension; ++a) {
    u64(p, n.channel_ids[a]);
    for (uint32_t b = 0; b < n.dimension; ++b) {
      u64(p, bits(n.matrix_lower[a][b]));
      u64(p, bits(n.matrix_upper[a][b]));
    }
    const double v[] = {n.initial_position_radius[a],
                        n.disturbance_position_radius[a],
                        n.initial_rate_radius[a],
                        n.disturbance_rate_radius[a],
                        n.initial_force_radius[a],
                        n.disturbance_force_radius[a],
                        n.maximum_position_radius[a],
                        n.maximum_rate_radius[a],
                        n.maximum_force_radius[a],
                        n.position_margin[a],
                        n.rate_margin[a],
                        n.force_margin[a]};
    for (double x : v)
      u64(p, bits(x));
  }
}
} // namespace
extern "C" uint32_t wm_canonical_closed_loop_error_tube_size(
    const wm_closed_loop_error_tube_certificate *c, size_t *out) {
  uint64_t d = 0;
  if (!c || !out || !native_ok(*c, d))
    return INVALID;
  *out = wire_size(c->dimension);
  return 0;
}
extern "C" uint32_t wm_encode_canonical_closed_loop_error_tube(
    const wm_closed_loop_error_tube_certificate *c, unsigned char *out,
    size_t cap, size_t *written) {
  uint64_t d = 0;
  if (!c || !out || !written || !native_ok(*c, d))
    return INVALID;
  size_t n = wire_size(c->dimension);
  if (cap < n)
    return CAPACITY;
  encode(*c, d, scratch);
  std::memcpy(out, scratch, n);
  *written = n;
  return 0;
}
extern "C" uint32_t wm_decode_canonical_closed_loop_error_tube(
    const unsigned char *in, size_t n,
    wm_canonical_closed_loop_error_tube_certificate *out) {
  if (!in || !out || n < 152 || n > 19864)
    return INVALID;
  const auto *p = in, *e = in + n;
  if (*p++ != 'W' || *p++ != 'M' || *p++ != 'E' || *p++ != 'T')
    return INVALID;
  uint32_t schema = 0, order = 0, length = 0;
  if (!r32(p, e, schema) || !r32(p, e, order) || !r32(p, e, length) ||
      schema != 1 || order != WM_CANONICAL_BYTE_ORDER_MARKER || length != n)
    return INVALID;
  auto &c = decoded;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 82;
  uint64_t dt = 0, rho = 0;
  if (!r32(p, e, c.accepted) || !r32(p, e, c.status) || !r32(p, e, c.valid) ||
      !r32(p, e, c.abstained) || !r32(p, e, c.dimension) ||
      !r32(p, e, c.controller_revision) || !r32(p, e, c.horizon_steps) ||
      !r32(p, e, c.reserved0) || !r64(p, e, c.controller_evidence_hash) ||
      !r64(p, e, c.controller_model_id) ||
      !r64(p, e, c.controller_provenance_hash) ||
      !r64(p, e, c.controller_sample_id) || !r64(p, e, c.embodiment_id) ||
      !r64(p, e, c.state_sample_id) || !r64(p, e, c.candidate_id) ||
      !r64(p, e, c.action_space_id) || !r64(p, e, dt) || !r64(p, e, rho) ||
      !r32(p, e, c.child_kind) || !r32(p, e, c.child_logical_abi) ||
      !r32(p, e, c.child_canonical_abi) || !r32(p, e, c.reserved1) ||
      !r64(p, e, c.child_digest) || n != wire_size(c.dimension))
    return INVALID;
  c.timestep = dbl(dt);
  c.contraction_upper = dbl(rho);
  for (uint32_t a = 0; a < c.dimension; ++a) {
    if (!r64(p, e, c.channel_ids[a]))
      return INVALID;
    for (uint32_t b = 0; b < c.dimension; ++b) {
      uint64_t lo = 0, hi = 0;
      if (!r64(p, e, lo) || !r64(p, e, hi))
        return INVALID;
      c.matrix_lower[a][b] = dbl(lo);
      c.matrix_upper[a][b] = dbl(hi);
    }
    double *v[] = {&c.initial_position_radius[a],
                   &c.disturbance_position_radius[a],
                   &c.initial_rate_radius[a],
                   &c.disturbance_rate_radius[a],
                   &c.initial_force_radius[a],
                   &c.disturbance_force_radius[a],
                   &c.maximum_position_radius[a],
                   &c.maximum_rate_radius[a],
                   &c.maximum_force_radius[a],
                   &c.position_margin[a],
                   &c.rate_margin[a],
                   &c.force_margin[a]};
    for (auto x : v) {
      uint64_t z = 0;
      if (!r64(p, e, z))
        return INVALID;
      *x = dbl(z);
    }
  }
  if (p != e || !portable_ok(c))
    return INVALID;
  *out = c;
  return 0;
}
extern "C" uint32_t wm_digest_canonical_closed_loop_error_tube(
    const wm_closed_loop_error_tube_certificate *c, uint64_t *out) {
  uint64_t d = 0;
  if (!c || !out || !native_ok(*c, d))
    return INVALID;
  size_t n = wire_size(c->dimension);
  encode(*c, d, scratch);
  *out = wm_certificate_content_id(scratch, n);
  return 0;
}
extern "C" uint32_t wm_resolve_canonical_closed_loop_error_tube(
    const wm_canonical_closed_loop_error_tube_certificate *c,
    const wm_transient_energy_budget_certificate *child,
    wm_closed_loop_error_tube_certificate *out) {
  if (!c || !child || !out || !portable_ok(*c))
    return INVALID;
  uint64_t d = 0;
  if (wm_digest_canonical_transient_energy_budget(child, &d) ||
      d != c->child_digest || c->accepted != child->accepted ||
      c->dimension != child->dimension ||
      c->embodiment_id != child->embodiment_id ||
      c->state_sample_id != child->state_sample_id ||
      c->action_space_id != child->action_space_id)
    return INVALID;
  bool feasible = false;
  if (!evidence(*c, child, feasible) ||
      !state(*c, feasible, child->valid != 0) ||
      (c->valid && c->candidate_id != child->candidate_id))
    return INVALID;
  auto &r = resolved;
  std::memset(&r, 0, sizeof(r));
  r.struct_size = sizeof(r);
  r.abi_version = 62;
  r.accepted = c->accepted;
  r.status = c->status;
  r.valid = c->valid;
  r.abstained = c->abstained;
  r.dimension = c->dimension;
  r.controller_revision = c->controller_revision;
  r.horizon_steps = c->horizon_steps;
  r.controller_evidence_hash = c->controller_evidence_hash;
  r.controller_model_id = c->controller_model_id;
  r.controller_provenance_hash = c->controller_provenance_hash;
  r.controller_sample_id = c->controller_sample_id;
  r.embodiment_id = c->embodiment_id;
  r.state_sample_id = c->state_sample_id;
  r.candidate_id = c->candidate_id;
  r.action_space_id = c->action_space_id;
  r.timestep = c->timestep;
  r.contraction_upper = c->contraction_upper;
  std::memcpy(r.channel_ids, c->channel_ids, sizeof(r.channel_ids));
  std::memcpy(r.matrix_lower, c->matrix_lower, sizeof(r.matrix_lower));
  std::memcpy(r.matrix_upper, c->matrix_upper, sizeof(r.matrix_upper));
  std::memcpy(r.initial_position_radius, c->initial_position_radius,
              sizeof(r.initial_position_radius));
  std::memcpy(r.disturbance_position_radius, c->disturbance_position_radius,
              sizeof(r.disturbance_position_radius));
  std::memcpy(r.initial_rate_radius, c->initial_rate_radius,
              sizeof(r.initial_rate_radius));
  std::memcpy(r.disturbance_rate_radius, c->disturbance_rate_radius,
              sizeof(r.disturbance_rate_radius));
  std::memcpy(r.initial_force_radius, c->initial_force_radius,
              sizeof(r.initial_force_radius));
  std::memcpy(r.disturbance_force_radius, c->disturbance_force_radius,
              sizeof(r.disturbance_force_radius));
  std::memcpy(r.maximum_position_radius, c->maximum_position_radius,
              sizeof(r.maximum_position_radius));
  std::memcpy(r.maximum_rate_radius, c->maximum_rate_radius,
              sizeof(r.maximum_rate_radius));
  std::memcpy(r.maximum_force_radius, c->maximum_force_radius,
              sizeof(r.maximum_force_radius));
  std::memcpy(r.position_margin, c->position_margin, sizeof(r.position_margin));
  std::memcpy(r.rate_margin, c->rate_margin, sizeof(r.rate_margin));
  std::memcpy(r.force_margin, c->force_margin, sizeof(r.force_margin));
  r.energy = *child;
  *out = r;
  return 0;
}
