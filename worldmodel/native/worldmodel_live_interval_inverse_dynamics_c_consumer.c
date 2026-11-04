#include "worldmodel_live_interval_inverse_dynamics.h"
#include <stdio.h>
int main(void) {
  printf("%u %zu %zu %zu\n", WM_LIVE_INTERVAL_INVERSE_DYNAMICS_ABI_VERSION,
         sizeof(wm_live_dynamics_uncertainty_manifest),
         sizeof(wm_live_interval_inverse_dynamics_certificate),
         sizeof(wm_live_interval_inverse_dynamics_summary));
  return WM_LIVE_INTERVAL_INVERSE_DYNAMICS_ABI_VERSION == 211U ? 0 : 1;
}
