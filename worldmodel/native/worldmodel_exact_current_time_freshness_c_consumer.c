#include "worldmodel_exact_current_time_freshness.h"
int main(void) {
  wm_exact_current_time_freshness_summary s = {0};
  return WM_EXACT_CURRENT_TIME_FRESHNESS_ABI_VERSION == 126U &&
         WM_EXACT_FRESHNESS_EXPIRED == 2U && WM_EXACT_FRESHNESS_ABSTAINED == 3U &&
         sizeof(s) > 0U ? 0 : 1;
}
