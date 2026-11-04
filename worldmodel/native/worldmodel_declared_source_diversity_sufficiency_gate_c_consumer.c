#include "worldmodel_declared_source_diversity_sufficiency_gate.h"
int main(void) {
  wm_declared_source_diversity_sufficiency_gate_summary s = {0};
  return WM_DECLARED_SOURCE_DIVERSITY_SUFFICIENCY_GATE_ABI_VERSION == 140U &&
         WM_SOURCE_DIVERSITY_GATE_COMPLETE == 1U && sizeof(s) > 0U ? 0 : 1;
}
