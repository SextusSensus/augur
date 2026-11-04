#include "worldmodel_rotational_action_conditioned_rigid_body_transition.h"

#include "worldmodel_certificate_arena.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>

namespace {
bool finite(double value) { return std::isfinite(value) != 0; }
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  return x < y ? y - x < an : x - y < bn;
}
uint64_t identity(const void *value, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(value), size);
}
double dot(const double *a, const double *b) {
  return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}
void cross(const double *a, const double *b, double *out) {
  out[0] = a[1] * b[2] - a[2] * b[1];
  out[1] = a[2] * b[0] - a[0] * b[2];
  out[2] = a[0] * b[1] - a[1] * b[0];
}
double norm(const double *a) { return std::sqrt(dot(a, a)); }
void mat_vec(const double *matrix, const double *vector, double *out) {
  for (uint32_t row = 0; row < 3U; ++row) {
    out[row] = 0.0;
    for (uint32_t column = 0; column < 3U; ++column)
      out[row] += matrix[3U * row + column] * vector[column];
  }
}
void quat_normalize_canonical(const double *input, double *output) {
  const double magnitude = std::sqrt(input[0] * input[0] + input[1] * input[1] +
                                     input[2] * input[2] + input[3] * input[3]);
  for (uint32_t index = 0; index < 4U; ++index) output[index] = input[index] / magnitude;
  const bool negate = output[3] < 0.0 ||
                      (output[3] == 0.0 &&
                       (output[2] < 0.0 ||
                        (output[2] == 0.0 &&
                         (output[1] < 0.0 ||
                          (output[1] == 0.0 && output[0] < 0.0)))));
  if (negate)
    for (uint32_t index = 0; index < 4U; ++index) output[index] = -output[index];
}
void quat_to_matrix(const double *q, double *r) {
  const double x = q[0], y = q[1], z = q[2], w = q[3];
  r[0] = 1.0 - 2.0 * (y * y + z * z);
  r[1] = 2.0 * (x * y - z * w);
  r[2] = 2.0 * (x * z + y * w);
  r[3] = 2.0 * (x * y + z * w);
  r[4] = 1.0 - 2.0 * (x * x + z * z);
  r[5] = 2.0 * (y * z - x * w);
  r[6] = 2.0 * (x * z - y * w);
  r[7] = 2.0 * (y * z + x * w);
  r[8] = 1.0 - 2.0 * (x * x + y * y);
}
void quat_multiply(const double *a, const double *b, double *out) {
  out[0] = a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1];
  out[1] = a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0];
  out[2] = a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3];
  out[3] = a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2];
}
void advance_orientation(const double *q, const double *omega_body,
                         double duration, double *out) {
  const double speed = norm(omega_body);
  double delta[4]{};
  if (speed <= 1e-15) {
    delta[3] = 1.0;
  } else {
    const double half = 0.5 * speed * duration;
    const double scale = std::sin(half) / speed;
    delta[0] = omega_body[0] * scale;
    delta[1] = omega_body[1] * scale;
    delta[2] = omega_body[2] * scale;
    delta[3] = std::cos(half);
  }
  double product[4];
  quat_multiply(q, delta, product);
  quat_normalize_canonical(product, out);
}
bool valid_spd(const double *matrix, double tolerance) {
  for (uint32_t index = 0; index < 9U; ++index)
    if (!finite(matrix[index])) return false;
  if (std::abs(matrix[1] - matrix[3]) > tolerance ||
      std::abs(matrix[2] - matrix[6]) > tolerance ||
      std::abs(matrix[5] - matrix[7]) > tolerance)
    return false;
  const double l00 = matrix[0];
  const double d2 = matrix[0] * matrix[4] - matrix[1] * matrix[3];
  const double determinant =
      matrix[0] * (matrix[4] * matrix[8] - matrix[5] * matrix[7]) -
      matrix[1] * (matrix[3] * matrix[8] - matrix[5] * matrix[6]) +
      matrix[2] * (matrix[3] * matrix[7] - matrix[4] * matrix[6]);
  return l00 > tolerance && d2 > tolerance && determinant > tolerance;
}
bool valid_body(const wm_rotational_rigid_body_state &body, uint64_t world_frame,
                double tolerance) {
  if (body.struct_size != sizeof(body) ||
      body.abi_version != WM_ROTATIONAL_ACTION_TRANSITION_ABI_VERSION ||
      body.entity_kind == 0U || body.reserved0 != 0U || body.entity_id == 0U ||
      body.world_frame_id != world_frame || body.world_frame_id > UINT32_MAX ||
      body.body_frame_id == 0U || body.body_frame_id > UINT32_MAX ||
      body.provenance_hash == 0U ||
      body.state_identity == 0U || !finite(body.mass_kg) || body.mass_kg <= 0.0 ||
      !finite(body.position_uncertainty_radius_m) ||
      body.position_uncertainty_radius_m < 0.0 ||
      !finite(body.orientation_uncertainty_rad) ||
      body.orientation_uncertainty_rad < 0.0 ||
      !valid_spd(body.inertia_com_body_kg_m2, tolerance))
    return false;
  double qnorm = 0.0;
  for (double component : body.orientation_xyzw) {
    if (!finite(component)) return false;
    qnorm += component * component;
  }
  if (qnorm <= tolerance * tolerance) return false;
  for (uint32_t axis = 0; axis < 3U; ++axis)
    if (!finite(body.position_world_m[axis]) ||
        !finite(body.linear_velocity_world_m_s[axis]) ||
        !finite(body.angular_velocity_body_rad_s[axis]))
      return false;
  auto material = body;
  material.state_identity = 0U;
  return identity(&material, sizeof(material)) == body.state_identity;
}
bool valid_action(const wm_rotational_contact_action &action, uint64_t object_id) {
  if (action.struct_size != sizeof(action) ||
      action.abi_version != WM_ROTATIONAL_ACTION_TRANSITION_ABI_VERSION ||
      action.action_kind != 1U || action.reserved0 != 0U || action.action_id == 0U ||
      action.target_entity_id != object_id || action.provenance_hash == 0U ||
      action.action_identity == 0U)
    return false;
  for (uint32_t axis = 0; axis < 3U; ++axis)
    if (!finite(action.commanded_robot_linear_velocity_world_m_s[axis]) ||
        !finite(action.commanded_robot_angular_velocity_body_rad_s[axis]))
      return false;
  auto material = action;
  material.action_identity = 0U;
  return identity(&material, sizeof(material)) == action.action_identity;
}
void fill_lower_body(const wm_rotational_rigid_body_state &source,
                     const double *linear_velocity, const double *angular_velocity,
                     wm_impact_body &body) {
  body.struct_size = sizeof(body);
  body.abi_version = WM_COUPLED_IMPACT_ABI_VERSION;
  body.body_id = source.entity_id;
  double q[4], rotation[9];
  quat_normalize_canonical(source.orientation_xyzw, q);
  quat_to_matrix(q, rotation);
  body.body_to_world[15] = 1.0;
  for (uint32_t row = 0; row < 3U; ++row) {
    for (uint32_t column = 0; column < 3U; ++column)
      body.body_to_world[4U * row + column] = rotation[3U * row + column];
    body.body_to_world[4U * row + 3U] = source.position_world_m[row];
    body.linear_velocity_world_m_s[row] = linear_velocity[row];
    body.angular_velocity_body_rad_s[row] = angular_velocity[row];
  }
  body.mass_kg = source.mass_kg;
  std::memcpy(body.inertia_com_body_kg_m2, source.inertia_com_body_kg_m2,
              sizeof(body.inertia_com_body_kg_m2));
  body.body_frame = static_cast<uint32_t>(source.body_frame_id);
  body.world_frame = static_cast<uint32_t>(source.world_frame_id);
  body.position_unit = 1U;
  body.velocity_unit = 10U;
}
void angular_momentum(const wm_rotational_rigid_body_state &body,
                      const double *linear_velocity, const double *angular_velocity,
                      double *out) {
  double linear_momentum[3], orbital[3], body_spin[3], q[4], rotation[9], spin[3];
  for (uint32_t axis = 0; axis < 3U; ++axis)
    linear_momentum[axis] = body.mass_kg * linear_velocity[axis];
  cross(body.position_world_m, linear_momentum, orbital);
  mat_vec(body.inertia_com_body_kg_m2, angular_velocity, body_spin);
  quat_normalize_canonical(body.orientation_xyzw, q);
  quat_to_matrix(q, rotation);
  mat_vec(rotation, body_spin, spin);
  for (uint32_t axis = 0; axis < 3U; ++axis) out[axis] = orbital[axis] + spin[axis];
}
}  // namespace

extern "C" uint32_t wm_predict_rotational_action_conditioned_rigid_body_transition(
    const wm_rotational_action_transition_request *request,
    wm_rotational_action_transition_certificate *output,
    wm_rotational_action_transition_summary *summary) {
  if (request == nullptr || output == nullptr || summary == nullptr) return 1U;
  if (overlaps(request, sizeof(*request), output, sizeof(*output)) ||
      overlaps(request, sizeof(*request), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), summary, sizeof(*summary)))
    return 7U;
  if (request->struct_size != sizeof(*request) ||
      request->abi_version != WM_ROTATIONAL_ACTION_TRANSITION_ABI_VERSION ||
      request->analysis_only != 1U || request->revision == 0U ||
      request->reserved0 != 0U || request->reserved1 != 0U ||
      request->reserved2 != 0U || request->reserved3 != 0U ||
      request->evidence_hash == 0U || request->request_id == 0U ||
      request->request_id > UINT32_MAX ||
      request->provenance_hash == 0U || request->sealing_identity == 0U ||
      request->world_frame_id == 0U || request->environment_snapshot_id == 0U ||
      request->prediction_epoch_id == 0U || !finite(request->reference_time_s) ||
      !finite(request->propagation_horizon_s) || request->propagation_horizon_s < 0.0 ||
      !finite(request->restitution) || request->restitution < 0.0 ||
      request->restitution > 1.0 || !finite(request->friction_coefficient) ||
      request->friction_coefficient < 0.0 ||
      !finite(request->contact_position_uncertainty_radius_m) ||
      request->contact_position_uncertainty_radius_m < 0.0 ||
      !finite(request->contact_normal_uncertainty_rad) ||
      request->contact_normal_uncertainty_rad < 0.0 ||
      !finite(request->uncertainty_resolution_threshold) ||
      request->uncertainty_resolution_threshold < 0.0 ||
      !finite(request->numerical_tolerance) || request->numerical_tolerance <= 0.0 ||
      !valid_body(request->robot, request->world_frame_id,
                  request->numerical_tolerance) ||
      !valid_body(request->object, request->world_frame_id,
                  request->numerical_tolerance) ||
      request->robot.entity_id == request->object.entity_id ||
      request->expected_robot_identity != request->robot.state_identity ||
      request->expected_object_identity != request->object.state_identity ||
      !valid_action(request->action, request->object.entity_id) ||
      request->expected_action_identity != request->action.action_identity)
    return 1U;
  double normal[3], normal_magnitude = 0.0;
  for (uint32_t axis = 0; axis < 3U; ++axis) {
    if (!finite(request->contact_point_world_m[axis]) ||
        !finite(request->contact_normal_robot_to_object_world[axis]))
      return 1U;
    normal_magnitude += request->contact_normal_robot_to_object_world[axis] *
                        request->contact_normal_robot_to_object_world[axis];
  }
  normal_magnitude = std::sqrt(normal_magnitude);
  if (normal_magnitude <= request->numerical_tolerance) return 1U;
  for (uint32_t axis = 0; axis < 3U; ++axis)
    normal[axis] = request->contact_normal_robot_to_object_world[axis] /
                   normal_magnitude;

  wm_rotational_action_transition_certificate result{};
  result.struct_size = sizeof(result);
  result.abi_version = WM_ROTATIONAL_ACTION_TRANSITION_ABI_VERSION;
  result.accepted = 1U;
  result.evidence_hash = request->evidence_hash;
  result.request_id = request->request_id;
  result.provenance_hash = request->provenance_hash;
  result.world_frame_id = request->world_frame_id;
  result.environment_snapshot_id = request->environment_snapshot_id;
  result.prediction_epoch_id = request->prediction_epoch_id;
  result.action_identity = request->action.action_identity;
  result.reference_time_s = request->reference_time_s;
  result.end_time_s = request->reference_time_s + request->propagation_horizon_s;
  if (!finite(result.end_time_s)) return 1U;

  const double total_contact_uncertainty =
      request->contact_position_uncertainty_radius_m +
      request->robot.position_uncertainty_radius_m +
      request->object.position_uncertainty_radius_m +
      request->contact_normal_uncertainty_rad +
      request->robot.orientation_uncertainty_rad +
      request->object.orientation_uncertainty_rad;
  if (total_contact_uncertainty > request->uncertainty_resolution_threshold) {
    result.status = WM_ROTATIONAL_ACTION_TRANSITION_UNRESOLVED;
    result.uncertainty_abstained = 1U;
  } else {
    wm_impact_body bodies[2]{};
    fill_lower_body(request->robot,
                    request->action.commanded_robot_linear_velocity_world_m_s,
                    request->action.commanded_robot_angular_velocity_body_rad_s,
                    bodies[0]);
    fill_lower_body(request->object, request->object.linear_velocity_world_m_s,
                    request->object.angular_velocity_body_rad_s, bodies[1]);
    wm_coupled_contact contact{};
    contact.struct_size = sizeof(contact);
    contact.abi_version = WM_COUPLED_IMPACT_ABI_VERSION;
    contact.contact_id = request->request_id;
    contact.body_a_id = request->robot.entity_id;
    contact.body_b_id = request->object.entity_id;
    std::memcpy(contact.point_world_m, request->contact_point_world_m,
                sizeof(contact.point_world_m));
    double solver_normal[3] = {-normal[0], -normal[1], -normal[2]};
    double helper[3] = {1.0, 0.0, 0.0};
    if (std::abs(solver_normal[0]) > 0.8) {
      helper[0] = 0.0;
      helper[1] = 1.0;
    }
    double tangent0[3], tangent1[3];
    cross(helper, solver_normal, tangent0);
    const double tangent_norm = norm(tangent0);
    for (double &component : tangent0) component /= tangent_norm;
    cross(solver_normal, tangent0, tangent1);
    for (uint32_t row = 0; row < 3U; ++row) {
      contact.contact_to_world[3U * row] = tangent0[row];
      contact.contact_to_world[3U * row + 1U] = tangent1[row];
      contact.contact_to_world[3U * row + 2U] = solver_normal[row];
    }
    contact.restitution = request->restitution;
    contact.friction_coefficient = request->friction_coefficient;
    contact.contact_frame = static_cast<uint32_t>(request->request_id);
    contact.world_frame = static_cast<uint32_t>(request->world_frame_id);
    contact.position_unit = 1U;
    contact.velocity_unit = 10U;
    wm_coupled_impact_policy policy{};
    policy.struct_size = sizeof(policy);
    policy.abi_version = WM_COUPLED_IMPACT_ABI_VERSION;
    policy.proposal_only = 1U;
    policy.maximum_iterations = 20000U;
    policy.solver_tolerance = request->numerical_tolerance;
    policy.physics_tolerance = std::max(request->numerical_tolerance, 1e-10);
    policy.minimum_pivot = request->numerical_tolerance;
    wm_coupled_body_result lower_bodies[2]{};
    if (wm_evaluate_coupled_impact(&policy, bodies, 2U, &contact, 1U,
                                   &result.lower_contact_result, 1U,
                                   lower_bodies, 2U, &result.lower_summary) != 0U ||
        result.lower_summary.solver_status != WM_COUPLED_SOLVER_CONVERGED ||
        result.lower_contact_result.mode == WM_CONTACT_MODE_SEPARATED)
      return 1U;
    result.status = WM_ROTATIONAL_ACTION_TRANSITION_COMPLETE;
    result.lower_solver_recomputed = 1U;
    result.contact_resolved = 1U;
    result.quaternion_normalized = 1U;
    result.kinetic_energy_before_j = result.lower_summary.kinetic_energy_before_j;
    result.kinetic_energy_after_j = result.lower_summary.kinetic_energy_after_j;
    result.energy_change_j = result.lower_summary.energy_change_j;
    result.energy_noncreation_proven =
        result.energy_change_j <= request->numerical_tolerance ? 1U : 0U;
    for (uint32_t axis = 0; axis < 3U; ++axis)
      result.contact_impulse_world_n_s[axis] =
          contact.contact_to_world[3U * axis] *
              result.lower_contact_result.impulse_contact_n_s[0] +
          contact.contact_to_world[3U * axis + 1U] *
              result.lower_contact_result.impulse_contact_n_s[1] +
          contact.contact_to_world[3U * axis + 2U] *
              result.lower_contact_result.impulse_contact_n_s[2];
    const wm_rotational_rigid_body_state *sources[2] = {&request->robot,
                                                         &request->object};
    wm_rotational_body_transition_result *destinations[2] = {&result.robot,
                                                              &result.object};
    for (uint32_t body_index = 0; body_index < 2U; ++body_index) {
      const auto &source = *sources[body_index];
      const auto &lower = lower_bodies[body_index];
      auto &destination = *destinations[body_index];
      destination.entity_id = source.entity_id;
      destination.parent_state_identity = source.state_identity;
      double q[4];
      quat_normalize_canonical(source.orientation_xyzw, q);
      for (uint32_t axis = 0; axis < 3U; ++axis) {
        destination.position_world_m[axis] =
            source.position_world_m[axis] +
            lower.linear_velocity_world_m_s[axis] * request->propagation_horizon_s;
        destination.linear_velocity_world_m_s[axis] =
            lower.linear_velocity_world_m_s[axis];
        destination.angular_velocity_body_rad_s[axis] =
            lower.angular_velocity_body_rad_s[axis];
        destination.linear_impulse_world_n_s[axis] =
            lower.linear_impulse_world_n_s[axis];
        destination.angular_impulse_body_n_m_s[axis] =
            lower.angular_impulse_body_n_m_s[axis];
      }
      advance_orientation(q, lower.angular_velocity_body_rad_s,
                          request->propagation_horizon_s,
                          destination.orientation_xyzw);
      destination.child_state_identity = 0U;
      destination.child_state_identity = identity(&destination, sizeof(destination));
    }
    double linear_residual[3], before_angular[3]{}, after_angular[3]{};
    double pre_robot_angular[3], pre_object_angular[3], post_robot_angular[3],
        post_object_angular[3];
    angular_momentum(request->robot,
                     request->action.commanded_robot_linear_velocity_world_m_s,
                     request->action.commanded_robot_angular_velocity_body_rad_s,
                     pre_robot_angular);
    angular_momentum(request->object, request->object.linear_velocity_world_m_s,
                     request->object.angular_velocity_body_rad_s,
                     pre_object_angular);
    angular_momentum(request->robot, result.robot.linear_velocity_world_m_s,
                     result.robot.angular_velocity_body_rad_s, post_robot_angular);
    angular_momentum(request->object, result.object.linear_velocity_world_m_s,
                     result.object.angular_velocity_body_rad_s, post_object_angular);
    for (uint32_t axis = 0; axis < 3U; ++axis) {
      linear_residual[axis] = result.robot.linear_impulse_world_n_s[axis] +
                              result.object.linear_impulse_world_n_s[axis];
      before_angular[axis] = pre_robot_angular[axis] + pre_object_angular[axis];
      after_angular[axis] = post_robot_angular[axis] + post_object_angular[axis];
      post_robot_angular[axis] = after_angular[axis] - before_angular[axis];
    }
    result.linear_momentum_residual_norm_kg_m_s = norm(linear_residual);
    result.angular_momentum_residual_norm_kg_m2_s = norm(post_robot_angular);
    result.linear_momentum_conserved =
        result.linear_momentum_residual_norm_kg_m_s <=
                10.0 * request->numerical_tolerance
            ? 1U
            : 0U;
    result.angular_momentum_conserved =
        result.angular_momentum_residual_norm_kg_m2_s <=
                10.0 * request->numerical_tolerance
            ? 1U
            : 0U;
    double robot_lever[3], object_lever[3], robot_torque[3], object_torque[3];
    for (uint32_t axis = 0; axis < 3U; ++axis) {
      robot_lever[axis] = request->contact_point_world_m[axis] -
                          request->robot.position_world_m[axis];
      object_lever[axis] = request->contact_point_world_m[axis] -
                           request->object.position_world_m[axis];
    }
    cross(robot_lever, result.robot.linear_impulse_world_n_s, robot_torque);
    cross(object_lever, result.object.linear_impulse_world_n_s, object_torque);
    result.central_impact_reduction =
        norm(robot_torque) <= 10.0 * request->numerical_tolerance &&
                norm(object_torque) <= 10.0 * request->numerical_tolerance
            ? 1U
            : 0U;
  }

  struct input_material {
    uint64_t request_id, robot, object, action, environment, epoch;
    double point[3], normal[3], time, horizon, restitution, friction, uncertainty;
  } input{};
  input.request_id = request->request_id;
  input.robot = request->robot.state_identity;
  input.object = request->object.state_identity;
  input.action = request->action.action_identity;
  input.environment = request->environment_snapshot_id;
  input.epoch = request->prediction_epoch_id;
  input.time = request->reference_time_s;
  input.horizon = request->propagation_horizon_s;
  input.restitution = request->restitution;
  input.friction = request->friction_coefficient;
  input.uncertainty = total_contact_uncertainty;
  std::memcpy(input.point, request->contact_point_world_m, sizeof(input.point));
  std::memcpy(input.normal, normal, sizeof(input.normal));
  result.input_content_identity = identity(&input, sizeof(input));
  struct transition_material {
    uint64_t input, robot_child, object_child, action;
    uint32_t status, resolved;
  } transition{};
  transition.input = result.input_content_identity;
  transition.robot_child = result.robot.child_state_identity;
  transition.object_child = result.object.child_state_identity;
  transition.action = result.action_identity;
  transition.status = result.status;
  transition.resolved = result.contact_resolved;
  result.transition_identity = identity(&transition, sizeof(transition));
  auto sealed = result;
  sealed.certificate_id = 0U;
  result.certificate_id = identity(&sealed, sizeof(sealed));
  wm_rotational_action_transition_summary result_summary{};
  result_summary.struct_size = sizeof(result_summary);
  result_summary.abi_version = WM_ROTATIONAL_ACTION_TRANSITION_ABI_VERSION;
  result_summary.status = result.status;
  result_summary.accepted = result.accepted;
  result_summary.contact_resolved = result.contact_resolved;
  result_summary.uncertainty_abstained = result.uncertainty_abstained;
  result_summary.execution_authorized = result.execution_authorized;
  result_summary.request_id = result.request_id;
  result_summary.certificate_id = result.certificate_id;
  result_summary.transition_identity = result.transition_identity;
  result_summary.energy_change_j = result.energy_change_j;
  result_summary.angular_momentum_residual_norm_kg_m2_s =
      result.angular_momentum_residual_norm_kg_m2_s;
  std::memcpy(output, &result, sizeof(result));
  std::memcpy(summary, &result_summary, sizeof(result_summary));
  return 0U;
}
