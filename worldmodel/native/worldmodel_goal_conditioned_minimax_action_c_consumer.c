#include "worldmodel_goal_conditioned_minimax_action.h"

int main(void) {
  wm_physical_goal_specification goal = {0};
  wm_goal_conditioned_minimax_action_request request = {0};
  wm_goal_conditioned_minimax_action_certificate certificate = {0};
  wm_goal_conditioned_minimax_action_summary summary = {0};
  goal.struct_size = (uint32_t)sizeof(goal);
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_GOAL_CONDITIONED_MINIMAX_ACTION_ABI_VERSION;
  certificate.struct_size = (uint32_t)sizeof(certificate);
  summary.struct_size = (uint32_t)sizeof(summary);
  return request.abi_version == UINT32_C(229) && goal.struct_size &&
                 certificate.struct_size && summary.struct_size
             ? 0
             : 1;
}

