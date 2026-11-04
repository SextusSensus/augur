#include "worldmodel_bounded_joint_scene_behavior_scenarios.h"

#include <stddef.h>

int main(void) {
  return WM_JOINT_SCENE_BEHAVIOR_ABI_VERSION == UINT32_C(259) &&
                 offsetof(wm_joint_scene_behavior_certificate, scenarios) > 0U
             ? 0
             : 1;
}
