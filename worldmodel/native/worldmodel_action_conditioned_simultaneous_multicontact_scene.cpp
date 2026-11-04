#include "worldmodel_action_conditioned_simultaneous_multicontact_scene.h"

#include "worldmodel_certificate_arena.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>

namespace {
bool fin(double x) { return std::isfinite(x) != 0; }
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  return x < y ? y - x < an : x - y < bn;
}
uint64_t cid(const void *x, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(x), n);
}
double dot(const double *a, const double *b) {
  return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}
void cross(const double *a, const double *b, double *o) {
  o[0] = a[1] * b[2] - a[2] * b[1];
  o[1] = a[2] * b[0] - a[0] * b[2];
  o[2] = a[0] * b[1] - a[1] * b[0];
}
double norm(const double *a) { return std::sqrt(dot(a, a)); }
void mv(const double *m, const double *v, double *o) {
  for (uint32_t r = 0; r < 3U; ++r) {
    o[r] = 0.0;
    for (uint32_t c = 0; c < 3U; ++c) o[r] += m[3U * r + c] * v[c];
  }
}
void canonical_q(const double *q, double *o) {
  const double n = std::sqrt(dot(q, q) + q[3] * q[3]);
  for (uint32_t i = 0; i < 4U; ++i) o[i] = q[i] / n;
  if (o[3] < 0.0 ||
      (o[3] == 0.0 &&
       (o[2] < 0.0 ||
        (o[2] == 0.0 && (o[1] < 0.0 || (o[1] == 0.0 && o[0] < 0.0))))))
    for (uint32_t i = 0; i < 4U; ++i) o[i] = -o[i];
}
void qmat(const double *q, double *r) {
  const double x = q[0], y = q[1], z = q[2], w = q[3];
  r[0] = 1 - 2 * (y * y + z * z); r[1] = 2 * (x * y - z * w);
  r[2] = 2 * (x * z + y * w); r[3] = 2 * (x * y + z * w);
  r[4] = 1 - 2 * (x * x + z * z); r[5] = 2 * (y * z - x * w);
  r[6] = 2 * (x * z - y * w); r[7] = 2 * (y * z + x * w);
  r[8] = 1 - 2 * (x * x + y * y);
}
void qmul(const double *a, const double *b, double *o) {
  o[0] = a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1];
  o[1] = a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0];
  o[2] = a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3];
  o[3] = a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2];
}
void advance(const double *q, const double *w, double t, double *o) {
  const double speed = norm(w);
  double d[4]{};
  if (speed <= 1e-15) d[3] = 1.0;
  else {
    const double h = 0.5 * speed * t, s = std::sin(h) / speed;
    d[0] = w[0] * s; d[1] = w[1] * s; d[2] = w[2] * s; d[3] = std::cos(h);
  }
  double p[4]; qmul(q, d, p); canonical_q(p, o);
}
bool spd(const double *m, double e) {
  for (uint32_t i = 0; i < 9U; ++i) if (!fin(m[i])) return false;
  if (std::abs(m[1] - m[3]) > e || std::abs(m[2] - m[6]) > e ||
      std::abs(m[5] - m[7]) > e) return false;
  const double d2 = m[0] * m[4] - m[1] * m[3];
  const double d3 = m[0] * (m[4] * m[8] - m[5] * m[7]) -
                    m[1] * (m[3] * m[8] - m[5] * m[6]) +
                    m[2] * (m[3] * m[7] - m[4] * m[6]);
  return m[0] > e && d2 > e && d3 > e;
}
bool body_ok(const wm_rotational_rigid_body_state &b, uint64_t frame, double e) {
  if (b.struct_size != sizeof(b) ||
      b.abi_version != WM_ROTATIONAL_ACTION_TRANSITION_ABI_VERSION ||
      b.entity_kind == 0U || b.reserved0 != 0U || b.entity_id == 0U ||
      b.world_frame_id != frame || b.world_frame_id > UINT32_MAX ||
      b.body_frame_id == 0U || b.body_frame_id > UINT32_MAX ||
      b.provenance_hash == 0U || b.state_identity == 0U || !fin(b.mass_kg) ||
      b.mass_kg <= 0.0 || !fin(b.position_uncertainty_radius_m) ||
      b.position_uncertainty_radius_m < 0.0 || !fin(b.orientation_uncertainty_rad) ||
      b.orientation_uncertainty_rad < 0.0 || !spd(b.inertia_com_body_kg_m2, e)) return false;
  double qn = 0.0;
  for (double x : b.orientation_xyzw) { if (!fin(x)) return false; qn += x * x; }
  if (qn <= e * e) return false;
  for (uint32_t k = 0; k < 3U; ++k)
    if (!fin(b.position_world_m[k]) || !fin(b.linear_velocity_world_m_s[k]) ||
        !fin(b.angular_velocity_body_rad_s[k])) return false;
  auto material = b; material.state_identity = 0U;
  return cid(&material, sizeof(material)) == b.state_identity;
}
bool action_ok(const wm_rotational_contact_action &a) {
  if (a.struct_size != sizeof(a) ||
      a.abi_version != WM_ROTATIONAL_ACTION_TRANSITION_ABI_VERSION ||
      a.action_kind != 1U || a.reserved0 != 0U || a.action_id == 0U ||
      a.target_entity_id == 0U || a.provenance_hash == 0U || a.action_identity == 0U)
    return false;
  for (uint32_t k = 0; k < 3U; ++k)
    if (!fin(a.commanded_robot_linear_velocity_world_m_s[k]) ||
        !fin(a.commanded_robot_angular_velocity_body_rad_s[k])) return false;
  auto material = a; material.action_identity = 0U;
  return cid(&material, sizeof(material)) == a.action_identity;
}
bool contact_ok(const wm_simultaneous_multicontact_descriptor &c) {
  if (c.struct_size != sizeof(c) ||
      c.abi_version != WM_SIMULTANEOUS_MULTICONTACT_SCENE_ABI_VERSION ||
      c.reserved0 != 0U || c.reserved1 != 0U || c.contact_id == 0U ||
      c.body_a_id == 0U || c.body_b_id == 0U || c.body_a_id == c.body_b_id ||
      c.provenance_hash == 0U || c.contact_identity == 0U || !fin(c.restitution) ||
      c.restitution < 0.0 || c.restitution > 1.0 || !fin(c.friction_coefficient) ||
      c.friction_coefficient < 0.0 || !fin(c.position_uncertainty_radius_m) ||
      c.position_uncertainty_radius_m < 0.0 || !fin(c.normal_uncertainty_rad) ||
      c.normal_uncertainty_rad < 0.0) return false;
  double n2 = 0.0;
  for (uint32_t k = 0; k < 3U; ++k) {
    if (!fin(c.point_world_m[k]) || !fin(c.normal_a_to_b_world[k])) return false;
    n2 += c.normal_a_to_b_world[k] * c.normal_a_to_b_world[k];
  }
  if (n2 <= 1e-24) return false;
  auto material = c; material.contact_identity = 0U;
  return cid(&material, sizeof(material)) == c.contact_identity;
}
void lower_body(const wm_rotational_rigid_body_state &s, const double *v,
                const double *w, wm_impact_body &b) {
  b.struct_size = sizeof(b); b.abi_version = WM_COUPLED_IMPACT_ABI_VERSION;
  b.body_id = s.entity_id; double q[4], r[9]; canonical_q(s.orientation_xyzw, q); qmat(q, r);
  b.body_to_world[15] = 1.0;
  for (uint32_t i = 0; i < 3U; ++i) {
    for (uint32_t j = 0; j < 3U; ++j) b.body_to_world[4U * i + j] = r[3U * i + j];
    b.body_to_world[4U * i + 3U] = s.position_world_m[i];
    b.linear_velocity_world_m_s[i] = v[i]; b.angular_velocity_body_rad_s[i] = w[i];
  }
  b.mass_kg = s.mass_kg; std::memcpy(b.inertia_com_body_kg_m2,
      s.inertia_com_body_kg_m2, sizeof(b.inertia_com_body_kg_m2));
  b.body_frame = static_cast<uint32_t>(s.body_frame_id);
  b.world_frame = static_cast<uint32_t>(s.world_frame_id);
  b.position_unit = 1U; b.velocity_unit = 10U;
}
void lower_contact(const wm_simultaneous_multicontact_descriptor &s,
                   uint64_t frame, wm_coupled_contact &c) {
  c.struct_size = sizeof(c); c.abi_version = WM_COUPLED_IMPACT_ABI_VERSION;
  c.contact_id = s.contact_id; c.body_a_id = s.body_a_id; c.body_b_id = s.body_b_id;
  std::memcpy(c.point_world_m, s.point_world_m, sizeof(c.point_world_m));
  double n[3]; const double nm = norm(s.normal_a_to_b_world);
  for (uint32_t i = 0; i < 3U; ++i) n[i] = -s.normal_a_to_b_world[i] / nm;
  double h[3] = {1, 0, 0}; if (std::abs(n[0]) > .8) { h[0] = 0; h[1] = 1; }
  double t0[3], t1[3]; cross(h, n, t0); const double tn = norm(t0);
  for (double &x : t0) x /= tn; cross(n, t0, t1);
  for (uint32_t r = 0; r < 3U; ++r) {
    c.contact_to_world[3U * r] = t0[r];
    c.contact_to_world[3U * r + 1U] = t1[r];
    c.contact_to_world[3U * r + 2U] = n[r];
  }
  c.restitution = s.restitution; c.friction_coefficient = s.friction_coefficient;
  c.contact_frame = static_cast<uint32_t>(s.contact_id);
  c.world_frame = static_cast<uint32_t>(frame); c.position_unit = 1U; c.velocity_unit = 10U;
}
void momentum(const wm_rotational_rigid_body_state &b, const double *v,
              const double *w, double *linear, double *angular) {
  for (uint32_t k = 0; k < 3U; ++k) linear[k] = b.mass_kg * v[k];
  double orbital[3], ibw[3], q[4], r[9], spin[3]; cross(b.position_world_m, linear, orbital);
  mv(b.inertia_com_body_kg_m2, w, ibw); canonical_q(b.orientation_xyzw, q);
  qmat(q, r); mv(r, ibw, spin);
  for (uint32_t k = 0; k < 3U; ++k) angular[k] = orbital[k] + spin[k];
}
}  // namespace

extern "C" uint32_t wm_predict_action_conditioned_simultaneous_multicontact_scene(
    const wm_action_conditioned_multicontact_scene_request *request,
    wm_action_conditioned_multicontact_scene_certificate *output,
    wm_action_conditioned_multicontact_scene_summary *summary) {
  if (!request || !output || !summary) return 1U;
  if (ov(request, sizeof(*request), output, sizeof(*output)) ||
      ov(request, sizeof(*request), summary, sizeof(*summary)) ||
      ov(output, sizeof(*output), summary, sizeof(*summary))) return 7U;
  if (request->struct_size != sizeof(*request) ||
      request->abi_version != WM_SIMULTANEOUS_MULTICONTACT_SCENE_ABI_VERSION ||
      request->analysis_only != 1U || request->revision == 0U ||
      request->body_count < 2U || request->body_count > WM_SIMULTANEOUS_MULTICONTACT_MAX_BODIES ||
      request->contact_count == 0U || request->contact_count > WM_SIMULTANEOUS_MULTICONTACT_MAX_CONTACTS ||
      request->reserved0 != 0U || request->reserved1 != 0U ||
      request->evidence_hash == 0U || request->request_id == 0U ||
      request->provenance_hash == 0U || request->sealing_identity == 0U ||
      request->world_frame_id == 0U || request->world_frame_id > UINT32_MAX ||
      request->environment_snapshot_id == 0U || request->prediction_epoch_id == 0U ||
      request->robot_entity_id == 0U || !fin(request->reference_time_s) ||
      !fin(request->propagation_horizon_s) || request->propagation_horizon_s < 0.0 ||
      !fin(request->uncertainty_resolution_threshold) ||
      request->uncertainty_resolution_threshold < 0.0 || !fin(request->numerical_tolerance) ||
      request->numerical_tolerance <= 0.0 || !action_ok(request->action) ||
      request->expected_action_identity != request->action.action_identity) return 1U;
  const wm_rotational_rigid_body_state zero_body{};
  const wm_simultaneous_multicontact_descriptor zero_contact{};
  for (uint32_t i = request->body_count; i < WM_SIMULTANEOUS_MULTICONTACT_MAX_BODIES; ++i)
    if (std::memcmp(&request->bodies[i], &zero_body, sizeof(zero_body)) != 0) return 1U;
  for (uint32_t i = request->contact_count; i < WM_SIMULTANEOUS_MULTICONTACT_MAX_CONTACTS; ++i)
    if (std::memcmp(&request->contacts[i], &zero_contact, sizeof(zero_contact)) != 0) return 1U;

  wm_rotational_rigid_body_state bodies[4]{};
  wm_simultaneous_multicontact_descriptor contacts[4]{};
  std::memcpy(bodies, request->bodies, request->body_count * sizeof(*bodies));
  std::memcpy(contacts, request->contacts, request->contact_count * sizeof(*contacts));
  std::sort(bodies, bodies + request->body_count,
            [](const auto &a, const auto &b) { return a.entity_id < b.entity_id; });
  std::sort(contacts, contacts + request->contact_count,
            [](const auto &a, const auto &b) { return a.contact_id < b.contact_id; });
  bool robot_found = false, target_found = false;
  double uncertainty = 0.0;
  for (uint32_t i = 0; i < request->body_count; ++i) {
    if (!body_ok(bodies[i], request->world_frame_id, request->numerical_tolerance)) return 1U;
    if (i && bodies[i - 1U].entity_id == bodies[i].entity_id) return 1U;
    robot_found |= bodies[i].entity_id == request->robot_entity_id;
    target_found |= bodies[i].entity_id == request->action.target_entity_id;
    uncertainty += bodies[i].position_uncertainty_radius_m + bodies[i].orientation_uncertainty_rad;
  }
  for (uint32_t i = 0; i < request->contact_count; ++i) {
    if (!contact_ok(contacts[i]) || contacts[i].contact_id > UINT32_MAX) return 1U;
    if (i && contacts[i - 1U].contact_id == contacts[i].contact_id) return 1U;
    bool a = false, b = false;
    for (uint32_t k = 0; k < request->body_count; ++k) {
      a |= bodies[k].entity_id == contacts[i].body_a_id;
      b |= bodies[k].entity_id == contacts[i].body_b_id;
    }
    if (!a || !b) return 1U;
    uncertainty += contacts[i].position_uncertainty_radius_m + contacts[i].normal_uncertainty_rad;
  }
  if (!robot_found || !target_found) return 1U;

  wm_action_conditioned_multicontact_scene_certificate result{};
  result.struct_size = sizeof(result);
  result.abi_version = WM_SIMULTANEOUS_MULTICONTACT_SCENE_ABI_VERSION;
  result.accepted = 1U; result.body_count = request->body_count;
  result.contact_count = request->contact_count; result.canonical_body_order = 1U;
  result.canonical_contact_order = 1U; result.contact_set_coupled = 1U;
  result.evidence_hash = request->evidence_hash; result.request_id = request->request_id;
  result.provenance_hash = request->provenance_hash; result.world_frame_id = request->world_frame_id;
  result.environment_snapshot_id = request->environment_snapshot_id;
  result.prediction_epoch_id = request->prediction_epoch_id;
  result.action_identity = request->action.action_identity;
  result.reference_time_s = request->reference_time_s;
  result.end_time_s = request->reference_time_s + request->propagation_horizon_s;
  if (!fin(result.end_time_s)) return 1U;

  if (uncertainty > request->uncertainty_resolution_threshold) {
    result.status = WM_SIMULTANEOUS_MULTICONTACT_UNRESOLVED;
    result.uncertainty_abstained = 1U;
  } else {
    wm_impact_body lb[4]{}; wm_coupled_contact lc[4]{};
    for (uint32_t i = 0; i < request->body_count; ++i) {
      const bool robot = bodies[i].entity_id == request->robot_entity_id;
      lower_body(bodies[i], robot ? request->action.commanded_robot_linear_velocity_world_m_s
                                  : bodies[i].linear_velocity_world_m_s,
                 robot ? request->action.commanded_robot_angular_velocity_body_rad_s
                       : bodies[i].angular_velocity_body_rad_s, lb[i]);
    }
    for (uint32_t i = 0; i < request->contact_count; ++i)
      lower_contact(contacts[i], request->world_frame_id, lc[i]);
    wm_coupled_impact_policy policy{}; policy.struct_size = sizeof(policy);
    policy.abi_version = WM_COUPLED_IMPACT_ABI_VERSION; policy.proposal_only = 1U;
    policy.maximum_iterations = 50000U; policy.solver_tolerance = request->numerical_tolerance;
    policy.physics_tolerance = std::max(request->numerical_tolerance, 1e-10);
    policy.minimum_pivot = request->numerical_tolerance;
    wm_coupled_contact_result cr[4]{}; wm_coupled_body_result br[4]{};
    if (wm_evaluate_coupled_impact(&policy, lb, request->body_count, lc,
          request->contact_count, cr, 4U, br, 4U, &result.lower_summary) != 0U ||
        result.lower_summary.solver_status != WM_COUPLED_SOLVER_CONVERGED) return 1U;
    result.status = WM_SIMULTANEOUS_MULTICONTACT_COMPLETE;
    result.lower_solver_recomputed = 1U;
    result.kinetic_energy_before_j = result.lower_summary.kinetic_energy_before_j;
    result.kinetic_energy_after_j = result.lower_summary.kinetic_energy_after_j;
    result.energy_change_j = result.lower_summary.energy_change_j;
    result.energy_noncreation_proven = result.energy_change_j <= request->numerical_tolerance;
    double p0[3]{}, p1[3]{}, l0[3]{}, l1[3]{};
    for (uint32_t i = 0; i < request->body_count; ++i) {
      const bool robot = bodies[i].entity_id == request->robot_entity_id;
      const double *pv = robot ? request->action.commanded_robot_linear_velocity_world_m_s
                               : bodies[i].linear_velocity_world_m_s;
      const double *pw = robot ? request->action.commanded_robot_angular_velocity_body_rad_s
                               : bodies[i].angular_velocity_body_rad_s;
      double lp0[3], la0[3], lp1[3], la1[3]; momentum(bodies[i], pv, pw, lp0, la0);
      momentum(bodies[i], br[i].linear_velocity_world_m_s,
               br[i].angular_velocity_body_rad_s, lp1, la1);
      for (uint32_t k = 0; k < 3U; ++k) { p0[k] += lp0[k]; p1[k] += lp1[k]; l0[k] += la0[k]; l1[k] += la1[k]; }
      auto &d = result.bodies[i]; d.entity_id = bodies[i].entity_id;
      d.parent_state_identity = bodies[i].state_identity;
      double q[4]; canonical_q(bodies[i].orientation_xyzw, q);
      for (uint32_t k = 0; k < 3U; ++k) {
        d.position_world_m[k] = bodies[i].position_world_m[k] +
                                br[i].linear_velocity_world_m_s[k] * request->propagation_horizon_s;
        d.linear_velocity_world_m_s[k] = br[i].linear_velocity_world_m_s[k];
        d.angular_velocity_body_rad_s[k] = br[i].angular_velocity_body_rad_s[k];
        d.linear_impulse_world_n_s[k] = br[i].linear_impulse_world_n_s[k];
        d.angular_impulse_body_n_m_s[k] = br[i].angular_impulse_body_n_m_s[k];
      }
      advance(q, br[i].angular_velocity_body_rad_s, request->propagation_horizon_s,
              d.orientation_xyzw);
      d.child_state_identity = 0U; d.child_state_identity = cid(&d, sizeof(d));
    }
    double pr[3], lr[3]; for (uint32_t k = 0; k < 3U; ++k) { pr[k] = p1[k] - p0[k]; lr[k] = l1[k] - l0[k]; }
    result.linear_momentum_residual_norm_kg_m_s = norm(pr);
    result.angular_momentum_residual_norm_kg_m2_s = norm(lr);
    result.linear_momentum_conserved = norm(pr) <= 20.0 * request->numerical_tolerance;
    result.angular_momentum_conserved = norm(lr) <= 20.0 * request->numerical_tolerance;
    for (uint32_t i = 0; i < request->contact_count; ++i) {
      auto &d = result.contacts[i]; d.contact_id = contacts[i].contact_id;
      d.contact_identity = contacts[i].contact_identity; d.body_a_id = contacts[i].body_a_id;
      d.body_b_id = contacts[i].body_b_id; d.mode = cr[i].mode;
      d.cone_violation = cr[i].cone_violation; d.normal_violation = cr[i].normal_violation;
      d.complementarity_residual = cr[i].complementarity_residual;
      for (uint32_t row = 0; row < 3U; ++row)
        d.impulse_world_n_s[row] = lc[i].contact_to_world[3U * row] * cr[i].impulse_contact_n_s[0] +
          lc[i].contact_to_world[3U * row + 1U] * cr[i].impulse_contact_n_s[1] +
          lc[i].contact_to_world[3U * row + 2U] * cr[i].impulse_contact_n_s[2];
    }
    if (request->body_count == 2U && request->contact_count == 1U) {
      uint32_t ri = bodies[0].entity_id == request->robot_entity_id ? 0U : 1U, oi = 1U - ri;
      if (bodies[oi].entity_id == request->action.target_entity_id &&
          ((contacts[0].body_a_id == bodies[ri].entity_id && contacts[0].body_b_id == bodies[oi].entity_id) ||
           (contacts[0].body_b_id == bodies[ri].entity_id && contacts[0].body_a_id == bodies[oi].entity_id))) {
        wm_rotational_action_transition_request one{};
        one.struct_size = sizeof(one); one.abi_version = WM_ROTATIONAL_ACTION_TRANSITION_ABI_VERSION;
        one.analysis_only = 1U; one.revision = request->revision; one.evidence_hash = request->evidence_hash;
        one.request_id = request->request_id; one.provenance_hash = request->provenance_hash;
        one.sealing_identity = request->sealing_identity; one.world_frame_id = request->world_frame_id;
        one.environment_snapshot_id = request->environment_snapshot_id;
        one.prediction_epoch_id = request->prediction_epoch_id; one.robot = bodies[ri]; one.object = bodies[oi];
        one.expected_robot_identity = one.robot.state_identity; one.expected_object_identity = one.object.state_identity;
        one.action = request->action; one.expected_action_identity = one.action.action_identity;
        one.reference_time_s = request->reference_time_s; one.propagation_horizon_s = request->propagation_horizon_s;
        std::memcpy(one.contact_point_world_m, contacts[0].point_world_m, sizeof(one.contact_point_world_m));
        const double sign = contacts[0].body_a_id == bodies[ri].entity_id ? 1.0 : -1.0;
        for (uint32_t k = 0; k < 3U; ++k) one.contact_normal_robot_to_object_world[k] = sign * contacts[0].normal_a_to_b_world[k];
        one.restitution = contacts[0].restitution; one.friction_coefficient = contacts[0].friction_coefficient;
        one.contact_position_uncertainty_radius_m = contacts[0].position_uncertainty_radius_m;
        one.contact_normal_uncertainty_rad = contacts[0].normal_uncertainty_rad;
        one.uncertainty_resolution_threshold = request->uncertainty_resolution_threshold;
        one.numerical_tolerance = request->numerical_tolerance;
        wm_rotational_action_transition_certificate oc{}; wm_rotational_action_transition_summary os{};
        if (wm_predict_rotational_action_conditioned_rigid_body_transition(&one, &oc, &os) != 0U ||
            std::memcmp(&result.bodies[ri], &oc.robot, sizeof(oc.robot)) != 0 ||
            std::memcmp(&result.bodies[oi], &oc.object, sizeof(oc.object)) != 0 ||
            result.kinetic_energy_before_j != oc.kinetic_energy_before_j ||
            result.kinetic_energy_after_j != oc.kinetic_energy_after_j ||
            result.energy_change_j != oc.energy_change_j) return 1U;
        result.one_contact_reduction_proven = 1U;
      }
    }
  }
  struct input_material { uint64_t request_id, action, environment, epoch, bodies[4], contacts[4];
    double time, horizon, uncertainty; uint32_t nb, nc; } input{};
  input.request_id = request->request_id; input.action = request->action.action_identity;
  input.environment = request->environment_snapshot_id; input.epoch = request->prediction_epoch_id;
  input.time = request->reference_time_s; input.horizon = request->propagation_horizon_s;
  input.uncertainty = uncertainty; input.nb = request->body_count; input.nc = request->contact_count;
  for (uint32_t i = 0; i < request->body_count; ++i) input.bodies[i] = bodies[i].state_identity;
  for (uint32_t i = 0; i < request->contact_count; ++i) input.contacts[i] = contacts[i].contact_identity;
  result.input_content_identity = cid(&input, sizeof(input));
  struct transition_material { uint64_t input, children[4]; uint32_t status, count; } tm{};
  tm.input = result.input_content_identity; tm.status = result.status; tm.count = result.body_count;
  for (uint32_t i = 0; i < result.body_count; ++i) tm.children[i] = result.bodies[i].child_state_identity;
  result.transition_identity = cid(&tm, sizeof(tm));
  auto sealed = result; sealed.certificate_id = 0U; result.certificate_id = cid(&sealed, sizeof(sealed));
  wm_action_conditioned_multicontact_scene_summary s{}; s.struct_size = sizeof(s);
  s.abi_version = WM_SIMULTANEOUS_MULTICONTACT_SCENE_ABI_VERSION; s.status = result.status;
  s.accepted = result.accepted; s.body_count = result.body_count; s.contact_count = result.contact_count;
  s.uncertainty_abstained = result.uncertainty_abstained; s.execution_authorized = result.execution_authorized;
  s.request_id = result.request_id; s.certificate_id = result.certificate_id;
  s.transition_identity = result.transition_identity; s.energy_change_j = result.energy_change_j;
  s.angular_momentum_residual_norm_kg_m2_s = result.angular_momentum_residual_norm_kg_m2_s;
  std::memcpy(output, &result, sizeof(result)); std::memcpy(summary, &s, sizeof(s)); return 0U;
}
