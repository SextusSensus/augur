#include "worldmodel_multi_sample_dynamics_audit.h"
int main(void) {
  wm_multi_sample_dynamics_audit_summary s = {0};
  return WM_MULTI_SAMPLE_DYNAMICS_AUDIT_ABI_VERSION == 131U &&
         WM_MAX_DYNAMICS_AUDIT_SAMPLES == 32U && sizeof(s) > 0U ? 0 : 1;
}
