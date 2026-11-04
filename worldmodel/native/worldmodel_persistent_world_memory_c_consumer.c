#include "worldmodel_persistent_world_memory.h"

int main(void) {
  wm_persistent_world_memory_request request = {0};
  wm_persistent_world_memory_certificate certificate = {0};
  wm_persistent_world_memory_summary summary = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_PERSISTENT_WORLD_MEMORY_ABI_VERSION;
  certificate.struct_size = (uint32_t)sizeof(certificate);
  summary.struct_size = (uint32_t)sizeof(summary);
  return request.abi_version == UINT32_C(227) &&
                 certificate.struct_size != UINT32_C(0) &&
                 summary.struct_size != UINT32_C(0)
             ? 0
             : 1;
}
