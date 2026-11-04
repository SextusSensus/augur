#include "worldmodel_memory_candidate_obstacle_admissibility.h"
int main(void) {
  wm_memory_candidate_obstacle_admissibility_request request = {0};
  wm_memory_candidate_obstacle_admissibility_certificate certificate = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_MEMORY_CANDIDATE_OBSTACLE_ADMISSIBILITY_ABI_VERSION;
  certificate.struct_size = (uint32_t)sizeof(certificate);
  return request.abi_version == UINT32_C(233) && certificate.struct_size ? 0 : 1;
}
