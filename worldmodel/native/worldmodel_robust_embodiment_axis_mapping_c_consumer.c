#include "worldmodel_robust_embodiment_axis_mapping.h"
int main(void) {
  wm_robust_embodiment_axis_mapping_certificate c = {0};
  return WM_ROBUST_EMBODIMENT_AXIS_MAPPING_ABI_VERSION == 106U &&
         WM_ROBUST_AXIS_MAPPING_ABSTAINED == 2U && sizeof(c) > 0U ? 0 : 1;
}
