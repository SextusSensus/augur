#include "worldmodel_evidence_deficit_closure_audit.h"
int main(void) {
  wm_evidence_deficit_closure_audit_summary s = {0};
  return WM_EVIDENCE_DEFICIT_CLOSURE_AUDIT_ABI_VERSION == 142U &&
         WM_DEFICIT_REGRESSED == 4U && sizeof(s) > 0U ? 0 : 1;
}
