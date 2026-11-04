#include "worldmodel_exact_scale_coverage_temporal_join.h"
int main(void) {
  wm_exact_scale_coverage_temporal_join_summary s = {0};
  return WM_EXACT_SCALE_COVERAGE_TEMPORAL_JOIN_ABI_VERSION == 125U &&
         WM_EXACT_SCALE_COVERAGE_TEMPORAL_ABSTAINED == 2U && sizeof(s) > 0U ? 0 : 1;
}
