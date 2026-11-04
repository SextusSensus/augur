#include "worldmodel_live_partitioned_state_actuator_feasibility.h"
#include <stddef.h>

int main(void) {
  wm_live_partitioned_state_actuator_certificate certificate = {0};
  return WM_LIVE_PARTITIONED_STATE_ACTUATOR_ABI_VERSION == 216U &&
         WM_LIVE_PARTITIONED_STATE_ACTUATOR_MAX_CELLS == 64U &&
         offsetof(wm_live_partitioned_state_actuator_certificate, cells) >
             offsetof(wm_live_partitioned_state_actuator_certificate, results) &&
         sizeof(certificate.cells) / sizeof(certificate.cells[0]) == 64U
             ? 0 : 1;
}
