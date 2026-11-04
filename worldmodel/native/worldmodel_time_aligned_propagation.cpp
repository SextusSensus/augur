#include "worldmodel_time_aligned_propagation.h"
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
template <class T, class Id>
bool same_by_id(const T *a, const T *b, uint32_t n, Id id) {
  for (uint32_t i = 0; i < n; ++i) {
    int j = -1;
    for (uint32_t k = 0; k < n; ++k)
      if (id(a[i]) == id(b[k]))
        j = (int)k;
    if (j < 0 || std::memcmp(&a[i], &b[j], sizeof(T)) != 0)
      return false;
  }
  return true;
}
} // namespace
extern "C" uint32_t wm_propagate_resources_to_joint_horizon(
    const wm_time_aligned_propagation_request *r,
    const wm_time_aligned_propagation_inputs *i,
    wm_time_aligned_propagation_certificate *out,
    wm_compliant_contact_state *nc, uint32_t nccap, wm_contact_mode_state *nm,
    uint32_t nmcap, wm_actuator_exposure_state *nx, uint32_t nxcap,
    wm_electrothermal_state *nt, uint32_t ntcap, wm_source_state *ns,
    uint32_t nscap, wm_time_aligned_propagation_summary *sum) {
  if (!r || !i || !out || !nc || !nm || !nx || !nt || !ns || !sum)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 23 ||
      r->time_unit != 3 || r->proposal_only != 1 || !r->observation_id ||
      !r->candidate_id || !r->model_identity || !r->trajectory_identity ||
      !r->input_evidence_hash || !fin(r->resource_timestamp_s) ||
      !fin(r->horizon_timestamp_s) || !fin(r->maximum_gap_s) ||
      r->maximum_gap_s <= 0 || !fin(r->timestamp_tolerance_s) ||
      r->timestamp_tolerance_s < 0 ||
      r->horizon_timestamp_s <= r->resource_timestamp_s ||
      r->horizon_timestamp_s - r->resource_timestamp_s > r->maximum_gap_s)
    return INVALID;
  if (i->struct_size != sizeof(*i) || i->abi_version != 23 ||
      !i->reconciliation_certificate || !i->reconciliation_summary ||
      !i->reconciled_joints || !i->reconciled_contacts ||
      !i->reconciled_modes || !i->reconciled_exposures ||
      !i->reconciled_thermal || !i->reconciled_sources || !i->horizon_request ||
      !i->horizon_inputs)
    return INVALID;
  const auto *c = i->reconciliation_certificate;
  const auto *s = i->reconciliation_summary;
  const auto *pr = i->horizon_request;
  const auto *pi = i->horizon_inputs;
  if (c->struct_size != sizeof(*c) || c->abi_version != 22 || !c->associated ||
      c->disposition != WM_RECONCILIATION_ASSOCIATED ||
      s->struct_size != sizeof(*s) || s->abi_version != 22 || !s->associated ||
      !s->state_committed || s->disposition != WM_RECONCILIATION_ASSOCIATED ||
      c->observation_id != r->observation_id ||
      s->observation_id != r->observation_id ||
      c->candidate_id != r->candidate_id ||
      s->candidate_id != r->candidate_id ||
      c->model_identity != r->model_identity ||
      s->model_identity != r->model_identity ||
      c->trajectory_identity != r->trajectory_identity ||
      s->trajectory_identity != r->trajectory_identity ||
      c->input_evidence_hash != r->input_evidence_hash ||
      s->input_evidence_hash != r->input_evidence_hash)
    return INVALID;
  if (pr->struct_size != sizeof(*pr) || pr->abi_version != 19 ||
      pr->candidate_id != r->candidate_id ||
      pr->model_identity != r->model_identity ||
      pr->trajectory_identity != r->trajectory_identity ||
      pr->input_evidence_hash != r->input_evidence_hash ||
      std::fabs(pr->timestamp_s - r->horizon_timestamp_s) >
          r->timestamp_tolerance_s ||
      pi->struct_size != sizeof(*pi) || pi->abi_version != 19 ||
      !pi->compliant_request || !pi->physical_request || !pi->physical_inputs)
    return INVALID;
  const auto *phys = pi->physical_inputs;
  uint32_t cn = i->contact_count, an = i->exposure_count, sn = i->source_count,
           jn = i->joint_count;
  if (!cn || cn != i->mode_count || cn != pi->contact_count ||
      cn != pi->prior_contact_count || cn != pi->prior_mode_count || !an ||
      an != i->thermal_count || an != phys->actuator_count || !sn ||
      sn != phys->source_count || !jn || jn != phys->dynamics_state_count)
    return INVALID;
  if (nccap < cn || nmcap < cn || nxcap < an || ntcap < an || nscap < sn)
    return CAPACITY;
  if (std::fabs(pi->compliant_request->timestamp_s - r->horizon_timestamp_s) >
          r->timestamp_tolerance_s ||
      std::fabs(pi->physical_request->timestamp_s - r->horizon_timestamp_s) >
          r->timestamp_tolerance_s)
    return INVALID;
  if (!same_by_id(
          i->reconciled_joints, phys->dynamics_states, jn,
          [](const wm_joint_dynamics_state &x) { return x.joint_id; }) ||
      !same_by_id(
          i->reconciled_contacts, pi->prior_contact_states, cn,
          [](const wm_compliant_contact_state &x) { return x.contact_id; }) ||
      !same_by_id(
          i->reconciled_modes, pi->prior_mode_states, cn,
          [](const wm_contact_mode_state &x) { return x.contact_id; }) ||
      !same_by_id(
          i->reconciled_exposures, phys->prior_exposure_states, an,
          [](const wm_actuator_exposure_state &x) { return x.actuator_id; }) ||
      !same_by_id(
          i->reconciled_thermal, phys->prior_thermal_states, an,
          [](const wm_electrothermal_state &x) { return x.actuator_id; }) ||
      !same_by_id(i->reconciled_sources, phys->prior_source_states, sn,
                  [](const wm_source_state &x) { return x.source_id; }))
    return INVALID;
  for (uint32_t k = 0; k < cn; ++k)
    if (std::fabs(i->reconciled_contacts[k].timestamp_s -
                  r->resource_timestamp_s) > r->timestamp_tolerance_s ||
        std::fabs(i->reconciled_modes[k].timestamp_s -
                  r->resource_timestamp_s) > r->timestamp_tolerance_s)
      return INVALID;
  for (uint32_t k = 0; k < an; ++k)
    if (std::fabs(i->reconciled_exposures[k].last_timestamp_s -
                  r->resource_timestamp_s) > r->timestamp_tolerance_s ||
        std::fabs(i->reconciled_thermal[k].timestamp_s -
                  r->resource_timestamp_s) > r->timestamp_tolerance_s)
      return INVALID;
  for (uint32_t k = 0; k < sn; ++k)
    if (std::fabs(i->reconciled_sources[k].timestamp_s -
                  r->resource_timestamp_s) > r->timestamp_tolerance_s)
      return INVALID;
  const void *op[] = {out, nc, nm, nx, nt, ns, sum};
  const size_t oz[] = {sizeof(*out),        sizeof(*nc) * nccap,
                       sizeof(*nm) * nmcap, sizeof(*nx) * nxcap,
                       sizeof(*nt) * ntcap, sizeof(*ns) * nscap,
                       sizeof(*sum)};
  for (int a = 0; a < 7; ++a)
    for (int b = a + 1; b < 7; ++b)
      if (ov(op[a], oz[a], op[b], oz[b]))
        return ALIAS;
  auto alias = [&](const void *p, size_t z) {
    if (!p)
      return false;
    for (int a = 0; a < 7; ++a)
      if (ov(op[a], oz[a], p, z))
        return true;
    return false;
  };
#define WM_ALIAS_ARRAY(P, N) alias((P), sizeof(*(P)) * (N))
  if (alias(r, sizeof(*r)) || alias(i, sizeof(*i)) || alias(c, sizeof(*c)) ||
      alias(s, sizeof(*s)) || alias(pr, sizeof(*pr)) ||
      alias(pi, sizeof(*pi)) || WM_ALIAS_ARRAY(i->reconciled_joints, jn) ||
      WM_ALIAS_ARRAY(i->reconciled_contacts, cn) ||
      WM_ALIAS_ARRAY(i->reconciled_modes, cn) ||
      WM_ALIAS_ARRAY(i->reconciled_exposures, an) ||
      WM_ALIAS_ARRAY(i->reconciled_thermal, an) ||
      WM_ALIAS_ARRAY(i->reconciled_sources, sn) ||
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
      WM_ALIAS_ARRAY(phys->prior_source_states, phys->prior_source_count))
    return ALIAS;
#undef WM_ALIAS_ARRAY
  wm_contact_load_pipeline_certificate pc{};
  wm_compliant_contact_state tc[WM_MAX_COUPLED_CONTACTS]{};
  wm_contact_mode_state tm[WM_MAX_COUPLED_CONTACTS]{};
  wm_actuator_exposure_state tx[WM_MAX_ACTUATORS]{};
  wm_electrothermal_state tt[WM_MAX_ACTUATORS]{};
  wm_source_state ts[WM_MAX_SHARED_BUSES]{};
  wm_contact_load_pipeline_summary ps{};
  uint32_t rc = wm_evaluate_contact_load_pipeline(
      pr, pi, &pc, tc, WM_MAX_COUPLED_CONTACTS, tm, WM_MAX_COUPLED_CONTACTS, tx,
      WM_MAX_ACTUATORS, tt, WM_MAX_ACTUATORS, ts, WM_MAX_SHARED_BUSES, &ps);
  if (rc)
    return rc;
  wm_time_aligned_propagation_certificate cert{};
  cert.struct_size = sizeof(cert);
  cert.abi_version = 23;
  cert.feasible = ps.feasible;
  cert.state_aligned = ps.feasible;
  cert.observation_id = r->observation_id;
  cert.candidate_id = r->candidate_id;
  cert.model_identity = r->model_identity;
  cert.trajectory_identity = r->trajectory_identity;
  cert.input_evidence_hash = r->input_evidence_hash;
  cert.resource_timestamp_s = r->resource_timestamp_s;
  cert.horizon_timestamp_s = r->horizon_timestamp_s;
  cert.propagation_interval_s =
      r->horizon_timestamp_s - r->resource_timestamp_s;
  cert.pipeline_certificate = pc;
  wm_time_aligned_propagation_summary z{};
  z.struct_size = sizeof(z);
  z.abi_version = 23;
  z.feasible = ps.feasible;
  z.state_committed = ps.feasible;
  z.contact_count = cn;
  z.actuator_count = an;
  z.source_count = sn;
  z.proposal_only = 1;
  z.observation_id = r->observation_id;
  z.candidate_id = r->candidate_id;
  z.model_identity = r->model_identity;
  z.trajectory_identity = r->trajectory_identity;
  z.input_evidence_hash = r->input_evidence_hash;
  z.resource_timestamp_s = r->resource_timestamp_s;
  z.horizon_timestamp_s = r->horizon_timestamp_s;
  z.propagation_interval_s = cert.propagation_interval_s;
  z.maximum_physics_residual = ps.maximum_physics_residual;
  *out = cert;
  if (ps.feasible) {
    std::memcpy(nc, tc, cn * sizeof(*nc));
    std::memcpy(nm, tm, cn * sizeof(*nm));
    std::memcpy(nx, tx, an * sizeof(*nx));
    std::memcpy(nt, tt, an * sizeof(*nt));
    std::memcpy(ns, ts, sn * sizeof(*ns));
  }
  *sum = z;
  return 0;
}
