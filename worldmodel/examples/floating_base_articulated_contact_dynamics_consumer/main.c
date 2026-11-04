#include "worldmodel_floating_base_articulated_contact_dynamics.h"

int main(void) {
  wm_floating_base_articulated_contact_request request = {0};
  wm_floating_base_articulated_contact_certificate certificate = {0};
  wm_floating_base_articulated_contact_summary summary = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_FLOATING_ARTICULATED_CONTACT_DYNAMICS_ABI_VERSION;
  return wm_step_floating_base_articulated_contact_dynamics(
             &request, &certificate, &summary) == UINT32_C(1)
             ? 0
             : 1;
}
