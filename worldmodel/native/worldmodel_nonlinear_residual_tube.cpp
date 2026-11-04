#include "worldmodel_nonlinear_residual_tube.h"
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
thread_local wm_closed_loop_error_tube_certificate closed_scratch;
thread_local wm_nonlinear_residual_tube_certificate certificate_scratch;
} // namespace
extern "C" uint32_t
wm_validate_nonlinear_residual_tube(const wm_nonlinear_residual_tube_request *r,
                                    const wm_nonlinear_residual_tube_inputs *i,
                                    wm_nonlinear_residual_tube_certificate *out,
                                    wm_nonlinear_residual_tube_summary *sum) {
  if (!r || !i || !out || !sum || !r->closed_loop_request ||
      !i->closed_loop_inputs || !i->closed_loop_certificate ||
      (!i->residuals && i->residual_count))
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(out, sizeof(*out), r, sizeof(*r)) ||
      ov(out, sizeof(*out), i, sizeof(*i)) ||
      ov(out, sizeof(*out), r->closed_loop_request,
         sizeof(*r->closed_loop_request)) ||
      ov(out, sizeof(*out), i->closed_loop_inputs,
         sizeof(*i->closed_loop_inputs)) ||
      ov(out, sizeof(*out), i->closed_loop_certificate,
         sizeof(*i->closed_loop_certificate)) ||
      ov(out, sizeof(*out), i->residuals,
         sizeof(*i->residuals) * i->residual_count))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 63 ||
      r->proposal_only != 1 || !r->residual_revision ||
      !r->residual_evidence_hash || !r->residual_model_id ||
      !r->residual_provenance_hash || !r->residual_sample_id ||
      !r->embodiment_id || !r->state_sample_id || !r->contact_mode_id ||
      i->struct_size != sizeof(*i) || i->abi_version != 63 ||
      i->residual_count > WM_MAX_ACTION_INTENT_AXES)
    return INVALID;
  auto &base = closed_scratch;
  std::memset(&base, 0, sizeof(base));
  wm_closed_loop_error_tube_summary bs{};
  uint32_t rc = wm_validate_closed_loop_error_tube(
      r->closed_loop_request, i->closed_loop_inputs, &base, &bs);
  if (rc || std::memcmp(&base, i->closed_loop_certificate, sizeof(base)))
    return INVALID;
  auto &c = certificate_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 63;
  c.accepted = base.accepted;
  c.dimension = base.dimension;
  c.residual_revision = r->residual_revision;
  c.horizon_steps = base.horizon_steps;
  c.residual_evidence_hash = r->residual_evidence_hash;
  c.residual_model_id = r->residual_model_id;
  c.residual_provenance_hash = r->residual_provenance_hash;
  c.residual_sample_id = r->residual_sample_id;
  c.embodiment_id = r->embodiment_id;
  c.state_sample_id = r->state_sample_id;
  c.contact_mode_id = r->contact_mode_id;
  c.candidate_id = base.candidate_id;
  c.action_space_id = base.action_space_id;
  c.timestep = base.timestep;
  c.contraction_upper = base.contraction_upper;
  c.closed_loop = base;
  wm_nonlinear_residual_tube_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 63;
  s.accepted = c.accepted;
  s.proposal_only = 1;
  s.dimension = c.dimension;
  s.residual_revision = c.residual_revision;
  s.horizon_steps = c.horizon_steps;
  s.residual_evidence_hash = c.residual_evidence_hash;
  s.residual_model_id = c.residual_model_id;
  s.residual_provenance_hash = c.residual_provenance_hash;
  s.residual_sample_id = c.residual_sample_id;
  s.embodiment_id = c.embodiment_id;
  s.state_sample_id = c.state_sample_id;
  s.contact_mode_id = c.contact_mode_id;
  s.candidate_id = c.candidate_id;
  s.action_space_id = c.action_space_id;
  s.timestep = c.timestep;
  s.contraction_upper = c.contraction_upper;
  if (!base.valid) {
    if (i->residual_count)
      return INVALID;
    c.status = WM_NONLINEAR_RESIDUAL_ABSTAINED;
    c.abstained = 1;
    s.status = c.status;
    s.abstained = 1;
    *out = c;
    *sum = s;
    return 0;
  }
  if (r->state_sample_id != base.state_sample_id ||
      r->embodiment_id != base.embodiment_id ||
      i->residual_count != base.dimension)
    return INVALID;
  const wm_nonlinear_residual_axis *res[WM_MAX_ACTION_INTENT_AXES]{};
  const wm_closed_loop_error_axis *axes[WM_MAX_ACTION_INTENT_AXES]{};
  for (uint32_t a = 0; a < i->closed_loop_inputs->axis_count; ++a)
    for (uint32_t k = 0; k < base.dimension; ++k)
      if (i->closed_loop_inputs->axes[a].channel_id == base.channel_ids[k])
        axes[k] = &i->closed_loop_inputs->axes[a];
  for (uint32_t a = 0; a < i->residual_count; ++a) {
    const auto &z = i->residuals[a];
    if (z.struct_size != sizeof(z) || z.abi_version != 63 ||
        z.presence_mask != WM_RESIDUAL_ALL_SOURCES_PRESENT || !z.channel_id ||
        z.contact_mode_id != r->contact_mode_id)
      return INVALID;
    uint32_t k = base.dimension;
    for (uint32_t q = 0; q < base.dimension; ++q)
      if (base.channel_ids[q] == z.channel_id) {
        k = q;
        break;
      }
    if (k == base.dimension || res[k])
      return INVALID;
    res[k] = &z;
    const double vals[] = {z.position_domain_radius,
                           z.rate_domain_radius,
                           z.force_domain_radius,
                           z.input_domain_radius,
                           z.nonlinear_position_radius,
                           z.linearization_position_radius,
                           z.discretization_position_radius,
                           z.saturation_position_radius,
                           z.contact_position_radius,
                           z.nonlinear_rate_radius,
                           z.linearization_rate_radius,
                           z.discretization_rate_radius,
                           z.saturation_rate_radius,
                           z.contact_rate_radius,
                           z.nonlinear_force_radius,
                           z.linearization_force_radius,
                           z.discretization_force_radius,
                           z.saturation_force_radius,
                           z.contact_force_radius};
    for (double x : vals)
      if (!std::isfinite(x) || x < 0)
        return INVALID;
  }
  double p[WM_MAX_ACTION_INTENT_AXES]{}, v[WM_MAX_ACTION_INTENT_AXES]{},
      f[WM_MAX_ACTION_INTENT_AXES]{};
  bool feasible = true;
  for (uint32_t k = 0; k < base.dimension; ++k) {
    if (!axes[k] || !res[k])
      return INVALID;
    const auto &z = *res[k];
    p[k] = axes[k]->initial_position_radius;
    v[k] = axes[k]->initial_rate_radius;
    f[k] = axes[k]->initial_force_radius;
    c.channel_ids[k] = base.channel_ids[k];
    c.presence_masks[k] = z.presence_mask;
    c.residual_contact_mode_ids[k] = z.contact_mode_id;
    c.nonlinear_position_radius[k] = z.nonlinear_position_radius;
    c.linearization_position_radius[k] = z.linearization_position_radius;
    c.discretization_position_radius[k] = z.discretization_position_radius;
    c.saturation_position_radius[k] = z.saturation_position_radius;
    c.contact_position_radius[k] = z.contact_position_radius;
    c.nonlinear_rate_radius[k] = z.nonlinear_rate_radius;
    c.linearization_rate_radius[k] = z.linearization_rate_radius;
    c.discretization_rate_radius[k] = z.discretization_rate_radius;
    c.saturation_rate_radius[k] = z.saturation_rate_radius;
    c.contact_rate_radius[k] = z.contact_rate_radius;
    c.nonlinear_force_radius[k] = z.nonlinear_force_radius;
    c.linearization_force_radius[k] = z.linearization_force_radius;
    c.discretization_force_radius[k] = z.discretization_force_radius;
    c.saturation_force_radius[k] = z.saturation_force_radius;
    c.contact_force_radius[k] = z.contact_force_radius;
    c.maximum_position_radius[k] = p[k];
    c.maximum_rate_radius[k] = v[k];
    c.maximum_force_radius[k] = f[k];
    c.position_domain_radius[k] = z.position_domain_radius;
    c.rate_domain_radius[k] = z.rate_domain_radius;
    c.force_domain_radius[k] = z.force_domain_radius;
    c.input_domain_radius[k] = z.input_domain_radius;
    if (p[k] > c.position_domain_radius[k] || v[k] > c.rate_domain_radius[k] ||
        f[k] > c.force_domain_radius[k] ||
        base.energy.actuator.dynamics.temporal.required_rate_upper[k] >
            c.input_domain_radius[k])
      feasible = false;
  }
  for (uint32_t step = 0; step < base.horizon_steps; ++step) {
    double np[WM_MAX_ACTION_INTENT_AXES]{}, nv[WM_MAX_ACTION_INTENT_AXES]{},
        nf[WM_MAX_ACTION_INTENT_AXES]{};
    for (uint32_t a = 0; a < base.dimension; ++a) {
      for (uint32_t b = 0; b < base.dimension; ++b) {
        double m = mag(axes[a]->matrix_lower[b], axes[a]->matrix_upper[b]);
        np[a] = up(np[a] + m * p[b]);
        nv[a] = up(nv[a] + m * v[b]);
        nf[a] = up(nf[a] + m * f[b]);
      }
      const auto &z = *res[a];
      double rp = up(up(up(up(z.nonlinear_position_radius +
                              z.linearization_position_radius) +
                           z.discretization_position_radius) +
                        z.saturation_position_radius) +
                     z.contact_position_radius);
      double rv =
          up(up(up(up(z.nonlinear_rate_radius + z.linearization_rate_radius) +
                   z.discretization_rate_radius) +
                z.saturation_rate_radius) +
             z.contact_rate_radius);
      double rf =
          up(up(up(up(z.nonlinear_force_radius + z.linearization_force_radius) +
                   z.discretization_force_radius) +
                z.saturation_force_radius) +
             z.contact_force_radius);
      np[a] = up(up(np[a] + axes[a]->disturbance_position_radius) + rp);
      nv[a] = up(up(nv[a] + axes[a]->disturbance_rate_radius) + rv);
      nf[a] = up(up(nf[a] + axes[a]->disturbance_force_radius) + rf);
      c.maximum_position_radius[a] =
          std::max(c.maximum_position_radius[a], np[a]);
      c.maximum_rate_radius[a] = std::max(c.maximum_rate_radius[a], nv[a]);
      c.maximum_force_radius[a] = std::max(c.maximum_force_radius[a], nf[a]);
      if (np[a] > c.position_domain_radius[a] ||
          nv[a] > c.rate_domain_radius[a] || nf[a] > c.force_domain_radius[a] ||
          np[a] > base.position_margin[a] || nv[a] > base.rate_margin[a] ||
          nf[a] > base.force_margin[a])
        feasible = false;
    }
    std::memcpy(p, np, sizeof(p));
    std::memcpy(v, nv, sizeof(v));
    std::memcpy(f, nf, sizeof(f));
  }
  if (feasible) {
    c.status = WM_NONLINEAR_RESIDUAL_VALID;
    c.valid = 1;
    s.status = c.status;
    s.valid = 1;
  } else {
    c.status = WM_NONLINEAR_RESIDUAL_ABSTAINED;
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
