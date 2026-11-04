#include "worldmodel_multistep_action_conditioned_scene_rollout.h"
#include "worldmodel_certificate_arena.h"

#include <cmath>
#include <cstdio>
#include <cstring>
#include <memory>

namespace {
uint64_t id(const void *value, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(value), size);
}
void seal(wm_action_coupled_sphere_body &body) {
  body.state_identity = 0U;
  body.state_identity = id(&body, sizeof(body));
}
void seal(wm_action_coupled_candidate &action) {
  action.action_identity = 0U;
  action.action_identity = id(&action, sizeof(action));
}
struct Fixture {
  wm_multistep_action_conditioned_scene_rollout_request request{};
  wm_multistep_action_conditioned_scene_rollout_certificate certificate{};
  wm_multistep_action_conditioned_scene_rollout_summary summary{};
  Fixture() {
    request.struct_size = sizeof(request);
    request.abi_version = WM_MULTISTEP_ACTION_ROLLOUT_ABI_VERSION;
    request.analysis_only = 1U;
    request.revision = 1U;
    request.step_count = 3U;
    request.evidence_hash = 70001U;
    request.rollout_id = 70002U;
    request.provenance_hash = 70003U;
    request.sealing_identity = 70004U;
    request.world_frame_id = 905U;
    request.environment_snapshot_id = 70005U;
    request.initial_prediction_epoch_id = 70006U;
    request.start_time_s = 10.0;
    request.restitution = 0.0;
    request.friction_coefficient = 0.5;
    request.process_uncertainty_growth_m_s = 0.01;
    request.numerical_tolerance = 1e-12;
    auto &robot = request.initial_robot;
    robot.struct_size = sizeof(robot);
    robot.abi_version = WM_ACTION_COUPLED_SCENE_ABI_VERSION;
    robot.entity_kind = WM_UNIFIED_ENTITY_ROBOT;
    robot.entity_id = 1U;
    robot.world_frame_id = 905U;
    robot.provenance_hash = 70007U;
    robot.mass_kg = 2.0;
    robot.radius_m = 0.5;
    seal(robot);
    auto &object = request.initial_object;
    object.struct_size = sizeof(object);
    object.abi_version = WM_ACTION_COUPLED_SCENE_ABI_VERSION;
    object.entity_kind = WM_UNIFIED_ENTITY_RIGID_OBJECT;
    object.entity_id = 2U;
    object.world_frame_id = 905U;
    object.provenance_hash = 70008U;
    object.center_world_m[0] = 2.0;
    object.mass_kg = 1.0;
    object.radius_m = 0.5;
    seal(object);
    request.expected_robot_identity = robot.state_identity;
    request.expected_object_identity = object.state_identity;
    for (uint32_t index = 0; index < request.step_count; ++index) {
      auto &step = request.steps[index];
      step.struct_size = sizeof(step);
      step.abi_version = WM_MULTISTEP_ACTION_ROLLOUT_ABI_VERSION;
      step.duration_s = index == 0U ? 2.0 : 1.0;
      auto &action = step.action;
      action.struct_size = sizeof(action);
      action.abi_version = WM_ACTION_COUPLED_SCENE_ABI_VERSION;
      action.action_kind = index == 0U ? WM_ACTION_COUPLED_CONTACT_PUSH
                                      : (index == 1U ? WM_ACTION_COUPLED_AVOID
                                                     : WM_ACTION_COUPLED_STOP);
      action.action_id = 71001U + index;
      action.provenance_hash = 71011U + index;
      action.target_entity_id = object.entity_id;
    }
    request.steps[0].action.commanded_robot_velocity_world_m_s[0] = 1.0;
    request.steps[1].action.commanded_robot_velocity_world_m_s[1] = 1.0;
    for (uint32_t index = 0; index < request.step_count; ++index)
      seal(request.steps[index].action);
    auto &step = request.steps[1];
    step.has_fresh_observation = 1U;
    auto &observation = step.observation;
    observation.struct_size = sizeof(observation);
    observation.abi_version = WM_MULTISTEP_ACTION_ROLLOUT_ABI_VERSION;
    observation.fresh = 1U;
    observation.observation_id = 72001U;
    observation.source_id = 72002U;
    observation.entity_id = object.entity_id;
    observation.world_frame_id = 905U;
    observation.evidence_hash = 72003U;
    observation.provenance_hash = 72004U;
    observation.observation_time_s = 13.0;
    observation.center_world_m[0] = 3.0;
    observation.velocity_world_m_s[0] = 0.0;
    observation.position_uncertainty_radius_m = 0.005;
    observation.velocity_uncertainty_radius_m_s = 0.005;
  }
};
bool run(Fixture &fixture) {
  return wm_rollout_multistep_action_conditioned_scene(
             &fixture.request, &fixture.certificate, &fixture.summary) == 0U;
}
bool rejects(Fixture &fixture) {
  const auto before = fixture.certificate;
  const auto summary_before = fixture.summary;
  return !run(fixture) &&
         std::memcmp(&before, &fixture.certificate, sizeof(before)) == 0 &&
         std::memcmp(&summary_before, &fixture.summary,
                     sizeof(summary_before)) == 0;
}
}  // namespace

#ifndef WM_MULTISTEP_ACTION_ROLLOUT_HARNESS_MAIN
#define WM_MULTISTEP_ACTION_ROLLOUT_HARNESS_MAIN main
#endif
#define main WM_MULTISTEP_ACTION_ROLLOUT_HARNESS_MAIN
int main() {
  auto fixture = std::make_unique<Fixture>();
  const auto request_before = fixture->request;
  if (!run(*fixture)) {
    std::printf("ABI263 initial request rejected\n");
    return 1;
  }
  if (fixture->certificate.completed_step_count != 3U ||
      fixture->certificate.contact_step_count != 1U ||
      fixture->certificate.no_contact_step_count != 1U ||
      fixture->certificate.unresolved_step_count != 1U ||
      fixture->certificate.observation_reconciliation_count != 1U ||
      !fixture->certificate.parent_lineage_complete ||
      !fixture->certificate.historical_states_immutable ||
      fixture->certificate.execution_authorized ||
      std::memcmp(&request_before, &fixture->request, sizeof(request_before)) != 0)
    {
      std::printf("ABI263 counts completed=%u contact=%u no_contact=%u unresolved=%u obs=%u\n",
                  fixture->certificate.completed_step_count,
                  fixture->certificate.contact_step_count,
                  fixture->certificate.no_contact_step_count,
                  fixture->certificate.unresolved_step_count,
                  fixture->certificate.observation_reconciliation_count);
      return 1;
    }
  for (uint32_t index = 0; index < 3U; ++index) {
    const auto &receipt = fixture->certificate.receipts[index];
    const uint64_t expected_parent =
        index == 0U ? fixture->certificate.initial_state_identity
                    : fixture->certificate.receipts[index - 1U].child_state_identity;
    if (receipt.parent_state_identity != expected_parent ||
        receipt.child_state_identity == 0U ||
        receipt.child_state_identity == receipt.parent_state_identity ||
        receipt.momentum_residual_norm_kg_m_s > 1e-12 ||
        receipt.energy_change_j > 1e-12)
      return 2;
  }
  if (!fixture->certificate.receipts[1].observation_used ||
      fixture->certificate.receipts[1].object_uncertainty_after_m >=
          fixture->certificate.receipts[1].object_uncertainty_predicted_m ||
      fixture->certificate.receipts[0].object_state.center_world_m[0] ==
          fixture->certificate.receipts[1].object_state.center_world_m[0])
    return 3;

  auto no_observation = std::make_unique<Fixture>();
  no_observation->request.steps[1].has_fresh_observation = 0U;
  std::memset(&no_observation->request.steps[1].observation, 0,
              sizeof(no_observation->request.steps[1].observation));
  if (!run(*no_observation)) return 4;
  for (uint32_t index = 0; index < 3U; ++index) {
    const auto &receipt = no_observation->certificate.receipts[index];
    if (receipt.object_uncertainty_after_m + 1e-12 <
        receipt.object_uncertainty_before_m)
      return 4;
  }

  auto stale = std::make_unique<Fixture>();
  stale->request.steps[1].observation.observation_time_s = 12.5;
  if (!rejects(*stale)) return 5;
  auto bad = std::make_unique<Fixture>();
  bad->request.steps[0].action.action_identity ^= 1U;
  if (!rejects(*bad)) return 6;
  bad = std::make_unique<Fixture>();
  bad->request.steps[2].duration_s = -1.0;
  if (!rejects(*bad)) return 7;
  bad = std::make_unique<Fixture>();
  const auto output_before = bad->certificate;
  if (wm_rollout_multistep_action_conditioned_scene(
          &bad->request, &bad->certificate,
          reinterpret_cast<wm_multistep_action_conditioned_scene_rollout_summary *>(
              &bad->certificate)) != 7U ||
      std::memcmp(&output_before, &bad->certificate, sizeof(output_before)) != 0)
    return 8;
  std::printf("ABI263 rollout: steps=%u contacts=%u observations=%u final=%llu\n",
              fixture->certificate.step_count,
              fixture->certificate.contact_step_count,
              fixture->certificate.observation_reconciliation_count,
              static_cast<unsigned long long>(
                  fixture->certificate.final_state_identity));
  return 0;
}
