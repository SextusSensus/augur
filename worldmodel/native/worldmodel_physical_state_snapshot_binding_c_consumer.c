#include "worldmodel_physical_state_snapshot_binding.h"
int main(void) {
  wm_physical_state_snapshot_binding_summary s = {0};
  return WM_PHYSICAL_STATE_SNAPSHOT_BINDING_ABI_VERSION == 127U &&
         WM_MAX_PHYSICAL_STATE_CHANNELS == 128U && WM_STATE_ENTITY_CONTACT == 3U &&
         sizeof(s) > 0U ? 0 : 1;
}
