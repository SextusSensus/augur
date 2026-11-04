#include "worldmodel_evidence_acquisition_deficit_manifest.h"
int main(void) {
  wm_evidence_acquisition_deficit_manifest_summary s = {0};
  return WM_EVIDENCE_ACQUISITION_DEFICIT_MANIFEST_ABI_VERSION == 141U &&
         WM_DEFICIT_COMBINED == 3U && sizeof(s) > 0U ? 0 : 1;
}
