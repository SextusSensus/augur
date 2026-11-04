#include "worldmodel_unified_physical_world_transition.h"

int main(void) {
  wm_unified_physical_world_transition_request request = {0};
  wm_unified_physical_world_transition_certificate certificate = {0};
  wm_unified_physical_world_transition_summary summary = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_UNIFIED_PHYSICAL_WORLD_TRANSITION_ABI_VERSION;
  certificate.struct_size = (uint32_t)sizeof(certificate);
  summary.struct_size = (uint32_t)sizeof(summary);
  return request.abi_version == UINT32_C(226) &&
                 certificate.struct_size != UINT32_C(0) &&
                 summary.struct_size != UINT32_C(0)
             ? 0
             : 1;
}
