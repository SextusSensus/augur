#include "worldmodel_action_conditioned_coupled_scene_transition.h"

#include "worldmodel_certificate_arena.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>

namespace {
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  return x < y ? y - x < an : x - y < bn;
}
uint64_t id(const void *value, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(value), size);
}
bool finite3(const double value[3]) {
  return std::isfinite(value[0]) && std::isfinite(value[1]) &&
         std::isfinite(value[2]);
}
double dot(const double a[3], const double b[3]) {
  return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}
double norm(const double a[3]) { return std::sqrt(dot(a, a)); }
uint64_t body_id(const wm_action_coupled_sphere_body &body) {
  auto material = body;
  material.state_identity = 0U;
  return id(&material, sizeof(material));
}
uint64_t action_id(const wm_action_coupled_candidate &action) {
  auto material = action;
  material.action_identity = 0U;
  return id(&material, sizeof(material));
}
uint64_t transition_id(const wm_action_coupled_transition_result &result) {
  auto material = result;
  material.transition_identity = 0U;
  return id(&material, sizeof(material));
}
bool body_valid(const wm_action_coupled_sphere_body &body,
                uint64_t frame) {
  return body.struct_size == sizeof(body) &&
         body.abi_version == WM_ACTION_COUPLED_SCENE_ABI_VERSION &&
         (body.entity_kind == WM_UNIFIED_ENTITY_ROBOT ||
          body.entity_kind == WM_UNIFIED_ENTITY_RIGID_OBJECT) &&
         body.reserved0 == 0U && body.entity_id != 0U &&
         body.world_frame_id == frame && body.state_identity != 0U &&
         body.state_identity == body_id(body) && body.provenance_hash != 0U &&
         finite3(body.center_world_m) && finite3(body.velocity_world_m_s) &&
         std::isfinite(body.mass_kg) && body.mass_kg > 0.0 &&
         std::isfinite(body.radius_m) && body.radius_m > 0.0 &&
         std::isfinite(body.position_uncertainty_radius_m) &&
         body.position_uncertainty_radius_m >= 0.0 &&
         std::isfinite(body.velocity_uncertainty_radius_m_s) &&
         body.velocity_uncertainty_radius_m_s >= 0.0;
}
bool action_valid(const wm_action_coupled_candidate &action,
                  uint64_t object_id) {
  return action.struct_size == sizeof(action) &&
         action.abi_version == WM_ACTION_COUPLED_SCENE_ABI_VERSION &&
         action.action_kind >= WM_ACTION_COUPLED_AVOID &&
         action.action_kind <= WM_ACTION_COUPLED_STOP &&
         action.reserved0 == 0U && action.action_id != 0U &&
         action.action_identity != 0U &&
         action.action_identity == action_id(action) &&
         action.provenance_hash != 0U &&
         action.target_entity_id == object_id &&
         finite3(action.commanded_robot_velocity_world_m_s);
}
}  // namespace

extern "C" uint32_t wm_predict_action_conditioned_coupled_scene_transition(
    const wm_action_conditioned_coupled_scene_request *request,
    wm_action_conditioned_coupled_scene_certificate *output,
    wm_action_conditioned_coupled_scene_summary *summary) {
  if (request == nullptr || output == nullptr || summary == nullptr) return 1U;
  if (overlaps(request, sizeof(*request), output, sizeof(*output)) ||
      overlaps(request, sizeof(*request), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), summary, sizeof(*summary)))
    return 7U;
  if (request->struct_size != sizeof(*request) ||
      request->abi_version != WM_ACTION_COUPLED_SCENE_ABI_VERSION ||
      request->analysis_only != 1U || request->revision == 0U ||
      request->action_count == 0U ||
      request->action_count > WM_ACTION_COUPLED_MAX_ACTIONS ||
      request->reserved0 != 0U || request->reserved1 != 0U ||
      request->reserved2 != 0U || request->evidence_hash == 0U ||
      request->request_id == 0U || request->provenance_hash == 0U ||
      request->sealing_identity == 0U || request->world_frame_id == 0U ||
      request->environment_snapshot_id == 0U ||
      request->prediction_epoch_id == 0U ||
      !std::isfinite(request->reference_time_s) ||
      !std::isfinite(request->horizon_s) || request->horizon_s <= 0.0 ||
      !std::isfinite(request->restitution) || request->restitution < 0.0 ||
      request->restitution > 1.0 ||
      !std::isfinite(request->friction_coefficient) ||
      request->friction_coefficient < 0.0 ||
      !std::isfinite(request->numerical_tolerance) ||
      request->numerical_tolerance <= 0.0 ||
      !body_valid(request->robot, request->world_frame_id) ||
      !body_valid(request->object, request->world_frame_id) ||
      request->robot.entity_kind != WM_UNIFIED_ENTITY_ROBOT ||
      request->object.entity_kind != WM_UNIFIED_ENTITY_RIGID_OBJECT ||
      request->robot.entity_id == request->object.entity_id ||
      request->expected_robot_identity != request->robot.state_identity ||
      request->expected_object_identity != request->object.state_identity)
    return 1U;
  for (uint32_t i = 0; i < request->action_count; ++i) {
    if (!action_valid(request->actions[i], request->object.entity_id)) return 1U;
    for (uint32_t j = 0; j < i; ++j)
      if (request->actions[i].action_id == request->actions[j].action_id ||
          request->actions[i].action_identity == request->actions[j].action_identity ||
          request->actions[i].action_kind == request->actions[j].action_kind)
        return 1U;
  }
  for (uint32_t i = request->action_count;
       i < WM_ACTION_COUPLED_MAX_ACTIONS; ++i) {
    const wm_action_coupled_candidate zero{};
    if (std::memcmp(&request->actions[i], &zero, sizeof(zero)) != 0) return 1U;
  }

  wm_action_conditioned_coupled_scene_certificate result{};
  result.struct_size = sizeof(result);
  result.abi_version = WM_ACTION_COUPLED_SCENE_ABI_VERSION;
  result.accepted = 1U;
  result.status = WM_ACTION_COUPLED_COMPLETE;
  result.action_count = request->action_count;
  result.swept_contact_evaluated = 1U;
  result.momentum_accounting_proven = 1U;
  result.energy_bound_proven = 1U;
  result.action_conditioning_proven = request->action_count > 1U;
  result.evidence_hash = request->evidence_hash;
  result.request_id = request->request_id;
  result.provenance_hash = request->provenance_hash;
  result.world_frame_id = request->world_frame_id;
  result.environment_snapshot_id = request->environment_snapshot_id;
  result.prediction_epoch_id = request->prediction_epoch_id;
  result.robot_identity = request->robot.state_identity;
  result.object_identity = request->object.state_identity;
  result.reference_time_s = request->reference_time_s;
  result.horizon_s = request->horizon_s;

  for (uint32_t index = 0; index < request->action_count; ++index) {
    const auto &action = request->actions[index];
    auto &out = result.results[index];
    out.action_index = index;
    out.action_kind = action.action_kind;
    out.action_id = action.action_id;
    out.action_identity = action.action_identity;
    out.robot_entity_id = request->robot.entity_id;
    out.object_entity_id = request->object.entity_id;
    out.uncertainty_explicit = 1U;
    double relative_position[3]{}, relative_velocity[3]{};
    for (uint32_t axis = 0; axis < 3U; ++axis) {
      relative_position[axis] =
          request->object.center_world_m[axis] - request->robot.center_world_m[axis];
      relative_velocity[axis] = request->object.velocity_world_m_s[axis] -
                                action.commanded_robot_velocity_world_m_s[axis];
      out.momentum_before_world_kg_m_s[axis] =
          request->robot.mass_kg * action.commanded_robot_velocity_world_m_s[axis] +
          request->object.mass_kg * request->object.velocity_world_m_s[axis];
    }
    const double combined_radius = request->robot.radius_m + request->object.radius_m;
    const double a = dot(relative_velocity, relative_velocity);
    const double b = 2.0 * dot(relative_position, relative_velocity);
    const double c = dot(relative_position, relative_position) -
                     combined_radius * combined_radius;
    double witness = request->horizon_s + 1.0;
    if (c <= request->numerical_tolerance) {
      const double distance = norm(relative_position);
      const double initial_normal_speed =
          distance > request->numerical_tolerance
              ? dot(relative_position, relative_velocity) / distance
              : 0.0;
      if (initial_normal_speed < -request->numerical_tolerance) witness = 0.0;
    } else if (a > request->numerical_tolerance) {
      const double discriminant = b * b - 4.0 * a * c;
      if (discriminant >= 0.0) {
        const double root = (-b - std::sqrt(std::max(0.0, discriminant))) /
                            (2.0 * a);
        if (root >= 0.0 && root <= request->horizon_s) witness = root;
      }
    }
    double closest_time = 0.0;
    if (a > request->numerical_tolerance)
      closest_time = std::clamp(-dot(relative_position, relative_velocity) / a,
                                0.0, request->horizon_s);
    double closest_vector[3]{};
    for (uint32_t axis = 0; axis < 3U; ++axis)
      closest_vector[axis] = relative_position[axis] +
                             closest_time * relative_velocity[axis];
    const double nominal_gap = norm(closest_vector) - combined_radius;
    const double uncertainty =
        request->robot.position_uncertainty_radius_m +
        request->object.position_uncertainty_radius_m +
        request->horizon_s *
            (request->robot.velocity_uncertainty_radius_m_s +
             request->object.velocity_uncertainty_radius_m_s);
    const bool ambiguous = uncertainty > 0.0 &&
                           (witness <= request->horizon_s ||
                            std::abs(nominal_gap) <= uncertainty);
    double robot_velocity[3]{}, object_velocity[3]{};
    std::memcpy(robot_velocity, action.commanded_robot_velocity_world_m_s,
                sizeof(robot_velocity));
    std::memcpy(object_velocity, request->object.velocity_world_m_s,
                sizeof(object_velocity));
    if (ambiguous) {
      out.status = WM_ACTION_COUPLED_UNRESOLVED;
      ++result.unresolved_count;
    } else if (witness > request->horizon_s) {
      out.status = WM_ACTION_COUPLED_NO_CONTACT;
      out.no_contact_proven = 1U;
      ++result.no_contact_count;
    } else {
      double separation[3]{};
      for (uint32_t axis = 0; axis < 3U; ++axis)
        separation[axis] = relative_position[axis] + witness * relative_velocity[axis];
      const double separation_norm = norm(separation);
      if (!(separation_norm > request->numerical_tolerance)) return 1U;
      for (uint32_t axis = 0; axis < 3U; ++axis)
        out.contact_normal_world[axis] = separation[axis] / separation_norm;
      const double relative_normal = dot(relative_velocity, out.contact_normal_world);
      if (relative_normal < -request->numerical_tolerance) {
        const double inverse_mass = 1.0 / request->robot.mass_kg +
                                    1.0 / request->object.mass_kg;
        const double normal_impulse =
            -(1.0 + request->restitution) * relative_normal / inverse_mass;
        double tangential[3]{};
        for (uint32_t axis = 0; axis < 3U; ++axis)
          tangential[axis] = relative_velocity[axis] -
                             relative_normal * out.contact_normal_world[axis];
        const double tangential_speed = norm(tangential);
        const double tangential_impulse = std::min(
            tangential_speed / inverse_mass,
            request->friction_coefficient * normal_impulse);
        for (uint32_t axis = 0; axis < 3U; ++axis) {
          const double tangent_direction = tangential_speed > request->numerical_tolerance
                                               ? tangential[axis] / tangential_speed
                                               : 0.0;
          out.impulse_world_n_s[axis] =
              normal_impulse * out.contact_normal_world[axis] -
              tangential_impulse * tangent_direction;
          robot_velocity[axis] -=
              out.impulse_world_n_s[axis] / request->robot.mass_kg;
          object_velocity[axis] +=
              out.impulse_world_n_s[axis] / request->object.mass_kg;
        }
      }
      out.status = WM_ACTION_COUPLED_CONTACT;
      out.contact_resolved = 1U;
      out.contact_time_s = witness;
      ++result.contact_count;
    }
    const double remaining = out.contact_resolved
                                 ? request->horizon_s - out.contact_time_s
                                 : request->horizon_s;
    for (uint32_t axis = 0; axis < 3U; ++axis) {
      const double robot_at_event = request->robot.center_world_m[axis] +
                                    (out.contact_resolved ? out.contact_time_s : 0.0) *
                                        action.commanded_robot_velocity_world_m_s[axis];
      const double object_at_event = request->object.center_world_m[axis] +
                                     (out.contact_resolved ? out.contact_time_s : 0.0) *
                                         request->object.velocity_world_m_s[axis];
      out.robot_position_world_m[axis] = robot_at_event + remaining * robot_velocity[axis];
      out.object_position_world_m[axis] = object_at_event + remaining * object_velocity[axis];
      out.robot_velocity_world_m_s[axis] = robot_velocity[axis];
      out.object_velocity_world_m_s[axis] = object_velocity[axis];
      out.momentum_after_world_kg_m_s[axis] =
          request->robot.mass_kg * robot_velocity[axis] +
          request->object.mass_kg * object_velocity[axis];
    }
    double momentum_residual[3]{};
    for (uint32_t axis = 0; axis < 3U; ++axis)
      momentum_residual[axis] = out.momentum_after_world_kg_m_s[axis] -
                                out.momentum_before_world_kg_m_s[axis];
    out.momentum_residual_norm_kg_m_s = norm(momentum_residual);
    out.kinetic_energy_before_j =
        0.5 * request->robot.mass_kg *
            dot(action.commanded_robot_velocity_world_m_s,
                action.commanded_robot_velocity_world_m_s) +
        0.5 * request->object.mass_kg *
            dot(request->object.velocity_world_m_s,
                request->object.velocity_world_m_s);
    out.kinetic_energy_after_j =
        0.5 * request->robot.mass_kg * dot(robot_velocity, robot_velocity) +
        0.5 * request->object.mass_kg * dot(object_velocity, object_velocity);
    out.energy_change_j = out.kinetic_energy_after_j - out.kinetic_energy_before_j;
    if (out.momentum_residual_norm_kg_m_s > request->numerical_tolerance ||
        out.energy_change_j > request->numerical_tolerance)
      return 1U;
    out.robot_velocity_uncertainty_radius_m_s =
        request->robot.velocity_uncertainty_radius_m_s;
    out.object_velocity_uncertainty_radius_m_s =
        request->object.velocity_uncertainty_radius_m_s;
    if (out.status == WM_ACTION_COUPLED_UNRESOLVED) {
      out.robot_velocity_uncertainty_radius_m_s += norm(out.impulse_world_n_s) /
                                                   request->robot.mass_kg;
      out.object_velocity_uncertainty_radius_m_s += norm(out.impulse_world_n_s) /
                                                    request->object.mass_kg;
    }
    out.transition_identity = transition_id(out);
  }
  std::sort(result.results, result.results + result.action_count,
            [](const wm_action_coupled_transition_result &left,
               const wm_action_coupled_transition_result &right) {
              return left.action_id < right.action_id;
            });
  struct input_material {
    uint64_t robot, object, request_id, epoch;
    uint32_t action_count, revision;
    double reference_time, horizon, restitution, friction;
    uint64_t transitions[WM_ACTION_COUPLED_MAX_ACTIONS];
  } input{result.robot_identity, result.object_identity, result.request_id,
          result.prediction_epoch_id, result.action_count, request->revision,
          result.reference_time_s, result.horizon_s, request->restitution,
          request->friction_coefficient, {}};
  for (uint32_t index = 0; index < result.action_count; ++index) {
    result.results[index].action_index = index;
    result.results[index].transition_identity = 0U;
    result.results[index].transition_identity = transition_id(result.results[index]);
    input.transitions[index] = result.results[index].transition_identity;
  }
  result.input_content_identity = id(&input, sizeof(input));
  auto sealed = result;
  sealed.certificate_id = 0U;
  result.certificate_id = id(&sealed, sizeof(sealed));
  wm_action_conditioned_coupled_scene_summary result_summary{};
  result_summary.struct_size = sizeof(result_summary);
  result_summary.abi_version = WM_ACTION_COUPLED_SCENE_ABI_VERSION;
  result_summary.status = result.status;
  result_summary.accepted = result.accepted;
  result_summary.action_count = result.action_count;
  result_summary.contact_count = result.contact_count;
  result_summary.no_contact_count = result.no_contact_count;
  result_summary.unresolved_count = result.unresolved_count;
  result_summary.request_id = result.request_id;
  result_summary.certificate_id = result.certificate_id;
  result_summary.prediction_epoch_id = result.prediction_epoch_id;
  std::memcpy(output, &result, sizeof(result));
  std::memcpy(summary, &result_summary, sizeof(result_summary));
  return 0U;
}
