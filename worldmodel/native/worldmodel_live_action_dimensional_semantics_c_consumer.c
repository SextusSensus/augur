#include "worldmodel_live_action_dimensional_semantics.h"
#include <stddef.h>

_Static_assert(WM_LIVE_ACTION_DIMENSIONAL_SEMANTICS_ABI_VERSION == 204, "ABI");
_Static_assert(WM_LIVE_ACTION_SI_UNIT_NEWTON != WM_LIVE_ACTION_SI_UNIT_METER_PER_SECOND,
               "force and linear velocity must be distinct");
_Static_assert(offsetof(wm_live_action_dimension_descriptor, source_coordinate_id) >
                   offsetof(wm_live_action_dimension_descriptor, target_unit_code),
               "descriptor layout");

int main(void) {
  wm_live_action_dimensional_semantics_request request = {0};
  wm_live_action_dimensional_semantics_certificate certificate = {0};
  wm_live_action_dimensional_semantics_summary summary = {0};
  return sizeof(request) && sizeof(certificate) && sizeof(summary) ? 0 : 1;
}
