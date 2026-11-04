#include "worldmodel_bounded_multimode_behavior_prediction.h"

#include <stddef.h>

int main(void) {
  return WM_MULTIMODE_BEHAVIOR_ABI_VERSION == UINT32_C(258) &&
                 offsetof(wm_behavior_mode_prediction, centers_world_m) >
                     offsetof(wm_behavior_mode_prediction, sample_times_s)
             ? 0
             : 1;
}
