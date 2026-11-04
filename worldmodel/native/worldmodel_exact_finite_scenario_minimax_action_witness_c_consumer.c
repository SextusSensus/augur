#include "worldmodel_exact_finite_scenario_minimax_action_witness.h"
int main(void) {
  wm_exact_finite_scenario_minimax_action_witness_summary s = {0};
  return WM_EXACT_FINITE_SCENARIO_MINIMAX_ACTION_WITNESS_ABI_VERSION == 149U &&
         WM_MAX_MINIMAX_SCENARIOS == 32U && sizeof(s) > 0U ? 0 : 1;
}
