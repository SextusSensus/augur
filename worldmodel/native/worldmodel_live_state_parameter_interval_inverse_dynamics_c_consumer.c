#include "worldmodel_live_state_parameter_interval_inverse_dynamics.h"
#include <stdio.h>
int main(void) {
  printf("%u %zu %zu %zu\n", WM_LIVE_STATE_PARAMETER_INTERVAL_DYNAMICS_ABI_VERSION,
         sizeof(wm_live_state_parameter_interval_dynamics_request),
         sizeof(wm_live_state_parameter_interval_dynamics_certificate),
         sizeof(wm_live_state_parameter_interval_dynamics_summary));
  return WM_LIVE_STATE_PARAMETER_INTERVAL_DYNAMICS_ABI_VERSION == 214U ? 0 : 1;
}
