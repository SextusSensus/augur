#include "worldmodel_action_conditioned_simultaneous_multicontact_scene.h"

#include <stddef.h>

int main(void) {
  wm_action_conditioned_multicontact_scene_request request = {0};
  wm_action_conditioned_multicontact_scene_certificate certificate = {0};
  wm_action_conditioned_multicontact_scene_summary summary = {0};
  return sizeof(request) > 0 && sizeof(certificate) > 0 && sizeof(summary) > 0 &&
                 offsetof(wm_action_conditioned_multicontact_scene_certificate,
                          certificate_id) > 0
             ? 0
             : 1;
}
