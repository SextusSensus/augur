#include "worldmodel_closed_loop_error_tube.h"
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>
#include <limits>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
double up(double x) {
  return std::nextafter(x, std::numeric_limits<double>::infinity());
}
double mag(double a, double b) { return std::max(std::fabs(a), std::fabs(b)); }
thread_local wm_transient_energy_budget_certificate energy_scratch;
thread_local wm_closed_loop_error_tube_certificate certificate_scratch;
} // namespace
extern "C" uint32_t
wm_validate_closed_loop_error_tube(const wm_closed_loop_error_tube_request *r,
                                   const wm_closed_loop_error_tube_inputs *i,
                                   wm_closed_loop_error_tube_certificate *out,
                                   wm_closed_loop_error_tube_summary *sum) {
  if (!r || !i || !out || !sum || !r->energy_request || !i->energy_inputs ||
      !i->energy_certificate || (!i->axes && i->axis_count))
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(out, sizeof(*out), r, sizeof(*r)) ||
      ov(out, sizeof(*out), i, sizeof(*i)) ||
      ov(out, sizeof(*out), r->energy_request, sizeof(*r->energy_request)) ||
      ov(out, sizeof(*out), i->energy_inputs, sizeof(*i->energy_inputs)) ||
      ov(out, sizeof(*out), i->energy_certificate,
         sizeof(*i->energy_certificate)) ||
      ov(out, sizeof(*out), i->axes, sizeof(*i->axes) * i->axis_count))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 62 ||
      r->proposal_only != 1 || !r->controller_revision ||
      !r->controller_evidence_hash || !r->controller_model_id ||
      !r->controller_provenance_hash || !r->controller_sample_id ||
      !r->embodiment_id || !r->state_sample_id || !r->horizon_steps ||
      r->horizon_steps > WM_MAX_ERROR_TUBE_STEPS ||
      !std::isfinite(r->timestep) || r->timestep <= 0 ||
      i->struct_size != sizeof(*i) || i->abi_version != 62 ||
      i->axis_count > WM_MAX_ACTION_INTENT_AXES)
    return INVALID;
  auto &base = energy_scratch;
  std::memset(&base, 0, sizeof(base));
  wm_transient_energy_budget_summary es{};
  uint32_t rc = wm_validate_transient_energy_budget(
      r->energy_request, i->energy_inputs, &base, &es);
  if (rc || std::memcmp(&base, i->energy_certificate, sizeof(base)))
    return INVALID;
  auto &c = certificate_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 62;
  c.accepted = base.accepted;
  c.dimension = base.dimension;
  c.controller_revision = r->controller_revision;
  c.horizon_steps = r->horizon_steps;
  c.controller_evidence_hash = r->controller_evidence_hash;
  c.controller_model_id = r->controller_model_id;
  c.controller_provenance_hash = r->controller_provenance_hash;
  c.controller_sample_id = r->controller_sample_id;
  c.embodiment_id = r->embodiment_id;
  c.state_sample_id = r->state_sample_id;
  c.candidate_id = base.candidate_id;
  c.action_space_id = base.action_space_id;
  c.timestep = r->timestep;
  c.energy = base;
  wm_closed_loop_error_tube_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 62;
  s.accepted = c.accepted;
  s.proposal_only = 1;
  s.dimension = c.dimension;
  s.controller_revision = c.controller_revision;
  s.horizon_steps = c.horizon_steps;
  s.controller_evidence_hash = c.controller_evidence_hash;
  s.controller_model_id = c.controller_model_id;
  s.controller_provenance_hash = c.controller_provenance_hash;
  s.controller_sample_id = c.controller_sample_id;
  s.embodiment_id = c.embodiment_id;
  s.state_sample_id = c.state_sample_id;
  s.candidate_id = c.candidate_id;
  s.action_space_id = c.action_space_id;
  s.timestep = c.timestep;
  if (!base.valid) {
    if (i->axis_count)
      return INVALID;
    c.status = WM_CLOSED_LOOP_TUBE_ABSTAINED;
    c.abstained = 1;
    s.status = c.status;
    s.abstained = 1;
    *out = c;
    *sum = s;
    return 0;
  }
  if (r->state_sample_id != base.state_sample_id ||
      r->embodiment_id != base.embodiment_id || i->axis_count != base.dimension)
    return INVALID;
  const wm_closed_loop_error_axis *rows[WM_MAX_ACTION_INTENT_AXES]{};
  double rho = 0;
  for (uint32_t a = 0; a < i->axis_count; ++a) {
    const auto &z = i->axes[a];
    if (z.struct_size != sizeof(z) || z.abi_version != 62 || !z.channel_id)
      return INVALID;
    uint32_t k = base.dimension;
    for (uint32_t q = 0; q < base.dimension; ++q)
      if (base.channel_ids[q] == z.channel_id) {
        k = q;
        break;
      }
    if (k == base.dimension || rows[k])
      return INVALID;
    rows[k] = &z;
    double row = 0;
    for (uint32_t q = 0; q < base.dimension; ++q) {
      if (!std::isfinite(z.matrix_lower[q]) ||
          !std::isfinite(z.matrix_upper[q]) ||
          z.matrix_lower[q] > z.matrix_upper[q])
        return INVALID;
      row = up(row + mag(z.matrix_lower[q], z.matrix_upper[q]));
    }
    for (uint32_t q = base.dimension; q < WM_MAX_ACTION_INTENT_AXES; ++q)
      if (z.matrix_lower[q] != 0 || z.matrix_upper[q] != 0)
        return INVALID;
    const double v[] = {
        z.initial_position_radius, z.disturbance_position_radius,
        z.initial_rate_radius,     z.disturbance_rate_radius,
        z.initial_force_radius,    z.disturbance_force_radius};
    for (double x : v)
      if (!std::isfinite(x) || x < 0)
        return INVALID;
    rho = std::max(rho, row);
  }
  c.contraction_upper = rho;
  s.contraction_upper = rho;
  bool feasible = rho < 1;
  double p[WM_MAX_ACTION_INTENT_AXES]{}, v[WM_MAX_ACTION_INTENT_AXES]{},
      f[WM_MAX_ACTION_INTENT_AXES]{};
  for (uint32_t k = 0; k < base.dimension; ++k) {
    p[k] = rows[k]->initial_position_radius;
    v[k] = rows[k]->initial_rate_radius;
    f[k] = rows[k]->initial_force_radius;
    c.maximum_position_radius[k] = p[k];
    c.maximum_rate_radius[k] = v[k];
    c.maximum_force_radius[k] = f[k];
    const auto &map = base.actuator.dynamics.temporal.calibration.mapping;
    c.position_margin[k] = std::min(map.values[k] - map.lower_limits[k],
                                    map.upper_limits[k] - map.values[k]);
    c.rate_margin[k] = base.actuator.dynamics.temporal.rate_limits[k] -
                       base.actuator.dynamics.temporal.required_rate_upper[k];
    c.force_margin[k] =
        base.actuator.derated_force_capacity[k] -
        mag(base.actuator.demand_lower[k], base.actuator.demand_upper[k]);
    if (c.position_margin[k] < 0 || c.rate_margin[k] < 0 ||
        c.force_margin[k] < 0 || p[k] > c.position_margin[k] ||
        v[k] > c.rate_margin[k] || f[k] > c.force_margin[k])
      feasible = false;
  }
  for (uint32_t step = 0; step < r->horizon_steps; ++step) {
    double np[WM_MAX_ACTION_INTENT_AXES]{}, nv[WM_MAX_ACTION_INTENT_AXES]{},
        nf[WM_MAX_ACTION_INTENT_AXES]{};
    for (uint32_t a = 0; a < base.dimension; ++a) {
      for (uint32_t b = 0; b < base.dimension; ++b) {
        double m = mag(rows[a]->matrix_lower[b], rows[a]->matrix_upper[b]);
        np[a] = up(np[a] + m * p[b]);
        nv[a] = up(nv[a] + m * v[b]);
        nf[a] = up(nf[a] + m * f[b]);
      }
      np[a] = up(np[a] + rows[a]->disturbance_position_radius);
      nv[a] = up(nv[a] + rows[a]->disturbance_rate_radius);
      nf[a] = up(nf[a] + rows[a]->disturbance_force_radius);
      c.maximum_position_radius[a] =
          std::max(c.maximum_position_radius[a], np[a]);
      c.maximum_rate_radius[a] = std::max(c.maximum_rate_radius[a], nv[a]);
      c.maximum_force_radius[a] = std::max(c.maximum_force_radius[a], nf[a]);
      if (np[a] > c.position_margin[a] || nv[a] > c.rate_margin[a] ||
          nf[a] > c.force_margin[a])
        feasible = false;
    }
    std::memcpy(p, np, sizeof(p));
    std::memcpy(v, nv, sizeof(v));
    std::memcpy(f, nf, sizeof(f));
  }
  for (uint32_t k = 0; k < base.dimension; ++k) {
    c.channel_ids[k] = base.channel_ids[k];
    for (uint32_t q = 0; q < base.dimension; ++q) {
      c.matrix_lower[k][q] = rows[k]->matrix_lower[q];
      c.matrix_upper[k][q] = rows[k]->matrix_upper[q];
    }
    c.initial_position_radius[k] = rows[k]->initial_position_radius;
    c.disturbance_position_radius[k] = rows[k]->disturbance_position_radius;
    c.initial_rate_radius[k] = rows[k]->initial_rate_radius;
    c.disturbance_rate_radius[k] = rows[k]->disturbance_rate_radius;
    c.initial_force_radius[k] = rows[k]->initial_force_radius;
    c.disturbance_force_radius[k] = rows[k]->disturbance_force_radius;
  }
  if (feasible) {
    c.status = WM_CLOSED_LOOP_TUBE_VALID;
    c.valid = 1;
    s.status = c.status;
    s.valid = 1;
  } else {
    c.status = WM_CLOSED_LOOP_TUBE_ABSTAINED;
    c.abstained = 1;
    c.candidate_id = 0;
    s.status = c.status;
    s.abstained = 1;
    s.candidate_id = 0;
  }
  *out = c;
  *sum = s;
  return 0;
}
