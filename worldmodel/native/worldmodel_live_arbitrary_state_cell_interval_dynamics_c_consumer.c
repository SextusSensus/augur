#include "worldmodel_live_arbitrary_state_cell_interval_dynamics.h"
#include <stddef.h>

int main(void) {
  wm_live_arbitrary_state_cell_dynamics_certificate certificate = {0};
  return WM_LIVE_ARBITRARY_STATE_CELL_DYNAMICS_ABI_VERSION == 217U &&
         offsetof(wm_live_arbitrary_state_cell_dynamics_certificate, results) >
             offsetof(wm_live_arbitrary_state_cell_dynamics_certificate,
                      maximum_effort_width) &&
         sizeof(certificate.results) / sizeof(certificate.results[0]) ==
             WM_MAX_DYNAMICS_BODIES ? 0 : 1;
}
