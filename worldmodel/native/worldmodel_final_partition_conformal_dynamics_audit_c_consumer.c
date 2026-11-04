#include "worldmodel_final_partition_conformal_dynamics_audit.h"
int main(void) {
  wm_final_partition_conformal_dynamics_audit_summary s = {0};
  return WM_FINAL_PARTITION_CONFORMAL_DYNAMICS_AUDIT_ABI_VERSION == 133U &&
         WM_FINAL_CONFORMAL_DYNAMICS_AUDIT_COMPLETE == 1U && sizeof(s) > 0U ? 0 : 1;
}
