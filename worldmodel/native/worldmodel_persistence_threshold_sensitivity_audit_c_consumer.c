#include "worldmodel_persistence_threshold_sensitivity_audit.h"
int main(void) {
  wm_persistence_threshold_sensitivity_audit_summary s = {0};
  return WM_PERSISTENCE_THRESHOLD_SENSITIVITY_AUDIT_ABI_VERSION == 145U &&
         WM_MAX_PERSISTENCE_THRESHOLDS == 7U && sizeof(s) > 0U ? 0 : 1;
}
