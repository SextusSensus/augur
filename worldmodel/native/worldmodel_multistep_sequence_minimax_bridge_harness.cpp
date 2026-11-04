#define WM_JOINT_SCENE_MINIMAX_HARNESS_MAIN sequence_minimax_embedded_main
#include "worldmodel_joint_scene_minimax_action_selection_harness.cpp"
#undef main

#include "worldmodel_multistep_sequence_minimax_bridge.h"

#include <cstdio>
#include <cstring>
#include <memory>

namespace {
void sequence_seal(wm_action_coupled_sphere_body &body) {
  body.state_identity = 0U;
  body.state_identity = id(&body, sizeof(body));
}
void sequence_seal(wm_action_coupled_candidate &action) {
  action.action_identity = 0U;
  action.action_identity = id(&action, sizeof(action));
}
struct SequenceFixture {
  std::unique_ptr<MinimaxFixture> minimax;
  wm_multistep_action_conditioned_scene_rollout_request rollout_requests[3]{};
  wm_multistep_action_conditioned_scene_rollout_certificate rollout_certificates[3]{};
  wm_multistep_action_conditioned_scene_rollout_summary rollout_summaries[3]{};
  wm_multistep_sequence_minimax_request request{};
  wm_multistep_sequence_minimax_certificate certificate{};
  wm_multistep_sequence_minimax_summary summary{};

  explicit SequenceFixture(bool later_push = false)
      : minimax(std::make_unique<MinimaxFixture>()) {
    if (!run(*minimax)) {
      std::fprintf(stderr, "ABI264 fixture: minimax rejected\n");
      std::abort();
    }
    for (uint32_t candidate = 0; candidate < 3U; ++candidate) {
      auto &rollout = rollout_requests[candidate];
      rollout.struct_size = sizeof(rollout);
      rollout.abi_version = WM_MULTISTEP_ACTION_ROLLOUT_ABI_VERSION;
      rollout.analysis_only = 1U;
      rollout.revision = 1U;
      rollout.step_count = 2U;
      rollout.evidence_hash = 73001U + candidate;
      rollout.rollout_id = 71001U + candidate;
      rollout.provenance_hash = 73101U + candidate;
      rollout.sealing_identity = 73201U + candidate;
      rollout.world_frame_id = 905U;
      rollout.environment_snapshot_id = 73301U;
      rollout.initial_prediction_epoch_id = 73401U;
      rollout.start_time_s = 10.0;
      rollout.restitution = 0.0;
      rollout.friction_coefficient = 0.5;
      rollout.process_uncertainty_growth_m_s = 0.0;
      rollout.numerical_tolerance = 1e-12;
      auto &robot = rollout.initial_robot;
      robot.struct_size = sizeof(robot);
      robot.abi_version = WM_ACTION_COUPLED_SCENE_ABI_VERSION;
      robot.entity_kind = WM_UNIFIED_ENTITY_ROBOT;
      robot.entity_id = 1U;
      robot.world_frame_id = 905U;
      robot.provenance_hash = 73501U;
      robot.mass_kg = 2.0;
      robot.radius_m = 0.5;
      sequence_seal(robot);
      auto &object = rollout.initial_object;
      object.struct_size = sizeof(object);
      object.abi_version = WM_ACTION_COUPLED_SCENE_ABI_VERSION;
      object.entity_kind = WM_UNIFIED_ENTITY_RIGID_OBJECT;
      object.entity_id = 2U;
      object.world_frame_id = 905U;
      object.provenance_hash = 73601U;
      object.center_world_m[0] = 2.0;
      object.mass_kg = 1.0;
      object.radius_m = 0.5;
      sequence_seal(object);
      rollout.expected_robot_identity = robot.state_identity;
      rollout.expected_object_identity = object.state_identity;
      for (uint32_t step_index = 0; step_index < 2U; ++step_index) {
        auto &step = rollout.steps[step_index];
        step.struct_size = sizeof(step);
        step.abi_version = WM_MULTISTEP_ACTION_ROLLOUT_ABI_VERSION;
        step.duration_s = candidate == 0U && step_index == 0U ? 1.0 : 2.0;
        auto &action = step.action;
        action.struct_size = sizeof(action);
        action.abi_version = WM_ACTION_COUPLED_SCENE_ABI_VERSION;
        action.action_kind = WM_ACTION_COUPLED_STOP;
        action.action_id = 74000U + candidate * 10U + step_index;
        action.provenance_hash = 74100U + candidate * 10U + step_index;
        action.target_entity_id = object.entity_id;
      }
      if (candidate == 1U) {
        rollout.steps[0].action.action_kind = WM_ACTION_COUPLED_CONTACT_PUSH;
        rollout.steps[0].action.commanded_robot_velocity_world_m_s[0] = 1.0;
      } else if (candidate == 2U) {
        rollout.steps[0].action.action_kind = WM_ACTION_COUPLED_AVOID;
        rollout.steps[0].action.commanded_robot_velocity_world_m_s[1] = 1.0;
      } else if (later_push) {
        rollout.steps[1].action.action_kind = WM_ACTION_COUPLED_CONTACT_PUSH;
        rollout.steps[1].action.commanded_robot_velocity_world_m_s[0] = 2.0;
      }
      for (uint32_t step_index = 0; step_index < 2U; ++step_index)
        sequence_seal(rollout.steps[step_index].action);
      const uint32_t rollout_code = wm_rollout_multistep_action_conditioned_scene(
          &rollout, &rollout_certificates[candidate],
          &rollout_summaries[candidate]);
      if (rollout_code != 0U) {
        std::fprintf(stderr, "ABI264 fixture: rollout %u rejected code=%u\n",
                     candidate, rollout_code);
        std::abort();
      }
    }
    request.struct_size = sizeof(request);
    request.abi_version = WM_MULTISTEP_SEQUENCE_MINIMAX_ABI_VERSION;
    request.analysis_only = 1U;
    request.revision = 1U;
    request.sequence_count = 3U;
    request.evidence_hash = 75001U;
    request.request_id = 75002U;
    request.provenance_hash = 75003U;
    request.sealing_identity = 75004U;
    request.expected_minimax_certificate_identity = minimax->certificate.certificate_id;
    request.target_object_entity_id = 2U;
    request.goal_frame_id = 905U;
    request.target_position_world_m[0] = 4.0;
    request.component_weights[0] = 1.0;
    request.goal_cost_weight = 1000.0;
    request.cost_tie_tolerance = 1e-12;
    request.minimax_request = &minimax->request;
    request.minimax_certificate = &minimax->certificate;
    for (uint32_t candidate = 0; candidate < 3U; ++candidate) {
      request.rollout_requests[candidate] = &rollout_requests[candidate];
      request.rollout_certificates[candidate] = &rollout_certificates[candidate];
      request.expected_rollout_certificate_identities[candidate] =
          rollout_certificates[candidate].certificate_id;
    }
  }
};
bool run_sequence(SequenceFixture &fixture) {
  return wm_bridge_multistep_sequence_minimax(
             &fixture.request, &fixture.certificate, &fixture.summary) == 0U;
}
bool rejects_sequence(SequenceFixture &fixture) {
  const auto before = fixture.certificate;
  const auto summary_before = fixture.summary;
  return !run_sequence(fixture) &&
         std::memcmp(&before, &fixture.certificate, sizeof(before)) == 0 &&
         std::memcmp(&summary_before, &fixture.summary,
                     sizeof(summary_before)) == 0;
}
}  // namespace

int main() {
  auto baseline = std::make_unique<SequenceFixture>();
  if (!run_sequence(*baseline) || !baseline->certificate.proposed ||
      baseline->certificate.selected_sequence_id != 71002U ||
      baseline->certificate.robust_candidate_count != 3U ||
      !baseline->certificate.multistep_consequences_in_cost ||
      baseline->certificate.execution_authorized)
    return 1;
  const uint64_t baseline_selected = baseline->certificate.selected_sequence_id;
  const uint64_t baseline_first_action_identity =
      baseline->rollout_requests[0].steps[0].action.action_identity;
  baseline.reset();

  auto changed = std::make_unique<SequenceFixture>(true);
  if (!run_sequence(*changed) || !changed->certificate.proposed ||
      changed->certificate.selected_sequence_id != 71001U ||
      changed->certificate.selected_sequence_id == baseline_selected ||
      changed->rollout_requests[0].steps[0].action.action_identity !=
          baseline_first_action_identity)
    return 2;
  const uint64_t changed_selected = changed->certificate.selected_sequence_id;
  const double changed_final =
      changed->certificate.candidates[0].final_object_position_world_m[0];
  changed.reset();

  auto tied = std::make_unique<SequenceFixture>();
  tied->request.cost_tie_tolerance = 10000.0;
  if (!run_sequence(*tied) || !tied->certificate.abstained ||
      tied->certificate.abstention_reason !=
          WM_MULTISTEP_SEQUENCE_MINIMAX_ABSTAIN_NONUNIQUE)
    return 3;
  tied.reset();

  auto uncertain = std::make_unique<SequenceFixture>();
  uncertain->rollout_requests[1].initial_robot.position_uncertainty_radius_m = 0.1;
  sequence_seal(uncertain->rollout_requests[1].initial_robot);
  uncertain->rollout_requests[1].expected_robot_identity =
      uncertain->rollout_requests[1].initial_robot.state_identity;
  if (wm_rollout_multistep_action_conditioned_scene(
          &uncertain->rollout_requests[1], &uncertain->rollout_certificates[1],
          &uncertain->rollout_summaries[1]) != 0U)
    return 4;
  uncertain->request.expected_rollout_certificate_identities[1] =
      uncertain->rollout_certificates[1].certificate_id;
  if (!run_sequence(*uncertain) ||
      uncertain->certificate.candidates[1].robustly_admissible ||
      uncertain->certificate.robust_candidate_count != 2U)
    return 4;
  uncertain.reset();

  auto bad = std::make_unique<SequenceFixture>();
  const auto valid_rollout = bad->rollout_certificates[0];
  bad->rollout_certificates[0].final_state_identity ^= 1U;
  if (!rejects_sequence(*bad)) return 5;
  bad->rollout_certificates[0] = valid_rollout;
  bad->rollout_requests[0].rollout_id ^= 1U;
  if (!rejects_sequence(*bad)) return 6;
  const auto before = bad->certificate;
  if (wm_bridge_multistep_sequence_minimax(
          &bad->request, &bad->certificate,
          reinterpret_cast<wm_multistep_sequence_minimax_summary *>(
              &bad->certificate)) != 7U ||
      std::memcmp(&before, &bad->certificate, sizeof(before)) != 0)
    return 7;
  std::printf("ABI264 sequence minimax: baseline=%llu changed=%llu final=%.9g robust=3\n",
              static_cast<unsigned long long>(baseline_selected),
              static_cast<unsigned long long>(changed_selected), changed_final);
  return 0;
}
