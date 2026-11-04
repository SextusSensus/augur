#include "worldmodel_linear_embodiment_action_adapter.h"
#include <stddef.h>
int main(void) {
  wm_linear_embodiment_action_certificate c = {0};
  return WM_LINEAR_EMBODIMENT_ACTION_ADAPTER_ABI_VERSION == 236U &&
         WM_LINEAR_ADAPTER_MAX_CANONICAL == 4U &&
         WM_LINEAR_ADAPTER_MAX_TARGET == 8U &&
         offsetof(wm_linear_embodiment_action_certificate, values) > 0U &&
         sizeof(c.values) / sizeof(c.values[0]) == 8U ? 0 : 1;
}
