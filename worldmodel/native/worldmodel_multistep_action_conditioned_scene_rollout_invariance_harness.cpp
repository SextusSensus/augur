#define WM_MULTISTEP_ACTION_ROLLOUT_HARNESS_MAIN multistep_embedded_main
#include "worldmodel_multistep_action_conditioned_scene_rollout_harness.cpp"
#undef main

#include <cmath>
#include <cstdio>
#include <cstring>
#include <memory>

namespace {
void rotate(double value[3]) {
  const double x = value[0];
  value[0] = -value[1];
  value[1] = x;
}
bool rotated_equal(const double original[3], const double transformed[3]) {
  return std::abs(-original[1] - transformed[0]) <= 1e-10 &&
         std::abs(original[0] - transformed[1]) <= 1e-10 &&
         std::abs(original[2] - transformed[2]) <= 1e-10;
}
}  // namespace

int main() {
  auto baseline = std::make_unique<Fixture>();
  auto replay = std::make_unique<Fixture>();
  if (!run(*baseline) || !run(*replay) ||
      std::memcmp(&baseline->certificate, &replay->certificate,
                  sizeof(baseline->certificate)) != 0)
    return 1;

  auto translated = std::make_unique<Fixture>();
  translated->request.start_time_s += 100.0;
  translated->request.steps[1].observation.observation_time_s += 100.0;
  if (!run(*translated)) return 2;
  for (uint32_t index = 0; index < 3U; ++index) {
    const auto &left = baseline->certificate.receipts[index];
    const auto &right = translated->certificate.receipts[index];
    if (std::abs((right.start_time_s - left.start_time_s) - 100.0) > 1e-12 ||
        std::abs((right.end_time_s - left.end_time_s) - 100.0) > 1e-12 ||
        std::memcmp(&left.robot_state, &right.robot_state,
                    sizeof(left.robot_state)) != 0 ||
        std::memcmp(&left.object_state, &right.object_state,
                    sizeof(left.object_state)) != 0)
      return 2;
  }

  auto rotated = std::make_unique<Fixture>();
  rotate(rotated->request.initial_robot.center_world_m);
  rotate(rotated->request.initial_robot.velocity_world_m_s);
  rotate(rotated->request.initial_object.center_world_m);
  rotate(rotated->request.initial_object.velocity_world_m_s);
  seal(rotated->request.initial_robot);
  seal(rotated->request.initial_object);
  rotated->request.expected_robot_identity =
      rotated->request.initial_robot.state_identity;
  rotated->request.expected_object_identity =
      rotated->request.initial_object.state_identity;
  for (uint32_t index = 0; index < 3U; ++index) {
    rotate(rotated->request.steps[index]
               .action.commanded_robot_velocity_world_m_s);
    seal(rotated->request.steps[index].action);
  }
  rotate(rotated->request.steps[1].observation.center_world_m);
  rotate(rotated->request.steps[1].observation.velocity_world_m_s);
  if (!run(*rotated)) return 3;
  for (uint32_t index = 0; index < 3U; ++index) {
    const auto &left = baseline->certificate.receipts[index];
    const auto &right = rotated->certificate.receipts[index];
    if (left.transition_status != right.transition_status ||
        !rotated_equal(left.robot_state.center_world_m,
                       right.robot_state.center_world_m) ||
        !rotated_equal(left.robot_state.velocity_world_m_s,
                       right.robot_state.velocity_world_m_s) ||
        !rotated_equal(left.object_state.center_world_m,
                       right.object_state.center_world_m) ||
        !rotated_equal(left.object_state.velocity_world_m_s,
                       right.object_state.velocity_world_m_s) ||
        std::abs(left.energy_change_j - right.energy_change_j) > 1e-10)
      return 3;
  }

  auto repeated = std::make_unique<Fixture>();
  repeated->request.process_uncertainty_growth_m_s = 0.0;
  repeated->request.steps[1].has_fresh_observation = 0U;
  std::memset(&repeated->request.steps[1].observation, 0,
              sizeof(repeated->request.steps[1].observation));
  repeated->request.steps[1].action.action_kind =
      WM_ACTION_COUPLED_CONTACT_PUSH;
  std::memset(repeated->request.steps[1].action.commanded_robot_velocity_world_m_s,
              0, sizeof(repeated->request.steps[1]
                            .action.commanded_robot_velocity_world_m_s));
  repeated->request.steps[1].action.commanded_robot_velocity_world_m_s[0] = 2.0;
  seal(repeated->request.steps[1].action);
  if (!run(*repeated) || repeated->certificate.contact_step_count != 2U)
    return 4;
  for (uint32_t index = 0; index < 3U; ++index)
    if (repeated->certificate.receipts[index]
                .momentum_residual_norm_kg_m_s > 1e-12 ||
        repeated->certificate.receipts[index].energy_change_j > 1e-12)
      return 4;

  auto uncertain = std::make_unique<Fixture>();
  uncertain->request.initial_robot.position_uncertainty_radius_m = 0.1;
  seal(uncertain->request.initial_robot);
  uncertain->request.expected_robot_identity =
      uncertain->request.initial_robot.state_identity;
  if (!run(*uncertain) ||
      uncertain->certificate.unresolved_step_count <
          baseline->certificate.unresolved_step_count ||
      uncertain->certificate.execution_authorized)
    return 5;

  std::printf("ABI263 invariance: replay=pass time=pass frame=pass repeated_contacts=%u uncertain=%u\n",
              repeated->certificate.contact_step_count,
              uncertain->certificate.unresolved_step_count);
  return 0;
}
