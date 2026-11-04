#include <worldmodel_bounded_joint_scene_behavior_scenarios.h>

int main(void) {
  wm_joint_scene_behavior_summary summary = {0};
  const uint32_t status =
      wm_construct_bounded_joint_scene_behavior_scenarios(NULL, NULL, &summary);
  return status == UINT32_C(1) ? 0 : 1;
}
