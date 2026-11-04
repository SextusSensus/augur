#include "worldmodel_held_out_transition_model_evidence_join.h"
int main(void) {
  wm_held_out_transition_model_evidence_join_summary s = {0};
  return WM_HELD_OUT_TRANSITION_MODEL_EVIDENCE_JOIN_ABI_VERSION == 152 &&
                 WM_MAX_TRANSITION_MODEL_KEYS == 64 && sizeof(s) > 0
             ? 0 : 1;
}
