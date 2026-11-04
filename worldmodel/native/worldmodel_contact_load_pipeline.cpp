#include "worldmodel_contact_load_pipeline.h"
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
int transform(const wm_contact_body_transform *x, uint32_t n, uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (x[i].contact_id == id)
      return (int)i;
  return -1;
}
int support(const wm_support_contact *x, uint32_t n, uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (x[i].contact_id == id)
      return (int)i;
  return -1;
}
int body(const wm_rigid_body *x, uint32_t n, uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (x[i].body_id == id)
      return (int)i;
  return -1;
}
bool rigid(const double *T) {
  for (int i = 0; i < 16; ++i)
    if (!fin(T[i]))
      return false;
  for (int i = 0; i < 3; ++i)
    for (int j = 0; j < 3; ++j) {
      double z = 0;
      for (int k = 0; k < 3; ++k)
        z += T[4 * k + i] * T[4 * k + j];
      if (std::fabs(z - (i == j ? 1. : 0.)) > 1e-9)
        return false;
    }
  double d = T[0] * (T[5] * T[10] - T[6] * T[9]) -
             T[1] * (T[4] * T[10] - T[6] * T[8]) +
             T[2] * (T[4] * T[9] - T[5] * T[8]);
  return std::fabs(d - 1) < 1e-9 && std::fabs(T[12]) + std::fabs(T[13]) +
                                            std::fabs(T[14]) +
                                            std::fabs(T[15] - 1) <
                                        1e-9;
}
void cross(const double *a, const double *b, double *c) {
  c[0] = a[1] * b[2] - a[2] * b[1];
  c[1] = a[2] * b[0] - a[0] * b[2];
  c[2] = a[0] * b[1] - a[1] * b[0];
}
} // namespace
extern "C" uint32_t wm_evaluate_contact_load_pipeline(
    const wm_contact_load_pipeline_request *r,
    const wm_contact_load_pipeline_inputs *i,
    wm_contact_load_pipeline_certificate *out, wm_compliant_contact_state *nc,
    uint32_t nccap, wm_contact_mode_state *nm, uint32_t nmcap,
    wm_actuator_exposure_state *nx, uint32_t nxcap, wm_electrothermal_state *nt,
    uint32_t ntcap, wm_source_state *ns, uint32_t nscap,
    wm_contact_load_pipeline_summary *sum) {
  if (!r || !i || !out || !nc || !nm || !nx || !nt || !ns || !sum)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 19 ||
      r->time_unit != 3 || r->proposal_only != 1 ||
      r->require_all_contacts_stable > 1 || !r->candidate_id ||
      !r->model_identity || !r->trajectory_identity ||
      !r->input_evidence_hash || !fin(r->timestamp_s) ||
      i->struct_size != sizeof(*i) || i->abi_version != 19)
    return INVALID;
  const uint32_t n = i->contact_count;
  if (!n || n > WM_MAX_COUPLED_CONTACTS || i->prior_contact_count != n ||
      i->prior_mode_count != n || i->support_count != n ||
      i->transform_count != n || nccap < n || nmcap < n)
    return nccap < n || nmcap < n ? CAPACITY : INVALID;
  if (!i->compliant_request || !i->contact_models || !i->contact_inputs ||
      !i->prior_contact_states || !i->mobility_certificate || !i->mode_policy ||
      !i->mode_templates || !i->prior_mode_states || !i->support_geometry ||
      !i->contact_body_transforms || !i->physical_request ||
      !i->physical_inputs)
    return INVALID;
  if (i->physical_inputs->struct_size != sizeof(*i->physical_inputs) ||
      i->physical_inputs->abi_version != 15 || !i->physical_inputs->base ||
      !i->physical_inputs->bodies || !i->physical_inputs->body_count ||
      i->physical_inputs->body_count > WM_MAX_DYNAMICS_BODIES ||
      !i->physical_inputs->actuator_count ||
      i->physical_inputs->actuator_count > WM_MAX_ACTUATORS ||
      !i->physical_inputs->source_count ||
      i->physical_inputs->source_count > WM_MAX_SHARED_BUSES ||
      i->physical_inputs->external_wrench_count != 0)
    return INVALID;
  if (nxcap < i->physical_inputs->actuator_count ||
      ntcap < i->physical_inputs->actuator_count ||
      nscap < i->physical_inputs->source_count)
    return CAPACITY;
  if (i->compliant_request->candidate_id != r->candidate_id ||
      i->compliant_request->model_identity != r->model_identity ||
      i->compliant_request->trajectory_identity != r->trajectory_identity ||
      i->compliant_request->input_evidence_hash != r->input_evidence_hash ||
      i->compliant_request->timestamp_s != r->timestamp_s ||
      i->physical_request->candidate_id != r->candidate_id ||
      i->physical_request->model_identity != r->model_identity ||
      i->physical_request->trajectory_identity != r->trajectory_identity ||
      i->physical_request->input_evidence_hash != r->input_evidence_hash ||
      i->physical_request->timestamp_s != r->timestamp_s)
    return INVALID;
  for (uint32_t a = 0; a < n; ++a) {
    const auto &T = i->contact_body_transforms[a];
    if (T.struct_size != sizeof(T) || T.abi_version != 19 || !T.contact_id ||
        !T.body_id || !rigid(T.body_to_world) || T.position_unit != 1)
      return INVALID;
    for (uint32_t b = 0; b < a; ++b)
      if (i->contact_body_transforms[b].contact_id == T.contact_id)
        return INVALID;
    int si = support(i->support_geometry, n, T.contact_id),
        bi = body(i->physical_inputs->bodies, i->physical_inputs->body_count,
                  T.body_id);
    if (si < 0 || bi < 0 || i->support_geometry[si].body_id != T.body_id ||
        i->support_geometry[si].world_frame != T.world_frame ||
        i->physical_inputs->bodies[bi].body_frame != T.body_frame)
      return INVALID;
  }
  const void *op[6] = {out, nc, nm, nx, nt, ns};
  const size_t os[6] = {sizeof(*out),        sizeof(*nc) * nccap,
                        sizeof(*nm) * nmcap, sizeof(*nx) * nxcap,
                        sizeof(*nt) * ntcap, sizeof(*ns) * nscap};
  for (int a = 0; a < 6; ++a) {
    if (ov(op[a], os[a], sum, sizeof(*sum)))
      return ALIAS;
    for (int b = a + 1; b < 6; ++b)
      if (ov(op[a], os[a], op[b], os[b]))
        return ALIAS;
  }
  auto output_alias = [&](const void *p, size_t z) {
    if (!p)
      return false;
    for (int a = 0; a < 6; ++a)
      if (ov(op[a], os[a], p, z))
        return true;
    return ov(sum, sizeof(*sum), p, z);
  };
  if (output_alias(r, sizeof(*r)) || output_alias(i, sizeof(*i)) ||
      output_alias(i->compliant_request, sizeof(*i->compliant_request)) ||
      output_alias(i->contact_models, sizeof(*i->contact_models) * n) ||
      output_alias(i->contact_inputs, sizeof(*i->contact_inputs) * n) ||
      output_alias(i->prior_contact_states,
                   sizeof(*i->prior_contact_states) * n) ||
      output_alias(i->mobility_certificate, sizeof(*i->mobility_certificate)) ||
      output_alias(i->mode_policy, sizeof(*i->mode_policy)) ||
      output_alias(i->mode_templates, sizeof(*i->mode_templates) * n) ||
      output_alias(i->prior_mode_states, sizeof(*i->prior_mode_states) * n) ||
      output_alias(i->support_geometry, sizeof(*i->support_geometry) * n) ||
      output_alias(i->contact_body_transforms,
                   sizeof(*i->contact_body_transforms) * n) ||
      output_alias(i->physical_request, sizeof(*i->physical_request)) ||
      output_alias(i->physical_inputs, sizeof(*i->physical_inputs)))
    return ALIAS;
  wm_contact_load_pipeline_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 19;
  c.candidate_id = r->candidate_id;
  c.model_identity = r->model_identity;
  c.trajectory_identity = r->trajectory_identity;
  c.input_evidence_hash = r->input_evidence_hash;
  bool contact_advanced = false, downstream_committed = false;
  wm_compliant_contact_state tc[WM_MAX_COUPLED_CONTACTS]{};
  uint32_t z = wm_step_compliant_contacts(
      i->compliant_request, i->contact_models, n, i->contact_inputs, n,
      i->prior_contact_states, n, i->mobility_certificate, c.contact_results, n,
      tc, n, &c.contact_summary);
  if (z)
    return z;
  if (!c.contact_summary.feasible) {
    c.blocking_stage = 1;
    goto publish;
  }
  {
    wm_contact_mode_observation obs[WM_MAX_COUPLED_CONTACTS]{};
    z = wm_derive_contact_mode_observations_from_compliant_results(
        c.contact_results, n, &c.contact_summary, i->mode_templates, n,
        r->timestamp_s, obs, n);
    if (z)
      return z;
    wm_contact_mode_state tm[WM_MAX_COUPLED_CONTACTS]{};
    z = wm_evaluate_contact_modes(i->mode_policy, obs, n, i->prior_mode_states,
                                  n, c.mode_results, n, tm, n, &c.mode_summary);
    if (z)
      return z;
    wm_support_contact stable[WM_MAX_COUPLED_CONTACTS]{};
    uint32_t sn = 0;
    z = wm_select_stable_support_contacts(i->support_geometry, n,
                                          c.mode_results, n, stable, n, &sn);
    if (z)
      return z;
    if ((r->require_all_contacts_stable && sn != n) || sn == 0) {
      std::memcpy(nc, tc, n * sizeof(*nc));
      std::memcpy(nm, tm, n * sizeof(*nm));
      contact_advanced = true;
      c.blocking_stage = 3;
      goto publish;
    }
    wm_compliant_contact_result sr[WM_MAX_COUPLED_CONTACTS]{};
    for (uint32_t a = 0; a < sn; ++a) {
      int q = -1;
      for (uint32_t b = 0; b < n; ++b)
        if (c.contact_results[b].contact_id == stable[a].contact_id)
          q = (int)b;
      if (q < 0) {
        c.blocking_stage = 3;
        goto publish;
      }
      sr[a] = c.contact_results[q];
    }
    wm_compliant_contact_summary ss = c.contact_summary;
    ss.contact_count = sn;
    z = wm_derive_contact_wrenches_from_compliant_results(
        sr, sn, &ss, stable, sn, c.derived_wrenches, sn);
    if (z)
      return z;
    uint32_t en = 0;
    for (uint32_t a = 0; a < sn; ++a) {
      int ti = transform(i->contact_body_transforms, n,
                         c.derived_wrenches[a].contact_id),
          si = support(stable, sn, c.derived_wrenches[a].contact_id);
      if (ti < 0 || si < 0 ||
          i->contact_body_transforms[ti].struct_size !=
              sizeof(wm_contact_body_transform) ||
          i->contact_body_transforms[ti].abi_version != 19 ||
          !rigid(i->contact_body_transforms[ti].body_to_world) ||
          i->contact_body_transforms[ti].body_id != stable[si].body_id ||
          i->contact_body_transforms[ti].position_unit != 1 ||
          i->contact_body_transforms[ti].world_frame !=
              stable[si].world_frame ||
          body(i->physical_inputs->bodies, i->physical_inputs->body_count,
               stable[si].body_id) < 0 ||
          i->contact_body_transforms[ti].body_frame !=
              i->physical_inputs
                  ->bodies[body(i->physical_inputs->bodies,
                                i->physical_inputs->body_count,
                                stable[si].body_id)]
                  .body_frame) {
        c.blocking_stage = 4;
        goto publish;
      }
      const auto &T = i->contact_body_transforms[ti];
      double f[3] = {c.derived_wrenches[a].wrench_base_origin_world[0],
                     c.derived_wrenches[a].wrench_base_origin_world[1],
                     c.derived_wrenches[a].wrench_base_origin_world[2]},
             mbase[3] = {c.derived_wrenches[a].wrench_base_origin_world[3],
                         c.derived_wrenches[a].wrench_base_origin_world[4],
                         c.derived_wrenches[a].wrench_base_origin_world[5]},
             basep[3] = {i->physical_inputs->base->base_to_world[3],
                         i->physical_inputs->base->base_to_world[7],
                         i->physical_inputs->base->base_to_world[11]},
             bodyp[3] = {T.body_to_world[3], T.body_to_world[7],
                         T.body_to_world[11]},
             d[3] = {bodyp[0] - basep[0], bodyp[1] - basep[1],
                     bodyp[2] - basep[2]},
             dxf[3], mbodyworld[3];
      cross(d, f, dxf);
      for (int k = 0; k < 3; ++k)
        mbodyworld[k] = mbase[k] - dxf[k];
      double wb[6]{};
      for (int k = 0; k < 3; ++k) {
        wb[k] = T.body_to_world[k] * mbodyworld[0] +
                T.body_to_world[4 + k] * mbodyworld[1] +
                T.body_to_world[8 + k] * mbodyworld[2];
        wb[k + 3] = T.body_to_world[k] * f[0] + T.body_to_world[4 + k] * f[1] +
                    T.body_to_world[8 + k] * f[2];
      }
      int ei = -1;
      for (uint32_t q = 0; q < en; ++q)
        if (c.external_wrenches[q].body_id == T.body_id)
          ei = (int)q;
      if (ei < 0) {
        ei = (int)en++;
        auto &e = c.external_wrenches[ei];
        e.struct_size = sizeof(e);
        e.abi_version = 9;
        e.body_id = T.body_id;
        e.body_frame = T.body_frame;
        e.force_unit = 4;
        e.torque_unit = 5;
      }
      for (int k = 0; k < 6; ++k)
        c.external_wrenches[ei].wrench_body[k] += wb[k];
    }
    wm_floating_physical_inputs pi = *i->physical_inputs;
    pi.contacts = stable;
    pi.contact_count = sn;
    pi.external_wrenches = c.external_wrenches;
    pi.external_wrench_count = en;
    wm_actuator_exposure_state tx[WM_MAX_ACTUATORS]{};
    wm_electrothermal_state tt[WM_MAX_ACTUATORS]{};
    wm_source_state ts[WM_MAX_SHARED_BUSES]{};
    wm_floating_physical_summary ps{};
    z = wm_certify_floating_physical_with_prescribed_contacts(
        i->physical_request, &pi, c.derived_wrenches, sn,
        &c.physical_certificate, tx, WM_MAX_ACTUATORS, tt, WM_MAX_ACTUATORS, ts,
        WM_MAX_SHARED_BUSES, &ps);
    if (z)
      return z;
    if (!ps.feasible) {
      c.blocking_stage = 5;
      goto publish;
    }
    std::memcpy(nc, tc, n * sizeof(*nc));
    std::memcpy(nm, tm, n * sizeof(*nm));
    std::memcpy(nx, tx, pi.actuator_count * sizeof(*nx));
    std::memcpy(nt, tt, pi.actuator_count * sizeof(*nt));
    std::memcpy(ns, ts, pi.source_count * sizeof(*ns));
    contact_advanced = true;
    downstream_committed = true;
    c.feasible = 1;
  }
publish:
  wm_contact_load_pipeline_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 19;
  s.feasible = c.feasible;
  s.blocking_stage = c.blocking_stage;
  s.contact_count = n;
  s.stable_contact_count = c.mode_summary.stable_support_count;
  s.contact_state_advanced = contact_advanced;
  s.downstream_state_committed = downstream_committed;
  s.proposal_only = 1;
  s.candidate_id = r->candidate_id;
  s.model_identity = r->model_identity;
  s.trajectory_identity = r->trajectory_identity;
  s.input_evidence_hash = r->input_evidence_hash;
  s.maximum_physics_residual =
      std::fmax(c.contact_summary.maximum_physics_residual,
                c.mode_summary.maximum_physics_residual);
  for (uint32_t a = 0; a < n; ++a)
    for (int k = 0; k < 3; ++k)
      s.total_contact_work_j +=
          c.contact_results[a].impulse_contact_n_s[k] *
          c.contact_results[a].post_relative_velocity_contact_m_s[k];
  *out = c;
  *sum = s;
  return 0;
}
