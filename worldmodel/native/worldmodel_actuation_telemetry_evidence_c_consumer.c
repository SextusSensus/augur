#include "worldmodel_actuation_telemetry_evidence.h"
int main(void) {
  wm_actuation_telemetry_evidence_summary s = {0};
  return WM_ACTUATION_TELEMETRY_EVIDENCE_ABI_VERSION == 113U &&
         WM_TELEMETRY_SOURCE_VIRTUAL_EXPERIENCE == 3U && sizeof(s) > 0U ? 0 : 1;
}
