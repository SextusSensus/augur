#include "worldmodel_state_reconciliation.h"
#include <cmath>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1U, CAPACITY = 2U, ALIAS = 7U;
bool fin(double x) { return std::isfinite(x) != 0; }
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
int by(const wm_joint_dynamics_state *x, uint32_t n, uint64_t id) {
  for (uint32_t k = 0; k < n; ++k)
    if (x[k].joint_id == id)
      return (int)k;
  return -1;
}
int by(const wm_compliant_contact_state *x, uint32_t n, uint64_t id) {
  for (uint32_t k = 0; k < n; ++k)
    if (x[k].contact_id == id)
      return (int)k;
  return -1;
}
int by(const wm_contact_mode_state *x, uint32_t n, uint64_t id) {
  for (uint32_t k = 0; k < n; ++k)
    if (x[k].contact_id == id)
      return (int)k;
  return -1;
}
int by(const wm_actuator_exposure_state *x, uint32_t n, uint64_t id) {
  for (uint32_t k = 0; k < n; ++k)
    if (x[k].actuator_id == id)
      return (int)k;
  return -1;
}
int by(const wm_electrothermal_state *x, uint32_t n, uint64_t id) {
  for (uint32_t k = 0; k < n; ++k)
    if (x[k].actuator_id == id)
      return (int)k;
  return -1;
}
int by(const wm_source_state *x, uint32_t n, uint64_t id) {
  for (uint32_t k = 0; k < n; ++k)
    if (x[k].source_id == id)
      return (int)k;
  return -1;
}
void score(double observed, double predicted, double tolerance,
           uint32_t component, uint64_t entity, double &maximum,
           uint32_t &limiting, uint64_t &limiting_entity) {
  double z = std::fabs(observed - predicted) / tolerance;
  if (z > maximum) {
    maximum = z;
    limiting = component;
    limiting_entity = entity;
  }
}
} // namespace
extern "C" uint32_t wm_reconcile_observed_state(
    const wm_state_reconciliation_request *r,
    const wm_state_reconciliation_inputs *i,
    wm_state_reconciliation_certificate *out, wm_joint_dynamics_state *nj,
    uint32_t njcap, wm_compliant_contact_state *nc, uint32_t nccap,
    wm_contact_mode_state *nm, uint32_t nmcap, wm_actuator_exposure_state *nx,
    uint32_t nxcap, wm_electrothermal_state *nt, uint32_t ntcap,
    wm_source_state *ns, uint32_t nscap, wm_state_reconciliation_summary *sum) {
  if (!r || !i || !out || !nj || !nc || !nm || !nx || !nt || !ns || !sum)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 22 ||
      r->time_unit != 3 || r->proposal_only != 1 || !r->observation_id ||
      !r->candidate_id || !r->model_identity || !r->trajectory_identity ||
      !r->input_evidence_hash || !fin(r->joint_observation_timestamp_s) ||
      !fin(r->resource_observation_timestamp_s) ||
      !fin(r->timestamp_tolerance_s) || r->timestamp_tolerance_s < 0 ||
      !fin(r->ambiguity_margin) || r->ambiguity_margin < 0)
    return INVALID;
  const double tol[] = {
      r->joint_position_tolerance, r->joint_velocity_tolerance,
      r->contact_state_tolerance,  r->mode_dwell_tolerance,
      r->exposure_tolerance_s,     r->thermal_tolerance_c,
      r->source_soc_tolerance,     r->source_voltage_tolerance_v};
  for (double z : tol)
    if (!fin(z) || z <= 0)
      return INVALID;
  if (i->struct_size != sizeof(*i) || i->abi_version != 22 ||
      !i->robust_request || !i->robust_inputs || !i->robust_certificate ||
      !i->observed_joints || !i->observed_contacts || !i->observed_modes ||
      !i->observed_exposures || !i->observed_thermal || !i->observed_sources)
    return INVALID;
  const auto *rr = i->robust_request;
  const auto *ri = i->robust_inputs;
  const auto *rc = i->robust_certificate;
  if (rr->struct_size != sizeof(*rr) || rr->abi_version != 21 ||
      ri->struct_size != sizeof(*ri) || ri->abi_version != 21 ||
      rc->struct_size != sizeof(*rc) || rc->abi_version != 21 ||
      !rc->robust_feasible || rc->scenario_count != ri->scenario_count ||
      r->candidate_id != rr->candidate_id ||
      r->model_identity != rr->model_identity ||
      r->trajectory_identity != rr->trajectory_identity ||
      r->input_evidence_hash != rr->input_evidence_hash)
    return INVALID;
  if (!ri->pipeline_inputs || !ri->pipeline_inputs->physical_inputs)
    return INVALID;
  const auto *pi = ri->pipeline_inputs;
  const auto *phys = pi->physical_inputs;
  if (std::fabs(r->joint_observation_timestamp_s -
                (rr->timestamp_s + rr->step_duration_s)) >
          r->timestamp_tolerance_s ||
      std::fabs(r->resource_observation_timestamp_s -
                ri->pipeline_request->timestamp_s) > r->timestamp_tolerance_s)
    return INVALID;
  uint32_t jn = ri->target_count, cn = pi->contact_count,
           an = phys->actuator_count, sn = phys->source_count;
  if (i->joint_count != jn || i->contact_count != cn || i->mode_count != cn ||
      i->exposure_count != an || i->thermal_count != an ||
      i->source_count != sn)
    return INVALID;
  if (njcap < jn || nccap < cn || nmcap < cn || nxcap < an || ntcap < an ||
      nscap < sn)
    return CAPACITY;
  const void *op[] = {out, nj, nc, nm, nx, nt, ns, sum};
  const size_t oz[] = {sizeof(*out),        sizeof(*nj) * njcap,
                       sizeof(*nc) * nccap, sizeof(*nm) * nmcap,
                       sizeof(*nx) * nxcap, sizeof(*nt) * ntcap,
                       sizeof(*ns) * nscap, sizeof(*sum)};
  for (int a = 0; a < 8; ++a)
    for (int b = a + 1; b < 8; ++b)
      if (ov(op[a], oz[a], op[b], oz[b]))
        return ALIAS;
  auto alias = [&](const void *p, size_t z) {
    if (!p)
      return false;
    for (int a = 0; a < 8; ++a)
      if (ov(op[a], oz[a], p, z))
        return true;
    return false;
  };
#define WM_ALIAS_ARRAY(P, N) alias((P), sizeof(*(P)) * (N))
  if (alias(r, sizeof(*r)) || alias(i, sizeof(*i)) || alias(rr, sizeof(*rr)) ||
      alias(ri, sizeof(*ri)) || alias(rc, sizeof(*rc)) ||
      WM_ALIAS_ARRAY(ri->targets, jn) ||
      WM_ALIAS_ARRAY(ri->scenarios, ri->scenario_count) ||
      alias(ri->pipeline_request, sizeof(*ri->pipeline_request)) ||
      alias(pi, sizeof(*pi)) ||
      alias(pi->compliant_request, sizeof(*pi->compliant_request)) ||
      WM_ALIAS_ARRAY(pi->contact_models, pi->contact_count) ||
      WM_ALIAS_ARRAY(pi->contact_inputs, pi->contact_count) ||
      WM_ALIAS_ARRAY(pi->prior_contact_states, pi->prior_contact_count) ||
      alias(pi->mobility_certificate, sizeof(*pi->mobility_certificate)) ||
      alias(pi->mode_policy, sizeof(*pi->mode_policy)) ||
      WM_ALIAS_ARRAY(pi->mode_templates, pi->contact_count) ||
      WM_ALIAS_ARRAY(pi->prior_mode_states, pi->prior_mode_count) ||
      WM_ALIAS_ARRAY(pi->support_geometry, pi->support_count) ||
      WM_ALIAS_ARRAY(pi->contact_body_transforms, pi->transform_count) ||
      alias(pi->physical_request, sizeof(*pi->physical_request)) ||
      alias(phys, sizeof(*phys)) ||
      alias(phys->floating_request, sizeof(*phys->floating_request)) ||
      alias(phys->base, sizeof(*phys->base)) ||
      WM_ALIAS_ARRAY(phys->contacts, phys->contact_count) ||
      alias(phys->dynamics_config, sizeof(*phys->dynamics_config)) ||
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
      WM_ALIAS_ARRAY(phys->prior_source_states, phys->prior_source_count) ||
      WM_ALIAS_ARRAY(i->observed_joints, jn) ||
      WM_ALIAS_ARRAY(i->observed_contacts, cn) ||
      WM_ALIAS_ARRAY(i->observed_modes, cn) ||
      WM_ALIAS_ARRAY(i->observed_exposures, an) ||
      WM_ALIAS_ARRAY(i->observed_thermal, an) ||
      WM_ALIAS_ARRAY(i->observed_sources, sn))
    return ALIAS;
  for (uint32_t s = 0; s < ri->scenario_count; ++s)
    if (WM_ALIAS_ARRAY(ri->scenarios[s].joint_ids,
                       ri->scenarios[s].joint_count) ||
        WM_ALIAS_ARRAY(ri->scenarios[s].acceleration_disturbances,
                       ri->scenarios[s].joint_count))
      return ALIAS;
#undef WM_ALIAS_ARRAY
  wm_robust_contact_tracking_certificate verified{};
  wm_robust_contact_tracking_summary verified_summary{};
  uint32_t verify_rc =
      wm_evaluate_robust_contact_tracking(rr, ri, &verified, &verified_summary);
  if (verify_rc)
    return verify_rc;
  if (std::memcmp(&verified, rc, sizeof(verified)) != 0 ||
      !verified_summary.robust_feasible)
    return INVALID;
  for (uint32_t a = 0; a < jn; ++a) {
    const auto &z = i->observed_joints[a];
    int prior =
        by(phys->dynamics_states, phys->dynamics_state_count, z.joint_id);
    if (z.struct_size != sizeof(z) || z.abi_version != 9 || !z.joint_id ||
        z.time_unit != 3 || !fin(z.position) || !fin(z.velocity) ||
        !fin(z.acceleration) || prior < 0 ||
        z.coordinate_unit != phys->dynamics_states[prior].coordinate_unit)
      return INVALID;
    for (uint32_t b = 0; b < a; ++b)
      if (i->observed_joints[b].joint_id == z.joint_id)
        return INVALID;
  }
  for (uint32_t a = 0; a < cn; ++a) {
    const auto &c = i->observed_contacts[a];
    const auto &m = i->observed_modes[a];
    int pc =
            by(pi->prior_contact_states, pi->prior_contact_count, c.contact_id),
        pm = by(pi->prior_mode_states, pi->prior_mode_count, m.contact_id);
    if (c.struct_size != sizeof(c) || c.abi_version != 18 || !c.initialized ||
        !c.contact_id || !fin(c.timestamp_s) ||
        std::fabs(c.timestamp_s - r->resource_observation_timestamp_s) >
            r->timestamp_tolerance_s ||
        !fin(c.normal_deformation_m) || c.normal_deformation_m < 0 ||
        !fin(c.tangent_elastic_displacement_m[0]) ||
        !fin(c.tangent_elastic_displacement_m[1]) ||
        !fin(c.cumulative_plastic_slip_m) || c.cumulative_plastic_slip_m < 0 ||
        !fin(c.stored_energy_j) || c.stored_energy_j < 0 ||
        !fin(c.cumulative_dissipation_j) || c.cumulative_dissipation_j < 0 ||
        m.struct_size != sizeof(m) || m.abi_version != 16 || !m.initialized ||
        !m.contact_id || !fin(m.timestamp_s) ||
        std::fabs(m.timestamp_s - r->resource_observation_timestamp_s) >
            r->timestamp_tolerance_s ||
        !fin(m.dwell_s) || m.dwell_s < 0 || pc < 0 || pm < 0 ||
        c.cumulative_plastic_slip_m <
            pi->prior_contact_states[pc].cumulative_plastic_slip_m ||
        c.cumulative_dissipation_j <
            pi->prior_contact_states[pc].cumulative_dissipation_j)
      return INVALID;
    for (uint32_t b = 0; b < a; ++b)
      if (i->observed_contacts[b].contact_id == c.contact_id ||
          i->observed_modes[b].contact_id == m.contact_id)
        return INVALID;
  }
  for (uint32_t a = 0; a < an; ++a) {
    const auto &x = i->observed_exposures[a];
    const auto &t = i->observed_thermal[a];
    int px = by(phys->prior_exposure_states, phys->prior_exposure_count,
                x.actuator_id),
        pt = by(phys->prior_thermal_states, phys->prior_thermal_count,
                t.actuator_id);
    if (x.struct_size != sizeof(x) || x.abi_version != 10 || !x.initialized ||
        !x.actuator_id || !fin(x.last_timestamp_s) ||
        std::fabs(x.last_timestamp_s - r->resource_observation_timestamp_s) >
            r->timestamp_tolerance_s ||
        !fin(x.peak_exposure_s) || x.peak_exposure_s < 0 ||
        t.struct_size != sizeof(t) || t.abi_version != 11 || !t.initialized ||
        !t.actuator_id || !fin(t.timestamp_s) ||
        std::fabs(t.timestamp_s - r->resource_observation_timestamp_s) >
            r->timestamp_tolerance_s ||
        !fin(t.winding_temperature_c) || !fin(t.case_temperature_c) || px < 0 ||
        pt < 0 ||
        x.peak_exposure_s < phys->prior_exposure_states[px].peak_exposure_s)
      return INVALID;
    for (uint32_t b = 0; b < a; ++b)
      if (i->observed_exposures[b].actuator_id == x.actuator_id ||
          i->observed_thermal[b].actuator_id == t.actuator_id)
        return INVALID;
  }
  for (uint32_t a = 0; a < sn; ++a) {
    const auto &s = i->observed_sources[a];
    int ps =
        by(phys->prior_source_states, phys->prior_source_count, s.source_id);
    if (s.struct_size != sizeof(s) || s.abi_version != 13 || !s.initialized ||
        !s.source_id || !s.bus_id || !fin(s.timestamp_s) ||
        std::fabs(s.timestamp_s - r->resource_observation_timestamp_s) >
            r->timestamp_tolerance_s ||
        !fin(s.state_of_charge) || s.state_of_charge < 0 ||
        s.state_of_charge > 1 || !fin(s.bus_voltage_v) || s.bus_voltage_v < 0 ||
        ps < 0 || s.bus_id != phys->prior_source_states[ps].bus_id)
      return INVALID;
    for (uint32_t b = 0; b < a; ++b)
      if (i->observed_sources[b].source_id == s.source_id)
        return INVALID;
  }
  wm_state_reconciliation_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 22;
  c.observation_id = r->observation_id;
  c.candidate_id = r->candidate_id;
  c.model_identity = r->model_identity;
  c.trajectory_identity = r->trajectory_identity;
  c.input_evidence_hash = r->input_evidence_hash;
  c.scenario_count = ri->scenario_count;
  c.joint_count = jn;
  c.contact_count = cn;
  c.actuator_count = an;
  c.source_count = sn;
  c.best_score = INFINITY;
  c.second_score = INFINITY;
  for (uint32_t si = 0; si < ri->scenario_count; ++si) {
    auto &z = c.scenarios[si];
    z.struct_size = sizeof(z);
    z.abi_version = 22;
    z.scenario_id = rc->scenarios[si].scenario_id;
    wm_joint_dynamics_state candidate[WM_MAX_DYNAMICS_BODIES]{};
    std::memcpy(candidate, phys->dynamics_states, jn * sizeof(*candidate));
    double mx = 0;
    uint32_t lc = 0;
    uint64_t le = 0;
    for (uint32_t q = 0; q < jn; ++q) {
      const auto &pj = rc->scenarios[si].joints[q];
      int ci = by(candidate, jn, pj.joint_id),
          oi = by(i->observed_joints, jn, pj.joint_id);
      if (ci < 0 || oi < 0)
        return INVALID;
      candidate[ci].position = pj.predicted_position;
      candidate[ci].velocity = pj.predicted_velocity;
      candidate[ci].acceleration = pj.proposed_acceleration;
      score(i->observed_joints[oi].position, pj.predicted_position,
            r->joint_position_tolerance, 1, pj.joint_id, mx, lc, le);
      score(i->observed_joints[oi].velocity, pj.predicted_velocity,
            r->joint_velocity_tolerance, 2, pj.joint_id, mx, lc, le);
    }
    wm_floating_physical_inputs fp = *phys;
    fp.dynamics_states = candidate;
    fp.dynamics_state_count = jn;
    wm_contact_load_pipeline_inputs li = *pi;
    li.physical_inputs = &fp;
    wm_contact_load_pipeline_certificate pc{};
    wm_compliant_contact_state xc[WM_MAX_COUPLED_CONTACTS]{};
    wm_contact_mode_state xm[WM_MAX_COUPLED_CONTACTS]{};
    wm_actuator_exposure_state xx[WM_MAX_ACTUATORS]{};
    wm_electrothermal_state xt[WM_MAX_ACTUATORS]{};
    wm_source_state xs[WM_MAX_SHARED_BUSES]{};
    wm_contact_load_pipeline_summary ps{};
    uint32_t e = wm_evaluate_contact_load_pipeline(
        ri->pipeline_request, &li, &pc, xc, WM_MAX_COUPLED_CONTACTS, xm,
        WM_MAX_COUPLED_CONTACTS, xx, WM_MAX_ACTUATORS, xt, WM_MAX_ACTUATORS, xs,
        WM_MAX_SHARED_BUSES, &ps);
    if (e)
      return e;
    if (!ps.feasible)
      return INVALID;
    for (uint32_t q = 0; q < cn; ++q) {
      int oi = by(i->observed_contacts, cn, xc[q].contact_id),
          mi = by(i->observed_modes, cn, xm[q].contact_id);
      if (oi < 0 || mi < 0)
        return INVALID;
      const auto &o = i->observed_contacts[oi];
      score(o.normal_deformation_m, xc[q].normal_deformation_m,
            r->contact_state_tolerance, 3, xc[q].contact_id, mx, lc, le);
      score(o.tangent_elastic_displacement_m[0],
            xc[q].tangent_elastic_displacement_m[0], r->contact_state_tolerance,
            3, xc[q].contact_id, mx, lc, le);
      score(o.tangent_elastic_displacement_m[1],
            xc[q].tangent_elastic_displacement_m[1], r->contact_state_tolerance,
            3, xc[q].contact_id, mx, lc, le);
      score(o.cumulative_plastic_slip_m, xc[q].cumulative_plastic_slip_m,
            r->contact_state_tolerance, 3, xc[q].contact_id, mx, lc, le);
      score(o.stored_energy_j, xc[q].stored_energy_j,
            r->contact_state_tolerance, 3, xc[q].contact_id, mx, lc, le);
      score(o.cumulative_dissipation_j, xc[q].cumulative_dissipation_j,
            r->contact_state_tolerance, 3, xc[q].contact_id, mx, lc, le);
      const auto &mo = i->observed_modes[mi];
      if (mo.last_mode != xm[q].last_mode ||
          mo.stable_support != xm[q].stable_support)
        mx = INFINITY;
      score(mo.dwell_s, xm[q].dwell_s, r->mode_dwell_tolerance, 4,
            xm[q].contact_id, mx, lc, le);
    }
    for (uint32_t q = 0; q < an; ++q) {
      int oi = by(i->observed_exposures, an, xx[q].actuator_id),
          ti = by(i->observed_thermal, an, xt[q].actuator_id);
      if (oi < 0 || ti < 0)
        return INVALID;
      score(i->observed_exposures[oi].peak_exposure_s, xx[q].peak_exposure_s,
            r->exposure_tolerance_s, 5, xx[q].actuator_id, mx, lc, le);
      score(i->observed_thermal[ti].winding_temperature_c,
            xt[q].winding_temperature_c, r->thermal_tolerance_c, 6,
            xt[q].actuator_id, mx, lc, le);
      score(i->observed_thermal[ti].case_temperature_c,
            xt[q].case_temperature_c, r->thermal_tolerance_c, 6,
            xt[q].actuator_id, mx, lc, le);
    }
    for (uint32_t q = 0; q < sn; ++q) {
      int oi = by(i->observed_sources, sn, xs[q].source_id);
      if (oi < 0)
        return INVALID;
      score(i->observed_sources[oi].state_of_charge, xs[q].state_of_charge,
            r->source_soc_tolerance, 7, xs[q].source_id, mx, lc, le);
      score(i->observed_sources[oi].bus_voltage_v, xs[q].bus_voltage_v,
            r->source_voltage_tolerance_v, 7, xs[q].source_id, mx, lc, le);
    }
    z.maximum_normalized_innovation = mx;
    z.consistent = mx <= 1;
    z.limiting_component = lc;
    z.limiting_entity_id = le;
    if (mx < c.best_score ||
        (mx == c.best_score && z.scenario_id < c.selected_scenario_id)) {
      c.second_score = c.best_score;
      c.second_scenario_id = c.selected_scenario_id;
      c.best_score = mx;
      c.selected_scenario_id = z.scenario_id;
    } else if (mx < c.second_score ||
               (mx == c.second_score && z.scenario_id < c.second_scenario_id)) {
      c.second_score = mx;
      c.second_scenario_id = z.scenario_id;
    }
  }
  c.association_margin = c.second_score - c.best_score;
  if (c.best_score > 1)
    c.disposition = WM_RECONCILIATION_INCONSISTENT;
  else if (c.scenario_count > 1 &&
           !(c.association_margin > r->ambiguity_margin))
    c.disposition = WM_RECONCILIATION_AMBIGUOUS;
  else {
    c.disposition = WM_RECONCILIATION_ASSOCIATED;
    c.associated = 1;
  }
  wm_state_reconciliation_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 22;
  s.disposition = c.disposition;
  s.associated = c.associated;
  s.state_committed = c.associated;
  s.scenario_count = c.scenario_count;
  s.proposal_only = 1;
  s.observation_id = r->observation_id;
  s.candidate_id = r->candidate_id;
  s.model_identity = r->model_identity;
  s.trajectory_identity = r->trajectory_identity;
  s.input_evidence_hash = r->input_evidence_hash;
  s.selected_scenario_id = c.selected_scenario_id;
  s.best_score = c.best_score;
  s.second_score = c.second_score;
  s.association_margin = c.association_margin;
  *out = c;
  if (c.associated) {
    std::memcpy(nj, i->observed_joints, jn * sizeof(*nj));
    std::memcpy(nc, i->observed_contacts, cn * sizeof(*nc));
    std::memcpy(nm, i->observed_modes, cn * sizeof(*nm));
    std::memcpy(nx, i->observed_exposures, an * sizeof(*nx));
    std::memcpy(nt, i->observed_thermal, an * sizeof(*nt));
    std::memcpy(ns, i->observed_sources, sn * sizeof(*ns));
  }
  *sum = s;
  return 0;
}
