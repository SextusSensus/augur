#include "worldmodel_rotational_action_conditioned_rigid_body_transition.h"

int main(void) {
  wm_rotational_action_transition_request request = {0};
  wm_rotational_action_transition_certificate certificate = {0};
  wm_rotational_action_transition_summary summary = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_ROTATIONAL_ACTION_TRANSITION_ABI_VERSION;
  return wm_predict_rotational_action_conditioned_rigid_body_transition(
             &request, &certificate, &summary) == UINT32_C(1)
             ? 0
             : 1;
}
