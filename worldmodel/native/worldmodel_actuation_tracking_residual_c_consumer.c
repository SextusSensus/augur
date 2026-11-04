#include "worldmodel_actuation_tracking_residual.h"
int main(void) {
  wm_actuation_tracking_residual_certificate c = {0};
  return WM_ACTUATION_TRACKING_RESIDUAL_ABI_VERSION == 114U &&
         WM_TRACKING_RESIDUAL_ABSTAINED == 3U && sizeof(c) > 0U ? 0 : 1;
}
