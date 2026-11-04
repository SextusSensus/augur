#include "worldmodel_evidence_bound_physical_regime_descriptor.h"
int main(void) {
  wm_evidence_bound_physical_regime_descriptor_summary s = {0};
  return WM_EVIDENCE_BOUND_PHYSICAL_REGIME_DESCRIPTOR_ABI_VERSION == 136U &&
         WM_REGIME_EVIDENCE_DISTURBANCE_FORCE == 4U && sizeof(s) > 0U ? 0 : 1;
}
