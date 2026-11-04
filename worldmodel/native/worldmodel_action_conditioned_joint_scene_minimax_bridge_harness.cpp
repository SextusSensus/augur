#define WM_JOINT_SCENE_MINIMAX_HARNESS_MAIN bridge_minimax_embedded_main
#include "worldmodel_joint_scene_minimax_action_selection_harness.cpp"
#undef main

#include "worldmodel_action_conditioned_joint_scene_minimax_bridge.h"

#include <cstdio>
#include <cstring>
#include <memory>

namespace {
void bridge_seal(wm_action_coupled_sphere_body &body) {
  body.state_identity = 0U;
  body.state_identity = id(&body, sizeof(body));
}
void bridge_seal(wm_action_coupled_candidate &action) {
  action.action_identity = 0U;
  action.action_identity = id(&action, sizeof(action));
}
struct BridgeFixture {
  std::unique_ptr<MinimaxFixture> minimax;
  wm_action_conditioned_coupled_scene_request coupled_request{};
  wm_action_conditioned_coupled_scene_certificate coupled_certificate{};
  wm_action_conditioned_coupled_scene_summary coupled_summary{};
  wm_action_coupled_minimax_bridge_request request{};
  wm_action_coupled_minimax_bridge_certificate certificate{};
  wm_action_coupled_minimax_bridge_summary summary{};

  explicit BridgeFixture(bool uncertain = false)
      : minimax(std::make_unique<MinimaxFixture>()) {
    if (!run(*minimax)) {
      std::printf("bridge fixture minimax rejected\n");
      std::abort();
    }
    coupled_request.struct_size = sizeof(coupled_request);
    coupled_request.abi_version = WM_ACTION_COUPLED_SCENE_ABI_VERSION;
    coupled_request.analysis_only = 1U;
    coupled_request.revision = 1U;
    coupled_request.action_count = 3U;
    coupled_request.evidence_hash = 68001U;
    coupled_request.request_id = 68002U;
    coupled_request.provenance_hash = 68003U;
    coupled_request.sealing_identity = 68004U;
    coupled_request.world_frame_id = 905U;
    coupled_request.environment_snapshot_id = 68005U;
    coupled_request.prediction_epoch_id = 68006U;
    coupled_request.reference_time_s = 10.0;
    coupled_request.horizon_s = 2.0;
    coupled_request.restitution = 0.0;
    coupled_request.friction_coefficient = 0.5;
    coupled_request.numerical_tolerance = 1e-12;
    auto &robot = coupled_request.robot;
    robot.struct_size = sizeof(robot);
    robot.abi_version = WM_ACTION_COUPLED_SCENE_ABI_VERSION;
    robot.entity_kind = WM_UNIFIED_ENTITY_ROBOT;
    robot.entity_id = 1U;
    robot.world_frame_id = 905U;
    robot.provenance_hash = 68007U;
    robot.mass_kg = 2.0;
    robot.radius_m = 0.5;
    robot.position_uncertainty_radius_m = uncertain ? 0.1 : 0.0;
    bridge_seal(robot);
    auto &object = coupled_request.object;
    object.struct_size = sizeof(object);
    object.abi_version = WM_ACTION_COUPLED_SCENE_ABI_VERSION;
    object.entity_kind = WM_UNIFIED_ENTITY_RIGID_OBJECT;
    object.entity_id = 2U;
    object.world_frame_id = 905U;
    object.provenance_hash = 68008U;
    object.center_world_m[0] = 2.0;
    object.mass_kg = 1.0;
    object.radius_m = 0.5;
    bridge_seal(object);
    coupled_request.expected_robot_identity = robot.state_identity;
    coupled_request.expected_object_identity = object.state_identity;
    for (uint32_t index = 0; index < 3U; ++index) {
      auto &action = coupled_request.actions[index];
      action.struct_size = sizeof(action);
      action.abi_version = WM_ACTION_COUPLED_SCENE_ABI_VERSION;
      action.action_kind = index + 1U;
      action.action_id = 71001U + index;
      action.provenance_hash = 68100U + index;
      action.target_entity_id = object.entity_id;
    }
    coupled_request.actions[0].commanded_robot_velocity_world_m_s[1] = 1.0;
    coupled_request.actions[1].commanded_robot_velocity_world_m_s[0] = 1.0;
    for (uint32_t index = 0; index < 3U; ++index)
      bridge_seal(coupled_request.actions[index]);
    if (wm_predict_action_conditioned_coupled_scene_transition(
            &coupled_request, &coupled_certificate, &coupled_summary) != 0U)
      {
        std::printf("bridge fixture coupled rejected\n");
        std::abort();
      }

    request.struct_size = sizeof(request);
    request.abi_version = WM_ACTION_COUPLED_MINIMAX_BRIDGE_ABI_VERSION;
    request.analysis_only = 1U;
    request.revision = 1U;
    request.evidence_hash = 69001U;
    request.request_id = 69002U;
    request.provenance_hash = 69003U;
    request.sealing_identity = 69004U;
    request.expected_minimax_certificate_identity = minimax->certificate.certificate_id;
    request.expected_coupled_certificate_identity = coupled_certificate.certificate_id;
    request.target_object_entity_id = object.entity_id;
    request.goal_frame_id = coupled_request.world_frame_id;
    request.target_position_world_m[0] = 3.0;
    request.component_weights[0] = 1.0;
    request.goal_cost_weight = 10.0;
    request.cost_tie_tolerance = 1e-12;
    request.minimax_request = &minimax->request;
    request.minimax_certificate = &minimax->certificate;
    request.coupled_request = &coupled_request;
    request.coupled_certificate = &coupled_certificate;
  }
};
bool run_bridge(BridgeFixture &fixture) {
  return wm_bridge_action_conditioned_joint_scene_minimax(
             &fixture.request, &fixture.certificate, &fixture.summary) == 0U;
}
bool rejects_bridge(BridgeFixture &fixture) {
  const auto before = fixture.certificate;
  const auto summary_before = fixture.summary;
  return !run_bridge(fixture) &&
         std::memcmp(&before, &fixture.certificate, sizeof(before)) == 0 &&
         std::memcmp(&summary_before, &fixture.summary,
                     sizeof(summary_before)) == 0;
}
}  // namespace

int main() {
  auto fixture = std::make_unique<BridgeFixture>();
  if (!run_bridge(*fixture)) {
    std::printf("bridge initial rejected\n");
    return 1;
  }
  if (!fixture->certificate.proposed ||
      fixture->certificate.selected_action_id != 71002U ||
      fixture->certificate.candidate_count != 3U ||
      fixture->certificate.scene_count != 32U ||
      fixture->certificate.robust_candidate_count != 3U ||
      !fixture->certificate.lower_certificates_recomputed ||
      !fixture->certificate.complete_matrix_joined ||
      !fixture->certificate.causal_consequences_in_cost ||
      fixture->certificate.execution_authorized)
    return 1;

  auto tied = std::make_unique<BridgeFixture>();
  tied->request.cost_tie_tolerance = 100.0;
  if (!run_bridge(*tied) || !tied->certificate.abstained ||
      tied->certificate.abstention_reason !=
          WM_ACTION_COUPLED_MINIMAX_BRIDGE_ABSTAIN_NONUNIQUE)
    return 2;
  tied.reset();

  auto uncertain = std::make_unique<BridgeFixture>(true);
  if (!run_bridge(*uncertain) || !uncertain->certificate.proposed ||
      uncertain->certificate.robust_candidate_count != 2U ||
      uncertain->certificate.selected_action_id == 71002U ||
      uncertain->certificate.execution_authorized)
    return 3;
  const uint32_t uncertain_robust_count =
      uncertain->certificate.robust_candidate_count;
  uncertain.reset();

  const uint32_t candidate_count = fixture->certificate.candidate_count;
  const uint32_t scene_count = fixture->certificate.scene_count;
  const uint64_t selected_action_id = fixture->certificate.selected_action_id;
  const double selected_cost = fixture->certificate.selected_worst_total_cost;
  fixture.reset();

  auto bad = std::make_unique<BridgeFixture>();
  const auto valid_coupled = bad->coupled_certificate;
  bad->coupled_certificate.results[0].transition_identity ^= 1U;
  if (!rejects_bridge(*bad)) return 4;
  bad->coupled_certificate = valid_coupled;
  bad->request.target_object_entity_id ^= 1U;
  if (!rejects_bridge(*bad)) return 5;
  bad->request.target_object_entity_id ^= 1U;
  const auto before = bad->certificate;
  if (wm_bridge_action_conditioned_joint_scene_minimax(
          &bad->request, &bad->certificate,
          reinterpret_cast<wm_action_coupled_minimax_bridge_summary *>(
              &bad->certificate)) != 7U ||
      std::memcmp(&before, &bad->certificate, sizeof(before)) != 0)
    return 6;
  std::printf("ABI262 bridge: candidates=%u scenes=%u selected=%llu cost=%.9g uncertain_robust=%u\n",
              candidate_count, scene_count,
              static_cast<unsigned long long>(selected_action_id),
              selected_cost,
              uncertain_robust_count);
  return 0;
}
