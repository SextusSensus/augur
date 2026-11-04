#include "worldmodel_evidence_bound_minimax_scenario_regime_coverage.h"
int main(void) {
  wm_evidence_bound_minimax_scenario_regime_coverage_summary s = {0};
  return WM_EVIDENCE_BOUND_MINIMAX_SCENARIO_REGIME_COVERAGE_ABI_VERSION == 150 &&
                 WM_MAX_MINIMAX_SCENARIOS == 32 && sizeof(s) > 0
             ? 0 : 1;
}
