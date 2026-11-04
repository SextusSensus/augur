#define WM_JOINT_SCENE_BEHAVIOR_HARNESS_MAIN joint_scene_embedded_main
#include "worldmodel_bounded_joint_scene_behavior_scenarios_harness.cpp"
#undef main

#include <vector>

namespace {

uint32_t aggregate_decision(
    const wm_joint_scene_behavior_certificate &certificate) {
  uint32_t decision = WM_START_TIME_DECISION_EXECUTE_NOW;
  for (uint32_t index = 0; index < certificate.scenario_count; ++index) {
    const auto &scenario = certificate.scenarios[index];
    auto branch = std::make_unique<ScheduleFixture>();
    branch->moving.q.obstacle_count = scenario.entity_count;
    for (uint32_t entity = 0; entity < scenario.entity_count; ++entity)
      branch->moving.q.obstacles[entity] = scenario.obstacles[entity];
    branch->refresh();
    if (!run_schedule(*branch)) return 0U;
    decision = std::max(decision, branch->c.decision);
  }
  return decision;
}

std::unique_ptr<BehaviorFixture> decision_behavior(uint32_t mask) {
  auto source = std::make_unique<BehaviorFixture>();
  auto prior = source->predicted->certificate;
  prior.reasoning_time_s = 10.0;
  for (uint32_t parent = 0; parent < prior.hypothesis_count; ++parent) {
    prior.hypotheses[parent].last_fresh_time_s -= 2.0;
    for (uint32_t track = 0; track < prior.hypotheses[parent].pair_count; ++track)
      prior.hypotheses[parent].tracks[track].timestamp_s = 10.0;
  }
  reseal(prior);
  auto result = std::make_unique<BehaviorFixture>(prior);
  result->request.enabled_mode_mask = mask;
  result->request.prediction_horizon_s = 4.0;
  if (!run_behavior(*result)) std::abort();
  return result;
}

}  // namespace

int main() {
  auto baseline = std::make_unique<JointFixture>();
  if (!run_joint(*baseline)) return 1;

  auto reordered_prior = baseline->behavior->certificate;
  std::reverse(reordered_prior.modes,
               reordered_prior.modes + reordered_prior.mode_count);
  reseal_behavior(reordered_prior);
  auto reordered = std::make_unique<JointFixture>(reordered_prior);
  if (!run_joint(*reordered) ||
      reordered->certificate.scenario_count != baseline->certificate.scenario_count)
    return 2;
  for (uint32_t index = 0; index < baseline->certificate.scenario_count; ++index) {
    if (std::memcmp(&baseline->certificate.scenarios[index],
                    &reordered->certificate.scenarios[index],
                    sizeof(wm_joint_scene_behavior_scenario)) != 0) {
      return 3;
    }
  }

  auto uncertain_behavior = std::make_unique<BehaviorFixture>();
  uncertain_behavior->request.model_uncertainty_growth_m_s = 1.0;
  if (!run_behavior(*uncertain_behavior)) return 4;
  auto uncertain =
      std::make_unique<JointFixture>(uncertain_behavior->certificate);
  if (!run_joint(*uncertain) || uncertain->certificate.execution_authorized != 0U ||
      uncertain->certificate.scenario_count != baseline->certificate.scenario_count)
    return 4;
  for (uint32_t index = 0; index < baseline->certificate.scenario_count; ++index) {
    const auto &a = baseline->certificate.scenarios[index];
    const auto &b = uncertain->certificate.scenarios[index];
    for (uint32_t entity = 0; entity < a.entity_count; ++entity) {
      if (b.obstacles[entity].uncertainty_growth_m_s <
          a.obstacles[entity].uncertainty_growth_m_s) {
        return 5;
      }
    }
  }

  auto coast_behavior = decision_behavior(WM_BEHAVIOR_MODE_MASK_COAST);
  auto coast_joint = std::make_unique<JointFixture>(coast_behavior->certificate);
  if (!run_joint(*coast_joint)) return 6;
  auto expanded_behavior = decision_behavior(WM_BEHAVIOR_MODE_MASK_COAST |
                                              WM_BEHAVIOR_MODE_MASK_BRAKE);
  auto expanded_joint =
      std::make_unique<JointFixture>(expanded_behavior->certificate);
  if (!run_joint(*expanded_joint) ||
      expanded_joint->certificate.scenario_count <=
          coast_joint->certificate.scenario_count) {
    return 6;
  }
  const uint32_t coast_decision = aggregate_decision(coast_joint->certificate);
  const uint32_t expanded_decision = aggregate_decision(expanded_joint->certificate);
  if (coast_decision == 0U || expanded_decision < coast_decision) return 7;

  std::printf("ABI259 order invariance and uncertainty/mode monotonicity pass\n");
  return 0;
}
