#include "worldmodel_physical_certificate.h"
#include <cmath>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, CAPACITY = 2, ALIAS = 7;
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
int find_joint(const wm_joint_dynamics_state *s, uint32_t n, uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (s[i].joint_id == id)
      return (int)i;
  return -1;
}
int find_effort(const wm_joint_effort_result *s, uint32_t n, uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (s[i].joint_id == id)
      return (int)i;
  return -1;
}
int find_ambient(const wm_electrothermal_input *s, uint32_t n, uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (s[i].actuator_id == id)
      return (int)i;
  return -1;
}
} // namespace
extern "C" uint32_t wm_certify_physical_feasibility(
    const wm_physical_request *r, const wm_physical_inputs *i,
    wm_physical_certificate *out, wm_actuator_exposure_state *nx,
    uint32_t nxcap, wm_electrothermal_state *nt, uint32_t ntcap,
    wm_physical_summary *sum) {
  if (!r || !i || !out || !nx || !nt || !sum || r->struct_size != sizeof(*r) ||
      r->abi_version != 12 || r->proposal_only != 1 ||
      !std::isfinite(r->timestamp_s) || r->input_evidence_hash == 0 ||
      i->struct_size != sizeof(*i) || i->abi_version != 12)
    return INVALID;
  if (i->actuator_count == 0 || i->actuator_count > 32 ||
      i->electrothermal_model_count != i->actuator_count ||
      i->ambient_input_count != i->actuator_count ||
      nxcap < i->actuator_count || ntcap < i->actuator_count)
    return CAPACITY;
  auto aliases_output = [&](const void *p, size_t n) {
    return p &&
           (ov(out, sizeof(*out), p, n) || ov(nx, sizeof(*nx) * nxcap, p, n) ||
            ov(nt, sizeof(*nt) * ntcap, p, n) || ov(sum, sizeof(*sum), p, n));
  };
  if (aliases_output(r, sizeof(*r)) || aliases_output(i, sizeof(*i)) ||
      ov(out, sizeof(*out), nx, sizeof(*nx) * nxcap) ||
      ov(out, sizeof(*out), nt, sizeof(*nt) * ntcap) ||
      ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(nx, sizeof(*nx) * nxcap, nt, sizeof(*nt) * ntcap) ||
      ov(nx, sizeof(*nx) * nxcap, sum, sizeof(*sum)) ||
      ov(nt, sizeof(*nt) * ntcap, sum, sizeof(*sum)))
    return ALIAS;
  if (aliases_output(i->kinematics_config, sizeof(*i->kinematics_config)) ||
      aliases_output(i->cover_request, sizeof(*i->cover_request)) ||
      aliases_output(i->filter_config, sizeof(*i->filter_config)) ||
      aliases_output(i->joints, sizeof(*i->joints) * i->joint_count) ||
      aliases_output(i->links, sizeof(*i->links) * i->link_count) ||
      aliases_output(i->trajectory,
                     sizeof(*i->trajectory) * i->trajectory_count) ||
      aliases_output(i->obstacles, sizeof(*i->obstacles) * i->obstacle_count) ||
      aliases_output(i->exemptions,
                     sizeof(*i->exemptions) * i->exemption_count) ||
      aliases_output(i->rate_request, sizeof(*i->rate_request)) ||
      aliases_output(i->rate_limits,
                     sizeof(*i->rate_limits) * i->rate_limit_count) ||
      aliases_output(i->dynamics_config, sizeof(*i->dynamics_config)) ||
      aliases_output(i->bodies, sizeof(*i->bodies) * i->body_count) ||
      aliases_output(i->dynamics_states,
                     sizeof(*i->dynamics_states) * i->dynamics_state_count) ||
      aliases_output(i->external_wrenches, sizeof(*i->external_wrenches) *
                                               i->external_wrench_count) ||
      aliases_output(i->actuator_models,
                     sizeof(*i->actuator_models) * i->actuator_count) ||
      aliases_output(i->prior_exposure_states,
                     sizeof(*i->prior_exposure_states) *
                         i->prior_exposure_count) ||
      aliases_output(i->electrothermal_models,
                     sizeof(*i->electrothermal_models) *
                         i->electrothermal_model_count) ||
      aliases_output(i->buses, sizeof(*i->buses) * i->bus_count) ||
      aliases_output(i->ambient_inputs,
                     sizeof(*i->ambient_inputs) * i->ambient_input_count) ||
      aliases_output(i->prior_thermal_states,
                     sizeof(*i->prior_thermal_states) * i->prior_thermal_count))
    return ALIAS;
  if (!i->rate_request || i->rate_request->candidate_id != r->candidate_id ||
      i->rate_request->model_identity != r->model_identity ||
      i->rate_request->trajectory_identity != r->trajectory_identity)
    return INVALID;
  wm_physical_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 12;
  c.candidate_id = r->candidate_id;
  c.model_identity = r->model_identity;
  c.trajectory_identity = r->trajectory_identity;
  c.input_evidence_hash = r->input_evidence_hash;
  c.geometry.struct_size = sizeof(c.geometry);
  c.geometry.abi_version = WM_UNIFIED_CERTIFICATE_ABI_VERSION;
  c.geometry_summary.struct_size = sizeof(c.geometry_summary);
  c.geometry_summary.abi_version = WM_UNIFIED_CERTIFICATE_ABI_VERSION;
  c.rate.struct_size = sizeof(c.rate);
  c.rate.abi_version = WM_RATE_FEASIBILITY_ABI_VERSION;
  uint32_t sg = wm_certify_joint_trajectory_geometry(
      i->kinematics_config, i->cover_request, i->filter_config, i->joints,
      i->joint_count, i->links, i->link_count, i->trajectory,
      i->trajectory_count, i->obstacles, i->obstacle_count, i->exemptions,
      i->exemption_count, r->model_identity, r->trajectory_identity,
      &c.geometry, &c.geometry_summary);
  uint32_t sr = wm_certify_joint_rates(
      i->rate_request, i->joints, i->joint_count, i->trajectory,
      i->trajectory_count, i->rate_limits, i->rate_limit_count, &c.rate);
  uint32_t sd = wm_evaluate_inverse_dynamics(
      i->dynamics_config, i->bodies, i->body_count, i->dynamics_states,
      i->dynamics_state_count, i->external_wrenches, i->external_wrench_count,
      c.dynamics_results, 32, &c.dynamics_summary);
  if (sg || sr || sd)
    return INVALID;
  wm_actuator_observation ao[32]{};
  for (uint32_t k = 0; k < i->actuator_count; ++k) {
    const auto &m = i->actuator_models[k];
    int e = find_effort(c.dynamics_results, i->body_count, m.joint_id),
        s = find_joint(i->dynamics_states, i->dynamics_state_count, m.joint_id);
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
  wm_actuator_exposure_state tx[32]{};
  uint32_t sa = wm_certify_actuator_feasibility(
      &ar, i->actuator_models, i->actuator_count, ao, i->actuator_count,
      i->prior_exposure_states, i->prior_exposure_count, c.actuator_results, 32,
      tx, 32, &c.actuator_summary);
  if (sa)
    return INVALID;
  wm_electrothermal_input ei[32]{};
  for (uint32_t k = 0; k < i->actuator_count; ++k) {
    const auto &m = i->electrothermal_models[k];
    int a = -1;
    for (uint32_t j = 0; j < i->actuator_count; ++j)
      if (c.actuator_results[j].actuator_id == m.actuator_id)
        a = (int)j;
    int amb =
        find_ambient(i->ambient_inputs, i->ambient_input_count, m.actuator_id);
    if (a < 0 || amb < 0)
      return INVALID;
    ei[k] = i->ambient_inputs[amb];
    ei[k].motor_speed = c.actuator_results[a].motor_speed;
    ei[k].motor_effort = c.actuator_results[a].motor_effort;
    ei[k].effort_unit = m.effort_unit;
    ei[k].speed_unit = m.speed_unit;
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
  wm_electrothermal_state tt[32]{};
  uint32_t se = wm_evaluate_electrothermal_state(
      &er, i->electrothermal_models, i->electrothermal_model_count, i->buses,
      i->bus_count, ei, i->actuator_count, i->prior_thermal_states,
      i->prior_thermal_count, c.electrothermal_results, 32, tt, 32,
      &c.electrothermal_summary);
  if (se)
    return INVALID;
  uint32_t block = 0;
  if (c.geometry.blocking_domain & 1)
    block |= 1;
  if (c.geometry.blocking_domain & 2)
    block |= 2;
  if (!c.rate.feasible)
    block |= 4;
  if (!c.actuator_summary.feasible)
    block |= 16;
  for (uint32_t k = 0; k < i->actuator_count; ++k) {
    if (!c.electrothermal_results[k].current_feasible)
      block |= 32;
    if (!c.electrothermal_results[k].voltage_feasible)
      block |= 64;
    if (!c.electrothermal_results[k].winding_temperature_feasible)
      block |= 128;
    if (!c.electrothermal_results[k].case_temperature_feasible)
      block |= 256;
  }
  c.blocking_domains = block;
  c.feasible = block == 0;
  wm_physical_summary ss{};
  ss.struct_size = sizeof(ss);
  ss.abi_version = 12;
  ss.feasible = c.feasible;
  ss.blocking_domains = block;
  ss.domains_evaluated = 5;
  ss.proposal_only = 1;
  ss.candidate_id = r->candidate_id;
  ss.model_identity = r->model_identity;
  ss.trajectory_identity = r->trajectory_identity;
  ss.input_evidence_hash = r->input_evidence_hash;
  *out = c;
  *sum = ss;
  if (c.feasible) {
    std::memcpy(nx, tx, i->actuator_count * sizeof(*nx));
    std::memcpy(nt, tt, i->actuator_count * sizeof(*nt));
  }
  return 0;
}
