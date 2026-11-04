#include "worldmodel_held_out_dynamics_prediction_audit.h"
int main(void) {
  wm_held_out_dynamics_prediction_audit_summary s = {0};
  return WM_HELD_OUT_DYNAMICS_PREDICTION_AUDIT_ABI_VERSION == 130U &&
         WM_PREDICTION_RELATION_DISCRETE_MISMATCH == 5U && sizeof(s) > 0U ? 0 : 1;
}
