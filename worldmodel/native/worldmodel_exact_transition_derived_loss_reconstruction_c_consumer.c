#include "worldmodel_exact_transition_derived_loss_reconstruction.h"
#include <stddef.h>
int main(void) {
  wm_exact_transition_derived_loss_reconstruction_summary s = {0};
  return WM_EXACT_TRANSITION_DERIVED_LOSS_RECONSTRUCTION_ABI_VERSION == 153U &&
         WM_MAX_LOSS_FUNCTIONAL_CHANNELS == 32U &&
         offsetof(wm_exact_transition_derived_loss_reconstruction_certificate, reconstructed_loss_numerators) > 0U &&
         sizeof(s) > 0U ? 0 : 1;
}
