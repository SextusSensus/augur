#include "worldmodel_action_conditioned_joint_scene_minimax_bridge.h"

int main(void) {
  wm_action_coupled_minimax_bridge_request request = {0};
  wm_action_coupled_minimax_bridge_certificate certificate = {0};
  wm_action_coupled_minimax_bridge_summary summary = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_ACTION_COUPLED_MINIMAX_BRIDGE_ABI_VERSION;
  return wm_bridge_action_conditioned_joint_scene_minimax(
             &request, &certificate, &summary) == UINT32_C(1)
             ? 0
             : 1;
}
