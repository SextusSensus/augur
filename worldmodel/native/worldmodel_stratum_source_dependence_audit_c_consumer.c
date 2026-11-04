#include "worldmodel_stratum_source_dependence_audit.h"
int main(void) {
  wm_stratum_source_dependence_audit_summary s = {0};
  return WM_STRATUM_SOURCE_DEPENDENCE_AUDIT_ABI_VERSION == 139U &&
         WM_MAX_STRATUM_SOURCE_IDENTITIES == 128U && sizeof(s) > 0U ? 0 : 1;
}
