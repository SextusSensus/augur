#include "worldmodel_multi_observation_final_coverage_audit.h"
int main(void) {
  wm_multi_observation_final_coverage_summary s = {0};
  return WM_MULTI_OBSERVATION_FINAL_COVERAGE_AUDIT_ABI_VERSION == 134U &&
         sizeof(s) > 0U ? 0 : 1;
}
