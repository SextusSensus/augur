#include "worldmodel_multiaxis_coverage_audit_join.h"
int main(void) {
  wm_multiaxis_coverage_audit_join_summary s = {0};
  return WM_MULTIAXIS_COVERAGE_AUDIT_JOIN_ABI_VERSION == 119U &&
         WM_MULTIAXIS_COVERAGE_ABSTAINED == 2U && sizeof(s) > 0U ? 0 : 1;
}
