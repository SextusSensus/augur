#include "worldmodel_declared_persistent_closure_gate.h"
int main(void) {
  wm_declared_persistent_closure_gate_summary s = {0};
  return WM_DECLARED_PERSISTENT_CLOSURE_GATE_ABI_VERSION == 144U &&
         WM_PERSISTENCE_OSCILLATING == 5U && sizeof(s) > 0U ? 0 : 1;
}
