#include "worldmodel_multistep_action_conditioned_scene_rollout.h"

#include <stddef.h>

int main(void) {
  wm_multistep_action_conditioned_scene_rollout_request request = {0};
  wm_multistep_action_conditioned_scene_rollout_certificate certificate = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_MULTISTEP_ACTION_ROLLOUT_ABI_VERSION;
  certificate.struct_size = (uint32_t)sizeof(certificate);
  return offsetof(wm_multistep_action_conditioned_scene_rollout_certificate,
                  receipts) == 0U;
}
