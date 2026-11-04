#include "worldmodel_multistep_action_conditioned_scene_rollout.h"

#include "worldmodel_certificate_arena.h"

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
uint64_t body_id(const wm_action_coupled_sphere_body &body) {
  auto material = body;
  material.state_identity = 0U;
  return id(&material, sizeof(material));
}
void seal_body(wm_action_coupled_sphere_body &body) {
  body.state_identity = 0U;
  body.state_identity = id(&body, sizeof(body));
}
uint64_t state_id(uint64_t robot, uint64_t object, uint32_t step,
                  double time) {
  struct material {
    uint64_t robot, object;
    uint32_t step, reserved;
    double time;
  } value{robot, object, step, 0U, time};
  return id(&value, sizeof(value));
}
bool finite3(const double value[3]) {
  return std::isfinite(value[0]) && std::isfinite(value[1]) &&
         std::isfinite(value[2]);
}
bool zero_observation(const wm_rollout_object_observation &observation) {
  const wm_rollout_object_observation zero{};
  return std::memcmp(&observation, &zero, sizeof(zero)) == 0;
}
}  // namespace

extern "C" uint32_t wm_rollout_multistep_action_conditioned_scene(
    const wm_multistep_action_conditioned_scene_rollout_request *request,
    wm_multistep_action_conditioned_scene_rollout_certificate *output,
    wm_multistep_action_conditioned_scene_rollout_summary *summary) {
  if (request == nullptr || output == nullptr || summary == nullptr) return 1U;
  if (overlaps(request, sizeof(*request), output, sizeof(*output)) ||
      overlaps(request, sizeof(*request), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), summary, sizeof(*summary)))
    return 7U;
  if (request->struct_size != sizeof(*request) ||
      request->abi_version != WM_MULTISTEP_ACTION_ROLLOUT_ABI_VERSION ||
      request->analysis_only != 1U || request->revision == 0U ||
      request->step_count == 0U ||
      request->step_count > WM_MULTISTEP_ACTION_ROLLOUT_MAX_STEPS ||
      request->reserved0 != 0U || request->reserved1 != 0U ||
      request->reserved2 != 0U || request->evidence_hash == 0U ||
      request->rollout_id == 0U || request->provenance_hash == 0U ||
      request->sealing_identity == 0U || request->world_frame_id == 0U ||
      request->environment_snapshot_id == 0U ||
      request->initial_prediction_epoch_id == 0U ||
      request->expected_robot_identity == 0U ||
      request->expected_object_identity == 0U ||
      !std::isfinite(request->start_time_s) ||
      !std::isfinite(request->restitution) || request->restitution < 0.0 ||
      request->restitution > 1.0 ||
      !std::isfinite(request->friction_coefficient) ||
      request->friction_coefficient < 0.0 ||
      !std::isfinite(request->process_uncertainty_growth_m_s) ||
      request->process_uncertainty_growth_m_s < 0.0 ||
      !std::isfinite(request->numerical_tolerance) ||
      request->numerical_tolerance <= 0.0 ||
      request->initial_robot.state_identity != request->expected_robot_identity ||
      request->initial_object.state_identity != request->expected_object_identity ||
      body_id(request->initial_robot) != request->initial_robot.state_identity ||
      body_id(request->initial_object) != request->initial_object.state_identity ||
      request->initial_robot.world_frame_id != request->world_frame_id ||
      request->initial_object.world_frame_id != request->world_frame_id ||
      request->initial_robot.entity_kind != WM_UNIFIED_ENTITY_ROBOT ||
      request->initial_object.entity_kind != WM_UNIFIED_ENTITY_RIGID_OBJECT)
    return 1U;
  for (uint32_t index = request->step_count;
       index < WM_MULTISTEP_ACTION_ROLLOUT_MAX_STEPS; ++index) {
    const wm_multistep_action_rollout_step zero{};
    if (std::memcmp(&request->steps[index], &zero, sizeof(zero)) != 0) return 1U;
  }

  wm_multistep_action_conditioned_scene_rollout_certificate result{};
  result.struct_size = sizeof(result);
  result.abi_version = WM_MULTISTEP_ACTION_ROLLOUT_ABI_VERSION;
  result.accepted = 1U;
  result.status = WM_MULTISTEP_ACTION_ROLLOUT_COMPLETE;
  result.step_count = request->step_count;
  result.parent_lineage_complete = 1U;
  result.historical_states_immutable = 1U;
  result.uncertainty_nondecreasing_without_observation = 1U;
  result.momentum_accounting_proven = 1U;
  result.energy_bound_proven = 1U;
  result.evidence_hash = request->evidence_hash;
  result.rollout_id = request->rollout_id;
  result.provenance_hash = request->provenance_hash;
  result.world_frame_id = request->world_frame_id;
  result.environment_snapshot_id = request->environment_snapshot_id;
  result.initial_robot_identity = request->initial_robot.state_identity;
  result.initial_object_identity = request->initial_object.state_identity;
  result.start_time_s = request->start_time_s;
  result.initial_state_identity = state_id(
      result.initial_robot_identity, result.initial_object_identity, 0U,
      result.start_time_s);

  auto robot = request->initial_robot;
  auto object = request->initial_object;
  uint64_t parent_state = result.initial_state_identity;
  double time = request->start_time_s;
  for (uint32_t index = 0; index < request->step_count; ++index) {
    const auto &step = request->steps[index];
    if (step.struct_size != sizeof(step) ||
        step.abi_version != WM_MULTISTEP_ACTION_ROLLOUT_ABI_VERSION ||
        step.reserved0 != 0U ||
        (step.has_fresh_observation != 0U &&
         step.has_fresh_observation != 1U) ||
        !std::isfinite(step.duration_s) || step.duration_s <= 0.0)
      return 1U;
    if (!step.has_fresh_observation && !zero_observation(step.observation))
      return 1U;
    const double end_time = time + step.duration_s;
    if (!std::isfinite(end_time) || end_time <= time) return 1U;
    auto &receipt = result.receipts[index];
    receipt.step_index = index;
    receipt.parent_state_identity = parent_state;
    receipt.action_identity = step.action.action_identity;
    receipt.start_time_s = time;
    receipt.end_time_s = end_time;
    receipt.object_uncertainty_before_m = object.position_uncertainty_radius_m;

    wm_action_conditioned_coupled_scene_request coupled{};
    coupled.struct_size = sizeof(coupled);
    coupled.abi_version = WM_ACTION_COUPLED_SCENE_ABI_VERSION;
    coupled.analysis_only = 1U;
    coupled.revision = request->revision;
    coupled.action_count = 1U;
    coupled.evidence_hash = request->evidence_hash;
    coupled.request_id = id(&receipt, sizeof(receipt));
    if (coupled.request_id == 0U) coupled.request_id = 1U;
    coupled.provenance_hash = request->provenance_hash;
    coupled.sealing_identity = request->sealing_identity;
    coupled.world_frame_id = request->world_frame_id;
    coupled.environment_snapshot_id = request->environment_snapshot_id;
    coupled.prediction_epoch_id = request->initial_prediction_epoch_id + index;
    coupled.expected_robot_identity = robot.state_identity;
    coupled.expected_object_identity = object.state_identity;
    coupled.reference_time_s = time;
    coupled.horizon_s = step.duration_s;
    coupled.restitution = request->restitution;
    coupled.friction_coefficient = request->friction_coefficient;
    coupled.numerical_tolerance = request->numerical_tolerance;
    coupled.robot = robot;
    coupled.object = object;
    coupled.actions[0] = step.action;
    wm_action_conditioned_coupled_scene_certificate coupled_certificate{};
    wm_action_conditioned_coupled_scene_summary coupled_summary{};
    if (wm_predict_action_conditioned_coupled_scene_transition(
            &coupled, &coupled_certificate, &coupled_summary) != 0U)
      return 1U;
    const auto &transition = coupled_certificate.results[0];
    receipt.transition_status = transition.status;
    receipt.coupled_certificate_id = coupled_certificate.certificate_id;
    receipt.transition_identity = transition.transition_identity;
    receipt.momentum_residual_norm_kg_m_s =
        transition.momentum_residual_norm_kg_m_s;
    receipt.energy_change_j = transition.energy_change_j;
    if (transition.status == WM_ACTION_COUPLED_CONTACT)
      ++result.contact_step_count;
    else if (transition.status == WM_ACTION_COUPLED_NO_CONTACT)
      ++result.no_contact_step_count;
    else
      ++result.unresolved_step_count;
    std::memcpy(robot.center_world_m, transition.robot_position_world_m,
                sizeof(robot.center_world_m));
    std::memcpy(robot.velocity_world_m_s, transition.robot_velocity_world_m_s,
                sizeof(robot.velocity_world_m_s));
    std::memcpy(object.center_world_m, transition.object_position_world_m,
                sizeof(object.center_world_m));
    std::memcpy(object.velocity_world_m_s, transition.object_velocity_world_m_s,
                sizeof(object.velocity_world_m_s));
    robot.position_uncertainty_radius_m +=
        step.duration_s * request->process_uncertainty_growth_m_s;
    object.position_uncertainty_radius_m +=
        step.duration_s * request->process_uncertainty_growth_m_s;
    robot.velocity_uncertainty_radius_m_s =
        transition.robot_velocity_uncertainty_radius_m_s;
    object.velocity_uncertainty_radius_m_s =
        transition.object_velocity_uncertainty_radius_m_s;
    seal_body(robot);
    seal_body(object);
    receipt.object_uncertainty_predicted_m =
        object.position_uncertainty_radius_m;
    receipt.predicted_state_identity =
        state_id(robot.state_identity, object.state_identity, index + 1U, end_time);

    if (step.has_fresh_observation) {
      const auto &observation = step.observation;
      if (observation.struct_size != sizeof(observation) ||
          observation.abi_version != WM_MULTISTEP_ACTION_ROLLOUT_ABI_VERSION ||
          observation.fresh != 1U || observation.reserved0 != 0U ||
          observation.observation_id == 0U || observation.source_id == 0U ||
          observation.entity_id != object.entity_id ||
          observation.world_frame_id != request->world_frame_id ||
          observation.evidence_hash == 0U || observation.provenance_hash == 0U ||
          !std::isfinite(observation.observation_time_s) ||
          std::abs(observation.observation_time_s - end_time) >
              request->numerical_tolerance ||
          !finite3(observation.center_world_m) ||
          !finite3(observation.velocity_world_m_s) ||
          !std::isfinite(observation.position_uncertainty_radius_m) ||
          observation.position_uncertainty_radius_m < 0.0 ||
          !std::isfinite(observation.velocity_uncertainty_radius_m_s) ||
          observation.velocity_uncertainty_radius_m_s < 0.0)
        return 1U;
      std::memcpy(object.center_world_m, observation.center_world_m,
                  sizeof(object.center_world_m));
      std::memcpy(object.velocity_world_m_s, observation.velocity_world_m_s,
                  sizeof(object.velocity_world_m_s));
      object.position_uncertainty_radius_m =
          observation.position_uncertainty_radius_m;
      object.velocity_uncertainty_radius_m_s =
          observation.velocity_uncertainty_radius_m_s;
      object.provenance_hash = observation.provenance_hash;
      seal_body(object);
      receipt.observation_used = 1U;
      receipt.observation_id = observation.observation_id;
      ++result.observation_reconciliation_count;
    }
    receipt.object_uncertainty_after_m = object.position_uncertainty_radius_m;
    receipt.child_state_identity =
        state_id(robot.state_identity, object.state_identity, index + 1U, end_time);
    receipt.robot_state = robot;
    receipt.object_state = object;
    parent_state = receipt.child_state_identity;
    time = end_time;
    ++result.completed_step_count;
  }
  result.final_state_identity = parent_state;
  result.end_time_s = time;
  result.input_content_identity = id(request, sizeof(*request));
  auto sealed = result;
  sealed.certificate_id = 0U;
  result.certificate_id = id(&sealed, sizeof(sealed));
  wm_multistep_action_conditioned_scene_rollout_summary result_summary{};
  result_summary.struct_size = sizeof(result_summary);
  result_summary.abi_version = WM_MULTISTEP_ACTION_ROLLOUT_ABI_VERSION;
  result_summary.status = result.status;
  result_summary.accepted = result.accepted;
  result_summary.step_count = result.step_count;
  result_summary.contact_step_count = result.contact_step_count;
  result_summary.unresolved_step_count = result.unresolved_step_count;
  result_summary.observation_reconciliation_count =
      result.observation_reconciliation_count;
  result_summary.rollout_id = result.rollout_id;
  result_summary.certificate_id = result.certificate_id;
  result_summary.final_state_identity = result.final_state_identity;
  result_summary.end_time_s = result.end_time_s;
  std::memcpy(output, &result, sizeof(result));
  std::memcpy(summary, &result_summary, sizeof(result_summary));
  return 0U;
}
