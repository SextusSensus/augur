#include "worldmodel_joint_scene_minimax_action_selection.h"

int main(void) {
  wm_joint_scene_minimax_action_request request = {0};
  wm_joint_scene_minimax_action_certificate certificate = {0};
  wm_joint_scene_minimax_action_summary summary = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_JOINT_SCENE_MINIMAX_ABI_VERSION;
  return wm_select_joint_scene_minimax_action(&request, &certificate, &summary) ==
                 1U
             ? 0
             : 1;
}
