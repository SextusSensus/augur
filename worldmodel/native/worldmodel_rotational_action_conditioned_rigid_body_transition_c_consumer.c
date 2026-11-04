#include "worldmodel_rotational_action_conditioned_rigid_body_transition.h"

#include <stddef.h>

int main(void) {
  wm_rotational_action_transition_request request = {0};
  wm_rotational_action_transition_certificate certificate = {0};
  wm_rotational_action_transition_summary summary = {0};
  return sizeof(request) > 0 && sizeof(certificate) > 0 && sizeof(summary) > 0 &&
                 offsetof(wm_rotational_action_transition_certificate,
                          certificate_id) > 0
             ? 0
             : 1;
}
