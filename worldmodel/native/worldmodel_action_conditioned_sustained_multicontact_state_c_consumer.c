#include "worldmodel_action_conditioned_sustained_multicontact_state.h"

#include <stddef.h>

int main(void) {
  volatile uint32_t abi = WM_SUSTAINED_MULTICONTACT_STATE_ABI_VERSION;
  volatile uint32_t bodies = WM_SUSTAINED_MULTICONTACT_MAX_BODIES;
  volatile uint32_t contacts = WM_SUSTAINED_MULTICONTACT_MAX_CONTACTS;
  wm_action_conditioned_sustained_multicontact_request request = {0};
  wm_action_conditioned_sustained_multicontact_certificate certificate = {0};
  wm_action_conditioned_sustained_multicontact_summary summary = {0};
  if (abi != 267U || bodies != 4U || contacts != 4U ||
      offsetof(wm_action_conditioned_sustained_multicontact_request, scene) == 0U ||
      sizeof(request) == 0U || sizeof(certificate) == 0U || sizeof(summary) == 0U)
    return 1;
  request.struct_size = (uint32_t)sizeof(request);
  certificate.struct_size = (uint32_t)sizeof(certificate);
  summary.struct_size = (uint32_t)sizeof(summary);
  return 0;
}
