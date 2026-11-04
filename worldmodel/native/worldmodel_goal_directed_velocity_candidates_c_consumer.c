#include "worldmodel_goal_directed_velocity_candidates.h"
int main(void) {
  wm_goal_velocity_candidate_specification specification = {0};
  wm_goal_directed_velocity_candidates_request request = {0};
  wm_goal_directed_velocity_candidates_certificate certificate = {0};
  wm_goal_directed_velocity_candidates_summary summary = {0};
  specification.struct_size = (uint32_t)sizeof(specification);
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_GOAL_DIRECTED_VELOCITY_CANDIDATES_ABI_VERSION;
  certificate.struct_size = (uint32_t)sizeof(certificate);
  summary.struct_size = (uint32_t)sizeof(summary);
  return request.abi_version == UINT32_C(231) && specification.struct_size &&
                 certificate.struct_size && summary.struct_size
             ? 0
             : 1;
}

