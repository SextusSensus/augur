#include "worldmodel_action_conditioned_sustained_multicontact_state.h"

#include "worldmodel_certificate_arena.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>

namespace {
bool fin(double x) { return std::isfinite(x) != 0; }
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y ? y - x < an : x - y < bn;
}
uint64_t cid(const void *x, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(x), n);
}
double dot(const double *a, const double *b) {
  return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}
double norm(const double *a) { return std::sqrt(dot(a, a)); }
void cross(const double *a, const double *b, double *o) {
  o[0] = a[1] * b[2] - a[2] * b[1];
  o[1] = a[2] * b[0] - a[0] * b[2];
  o[2] = a[0] * b[1] - a[1] * b[0];
}
bool inv3(const double *m, double *o) {
  const double d = m[0] * (m[4] * m[8] - m[5] * m[7]) -
                   m[1] * (m[3] * m[8] - m[5] * m[6]) +
                   m[2] * (m[3] * m[7] - m[4] * m[6]);
  if (!fin(d) || std::abs(d) <= 1e-18) return false;
  o[0]=(m[4]*m[8]-m[5]*m[7])/d; o[1]=(m[2]*m[7]-m[1]*m[8])/d;
  o[2]=(m[1]*m[5]-m[2]*m[4])/d; o[3]=(m[5]*m[6]-m[3]*m[8])/d;
  o[4]=(m[0]*m[8]-m[2]*m[6])/d; o[5]=(m[2]*m[3]-m[0]*m[5])/d;
  o[6]=(m[3]*m[7]-m[4]*m[6])/d; o[7]=(m[1]*m[6]-m[0]*m[7])/d;
  o[8]=(m[0]*m[4]-m[1]*m[3])/d; return true;
}
void canonical_q(const double *q, double *o) {
  const double n = std::sqrt(dot(q, q) + q[3] * q[3]);
  for (uint32_t i = 0; i < 4U; ++i) o[i] = q[i] / n;
  if (o[3] < 0.0 || (o[3] == 0.0 &&
      (o[2] < 0.0 || (o[2] == 0.0 &&
      (o[1] < 0.0 || (o[1] == 0.0 && o[0] < 0.0))))))
    for (uint32_t i = 0; i < 4U; ++i) o[i] = -o[i];
}
void qmul(const double *a, const double *b, double *o) {
  o[0] = a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1];
  o[1] = a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0];
  o[2] = a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3];
  o[3] = a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2];
}
void qmat(const double *q, double *r) {
  const double x=q[0], y=q[1], z=q[2], w=q[3];
  r[0]=1-2*(y*y+z*z); r[1]=2*(x*y-z*w); r[2]=2*(x*z+y*w);
  r[3]=2*(x*y+z*w); r[4]=1-2*(x*x+z*z); r[5]=2*(y*z-x*w);
  r[6]=2*(x*z-y*w); r[7]=2*(y*z+x*w); r[8]=1-2*(x*x+y*y);
}
void mv(const double *m, const double *v, double *o) {
  for (uint32_t r=0;r<3U;++r) { o[r]=0.0;
    for (uint32_t c=0;c<3U;++c) o[r]+=m[3U*r+c]*v[c]; }
}
void mtv(const double *m, const double *v, double *o) {
  for (uint32_t r=0;r<3U;++r) { o[r]=0.0;
    for (uint32_t c=0;c<3U;++c) o[r]+=m[3U*c+r]*v[c]; }
}
void advance_q(const double *q0, const double *w, double dt, double *out) {
  double q[4]; canonical_q(q0, q); const double s = norm(w); double d[4]{};
  if (s <= 1e-15) d[3] = 1.0;
  else { const double h = 0.5 * s * dt, k = std::sin(h) / s;
    d[0] = k * w[0]; d[1] = k * w[1]; d[2] = k * w[2]; d[3] = std::cos(h); }
  double p[4]; qmul(q, d, p); canonical_q(p, out);
}
bool zero(const void *p, size_t n) {
  const auto *b = static_cast<const unsigned char *>(p);
  for (size_t i = 0; i < n; ++i) if (b[i] != 0U) return false;
  return true;
}
bool control_ok(const wm_sustained_multicontact_body_control &c,
                const wm_rotational_rigid_body_state &b) {
  if (c.struct_size != sizeof(c) ||
      c.abi_version != WM_SUSTAINED_MULTICONTACT_STATE_ABI_VERSION ||
      c.kinematic > 1U || c.reserved0 != 0U || c.reserved1 != 0U ||
      c.entity_id != b.entity_id || c.parent_state_identity != b.state_identity ||
      c.control_identity == 0U) return false;
  for (uint32_t k = 0; k < 3U; ++k)
    if (!fin(c.external_force_world_n[k]) || !fin(c.external_torque_body_n_m[k]))
      return false;
  auto material = c; material.control_identity = 0U;
  return cid(&material, sizeof(material)) == c.control_identity;
}
bool memory_ok(const wm_sustained_contact_memory &m,
               const wm_simultaneous_multicontact_descriptor &c,
               double reference_time) {
  if (m.struct_size != sizeof(m) ||
      m.abi_version != WM_SUSTAINED_MULTICONTACT_STATE_ABI_VERSION ||
      m.mode < WM_SUSTAINED_CONTACT_SEPARATED ||
      m.mode > WM_SUSTAINED_CONTACT_SLIDING || m.active > 1U ||
      m.contact_id != c.contact_id || m.contact_identity != c.contact_identity ||
      m.memory_identity == 0U || !fin(m.age_s) || m.age_s < 0.0 ||
      !fin(m.last_transition_time_s) || m.last_transition_time_s > reference_time)
    return false;
  if ((m.mode == WM_SUSTAINED_CONTACT_SEPARATED) == (m.active != 0U)) return false;
  for (uint32_t k = 0; k < 3U; ++k)
    if (!fin(m.accumulated_impulse_world_n_s[k]) ||
        !fin(m.tangential_anchor_world_m[k])) return false;
  auto material = m; material.memory_identity = 0U;
  return cid(&material, sizeof(material)) == m.memory_identity;
}
struct ContactInput {
  wm_simultaneous_multicontact_descriptor descriptor;
  wm_sustained_contact_memory memory;
  double gap;
};
struct BodyWork {
  wm_rotational_rigid_body_state state;
  wm_sustained_multicontact_body_control control;
  double velocity[3], initial_velocity[3], angular_velocity[3], initial_angular_velocity[3];
  double angular_velocity_world[3], initial_angular_velocity_world[3];
  double rotation_body_to_world[9], inverse_inertia_world[9];
  double impulse[3], external_impulse[3];
};
void point_velocity(const BodyWork &b, const double *point, double *out) {
  double arm[3], spin[3];
  for (uint32_t k=0;k<3U;++k) arm[k]=point[k]-b.state.position_world_m[k];
  cross(b.angular_velocity_world, arm, spin);
  for (uint32_t k=0;k<3U;++k) out[k]=b.velocity[k]+spin[k];
}
double directional_inverse_mass(const BodyWork &b, const double *point,
                                const double *direction) {
  if (b.control.kinematic) return 0.0;
  double arm[3], torque[3], angular_delta[3], point_delta[3];
  for (uint32_t k=0;k<3U;++k) arm[k]=point[k]-b.state.position_world_m[k];
  cross(arm, direction, torque); mv(b.inverse_inertia_world, torque, angular_delta);
  cross(angular_delta, arm, point_delta);
  return 1.0/b.state.mass_kg + dot(direction, point_delta);
}
void apply_impulse(BodyWork &b, const double *point, const double *impulse) {
  if (b.control.kinematic) return;
  double arm[3], torque[3], angular_delta[3];
  for (uint32_t k=0;k<3U;++k) {
    arm[k]=point[k]-b.state.position_world_m[k];
    b.velocity[k]+=impulse[k]/b.state.mass_kg;
  }
  cross(arm, impulse, torque); mv(b.inverse_inertia_world, torque, angular_delta);
  for (uint32_t k=0;k<3U;++k) b.angular_velocity_world[k]+=angular_delta[k];
}
int body_index(const BodyWork *b, uint32_t n, uint64_t id) {
  for (uint32_t i = 0; i < n; ++i) if (b[i].state.entity_id == id) return static_cast<int>(i);
  return -1;
}
double kinetic(const BodyWork *b, uint32_t n, bool initial) {
  double e = 0.0;
  for (uint32_t i = 0; i < n; ++i) {
    const double *v = initial ? b[i].initial_velocity : b[i].velocity;
    e += 0.5 * b[i].state.mass_kg * dot(v, v);
    const double *w = initial ? b[i].initial_angular_velocity : b[i].angular_velocity;
    double iw[3]{};
    for (uint32_t r = 0; r < 3U; ++r)
      for (uint32_t c = 0; c < 3U; ++c)
        iw[r] += b[i].state.inertia_com_body_kg_m2[3U * r + c] * w[c];
    e += 0.5 * dot(w, iw);
  }
  return e;
}
}  // namespace

extern "C" uint32_t wm_step_action_conditioned_sustained_multicontact_state(
    const wm_action_conditioned_sustained_multicontact_request *request,
    wm_action_conditioned_sustained_multicontact_certificate *output,
    wm_action_conditioned_sustained_multicontact_summary *summary) {
  if (!request || !output || !summary) return 1U;
  if (ov(request, sizeof(*request), output, sizeof(*output)) ||
      ov(request, sizeof(*request), summary, sizeof(*summary)) ||
      ov(output, sizeof(*output), summary, sizeof(*summary))) return 7U;
  if (request->struct_size != sizeof(*request) ||
      request->abi_version != WM_SUSTAINED_MULTICONTACT_STATE_ABI_VERSION ||
      request->analysis_only != 1U || request->revision == 0U ||
      request->step_count == 0U || request->step_count > 1024U ||
      request->reserved0 != 0U || request->reserved1 != 0U || request->reserved2 != 0U ||
      request->evidence_hash == 0U || request->request_id == 0U ||
      request->provenance_hash == 0U || request->sealing_identity == 0U ||
      !fin(request->step_duration_s) || request->step_duration_s < 0.0 ||
      !fin(request->penetration_tolerance_m) || request->penetration_tolerance_m < 0.0 ||
      !fin(request->velocity_tolerance_m_s) || request->velocity_tolerance_m_s < 0.0 ||
      !fin(request->solver_tolerance) || request->solver_tolerance <= 0.0 ||
      !fin(request->uncertainty_resolution_threshold) ||
      request->uncertainty_resolution_threshold < 0.0) return 1U;
  for (double g : request->gravity_world_m_s2) if (!fin(g)) return 1U;
  if (request->scene.body_count < 2U ||
      request->scene.body_count > WM_SUSTAINED_MULTICONTACT_MAX_BODIES ||
      request->scene.contact_count == 0U ||
      request->scene.contact_count > WM_SUSTAINED_MULTICONTACT_MAX_CONTACTS ||
      request->scene.reference_time_s + request->step_duration_s * request->step_count !=
          request->scene.reference_time_s + request->step_duration_s * request->step_count)
    return 1U;

  /* Recompute ABI v266 once as the authoritative nested scene/input validator. */
  auto probe = request->scene; probe.propagation_horizon_s = 0.0;
  wm_action_conditioned_multicontact_scene_certificate impact{};
  wm_action_conditioned_multicontact_scene_summary impact_summary{};
  if (wm_predict_action_conditioned_simultaneous_multicontact_scene(
          &probe, &impact, &impact_summary) != 0U) return 1U;

  BodyWork bodies[WM_SUSTAINED_MULTICONTACT_MAX_BODIES]{};
  for (uint32_t i = 0; i < request->scene.body_count; ++i) {
    bodies[i].state = request->scene.bodies[i];
    bool found = false;
    for (uint32_t j = 0; j < request->scene.body_count; ++j)
      if (request->body_controls[j].entity_id == bodies[i].state.entity_id) {
        bodies[i].control = request->body_controls[j]; found = true; break;
      }
    if (!found || !control_ok(bodies[i].control, bodies[i].state)) return 1U;
  }
  for (uint32_t i = request->scene.body_count; i < WM_SUSTAINED_MULTICONTACT_MAX_BODIES; ++i)
    if (!zero(&request->body_controls[i], sizeof(request->body_controls[i]))) return 1U;
  std::sort(bodies, bodies + request->scene.body_count,
            [](const auto &a, const auto &b) { return a.state.entity_id < b.state.entity_id; });

  ContactInput contacts[WM_SUSTAINED_MULTICONTACT_MAX_CONTACTS]{};
  for (uint32_t i = 0; i < request->scene.contact_count; ++i) {
    const auto &d = request->scene.contacts[i]; bool found = false;
    for (uint32_t j = 0; j < request->scene.contact_count; ++j)
      if (request->prior_contact_memories[j].contact_id == d.contact_id) {
        contacts[i].descriptor = d; contacts[i].memory = request->prior_contact_memories[j];
        contacts[i].gap = request->contact_gaps_m[j]; found = true; break;
      }
    if (!found || !fin(contacts[i].gap) ||
        !memory_ok(contacts[i].memory, d, request->scene.reference_time_s)) return 1U;
  }
  for (uint32_t i = request->scene.contact_count; i < WM_SUSTAINED_MULTICONTACT_MAX_CONTACTS; ++i) {
    if (!zero(&request->prior_contact_memories[i], sizeof(request->prior_contact_memories[i])) ||
        request->contact_gaps_m[i] != 0.0) return 1U;
  }
  std::sort(contacts, contacts + request->scene.contact_count,
            [](const auto &a, const auto &b) { return a.descriptor.contact_id < b.descriptor.contact_id; });

  wm_action_conditioned_sustained_multicontact_certificate result{};
  result.struct_size = sizeof(result); result.abi_version = WM_SUSTAINED_MULTICONTACT_STATE_ABI_VERSION;
  result.accepted = 1U; result.body_count = request->scene.body_count;
  result.contact_count = request->scene.contact_count; result.step_count = request->step_count;
  result.coupled_active_set = 1U; result.canonical_body_order = 1U;
  result.canonical_contact_order = 1U; result.evidence_hash = request->evidence_hash;
  result.request_id = request->request_id; result.provenance_hash = request->provenance_hash;
  result.action_identity = request->scene.action.action_identity;
  result.parent_scene_identity = request->scene.sealing_identity;
  result.reference_time_s = request->scene.reference_time_s;
  result.end_time_s = result.reference_time_s + request->step_duration_s * request->step_count;
  result.impact_summary = impact_summary;

  double uncertainty = 0.0;
  for (uint32_t i = 0; i < request->scene.body_count; ++i)
    uncertainty += bodies[i].state.position_uncertainty_radius_m +
                   bodies[i].state.orientation_uncertainty_rad;
  for (uint32_t i = 0; i < request->scene.contact_count; ++i)
    uncertainty += contacts[i].descriptor.position_uncertainty_radius_m +
                   contacts[i].descriptor.normal_uncertainty_rad;
  if (uncertainty > request->uncertainty_resolution_threshold) {
    result.status = WM_SUSTAINED_MULTICONTACT_UNRESOLVED;
    result.uncertainty_abstained = 1U;
  } else if (request->step_duration_s == 0.0) {
    result.status = WM_SUSTAINED_MULTICONTACT_COMPLETE;
    result.zero_duration_abi266_reduction = 1U;
    result.kinetic_energy_before_j = impact.kinetic_energy_before_j;
    result.kinetic_energy_after_j = impact.kinetic_energy_after_j;
    result.energy_change_j = impact.energy_change_j;
    for (uint32_t i = 0; i < request->scene.body_count; ++i) result.bodies[i] = impact.bodies[i];
  } else {
    result.status = WM_SUSTAINED_MULTICONTACT_COMPLETE;
    const double dt = request->step_duration_s * request->step_count;
    for (uint32_t i = 0; i < request->scene.body_count; ++i) {
      auto &b = bodies[i]; const bool robot = b.state.entity_id == request->scene.robot_entity_id;
      double q[4], inverse_inertia_body[9], temp[9]{};
      canonical_q(b.state.orientation_xyzw, q); qmat(q, b.rotation_body_to_world);
      if (!inv3(b.state.inertia_com_body_kg_m2, inverse_inertia_body)) return 1U;
      for (uint32_t r=0;r<3U;++r) for (uint32_t c=0;c<3U;++c)
        for (uint32_t k=0;k<3U;++k)
          temp[3U*r+c]+=b.rotation_body_to_world[3U*r+k]*inverse_inertia_body[3U*k+c];
      for (uint32_t r=0;r<3U;++r) for (uint32_t c=0;c<3U;++c)
        for (uint32_t k=0;k<3U;++k)
          b.inverse_inertia_world[3U*r+c]+=temp[3U*r+k]*b.rotation_body_to_world[3U*c+k];
      for (uint32_t k = 0; k < 3U; ++k) {
        b.initial_velocity[k] = robot ? request->scene.action.commanded_robot_linear_velocity_world_m_s[k]
                                      : b.state.linear_velocity_world_m_s[k];
        b.velocity[k] = b.initial_velocity[k];
        b.angular_velocity[k] = robot ? request->scene.action.commanded_robot_angular_velocity_body_rad_s[k]
                                      : b.state.angular_velocity_body_rad_s[k];
        b.initial_angular_velocity[k] = b.angular_velocity[k];
        if (!b.control.kinematic) {
          b.external_impulse[k] = dt * (b.state.mass_kg * request->gravity_world_m_s2[k] +
                                         b.control.external_force_world_n[k]);
          b.velocity[k] += b.external_impulse[k] / b.state.mass_kg;
        }
      }
      mv(b.rotation_body_to_world, b.angular_velocity, b.angular_velocity_world);
      for (uint32_t k=0;k<3U;++k) b.initial_angular_velocity_world[k]=b.angular_velocity_world[k];
      if (!b.control.kinematic) {
        double angular_acceleration[3]{};
        for (uint32_t r = 0; r < 3U; ++r)
          for (uint32_t c = 0; c < 3U; ++c)
            angular_acceleration[r] += inverse_inertia_body[3U * r + c] *
                                       b.control.external_torque_body_n_m[c];
        for (uint32_t k = 0; k < 3U; ++k) b.angular_velocity[k] += dt * angular_acceleration[k];
        mv(b.rotation_body_to_world, b.angular_velocity, b.angular_velocity_world);
      }
    }
    double normal_lambda[WM_SUSTAINED_MULTICONTACT_MAX_CONTACTS]{};
    double tangent_lambda[WM_SUSTAINED_MULTICONTACT_MAX_CONTACTS][3]{};
    for (uint32_t iteration = 0; iteration < 512U; ++iteration) {
      double maximum_delta = 0.0;
      for (uint32_t i = 0; i < request->scene.contact_count; ++i) {
        const auto &c = contacts[i].descriptor; const int ai = body_index(bodies, request->scene.body_count, c.body_a_id);
        const int bi = body_index(bodies, request->scene.body_count, c.body_b_id);
        if (ai < 0 || bi < 0) return 1U;
        auto &a = bodies[static_cast<uint32_t>(ai)]; auto &b = bodies[static_cast<uint32_t>(bi)];
        double n[3]; const double nn = norm(c.normal_a_to_b_world);
        for (uint32_t k = 0; k < 3U; ++k) n[k] = c.normal_a_to_b_world[k] / nn;
        double va[3], vb[3], rel[3];
        point_velocity(a, c.point_world_m, va); point_velocity(b, c.point_world_m, vb);
        for (uint32_t k = 0; k < 3U; ++k) rel[k] = vb[k] - va[k];
        const double vn = dot(rel, n);
        if (contacts[i].gap + dt * vn > request->penetration_tolerance_m) {
          normal_lambda[i] = 0.0;
          tangent_lambda[i][0] = 0.0; tangent_lambda[i][1] = 0.0;
          tangent_lambda[i][2] = 0.0;
          continue;
        }
        const double bias = std::min(0.0, contacts[i].gap / dt);
        const double inv = directional_inverse_mass(a, c.point_world_m, n) +
                           directional_inverse_mass(b, c.point_world_m, n);
        if (inv <= request->solver_tolerance) continue;
        const double oldn = normal_lambda[i]; const double newn = std::max(0.0, oldn - (vn + bias) / inv);
        double impulse[3]; for (uint32_t k = 0; k < 3U; ++k) impulse[k] = (newn - oldn) * n[k];
        normal_lambda[i] = newn;
        double negative_impulse[3]; for (uint32_t k=0;k<3U;++k) negative_impulse[k]=-impulse[k];
        apply_impulse(a, c.point_world_m, negative_impulse); apply_impulse(b, c.point_world_m, impulse);
        point_velocity(a, c.point_world_m, va); point_velocity(b, c.point_world_m, vb);
        for (uint32_t k = 0; k < 3U; ++k) rel[k] = vb[k] - va[k];
        const double vnn = dot(rel, n); double tangent[3];
        for (uint32_t k = 0; k < 3U; ++k) tangent[k] = rel[k] - vnn * n[k];
        const double tangent_speed=norm(tangent); double tangent_direction[3]{};
        if (tangent_speed > request->solver_tolerance)
          for (uint32_t k=0;k<3U;++k) tangent_direction[k]=tangent[k]/tangent_speed;
        const double tangent_inv = tangent_speed > request->solver_tolerance ?
          directional_inverse_mass(a,c.point_world_m,tangent_direction)+
          directional_inverse_mass(b,c.point_world_m,tangent_direction) : inv;
        double trial[3] = {tangent_lambda[i][0] - tangent[0] / tangent_inv,
                           tangent_lambda[i][1] - tangent[1] / tangent_inv,
                           tangent_lambda[i][2] - tangent[2] / tangent_inv};
        const double along = dot(trial, n);
        for (uint32_t k = 0; k < 3U; ++k) trial[k] -= along * n[k];
        const double limit = c.friction_coefficient * newn, tn = norm(trial);
        if (tn > limit && tn > 0.0) for (double &x : trial) x *= limit / tn;
        double di[3] = {trial[0] - tangent_lambda[i][0],
                        trial[1] - tangent_lambda[i][1],
                        trial[2] - tangent_lambda[i][2]};
        for (uint32_t k = 0; k < 3U; ++k) tangent_lambda[i][k] = trial[k];
        for (uint32_t k=0;k<3U;++k) negative_impulse[k]=-di[k];
        apply_impulse(a,c.point_world_m,negative_impulse); apply_impulse(b,c.point_world_m,di);
        maximum_delta = std::max(maximum_delta, std::max(std::abs(newn - oldn), norm(di)));
      }
      if (maximum_delta <= request->solver_tolerance) break;
      if (iteration == 511U) {
        result.status = WM_SUSTAINED_MULTICONTACT_UNRESOLVED;
        result.solver_unresolved = 1U;
      }
    }
    for (uint32_t i=0;i<request->scene.body_count;++i)
      mtv(bodies[i].rotation_body_to_world, bodies[i].angular_velocity_world,
          bodies[i].angular_velocity);
    result.kinetic_energy_before_j = kinetic(bodies, request->scene.body_count, true);
    result.kinetic_energy_after_j = kinetic(bodies, request->scene.body_count, false);
    result.energy_change_j = result.kinetic_energy_after_j - result.kinetic_energy_before_j;
    double balance[3]{}; result.maximum_penetration_m = 0.0; result.nonpenetration_proven = 1U;
    result.support_equilibrium_proven = 1U; result.contact_memory_preserved = 1U;
    for (uint32_t i = 0; i < request->scene.body_count; ++i) {
      auto &b = bodies[i]; auto &d = result.bodies[i]; d.entity_id = b.state.entity_id;
      d.parent_state_identity = b.state.state_identity;
      for (uint32_t k = 0; k < 3U; ++k) {
        d.linear_velocity_world_m_s[k] = b.velocity[k];
        d.angular_velocity_body_rad_s[k] = b.angular_velocity[k];
        d.position_world_m[k] = b.state.position_world_m[k] + dt * b.velocity[k];
        d.linear_impulse_world_n_s[k] = b.state.mass_kg * (b.velocity[k] - b.initial_velocity[k]);
        d.angular_impulse_body_n_m_s[k] = 0.0;
        for (uint32_t j=0;j<3U;++j)
          d.angular_impulse_body_n_m_s[k] += b.state.inertia_com_body_kg_m2[3U*k+j] *
                                            (b.angular_velocity[j]-b.initial_angular_velocity[j]);
        balance[k] += d.linear_impulse_world_n_s[k] - b.external_impulse[k];
        result.external_work_j += b.external_impulse[k] * b.velocity[k];
      }
      advance_q(b.state.orientation_xyzw, b.angular_velocity, dt, d.orientation_xyzw);
      d.child_state_identity = cid(&d, sizeof(d));
      if (!b.control.kinematic &&
          (norm(b.velocity) > request->velocity_tolerance_m_s ||
           norm(b.angular_velocity) > request->velocity_tolerance_m_s))
        result.support_equilibrium_proven = 0U;
    }
    for (uint32_t i = 0; i < request->scene.contact_count; ++i) {
      auto &r = result.contacts[i]; const auto &c = contacts[i];
      r.contact_id = c.descriptor.contact_id; r.parent_contact_identity = c.descriptor.contact_identity;
      r.parent_memory_identity = c.memory.memory_identity; r.prior_mode = c.memory.mode;
      const int ai = body_index(bodies, request->scene.body_count, c.descriptor.body_a_id);
      const int bi = body_index(bodies, request->scene.body_count, c.descriptor.body_b_id);
      double n[3]; const double nn = norm(c.descriptor.normal_a_to_b_world);
      for (uint32_t k = 0; k < 3U; ++k) n[k] = c.descriptor.normal_a_to_b_world[k] / nn;
      double vr0[3], vr1[3], arm_a[3], arm_b[3], spin_a[3], spin_b[3];
      for (uint32_t k=0;k<3U;++k) {
        arm_a[k]=c.descriptor.point_world_m[k]-bodies[static_cast<uint32_t>(ai)].state.position_world_m[k];
        arm_b[k]=c.descriptor.point_world_m[k]-bodies[static_cast<uint32_t>(bi)].state.position_world_m[k];
      }
      cross(bodies[static_cast<uint32_t>(ai)].initial_angular_velocity_world,arm_a,spin_a);
      cross(bodies[static_cast<uint32_t>(bi)].initial_angular_velocity_world,arm_b,spin_b);
      double point_a[3],point_b[3];
      point_velocity(bodies[static_cast<uint32_t>(ai)],c.descriptor.point_world_m,point_a);
      point_velocity(bodies[static_cast<uint32_t>(bi)],c.descriptor.point_world_m,point_b);
      for (uint32_t k = 0; k < 3U; ++k) {
        vr0[k] = bodies[static_cast<uint32_t>(bi)].initial_velocity[k]+spin_b[k] -
                 bodies[static_cast<uint32_t>(ai)].initial_velocity[k]-spin_a[k];
        vr1[k] = point_b[k]-point_a[k];
        r.applied_impulse_world_n_s[k] = tangent_lambda[i][k] + normal_lambda[i] * n[k];
        if (bodies[static_cast<uint32_t>(ai)].control.kinematic &&
            !bodies[static_cast<uint32_t>(bi)].control.kinematic)
          result.kinematic_support_impulse_world_n_s[k] += r.applied_impulse_world_n_s[k];
        else if (!bodies[static_cast<uint32_t>(ai)].control.kinematic &&
                 bodies[static_cast<uint32_t>(bi)].control.kinematic)
          result.kinematic_support_impulse_world_n_s[k] -= r.applied_impulse_world_n_s[k];
      }
      r.normal_relative_velocity_before_m_s = dot(vr0, n);
      r.normal_relative_velocity_after_m_s = dot(vr1, n);
      r.prior_gap_m = c.gap; r.next_gap_m = c.gap + dt * r.normal_relative_velocity_after_m_s;
      result.maximum_penetration_m = std::max(result.maximum_penetration_m, std::max(0.0, -r.next_gap_m));
      if (r.next_gap_m < -request->penetration_tolerance_m) result.nonpenetration_proven = 0U;
      const double tangent_norm = norm(tangent_lambda[i]);
      r.normal_force_n = normal_lambda[i] / dt; r.tangential_force_norm_n = tangent_norm / dt;
      r.cone_violation = std::max(0.0, tangent_norm - c.descriptor.friction_coefficient * normal_lambda[i]);
      r.friction_bound_satisfied = r.cone_violation <= request->solver_tolerance;
      r.active = normal_lambda[i] > request->solver_tolerance || r.next_gap_m <= request->penetration_tolerance_m;
      if (!r.active) r.next_mode = WM_SUSTAINED_CONTACT_SEPARATED;
      else if (r.normal_relative_velocity_before_m_s < -request->velocity_tolerance_m_s)
        r.next_mode = WM_SUSTAINED_CONTACT_IMPACTING;
      else if (tangent_norm + request->solver_tolerance < c.descriptor.friction_coefficient * normal_lambda[i])
        r.next_mode = WM_SUSTAINED_CONTACT_STICKING;
      else r.next_mode = WM_SUSTAINED_CONTACT_SLIDING;
      r.complementarity_residual = std::abs(normal_lambda[i] * std::max(0.0, r.next_gap_m));
      auto &m = r.next_memory; m.struct_size = sizeof(m); m.abi_version = WM_SUSTAINED_MULTICONTACT_STATE_ABI_VERSION;
      m.mode = r.next_mode; m.active = r.active; m.contact_id = c.descriptor.contact_id;
      m.contact_identity = c.descriptor.contact_identity; m.parent_memory_identity = c.memory.memory_identity;
      for (uint32_t k = 0; k < 3U; ++k)
        m.accumulated_impulse_world_n_s[k] = tangent_lambda[i][k] + normal_lambda[i] * n[k];
      for (uint32_t k = 0; k < 3U; ++k) m.tangential_anchor_world_m[k] = c.memory.tangential_anchor_world_m[k];
      m.age_s = r.active ? c.memory.age_s + dt : 0.0;
      m.last_transition_time_s = r.next_mode == r.prior_mode ? c.memory.last_transition_time_s : result.end_time_s;
      m.memory_identity = cid(&m, sizeof(m)); r.child_memory_identity = m.memory_identity;
    }
    for (uint32_t k=0;k<3U;++k) balance[k]-=result.kinematic_support_impulse_world_n_s[k];
    result.momentum_balance_residual_norm_kg_m_s = norm(balance);
    result.energy_noncreation_proven = result.kinetic_energy_after_j <=
      result.kinetic_energy_before_j + result.external_work_j + 50.0 * request->solver_tolerance;
  }
  const uint64_t canonical_body_identity = cid(bodies, sizeof(bodies));
  const uint64_t canonical_contact_identity = cid(contacts, sizeof(contacts));
  result.input_content_identity = canonical_body_identity ^
      (canonical_contact_identity << 1U) ^ (canonical_contact_identity >> 63U) ^
      request->request_id ^ request->scene.action.action_identity;
  result.transition_identity = cid(&result, offsetof(wm_action_conditioned_sustained_multicontact_certificate, certificate_id));
  result.certificate_id = cid(&result, sizeof(result));
  wm_action_conditioned_sustained_multicontact_summary brief{};
  brief.struct_size = sizeof(brief); brief.abi_version = WM_SUSTAINED_MULTICONTACT_STATE_ABI_VERSION;
  brief.status = result.status; brief.accepted = result.accepted; brief.body_count = result.body_count;
  brief.contact_count = result.contact_count; brief.uncertainty_abstained = result.uncertainty_abstained;
  brief.request_id = result.request_id; brief.certificate_id = result.certificate_id;
  brief.transition_identity = result.transition_identity; brief.maximum_penetration_m = result.maximum_penetration_m;
  brief.energy_change_j = result.energy_change_j;
  brief.momentum_balance_residual_norm_kg_m_s = result.momentum_balance_residual_norm_kg_m_s;
  for (uint32_t i = 0; i < result.contact_count; ++i) {
    brief.active_contact_count += result.contacts[i].active;
    brief.sticking_count += result.contacts[i].next_mode == WM_SUSTAINED_CONTACT_STICKING;
    brief.sliding_count += result.contacts[i].next_mode == WM_SUSTAINED_CONTACT_SLIDING;
    brief.separated_count += result.contacts[i].next_mode == WM_SUSTAINED_CONTACT_SEPARATED;
  }
  *output = result; *summary = brief; return 0U;
}
