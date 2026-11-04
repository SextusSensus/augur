#include "worldmodel_coverage_gate_context_reconstruction.h"
int main(void) {
  wm_coverage_gate_context_reconstruction_summary s = {0};
  return WM_COVERAGE_GATE_CONTEXT_RECONSTRUCTION_ABI_VERSION == 122U &&
         WM_COVERAGE_CONTEXT_ABSTAINED == 3U && sizeof(s) > 0U ? 0 : 1;
}
