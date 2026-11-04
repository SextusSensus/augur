#include "worldmodel_held_out_conformal_coverage_audit.h"
int main(void) {
  wm_held_out_conformal_coverage_audit_summary s = {0};
  return WM_HELD_OUT_CONFORMAL_COVERAGE_AUDIT_ABI_VERSION == 118U &&
         WM_CONFORMAL_COVERAGE_ABSTAINED == 2U && sizeof(s) > 0U ? 0 : 1;
}
