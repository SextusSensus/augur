#include <worldmodel_force_aware_observed_grasp_cycle.h>

int main(void) {
  wm_force_aware_observed_grasp_cycle_request request = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_FORCE_AWARE_OBSERVED_GRASP_CYCLE_ABI_VERSION;
  return request.abi_version == UINT32_C(239) ? 0 : 1;
}
