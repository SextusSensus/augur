#include "worldmodel_multiscan_identity_hypothesis_persistence.h"

#include <stddef.h>

int main(void) {
  return WM_MULTISCAN_IDENTITY_ABI_VERSION == UINT32_C(256) &&
                 offsetof(wm_multiscan_identity_hypothesis_certificate, hypotheses) > 0U
             ? 0
             : 1;
}
