#include "worldmodel_declared_physical_regime_stratified_coverage.h"
int main(void) {
  wm_declared_physical_regime_stratified_coverage_summary s = {0};
  return WM_DECLARED_PHYSICAL_REGIME_STRATIFIED_COVERAGE_ABI_VERSION == 135U &&
         WM_REGIME_UNIT_NEWTON == 3U && sizeof(s) > 0U ? 0 : 1;
}
