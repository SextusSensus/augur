#include "worldmodel_coverage_evidence_sufficiency_gate.h"
int main(void) {
  wm_coverage_evidence_sufficiency_gate_summary s = {0};
  return WM_COVERAGE_EVIDENCE_SUFFICIENCY_GATE_ABI_VERSION == 121U &&
         WM_COVERAGE_THRESHOLD_COMPARISON_TOLERANCE == 1.0e-12 && sizeof(s) > 0U ? 0 : 1;
}
