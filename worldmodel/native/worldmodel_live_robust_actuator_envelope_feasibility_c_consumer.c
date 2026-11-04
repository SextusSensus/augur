#include "worldmodel_live_robust_actuator_envelope_feasibility.h"
#include <stddef.h>

_Static_assert(WM_LIVE_ROBUST_ACTUATOR_ENVELOPE_ABI_VERSION == 206, "ABI");
_Static_assert(offsetof(wm_live_robust_actuator_result, canonical_effort) >
                   offsetof(wm_live_robust_actuator_result, joint_id),
               "result layout");

int main(void) {
  wm_live_robust_actuator_envelope_request request = {0};
  wm_live_robust_actuator_envelope_certificate certificate = {0};
  wm_live_robust_actuator_envelope_summary summary = {0};
  return sizeof(request) && sizeof(certificate) && sizeof(summary) ? 0 : 1;
}
