#include "worldmodel_live_adaptive_state_partition_actuator_feasibility.h"

int main(void) {
  wm_live_adaptive_state_partition_actuator_request request = {0};
  wm_live_adaptive_state_partition_actuator_certificate certificate = {0};
  wm_live_adaptive_state_partition_actuator_summary summary = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_ABI_VERSION;
  certificate.struct_size = (uint32_t)sizeof(certificate);
  summary.struct_size = (uint32_t)sizeof(summary);
  return request.abi_version == UINT32_C(218) &&
                 certificate.struct_size != UINT32_C(0) &&
                 summary.struct_size != UINT32_C(0)
             ? 0
             : 1;
}
