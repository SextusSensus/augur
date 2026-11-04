#include "worldmodel_exact_coverage_floor_significance_sensitivity.h"
int main(void) {
  return WM_EXACT_COVERAGE_FLOOR_SIGNIFICANCE_SENSITIVITY_ABI_VERSION == 161u &&
                 WM_MAX_SIGNIFICANCE_SENSITIVITY_LEVELS == 8u
             ? 0
             : 1;
}
