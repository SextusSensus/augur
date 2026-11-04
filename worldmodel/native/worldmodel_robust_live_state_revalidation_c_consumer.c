#include "worldmodel_robust_live_state_revalidation.h"
int main(void) {
  wm_robust_live_state_revalidation_certificate c = {0};
  return WM_ROBUST_LIVE_STATE_REVALIDATION_ABI_VERSION == 104U &&
         WM_ROBUST_LIVE_STATE_ABSTAINED == 2U && sizeof(c) > 0U ? 0 : 1;
}
