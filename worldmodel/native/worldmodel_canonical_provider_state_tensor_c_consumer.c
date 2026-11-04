#include "worldmodel_canonical_provider_state_tensor.h"

int main(void) {
  wm_canonical_provider_state_tensor_summary summary = {0};
  return WM_CANONICAL_PROVIDER_STATE_TENSOR_ABI_VERSION == 197U &&
                 WM_PROVIDER_STATE_STATISTIC_WIDTH == 4U &&
                 sizeof(summary) > 0U
             ? 0
             : 1;
}
