#include "worldmodel_live_dynamics_actuator_feasibility.h"
#include <stdio.h>
int main(void) {
  printf("%u %zu %zu %zu\n", WM_LIVE_DYNAMICS_ACTUATOR_FEASIBILITY_ABI_VERSION,
         sizeof(wm_live_dynamics_actuator_request),
         sizeof(wm_live_dynamics_actuator_certificate),
         sizeof(wm_live_dynamics_actuator_summary));
  return WM_LIVE_DYNAMICS_ACTUATOR_FEASIBILITY_ABI_VERSION == 210U ? 0 : 1;
}
