#include "worldmodel_robot_path_acceleration_effort_feasibility.h"
#include <stddef.h>
int main(void) {
  return WM_ROBOT_PATH_ACCELERATION_EFFORT_ABI_VERSION == UINT32_C(248) &&
                 sizeof(wm_robot_path_acceleration_effort_request) >
                     sizeof(wm_dynamics_config) &&
                 offsetof(wm_robot_path_acceleration_effort_certificate, candidates) > 0
             ? 0
             : 1;
}
