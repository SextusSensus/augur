#include "worldmodel_persistent_evidence_physical_context_reconstruction.h"
int main(void) {
  wm_persistent_evidence_physical_context_reconstruction_summary s = {0};
  return WM_PERSISTENT_EVIDENCE_PHYSICAL_CONTEXT_RECONSTRUCTION_ABI_VERSION == 146U &&
         sizeof(s) > 0U ? 0 : 1;
}
