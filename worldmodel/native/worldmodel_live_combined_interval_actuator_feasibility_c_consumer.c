#include "worldmodel_live_combined_interval_actuator_feasibility.h"

#include <stdio.h>

int main(void) {
  printf("%u %zu %zu %zu\n",
         WM_LIVE_COMBINED_INTERVAL_ACTUATOR_ABI_VERSION,
         sizeof(wm_live_combined_interval_actuator_request),
         sizeof(wm_live_combined_interval_actuator_certificate),
         sizeof(wm_live_combined_interval_actuator_summary));
  return WM_LIVE_COMBINED_INTERVAL_ACTUATOR_ABI_VERSION == 215U ? 0 : 1;
}
