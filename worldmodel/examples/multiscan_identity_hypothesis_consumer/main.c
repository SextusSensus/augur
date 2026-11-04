#include <worldmodel_multiscan_identity_hypothesis_persistence.h>

#include <stddef.h>

int main(void) {
  const uint32_t status =
      wm_persist_multiscan_identity_hypotheses(NULL, NULL, NULL);
  return WM_MULTISCAN_IDENTITY_ABI_VERSION == UINT32_C(256) &&
                 status == UINT32_C(1)
             ? 0
             : 1;
}
