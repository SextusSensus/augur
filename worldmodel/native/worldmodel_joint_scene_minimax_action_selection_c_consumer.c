#include "worldmodel_joint_scene_minimax_action_selection.h"

#include <stddef.h>

int main(void) {
  wm_joint_scene_minimax_action_request request = {0};
  wm_joint_scene_minimax_action_certificate certificate = {0};
  wm_joint_scene_minimax_action_summary summary = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_JOINT_SCENE_MINIMAX_ABI_VERSION;
  certificate.struct_size = (uint32_t)sizeof(certificate);
  summary.struct_size = (uint32_t)sizeof(summary);
  return offsetof(wm_joint_scene_minimax_action_certificate, cells) == 0U;
}
