#include "worldmodel_action_conditioned_sustained_multicontact_state.h"

int main(void) {
  wm_action_conditioned_sustained_multicontact_request request = {0};
  wm_action_conditioned_sustained_multicontact_certificate certificate = {0};
  wm_action_conditioned_sustained_multicontact_summary summary = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_SUSTAINED_MULTICONTACT_STATE_ABI_VERSION;
  return wm_step_action_conditioned_sustained_multicontact_state(
             &request, &certificate, &summary) == UINT32_C(1)
             ? 0
             : 1;
}
