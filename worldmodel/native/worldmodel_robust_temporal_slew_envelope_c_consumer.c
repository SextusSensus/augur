#include "worldmodel_robust_temporal_slew_envelope.h"
int main(void) {
  wm_robust_temporal_slew_envelope_certificate c = {0};
  return WM_ROBUST_TEMPORAL_SLEW_ENVELOPE_ABI_VERSION == 108U &&
         WM_ROBUST_SLEW_ABSTAINED == 2U && sizeof(c) > 0U ? 0 : 1;
}
