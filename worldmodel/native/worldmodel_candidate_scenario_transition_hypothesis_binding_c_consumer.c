#include "worldmodel_candidate_scenario_transition_hypothesis_binding.h"
int main(void) {
  wm_candidate_scenario_transition_hypothesis_binding_summary s = {0};
  return WM_CANDIDATE_SCENARIO_TRANSITION_HYPOTHESIS_BINDING_ABI_VERSION == 151 &&
                 WM_MAX_PHYSICAL_STATE_CHANNELS == 128 && sizeof(s) > 0
             ? 0 : 1;
}
