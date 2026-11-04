#include "worldmodel_robust_contact_tracking.h"
#include <cmath>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1U, ALIAS = 7U;
bool fin(double x) { return std::isfinite(x) != 0; }
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
int state(const wm_joint_dynamics_state *x, uint32_t n, uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (x[i].joint_id == id)
      return (int)i;
  return -1;
}
int body(const wm_rigid_body *x, uint32_t n, uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (x[i].joint_id == id)
      return (int)i;
  return -1;
}
int disturbance(const wm_tracking_disturbance_scenario &s, uint64_t id) {
  for (uint32_t i = 0; i < s.joint_count; ++i)
    if (s.joint_ids[i] == id)
      return (int)i;
  return -1;
}
int effort(const wm_joint_effort_result *x, uint32_t n, uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (x[i].joint_id == id)
      return (int)i;
  return -1;
}
} // namespace
extern "C" uint32_t
wm_evaluate_robust_contact_tracking(const wm_robust_contact_tracking_request *r,
                                    const wm_robust_contact_tracking_inputs *i,
                                    wm_robust_contact_tracking_certificate *out,
                                    wm_robust_contact_tracking_summary *sum) {
  if (!r || !i || !out || !sum)
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 21 ||
      r->time_unit != 3 || r->proposal_only != 1 || !r->candidate_id ||
      !r->model_identity || !r->trajectory_identity ||
      !r->input_evidence_hash || !fin(r->timestamp_s) ||
      !fin(r->step_duration_s) || r->step_duration_s <= 0 ||
      !fin(r->contraction_factor) || r->contraction_factor < 0 ||
      r->contraction_factor > 1 || !fin(r->numerical_tolerance) ||
      r->numerical_tolerance < 0 || i->struct_size != sizeof(*i) ||
      i->abi_version != 21 || !i->pipeline_request || !i->pipeline_inputs ||
      !i->targets || !i->scenarios || !i->target_count ||
      i->target_count > WM_MAX_DYNAMICS_BODIES || !i->scenario_count ||
      i->scenario_count > WM_MAX_TRACKING_SCENARIOS)
    return INVALID;
  const auto *pr = i->pipeline_request;
  const auto *pi = i->pipeline_inputs;
  if (pr->struct_size != sizeof(*pr) || pr->abi_version != 19 ||
      pr->candidate_id != r->candidate_id ||
      pr->model_identity != r->model_identity ||
      pr->trajectory_identity != r->trajectory_identity ||
      pr->input_evidence_hash != r->input_evidence_hash ||
      pr->timestamp_s != r->timestamp_s || pi->struct_size != sizeof(*pi) ||
      pi->abi_version != 19 || !pi->physical_inputs)
    return INVALID;
  const auto *phys = pi->physical_inputs;
  uint32_t n = i->target_count;
  if (phys->struct_size != sizeof(*phys) || phys->abi_version != 15 ||
      !phys->bodies || !phys->dynamics_states ||
      phys->dynamics_state_count != n || phys->actuator_count != n)
    return INVALID;
  uint32_t active = 0;
  for (uint32_t k = 0; k < phys->body_count; ++k)
    if (phys->bodies[k].joint_type != 0)
      ++active;
  if (active != n)
    return INVALID;
  auto aliases = [&](const void *p, size_t z) {
    return p && (ov(out, sizeof(*out), p, z) || ov(sum, sizeof(*sum), p, z));
  };
#define WM_ALIAS_ARRAY(P, N) aliases((P), sizeof(*(P)) * (N))
  if (aliases(r, sizeof(*r)) || aliases(i, sizeof(*i)) ||
      aliases(pr, sizeof(*pr)) || aliases(pi, sizeof(*pi)) ||
      WM_ALIAS_ARRAY(i->targets, n) ||
      WM_ALIAS_ARRAY(i->scenarios, i->scenario_count) ||
      aliases(phys, sizeof(*phys)) ||
      aliases(pi->compliant_request, sizeof(*pi->compliant_request)) ||
      WM_ALIAS_ARRAY(pi->contact_models, pi->contact_count) ||
      WM_ALIAS_ARRAY(pi->contact_inputs, pi->contact_count) ||
      WM_ALIAS_ARRAY(pi->prior_contact_states, pi->prior_contact_count) ||
      aliases(pi->mobility_certificate, sizeof(*pi->mobility_certificate)) ||
      aliases(pi->mode_policy, sizeof(*pi->mode_policy)) ||
      WM_ALIAS_ARRAY(pi->mode_templates, pi->contact_count) ||
      WM_ALIAS_ARRAY(pi->prior_mode_states, pi->prior_mode_count) ||
      WM_ALIAS_ARRAY(pi->support_geometry, pi->support_count) ||
      WM_ALIAS_ARRAY(pi->contact_body_transforms, pi->transform_count) ||
      aliases(pi->physical_request, sizeof(*pi->physical_request)) ||
      aliases(phys->floating_request, sizeof(*phys->floating_request)) ||
      aliases(phys->base, sizeof(*phys->base)) ||
      WM_ALIAS_ARRAY(phys->contacts, phys->contact_count) ||
      aliases(phys->dynamics_config, sizeof(*phys->dynamics_config)) ||
      WM_ALIAS_ARRAY(phys->bodies, phys->body_count) ||
      WM_ALIAS_ARRAY(phys->dynamics_states, phys->dynamics_state_count) ||
      WM_ALIAS_ARRAY(phys->external_wrenches, phys->external_wrench_count) ||
      WM_ALIAS_ARRAY(phys->actuator_models, phys->actuator_count) ||
      WM_ALIAS_ARRAY(phys->prior_exposure_states, phys->prior_exposure_count) ||
      WM_ALIAS_ARRAY(phys->electrothermal_models,
                     phys->electrothermal_model_count) ||
      WM_ALIAS_ARRAY(phys->bus_bounds, phys->bus_bound_count) ||
      WM_ALIAS_ARRAY(phys->ambient_inputs, phys->ambient_input_count) ||
      WM_ALIAS_ARRAY(phys->prior_thermal_states, phys->prior_thermal_count) ||
      WM_ALIAS_ARRAY(phys->source_models, phys->source_count) ||
      WM_ALIAS_ARRAY(phys->prior_source_states, phys->prior_source_count))
    return ALIAS;
#undef WM_ALIAS_ARRAY
  for (uint32_t s = 0; s < i->scenario_count; ++s) {
    const auto &x = i->scenarios[s];
    if (x.struct_size != sizeof(x) || x.abi_version != 21 || !x.scenario_id ||
        !x.joint_ids || !x.acceleration_disturbances || x.joint_count != n ||
        x.acceleration_unit != 12)
      return INVALID;
    for (uint32_t q = 0; q < s; ++q)
      if (i->scenarios[q].scenario_id == x.scenario_id)
        return INVALID;
    if (aliases(x.joint_ids, sizeof(*x.joint_ids) * n) ||
        aliases(x.acceleration_disturbances,
                sizeof(*x.acceleration_disturbances) * n))
      return ALIAS;
    for (uint32_t q = 0; q < n; ++q) {
      if (!x.joint_ids[q] || !fin(x.acceleration_disturbances[q]))
        return INVALID;
      for (uint32_t z = 0; z < q; ++z)
        if (x.joint_ids[z] == x.joint_ids[q])
          return INVALID;
    }
  }
  for (uint32_t k = 0; k < n; ++k) {
    const auto &t = i->targets[k];
    if (t.struct_size != sizeof(t) || t.abi_version != 20 || !t.joint_id ||
        !fin(t.target_position) || !fin(t.target_velocity) ||
        !fin(t.target_acceleration) || !fin(t.position_gain) ||
        t.position_gain <= 0 || !fin(t.velocity_gain) || t.velocity_gain <= 0 ||
        !fin(t.maximum_absolute_acceleration) ||
        t.maximum_absolute_acceleration <= 0 ||
        !fin(t.maximum_absolute_velocity) || t.maximum_absolute_velocity <= 0 ||
        t.time_unit != 3)
      return INVALID;
    for (uint32_t q = 0; q < k; ++q)
      if (i->targets[q].joint_id == t.joint_id)
        return INVALID;
    int si = state(phys->dynamics_states, n, t.joint_id),
        bi = body(phys->bodies, phys->body_count, t.joint_id);
    if (si < 0 || bi < 0)
      return INVALID;
    const auto &b = phys->bodies[bi];
    const auto &q = phys->dynamics_states[si];
    if (b.struct_size != sizeof(b) || b.abi_version != 9 || b.joint_type == 0 ||
        b.coordinate_unit != t.coordinate_unit || q.struct_size != sizeof(q) ||
        q.abi_version != 9 || q.coordinate_unit != t.coordinate_unit ||
        q.time_unit != 3 || !fin(q.position) || !fin(q.velocity) ||
        !fin(q.acceleration))
      return INVALID;
    for (uint32_t s = 0; s < i->scenario_count; ++s)
      if (disturbance(i->scenarios[s], t.joint_id) < 0)
        return INVALID;
  }
  std::memset(out, 0, sizeof(*out));
  out->struct_size = sizeof(*out);
  out->abi_version = 21;
  out->scenario_count = i->scenario_count;
  out->candidate_id = r->candidate_id;
  out->model_identity = r->model_identity;
  out->trajectory_identity = r->trajectory_identity;
  out->input_evidence_hash = r->input_evidence_hash;
  out->worst_contraction_residual = -INFINITY;
  uint32_t feasible = 0;
  for (uint32_t s = 0; s < i->scenario_count; ++s) {
    auto &z = out->scenarios[s];
    const auto &sc = i->scenarios[s];
    z.struct_size = sizeof(z);
    z.abi_version = 21;
    z.scenario_id = sc.scenario_id;
    wm_joint_dynamics_state candidate[WM_MAX_DYNAMICS_BODIES]{};
    std::memcpy(candidate, phys->dynamics_states, n * sizeof(*candidate));
    bool track = true;
    for (uint32_t k = 0; k < n; ++k) {
      const auto &t = i->targets[k];
      if (t.struct_size != sizeof(t) || t.abi_version != 20 || !t.joint_id ||
          !fin(t.target_position) || !fin(t.target_velocity) ||
          !fin(t.target_acceleration) || !fin(t.position_gain) ||
          t.position_gain <= 0 || !fin(t.velocity_gain) ||
          t.velocity_gain <= 0 || !fin(t.maximum_absolute_acceleration) ||
          t.maximum_absolute_acceleration <= 0 ||
          !fin(t.maximum_absolute_velocity) ||
          t.maximum_absolute_velocity <= 0 || t.time_unit != 3)
        return INVALID;
      for (uint32_t q = 0; q < k; ++q)
        if (i->targets[q].joint_id == t.joint_id)
          return INVALID;
      int si = state(phys->dynamics_states, n, t.joint_id),
          bi = body(phys->bodies, phys->body_count, t.joint_id),
          di = disturbance(sc, t.joint_id);
      if (si < 0 || bi < 0 || di < 0 || phys->bodies[bi].joint_type == 0 ||
          phys->dynamics_states[si].coordinate_unit != t.coordinate_unit)
        return INVALID;
      const auto &q = phys->dynamics_states[si];
      double ep = t.target_position - q.position,
             ev = t.target_velocity - q.velocity,
             a = t.target_acceleration + t.position_gain * ep +
                 t.velocity_gain * ev + sc.acceleration_disturbances[di],
             qp = q.position + r->step_duration_s * q.velocity +
                  .5 * r->step_duration_s * r->step_duration_s * a,
             vp = q.velocity + r->step_duration_s * a,
             v0 = .5 * (t.position_gain * ep * ep + ev * ev),
             e1 = t.target_position - qp, e2 = t.target_velocity - vp,
             v1 = .5 * (t.position_gain * e1 * e1 + e2 * e2),
             ar = std::fabs(a) / t.maximum_absolute_acceleration,
             vr = std::fabs(vp) / t.maximum_absolute_velocity;
      z.initial_lyapunov += v0;
      z.predicted_lyapunov += v1;
      z.maximum_acceleration_ratio =
          std::fmax(z.maximum_acceleration_ratio, ar);
      z.maximum_velocity_ratio = std::fmax(z.maximum_velocity_ratio, vr);
      candidate[si].acceleration = a;
      auto &j = z.joints[k];
      j.struct_size = sizeof(j);
      j.abi_version = 20;
      j.joint_id = t.joint_id;
      j.position_error = ep;
      j.velocity_error = ev;
      j.proposed_acceleration = a;
      j.predicted_position = qp;
      j.predicted_velocity = vp;
      j.initial_lyapunov = v0;
      j.predicted_lyapunov = v1;
      j.acceleration_ratio = ar;
      j.velocity_ratio = vr;
      j.coordinate_unit = t.coordinate_unit;
      if (ar > 1 || vr > 1)
        track = false;
    }
    z.contraction_residual = z.predicted_lyapunov -
                             r->contraction_factor * z.initial_lyapunov -
                             r->numerical_tolerance;
    if (z.contraction_residual > 0)
      track = false;
    z.tracking_feasible = track;
    if (track) {
      wm_floating_physical_inputs fp = *phys;
      fp.dynamics_states = candidate;
      fp.dynamics_state_count = n;
      wm_contact_load_pipeline_inputs li = *pi;
      li.physical_inputs = &fp;
      wm_compliant_contact_state nc[WM_MAX_COUPLED_CONTACTS]{};
      wm_contact_mode_state nm[WM_MAX_COUPLED_CONTACTS]{};
      wm_actuator_exposure_state nx[WM_MAX_ACTUATORS]{};
      wm_electrothermal_state nt[WM_MAX_ACTUATORS]{};
      wm_source_state ns[WM_MAX_SHARED_BUSES]{};
      wm_contact_load_pipeline_summary ps{};
      uint32_t rc = wm_evaluate_contact_load_pipeline(
          pr, &li, &z.pipeline_certificate, nc, WM_MAX_COUPLED_CONTACTS, nm,
          WM_MAX_COUPLED_CONTACTS, nx, WM_MAX_ACTUATORS, nt, WM_MAX_ACTUATORS,
          ns, WM_MAX_SHARED_BUSES, &ps);
      if (rc)
        return rc;
      z.physical_feasible = ps.feasible;
      if (ps.feasible) {
        ++feasible;
        for (uint32_t k = 0; k < n; ++k) {
          int ei = effort(
              z.pipeline_certificate.physical_certificate.dynamics_results,
              phys->body_count, z.joints[k].joint_id);
          if (ei < 0)
            return INVALID;
          z.joints[k].required_effort =
              z.pipeline_certificate.physical_certificate.dynamics_results[ei]
                  .required_effort;
          z.joints[k].physical_feasible = 1;
          z.maximum_absolute_effort =
              std::fmax(z.maximum_absolute_effort,
                        std::fabs(z.joints[k].required_effort));
        }
      }
    }
    if (z.contraction_residual > out->worst_contraction_residual ||
        (z.contraction_residual == out->worst_contraction_residual &&
         z.scenario_id < out->limiting_scenario_id)) {
      out->worst_contraction_residual = z.contraction_residual;
      out->limiting_scenario_id = z.scenario_id;
    }
    out->worst_acceleration_ratio =
        std::fmax(out->worst_acceleration_ratio, z.maximum_acceleration_ratio);
    out->worst_velocity_ratio =
        std::fmax(out->worst_velocity_ratio, z.maximum_velocity_ratio);
  }
  out->robust_feasible = feasible == i->scenario_count;
  wm_robust_contact_tracking_summary x{};
  x.struct_size = sizeof(x);
  x.abi_version = 21;
  x.robust_feasible = out->robust_feasible;
  x.scenario_count = i->scenario_count;
  x.feasible_count = feasible;
  x.state_committed = 0;
  x.proposal_only = 1;
  x.candidate_id = r->candidate_id;
  x.model_identity = r->model_identity;
  x.trajectory_identity = r->trajectory_identity;
  x.input_evidence_hash = r->input_evidence_hash;
  x.limiting_scenario_id = out->limiting_scenario_id;
  x.worst_contraction_residual = out->worst_contraction_residual;
  x.worst_acceleration_ratio = out->worst_acceleration_ratio;
  x.worst_velocity_ratio = out->worst_velocity_ratio;
  *sum = x;
  return 0;
}
