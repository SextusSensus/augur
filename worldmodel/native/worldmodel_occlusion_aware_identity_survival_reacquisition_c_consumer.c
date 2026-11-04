#include "worldmodel_occlusion_aware_identity_survival_reacquisition.h"

#include <stddef.h>

int main(void) {
  return WM_OCCLUSION_IDENTITY_ABI_VERSION == UINT32_C(257) &&
                 offsetof(wm_occlusion_identity_certificate, hypotheses) > 0U
             ? 0
             : 1;
}
