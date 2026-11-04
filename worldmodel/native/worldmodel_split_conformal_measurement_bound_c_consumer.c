#include "worldmodel_split_conformal_measurement_bound.h"
int main(void) {
  wm_split_conformal_measurement_bound_certificate c = {0};
  return WM_SPLIT_CONFORMAL_MEASUREMENT_BOUND_ABI_VERSION == 116U &&
         WM_MAX_CONFORMAL_CALIBRATION_SCORES == 256U && sizeof(c) > 0U ? 0 : 1;
}
