#include "worldmodel_live_inverse_dynamics_state_intervals.h"
#include <stdio.h>
int main(void) {
  printf("%u %zu %zu %zu\n", WM_LIVE_INVERSE_DYNAMICS_STATE_INTERVALS_ABI_VERSION,
         sizeof(wm_live_inverse_dynamics_state_intervals_request),
         sizeof(wm_live_inverse_dynamics_state_intervals_certificate),
         sizeof(wm_live_inverse_dynamics_state_intervals_summary));
  return WM_LIVE_INVERSE_DYNAMICS_STATE_INTERVALS_ABI_VERSION == 213U ? 0 : 1;
}
