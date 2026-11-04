#include "worldmodel_evidence_bound_regime_stratified_coverage.h"
int main(void) {
  wm_evidence_bound_regime_stratified_coverage_summary s = {0};
  return WM_EVIDENCE_BOUND_REGIME_STRATIFIED_COVERAGE_ABI_VERSION == 137U &&
         WM_EVIDENCE_BOUND_REGIME_STRATIFIED_COVERAGE_COMPLETE == 1U &&
         sizeof(s) > 0U ? 0 : 1;
}
