#include "worldmodel_action_conditioned_simultaneous_multicontact_scene.h"

int main(void) {
  wm_action_conditioned_multicontact_scene_request request = {0};
  wm_action_conditioned_multicontact_scene_certificate certificate = {0};
  wm_action_conditioned_multicontact_scene_summary summary = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_SIMULTANEOUS_MULTICONTACT_SCENE_ABI_VERSION;
  return wm_predict_action_conditioned_simultaneous_multicontact_scene(
             &request, &certificate, &summary) == UINT32_C(1)
             ? 0
             : 1;
}
