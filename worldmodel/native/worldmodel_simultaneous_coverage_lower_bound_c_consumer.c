#include "worldmodel_simultaneous_coverage_lower_bound.h"
int main(void) {
  wm_simultaneous_coverage_lower_bound_summary s = {0};
  return WM_SIMULTANEOUS_COVERAGE_LOWER_BOUND_ABI_VERSION == 120U &&
         WM_COVERAGE_BOUND_HOEFFDING_BONFERRONI == 1U && sizeof(s) > 0U ? 0 : 1;
}
