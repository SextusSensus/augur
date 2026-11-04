#include "worldmodel_contact_tracking.h"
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
int effort(const wm_joint_effort_result *x, uint32_t n, uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (x[i].joint_id == id)
      return (int)i;
  return -1;
}
int actuator_model(const wm_actuator_model *x, uint32_t n, uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (x[i].joint_id == id)
      return (int)i;
  return -1;
}
int actuator_result(const wm_actuator_result *x, uint32_t n, uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (x[i].actuator_id == id)
      return (int)i;
  return -1;
}
} // namespace
extern "C" uint32_t wm_evaluate_contact_tracking(
    const wm_contact_tracking_request *r, const wm_contact_tracking_inputs *i,
    wm_contact_tracking_certificate *out, wm_joint_dynamics_state *nj,
    uint32_t njcap, wm_compliant_contact_state *nc, uint32_t nccap,
    wm_contact_mode_state *nm, uint32_t nmcap, wm_actuator_exposure_state *nx,
    uint32_t nxcap, wm_electrothermal_state *nt, uint32_t ntcap,
    wm_source_state *ns, uint32_t nscap, wm_contact_tracking_summary *sum) {
  if (!r || !i || !out || !nj || !nc || !nm || !nx || !nt || !ns || !sum)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 20 ||
      r->time_unit != 3 || r->proposal_only != 1 || !r->candidate_id ||
      !r->model_identity || !r->trajectory_identity ||
      !r->input_evidence_hash || !fin(r->timestamp_s) ||
      !fin(r->step_duration_s) || r->step_duration_s <= 0 ||
      !fin(r->contraction_factor) || r->contraction_factor < 0 ||
      r->contraction_factor > 1 || !fin(r->numerical_tolerance) ||
      r->numerical_tolerance < 0 || i->struct_size != sizeof(*i) ||
      i->abi_version != 20 || !i->pipeline_request || !i->pipeline_inputs ||
      !i->targets)
    return INVALID;
  const auto *pi = i->pipeline_inputs;
  const auto *pr = i->pipeline_request;
  if (pr->struct_size != sizeof(*pr) || pr->abi_version != 19 ||
      pr->candidate_id != r->candidate_id ||
      pr->model_identity != r->model_identity ||
      pr->trajectory_identity != r->trajectory_identity ||
      pr->input_evidence_hash != r->input_evidence_hash ||
      pr->timestamp_s != r->timestamp_s || !pi->physical_inputs ||
      !pi->physical_inputs->bodies || !pi->physical_inputs->dynamics_states)
    return INVALID;
  const auto *phys = pi->physical_inputs;
  uint32_t nb = phys->body_count, nd = phys->dynamics_state_count,
           n = i->target_count, active = 0;
  for (uint32_t k = 0; k < nb; ++k)
    if (phys->bodies[k].joint_type != 0)
      ++active;
  if (!nb || nb > WM_MAX_DYNAMICS_BODIES || !n || n > WM_MAX_DYNAMICS_BODIES ||
      nd != n || active != n || phys->actuator_count != n || njcap < n ||
      nccap < pi->contact_count || nmcap < pi->contact_count ||
      nxcap < phys->actuator_count || ntcap < phys->actuator_count ||
      nscap < phys->source_count)
    return njcap < n || nccap < pi->contact_count ||
                   nmcap < pi->contact_count || nxcap < phys->actuator_count ||
                   ntcap < phys->actuator_count || nscap < phys->source_count
               ? CAPACITY
               : INVALID;
  const void *op[7] = {out, nj, nc, nm, nx, nt, ns};
  const size_t oz[7] = {sizeof(*out),        sizeof(*nj) * njcap,
                        sizeof(*nc) * nccap, sizeof(*nm) * nmcap,
                        sizeof(*nx) * nxcap, sizeof(*nt) * ntcap,
                        sizeof(*ns) * nscap};
  for (int a = 0; a < 7; ++a) {
    if (ov(op[a], oz[a], sum, sizeof(*sum)))
      return ALIAS;
    for (int b = a + 1; b < 7; ++b)
      if (ov(op[a], oz[a], op[b], oz[b]))
        return ALIAS;
  }
  auto aliases = [&](const void *p, size_t z) {
    if (!p)
      return false;
    for (int a = 0; a < 7; ++a)
      if (ov(op[a], oz[a], p, z))
        return true;
    return ov(sum, sizeof(*sum), p, z);
  };
  if (aliases(r, sizeof(*r)) || aliases(i, sizeof(*i)) ||
      aliases(pr, sizeof(*pr)) || aliases(pi, sizeof(*pi)) ||
      aliases(i->targets, sizeof(*i->targets) * n) ||
      aliases(phys, sizeof(*phys)) ||
      aliases(phys->bodies, sizeof(*phys->bodies) * nb) ||
      aliases(phys->dynamics_states, sizeof(*phys->dynamics_states) * nd))
    return ALIAS;
  wm_contact_tracking_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 20;
  c.candidate_id = r->candidate_id;
  c.model_identity = r->model_identity;
  c.trajectory_identity = r->trajectory_identity;
  c.input_evidence_hash = r->input_evidence_hash;
  wm_joint_dynamics_state candidate[WM_MAX_DYNAMICS_BODIES]{};
  std::memcpy(candidate, phys->dynamics_states, n * sizeof(*candidate));
  double maxa = 0, maxv = 0;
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
    int si = state(phys->dynamics_states, nd, t.joint_id),
        bi = body(phys->bodies, nb, t.joint_id);
    if (si < 0 || bi < 0 || phys->bodies[bi].joint_type == 0 ||
        phys->dynamics_states[si].struct_size !=
            sizeof(wm_joint_dynamics_state) ||
        phys->dynamics_states[si].abi_version != 9 ||
        phys->dynamics_states[si].coordinate_unit != t.coordinate_unit ||
        phys->bodies[bi].coordinate_unit != t.coordinate_unit ||
        phys->dynamics_states[si].time_unit != 3)
      return INVALID;
    const auto &s = phys->dynamics_states[si];
    if (!fin(s.position) || !fin(s.velocity) || !fin(s.acceleration))
      return INVALID;
    double ep = t.target_position - s.position,
           ev = t.target_velocity - s.velocity,
           a = t.target_acceleration + t.position_gain * ep +
               t.velocity_gain * ev,
           qp = s.position + r->step_duration_s * s.velocity +
                .5 * r->step_duration_s * r->step_duration_s * a,
           vp = s.velocity + r->step_duration_s * a,
           v0 = .5 * (t.position_gain * ep * ep + ev * ev),
           ep1 = t.target_position - qp, ev1 = t.target_velocity - vp,
           v1 = .5 * (t.position_gain * ep1 * ep1 + ev1 * ev1),
           ar = std::fabs(a) / t.maximum_absolute_acceleration,
           vr = std::fabs(vp) / t.maximum_absolute_velocity;
    c.initial_lyapunov += v0;
    c.predicted_lyapunov += v1;
    maxa = std::fmax(maxa, ar);
    maxv = std::fmax(maxv, vr);
    candidate[si].acceleration = a;
    auto &z = c.joints[k];
    z.struct_size = sizeof(z);
    z.abi_version = 20;
    z.joint_id = t.joint_id;
    z.position_error = ep;
    z.velocity_error = ev;
    z.proposed_acceleration = a;
    z.predicted_position = qp;
    z.predicted_velocity = vp;
    z.initial_lyapunov = v0;
    z.predicted_lyapunov = v1;
    z.acceleration_ratio = ar;
    z.velocity_ratio = vr;
    z.coordinate_unit = t.coordinate_unit;
    z.tracking_feasible = ar <= 1 && vr <= 1;
  }
  c.contraction_residual = c.predicted_lyapunov -
                           r->contraction_factor * c.initial_lyapunov -
                           r->numerical_tolerance;
  bool tracking = c.contraction_residual <= 0 && maxa <= 1 && maxv <= 1;
  if (!tracking) {
    c.blocking_stage = 1;
    goto publish;
  }
  {
    wm_floating_physical_inputs fp = *phys;
    fp.dynamics_states = candidate;
    fp.dynamics_state_count = n;
    wm_contact_load_pipeline_inputs li = *pi;
    li.physical_inputs = &fp;
    wm_compliant_contact_state tc[WM_MAX_COUPLED_CONTACTS]{};
    wm_contact_mode_state tm[WM_MAX_COUPLED_CONTACTS]{};
    wm_actuator_exposure_state tx[WM_MAX_ACTUATORS]{};
    wm_electrothermal_state tt[WM_MAX_ACTUATORS]{};
    wm_source_state ts[WM_MAX_SHARED_BUSES]{};
    wm_contact_load_pipeline_summary ps{};
    uint32_t z = wm_evaluate_contact_load_pipeline(
        pr, &li, &c.pipeline_certificate, tc, WM_MAX_COUPLED_CONTACTS, tm,
        WM_MAX_COUPLED_CONTACTS, tx, WM_MAX_ACTUATORS, tt, WM_MAX_ACTUATORS, ts,
        WM_MAX_SHARED_BUSES, &ps);
    if (z)
      return z;
    if (!ps.feasible) {
      c.blocking_stage = 2;
      goto publish;
    }
    for (uint32_t k = 0; k < n; ++k) {
      int ei = effort(
              c.pipeline_certificate.physical_certificate.dynamics_results, nb,
              c.joints[k].joint_id),
          mi = actuator_model(phys->actuator_models, phys->actuator_count,
                              c.joints[k].joint_id);
      if (ei < 0 || mi < 0)
        return INVALID;
      int ai = actuator_result(
          c.pipeline_certificate.physical_certificate.actuator_results,
          phys->actuator_count, phys->actuator_models[mi].actuator_id);
      if (ai < 0)
        return INVALID;
      c.joints[k].required_effort =
          c.pipeline_certificate.physical_certificate.dynamics_results[ei]
              .required_effort;
      c.joints[k].motor_effort =
          c.pipeline_certificate.physical_certificate.actuator_results[ai]
              .motor_effort;
      c.joints[k].physical_feasible = 1;
      int si = state(candidate, n, c.joints[k].joint_id);
      candidate[si].position = c.joints[k].predicted_position;
      candidate[si].velocity = c.joints[k].predicted_velocity;
    }
    std::memcpy(nj, candidate, n * sizeof(*nj));
    std::memcpy(nc, tc, pi->contact_count * sizeof(*nc));
    std::memcpy(nm, tm, pi->contact_count * sizeof(*nm));
    std::memcpy(nx, tx, phys->actuator_count * sizeof(*nx));
    std::memcpy(nt, tt, phys->actuator_count * sizeof(*nt));
    std::memcpy(ns, ts, phys->source_count * sizeof(*ns));
    c.feasible = 1;
  }
publish:
  wm_contact_tracking_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 20;
  s.feasible = c.feasible;
  s.blocking_stage = c.blocking_stage;
  s.joint_count = n;
  s.tracking_feasible = tracking;
  s.physical_feasible = c.feasible;
  s.state_committed = c.feasible;
  s.proposal_only = 1;
  s.candidate_id = r->candidate_id;
  s.model_identity = r->model_identity;
  s.trajectory_identity = r->trajectory_identity;
  s.input_evidence_hash = r->input_evidence_hash;
  s.initial_lyapunov = c.initial_lyapunov;
  s.predicted_lyapunov = c.predicted_lyapunov;
  s.contraction_residual = c.contraction_residual;
  s.maximum_acceleration_ratio = maxa;
  s.maximum_velocity_ratio = maxv;
  *out = c;
  *sum = s;
  return 0;
}
