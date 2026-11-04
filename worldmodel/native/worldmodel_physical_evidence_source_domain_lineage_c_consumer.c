#include "worldmodel_physical_evidence_source_domain_lineage.h"
int main(void) {
  wm_physical_evidence_source_domain_lineage_summary s = {0};
  return WM_PHYSICAL_EVIDENCE_SOURCE_DOMAIN_LINEAGE_ABI_VERSION == 138U &&
         WM_ACQUISITION_DOMAIN_OPERATOR_DECLARATION == 5U && sizeof(s) > 0U ? 0 : 1;
}
