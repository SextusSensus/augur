#include "worldmodel_multicycle_deficit_trajectory_audit.h"
int main(void) {
  wm_multicycle_deficit_trajectory_audit_summary s = {0};
  return WM_MULTICYCLE_DEFICIT_TRAJECTORY_AUDIT_ABI_VERSION == 143U &&
         WM_TRAJECTORY_REGRESSED == 6U && sizeof(s) > 0U ? 0 : 1;
}
