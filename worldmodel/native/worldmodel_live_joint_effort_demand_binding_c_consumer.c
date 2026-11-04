#include "worldmodel_live_joint_effort_demand_binding.h"
#include <stddef.h>

_Static_assert(WM_LIVE_JOINT_EFFORT_DEMAND_BINDING_ABI_VERSION == 205, "ABI");
_Static_assert(offsetof(wm_live_joint_effort_demand, canonical_effort) >
                   offsetof(wm_live_joint_effort_demand, joint_id),
               "demand layout");

int main(void) {
  wm_live_joint_effort_demand_binding_request request = {0};
  wm_live_joint_effort_demand_binding_certificate certificate = {0};
  wm_live_joint_effort_demand_binding_summary summary = {0};
  return sizeof(request) && sizeof(certificate) && sizeof(summary) ? 0 : 1;
}
