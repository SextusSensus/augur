#include "worldmodel_force_aware_observed_grasp_cycle.h"

int main(void) {
  wm_force_aware_observed_grasp_cycle_request request = {0};
  wm_force_aware_observed_grasp_cycle_certificate certificate = {0};
  wm_force_aware_observed_grasp_cycle_summary summary = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_FORCE_AWARE_OBSERVED_GRASP_CYCLE_ABI_VERSION;
  certificate.struct_size = (uint32_t)sizeof(certificate);
  summary.struct_size = (uint32_t)sizeof(summary);
  return request.abi_version == UINT32_C(239) && certificate.struct_size &&
                 summary.struct_size ? 0 : 1;
}
