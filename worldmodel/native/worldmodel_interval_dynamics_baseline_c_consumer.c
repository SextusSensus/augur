#include "worldmodel_interval_dynamics_baseline.h"
int main(void) {
  wm_interval_dynamics_baseline_summary s = {0};
  return WM_INTERVAL_DYNAMICS_BASELINE_ABI_VERSION == 129U &&
         WM_DYNAMICS_CHANNEL_DISCRETE == 2U && WM_RATE_UNIT_NEWTON_PER_SECOND == 6U &&
         sizeof(s) > 0U ? 0 : 1;
}
