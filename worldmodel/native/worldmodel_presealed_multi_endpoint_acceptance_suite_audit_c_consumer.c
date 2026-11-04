#include "worldmodel_presealed_multi_endpoint_acceptance_suite_audit.h"
int main(void) {
  return WM_PRESEALED_MULTI_ENDPOINT_ACCEPTANCE_SUITE_AUDIT_ABI_VERSION == 164u &&
                 WM_MAX_ACCEPTANCE_SUITE_ENDPOINTS == 16u
             ? 0
             : 1;
}
