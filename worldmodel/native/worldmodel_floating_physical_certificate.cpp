#include "worldmodel_floating_physical_certificate.h"
#include <cmath>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1U, CAPACITY = 2U, ALIAS = 7U;
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
void rv(const double *R, const double *x, double *y) {
  for (int i = 0; i < 3; ++i) {
    y[i] = 0;
    for (int j = 0; j < 3; ++j)
      y[i] += R[3 * i + j] * x[j];
  }
}
void cross(const double *a, const double *b, double *c) {
  c[0] = a[1] * b[2] - a[2] * b[1];
  c[1] = a[2] * b[0] - a[0] * b[2];
  c[2] = a[0] * b[1] - a[1] * b[0];
}
int effort(const wm_joint_effort_result *x, uint32_t n, uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (x[i].joint_id == id)
      return (int)i;
  return -1;
}
int state(const wm_joint_dynamics_state *x, uint32_t n, uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (x[i].joint_id == id)
      return (int)i;
  return -1;
}
int ambient(const wm_electrothermal_input *x, uint32_t n, uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (x[i].actuator_id == id)
      return (int)i;
  return -1;
}
int actuator(const wm_actuator_result *x, uint32_t n, uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (x[i].actuator_id == id)
      return (int)i;
  return -1;
}
int root(const wm_rigid_body *x, uint32_t n) {
  int r = -1;
  for (uint32_t i = 0; i < n; ++i)
    if (x[i].parent_body_id == 0) {
      if (r >= 0)
        return -1;
      r = (int)i;
    }
  return r;
}
void root_reaction(const wm_floating_base_model &base,
                   const wm_rigid_body &body,
                   const wm_joint_effort_result &result, double *w) {
  double Rb[9] = {
      base.base_to_world[0], base.base_to_world[1], base.base_to_world[2],
      base.base_to_world[4], base.base_to_world[5], base.base_to_world[6],
      base.base_to_world[8], base.base_to_world[9], base.base_to_world[10]};
  double Rr[9] = {body.body_to_parent_home[0], body.body_to_parent_home[1],
                  body.body_to_parent_home[2], body.body_to_parent_home[4],
                  body.body_to_parent_home[5], body.body_to_parent_home[6],
                  body.body_to_parent_home[8], body.body_to_parent_home[9],
                  body.body_to_parent_home[10]},
         R[9];
  for (int i = 0; i < 3; ++i)
    for (int j = 0; j < 3; ++j) {
      R[3 * i + j] = 0;
      for (int k = 0; k < 3; ++k)
        R[3 * i + j] += Rb[3 * i + k] * Rr[3 * k + j];
    }
  double f[3], m[3];
  rv(R, result.transmitted_wrench_body + 3, f);
  rv(R, result.transmitted_wrench_body, m);
  double pbase[3] = {body.body_to_parent_home[3], body.body_to_parent_home[7],
                     body.body_to_parent_home[11]},
         p[3], pxf[3];
  rv(Rb, pbase, p);
  cross(p, f, pxf);
  for (int i = 0; i < 3; ++i) {
    w[i] = f[i];
    w[i + 3] = m[i] + pxf[i];
  }
}
} // namespace
extern "C" uint32_t wm_certify_floating_physical_feasibility(
    const wm_floating_physical_request *r, const wm_floating_physical_inputs *i,
    wm_floating_physical_certificate *out, wm_actuator_exposure_state *nx,
    uint32_t nxcap, wm_electrothermal_state *nt, uint32_t ntcap,
    wm_source_state *ns, uint32_t nscap, wm_floating_physical_summary *sum) {
  if (!r || !i || !out || !nx || !nt || !ns || !sum ||
      r->struct_size != sizeof(*r) || r->abi_version != 15 ||
      r->proposal_only != 1 || !std::isfinite(r->timestamp_s) ||
      !r->input_evidence_hash || i->struct_size != sizeof(*i) ||
      i->abi_version != 15)
    return INVALID;
  if (!i->floating_request || !i->base || !i->dynamics_config || !i->bodies ||
      !i->dynamics_states || !i->actuator_models || !i->electrothermal_models ||
      !i->bus_bounds || !i->ambient_inputs || !i->source_models ||
      !i->prior_source_states)
    return INVALID;
  if (!i->body_count || i->body_count > WM_MAX_DYNAMICS_BODIES ||
      i->contact_count > WM_MAX_SUPPORT_CONTACTS || !i->actuator_count ||
      i->actuator_count > WM_MAX_ACTUATORS ||
      i->electrothermal_model_count != i->actuator_count ||
      i->ambient_input_count != i->actuator_count || !i->source_count ||
      i->source_count > WM_MAX_SHARED_BUSES || nxcap < i->actuator_count ||
      ntcap < i->actuator_count || nscap < i->source_count)
    return CAPACITY;
  auto aliases = [&](const void *p, size_t n) {
    return p &&
           (ov(out, sizeof(*out), p, n) || ov(nx, sizeof(*nx) * nxcap, p, n) ||
            ov(nt, sizeof(*nt) * ntcap, p, n) ||
            ov(ns, sizeof(*ns) * nscap, p, n) || ov(sum, sizeof(*sum), p, n));
  };
  if (aliases(r, sizeof(*r)) || aliases(i, sizeof(*i)) ||
      ov(out, sizeof(*out), nx, sizeof(*nx) * nxcap) ||
      ov(out, sizeof(*out), nt, sizeof(*nt) * ntcap) ||
      ov(out, sizeof(*out), ns, sizeof(*ns) * nscap) ||
      ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(nx, sizeof(*nx) * nxcap, nt, sizeof(*nt) * ntcap) ||
      ov(nx, sizeof(*nx) * nxcap, ns, sizeof(*ns) * nscap) ||
      ov(nt, sizeof(*nt) * ntcap, ns, sizeof(*ns) * nscap))
    return ALIAS;
  if (aliases(i->floating_request, sizeof(*i->floating_request)) ||
      aliases(i->base, sizeof(*i->base)) ||
      aliases(i->contacts, sizeof(*i->contacts) * i->contact_count) ||
      aliases(i->dynamics_config, sizeof(*i->dynamics_config)) ||
      aliases(i->bodies, sizeof(*i->bodies) * i->body_count) ||
      aliases(i->dynamics_states,
              sizeof(*i->dynamics_states) * i->dynamics_state_count) ||
      aliases(i->external_wrenches,
              sizeof(*i->external_wrenches) * i->external_wrench_count) ||
      aliases(i->actuator_models,
              sizeof(*i->actuator_models) * i->actuator_count) ||
      aliases(i->prior_exposure_states,
              sizeof(*i->prior_exposure_states) * i->prior_exposure_count) ||
      aliases(i->electrothermal_models, sizeof(*i->electrothermal_models) *
                                            i->electrothermal_model_count) ||
      aliases(i->bus_bounds, sizeof(*i->bus_bounds) * i->bus_bound_count) ||
      aliases(i->ambient_inputs,
              sizeof(*i->ambient_inputs) * i->ambient_input_count) ||
      aliases(i->prior_thermal_states,
              sizeof(*i->prior_thermal_states) * i->prior_thermal_count) ||
      aliases(i->source_models, sizeof(*i->source_models) * i->source_count) ||
      aliases(i->prior_source_states,
              sizeof(*i->prior_source_states) * i->prior_source_count))
    return ALIAS;
  if (i->floating_request->candidate_id != r->candidate_id ||
      i->floating_request->model_identity != r->model_identity ||
      i->floating_request->trajectory_identity != r->trajectory_identity ||
      i->floating_request->input_evidence_hash != r->input_evidence_hash)
    return INVALID;
  wm_floating_physical_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 15;
  c.candidate_id = r->candidate_id;
  c.model_identity = r->model_identity;
  c.trajectory_identity = r->trajectory_identity;
  c.input_evidence_hash = r->input_evidence_hash;
  uint32_t sd = wm_evaluate_inverse_dynamics(
      i->dynamics_config, i->bodies, i->body_count, i->dynamics_states,
      i->dynamics_state_count, i->external_wrenches, i->external_wrench_count,
      c.dynamics_results, WM_MAX_DYNAMICS_BODIES, &c.dynamics_summary);
  if (sd)
    return INVALID;
  int ri = root(i->bodies, i->body_count);
  if (ri < 0)
    return INVALID;
  wm_floating_base_request fr = *i->floating_request;
  root_reaction(*i->base, i->bodies[ri], c.dynamics_results[ri],
                fr.articulated_wrench_base_origin_world);
  uint32_t sc = wm_evaluate_floating_contact_feasibility(
      &fr, i->base, i->contacts, i->contact_count, c.contact_results,
      WM_MAX_SUPPORT_CONTACTS, &c.contact_summary);
  if (sc)
    return INVALID;
  wm_actuator_observation ao[WM_MAX_ACTUATORS]{};
  for (uint32_t k = 0; k < i->actuator_count; ++k) {
    const auto &m = i->actuator_models[k];
    int e = effort(c.dynamics_results, i->body_count, m.joint_id),
        s = state(i->dynamics_states, i->dynamics_state_count, m.joint_id);
    if (e < 0 || s < 0)
      return INVALID;
    ao[k].struct_size = sizeof(ao[k]);
    ao[k].abi_version = 10;
    ao[k].actuator_id = m.actuator_id;
    ao[k].joint_id = m.joint_id;
    ao[k].joint_velocity = i->dynamics_states[s].velocity;
    ao[k].required_joint_effort = c.dynamics_results[e].required_effort;
    ao[k].effort_unit = m.effort_unit;
    ao[k].speed_unit = m.speed_unit;
  }
  wm_actuator_request ar{};
  ar.struct_size = sizeof(ar);
  ar.abi_version = 10;
  ar.time_unit = 3;
  ar.proposal_only = 1;
  ar.candidate_id = r->candidate_id;
  ar.model_identity = r->model_identity;
  ar.trajectory_identity = r->trajectory_identity;
  ar.timestamp_s = r->timestamp_s;
  wm_actuator_exposure_state tx[WM_MAX_ACTUATORS]{};
  if (wm_certify_actuator_feasibility(
          &ar, i->actuator_models, i->actuator_count, ao, i->actuator_count,
          i->prior_exposure_states, i->prior_exposure_count, c.actuator_results,
          WM_MAX_ACTUATORS, tx, WM_MAX_ACTUATORS, &c.actuator_summary))
    return INVALID;
  wm_electrothermal_input ei[WM_MAX_ACTUATORS]{};
  for (uint32_t k = 0; k < i->actuator_count; ++k) {
    int a = actuator(c.actuator_results, i->actuator_count,
                     i->electrothermal_models[k].actuator_id),
        am = ambient(i->ambient_inputs, i->ambient_input_count,
                     i->electrothermal_models[k].actuator_id);
    if (a < 0 || am < 0)
      return INVALID;
    ei[k] = i->ambient_inputs[am];
    ei[k].motor_speed = c.actuator_results[a].motor_speed;
    ei[k].motor_effort = c.actuator_results[a].motor_effort;
    ei[k].effort_unit = i->electrothermal_models[k].effort_unit;
    ei[k].speed_unit = i->electrothermal_models[k].speed_unit;
  }
  wm_electrothermal_request er{};
  er.struct_size = sizeof(er);
  er.abi_version = 11;
  er.time_unit = 3;
  er.proposal_only = 1;
  er.candidate_id = r->candidate_id;
  er.model_identity = r->model_identity;
  er.trajectory_identity = r->trajectory_identity;
  er.timestamp_s = r->timestamp_s;
  wm_electrothermal_state tt[WM_MAX_ACTUATORS]{};
  if (wm_evaluate_electrothermal_state(
          &er, i->electrothermal_models, i->electrothermal_model_count,
          i->bus_bounds, i->bus_bound_count, ei, i->actuator_count,
          i->prior_thermal_states, i->prior_thermal_count,
          c.electrothermal_results, WM_MAX_ACTUATORS, tt, WM_MAX_ACTUATORS,
          &c.electrothermal_summary))
    return INVALID;
  wm_source_request sr{};
  sr.struct_size = sizeof(sr);
  sr.abi_version = 13;
  sr.time_unit = 3;
  sr.proposal_only = 1;
  sr.candidate_id = r->candidate_id;
  sr.model_identity = r->model_identity;
  sr.trajectory_identity = r->trajectory_identity;
  sr.input_evidence_hash = r->input_evidence_hash;
  sr.timestamp_s = r->timestamp_s;
  wm_source_state ts[WM_MAX_SHARED_BUSES]{};
  if (wm_evaluate_shared_bus(&sr, i->source_models, i->source_count,
                             c.electrothermal_results, i->actuator_count,
                             i->prior_source_states, i->prior_source_count,
                             c.bus_results, WM_MAX_SHARED_BUSES, ts,
                             WM_MAX_SHARED_BUSES, &c.bus_summary))
    return INVALID;
  uint32_t block = 0;
  if (!c.contact_summary.feasible)
    block |= c.contact_summary.solver_status
                 ? WM_FLOAT_PHYS_BLOCK_CONTACT_SOLVER
                 : WM_FLOAT_PHYS_BLOCK_CONTACT;
  if (!c.actuator_summary.feasible)
    block |= WM_FLOAT_PHYS_BLOCK_ACTUATOR;
  for (uint32_t k = 0; k < i->actuator_count; ++k) {
    if (!c.electrothermal_results[k].current_feasible)
      block |= WM_FLOAT_PHYS_BLOCK_CURRENT;
    if (!c.electrothermal_results[k].voltage_feasible)
      block |= WM_FLOAT_PHYS_BLOCK_VOLTAGE;
    if (!c.electrothermal_results[k].winding_temperature_feasible)
      block |= WM_FLOAT_PHYS_BLOCK_WINDING;
    if (!c.electrothermal_results[k].case_temperature_feasible)
      block |= WM_FLOAT_PHYS_BLOCK_CASE;
  }
  if (!c.bus_summary.feasible)
    block |= WM_FLOAT_PHYS_BLOCK_SOURCE;
  for (uint32_t k = 0; k < i->source_count; ++k)
    if (!c.bus_results[k].soc_feasible)
      block |= WM_FLOAT_PHYS_BLOCK_SOC;
  c.blocking_domains = block;
  c.feasible = block == 0;
  wm_floating_physical_summary ss{};
  ss.struct_size = sizeof(ss);
  ss.abi_version = 15;
  ss.feasible = c.feasible;
  ss.blocking_domains = block;
  ss.domains_evaluated = 5;
  ss.proposal_only = 1;
  ss.candidate_id = r->candidate_id;
  ss.model_identity = r->model_identity;
  ss.trajectory_identity = r->trajectory_identity;
  ss.input_evidence_hash = r->input_evidence_hash;
  ss.state_committed = c.feasible;
  *out = c;
  *sum = ss;
  if (c.feasible) {
    std::memcpy(nx, tx, i->actuator_count * sizeof(*nx));
    std::memcpy(nt, tt, i->actuator_count * sizeof(*nt));
    std::memcpy(ns, ts, i->source_count * sizeof(*ns));
  }
  return 0;
}

extern "C" uint32_t wm_certify_floating_physical_with_prescribed_contacts(
    const wm_floating_physical_request *r, const wm_floating_physical_inputs *i,
    const wm_contact_wrench_result *w, uint32_t nw,
    wm_floating_physical_certificate *out, wm_actuator_exposure_state *nx,
    uint32_t nxcap, wm_electrothermal_state *nt, uint32_t ntcap,
    wm_source_state *ns, uint32_t nscap, wm_floating_physical_summary *sum) {
  if (!r || !i || !w || !out || !nx || !nt || !ns || !sum || nw == 0 ||
      nw != i->contact_count || i->external_wrench_count == 0 ||
      i->external_wrench_count > nw || !i->contacts || !i->external_wrenches)
    return INVALID;
  if (ov(out, sizeof(*out), w, sizeof(*w) * nw) ||
      ov(sum, sizeof(*sum), w, sizeof(*w) * nw) ||
      ov(nx, sizeof(*nx) * nxcap, w, sizeof(*w) * nw) ||
      ov(nt, sizeof(*nt) * ntcap, w, sizeof(*w) * nw) ||
      ov(ns, sizeof(*ns) * nscap, w, sizeof(*w) * nw))
    return ALIAS;
  wm_joint_effort_result loaded[WM_MAX_DYNAMICS_BODIES]{};
  wm_inverse_dynamics_summary loaded_ids{};
  uint32_t z = wm_evaluate_inverse_dynamics(
      i->dynamics_config, i->bodies, i->body_count, i->dynamics_states,
      i->dynamics_state_count, i->external_wrenches, i->external_wrench_count,
      loaded, WM_MAX_DYNAMICS_BODIES, &loaded_ids);
  if (z)
    return INVALID;
  int loaded_root = root(i->bodies, i->body_count);
  if (loaded_root < 0)
    return INVALID;
  wm_floating_base_request downstream_request = *i->floating_request;
  root_reaction(*i->base, i->bodies[loaded_root], loaded[loaded_root],
                downstream_request.articulated_wrench_base_origin_world);
  wm_floating_contact_summary residual{};
  z = wm_validate_prescribed_contact_wrenches(
      &downstream_request, i->base, nullptr, 0, nullptr, 0, &residual);
  if (z)
    return INVALID;
  for (int j = 0; j < 6; ++j)
    downstream_request.external_wrench_base_origin_world[j] +=
        residual.required_wrench_base_origin_world[j];
  wm_floating_physical_inputs downstream = *i;
  downstream.floating_request = &downstream_request;
  downstream.contacts = nullptr;
  downstream.contact_count = 0;
  wm_floating_physical_certificate cert{};
  wm_actuator_exposure_state tx[WM_MAX_ACTUATORS]{};
  wm_electrothermal_state tt[WM_MAX_ACTUATORS]{};
  wm_source_state ts[WM_MAX_SHARED_BUSES]{};
  wm_floating_physical_summary ss{};
  z = wm_certify_floating_physical_feasibility(
      r, &downstream, &cert, tx, WM_MAX_ACTUATORS, tt, WM_MAX_ACTUATORS, ts,
      WM_MAX_SHARED_BUSES, &ss);
  if (z)
    return z;
  wm_joint_effort_result baseline[WM_MAX_DYNAMICS_BODIES]{};
  wm_inverse_dynamics_summary ids{};
  z = wm_evaluate_inverse_dynamics(i->dynamics_config, i->bodies, i->body_count,
                                   i->dynamics_states, i->dynamics_state_count,
                                   nullptr, 0, baseline, WM_MAX_DYNAMICS_BODIES,
                                   &ids);
  if (z)
    return INVALID;
  int ri = root(i->bodies, i->body_count);
  if (ri < 0)
    return INVALID;
  wm_floating_base_request fr = *i->floating_request;
  root_reaction(*i->base, i->bodies[ri], baseline[ri],
                fr.articulated_wrench_base_origin_world);
  wm_floating_contact_summary prescribed{};
  z = wm_validate_prescribed_contact_wrenches(
      &fr, i->base, i->contacts, i->contact_count, w, nw, &prescribed);
  if (z)
    return INVALID;
  cert.contact_summary = prescribed;
  for (uint32_t k = 0; k < nw; ++k)
    cert.contact_results[k] = w[k];
  if (!prescribed.feasible) {
    cert.feasible = 0;
    cert.blocking_domains |= WM_FLOAT_PHYS_BLOCK_CONTACT;
    ss.feasible = 0;
    ss.blocking_domains = cert.blocking_domains;
    ss.state_committed = 0;
  }
  *out = cert;
  *sum = ss;
  if (cert.feasible) {
    std::memcpy(nx, tx, i->actuator_count * sizeof(*nx));
    std::memcpy(nt, tt, i->actuator_count * sizeof(*nt));
    std::memcpy(ns, ts, i->source_count * sizeof(*ns));
  }
  return 0;
}
