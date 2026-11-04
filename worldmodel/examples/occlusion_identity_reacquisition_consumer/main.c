#include <stdint.h>

#include <worldmodel_occlusion_aware_identity_survival_reacquisition.h>

int main(void) {
  typedef char wm_expected_occlusion_identity_abi[
      WM_OCCLUSION_IDENTITY_ABI_VERSION == UINT32_C(257) ? 1 : -1];
  wm_occlusion_identity_summary summary = {0};
  const int invalid_status =
      (int)wm_update_occlusion_aware_identity_histories(NULL, NULL, &summary);

  if (sizeof(wm_expected_occlusion_identity_abi) != 1U || invalid_status != 1) {
    return 2;
  }
  return 0;
}
