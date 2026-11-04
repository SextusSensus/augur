#include "worldmodel_measurement_uncertainty_envelope.h"
int main(void) {
  wm_measurement_uncertainty_envelope_certificate c = {0};
  return WM_MEASUREMENT_UNCERTAINTY_ENVELOPE_ABI_VERSION == 115U &&
         WM_UNCERTAINTY_ABSTAINED == 4U && sizeof(c) > 0U ? 0 : 1;
}
