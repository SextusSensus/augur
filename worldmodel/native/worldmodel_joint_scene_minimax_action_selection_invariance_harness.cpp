#define WM_JOINT_SCENE_MINIMAX_HARNESS_MAIN joint_minimax_embedded_main
#include "worldmodel_joint_scene_minimax_action_selection_harness.cpp"
#undef main

#include <cmath>
#include <cstdio>
#include <memory>

int main() {
  auto baseline = std::make_unique<MinimaxFixture>();
  auto uncertain = std::make_unique<MinimaxFixture>(true, UINT32_C(15), 0.20);
  if (!run(*baseline) || !run(*uncertain) ||
      baseline->certificate.selected_action_candidate_id !=
          uncertain->certificate.selected_action_candidate_id ||
      uncertain->certificate.selected_worst_case_cost + 1e-12 <
          baseline->certificate.selected_worst_case_cost ||
      uncertain->certificate.execution_authorized != 0U)
    return 1;

  auto coast = std::make_unique<MinimaxFixture>(
      true, WM_BEHAVIOR_MODE_MASK_COAST, 0.01);
  if (!run(*coast) || coast->scenario_count != 2U ||
      baseline->scenario_count != 32U ||
      baseline->certificate.selected_worst_case_cost + 1e-12 <
          coast->certificate.selected_worst_case_cost ||
      baseline->certificate.execution_authorized != 0U)
    return 2;

  std::printf("ABI260 invariance: coast_scenarios=%u full_scenarios=%u coast_worst=%.9g full_worst=%.9g uncertain_worst=%.9g\n",
              coast->scenario_count, baseline->scenario_count,
              coast->certificate.selected_worst_case_cost,
              baseline->certificate.selected_worst_case_cost,
              uncertain->certificate.selected_worst_case_cost);
  return 0;
}
