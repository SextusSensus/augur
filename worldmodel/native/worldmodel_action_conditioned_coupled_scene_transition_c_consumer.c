#include "worldmodel_action_conditioned_coupled_scene_transition.h"

#include <stddef.h>

int main(void) {
  wm_action_conditioned_coupled_scene_request request = {0};
  wm_action_conditioned_coupled_scene_certificate certificate = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_ACTION_COUPLED_SCENE_ABI_VERSION;
  certificate.struct_size = (uint32_t)sizeof(certificate);
  return offsetof(wm_action_conditioned_coupled_scene_certificate, results) ==
                 0U;
}
