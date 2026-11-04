#include "worldmodel_physical_transition_sample.h"
int main(void) {
  wm_physical_transition_sample_summary s = {0};
  return WM_PHYSICAL_TRANSITION_SAMPLE_ABI_VERSION == 128U &&
         WM_TRANSITION_ACTION_VIRTUAL == 4U && WM_PHYSICAL_TRANSITION_UNAVAILABLE == 2U &&
         sizeof(s) > 0U ? 0 : 1;
}
