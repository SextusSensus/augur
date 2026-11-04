#include "worldmodel_robust_calibrated_axis_transform.h"
int main(void) {
  wm_robust_calibrated_axis_transform_certificate c = {0};
  return WM_ROBUST_CALIBRATED_AXIS_TRANSFORM_ABI_VERSION == 107U &&
         WM_ROBUST_CALIBRATION_ABSTAINED == 2U && sizeof(c) > 0U ? 0 : 1;
}
