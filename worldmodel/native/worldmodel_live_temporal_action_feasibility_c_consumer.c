#include "worldmodel_live_temporal_action_feasibility.h"

#include <stddef.h>

_Static_assert(WM_LIVE_TEMPORAL_ACTION_FEASIBILITY_ABI_VERSION == 201,
               "ABI version");
_Static_assert(offsetof(wm_live_prior_action_reference, values) >
                   offsetof(wm_live_prior_action_reference, channel_ids),
               "reference layout");
_Static_assert(offsetof(wm_live_temporal_action_feasibility_certificate,
                        observed_changes) >
                   offsetof(wm_live_temporal_action_feasibility_certificate,
                            prior_values),
               "certificate layout");

int main(void) {
  wm_live_temporal_action_feasibility_request q = {0};
  wm_live_temporal_action_feasibility_certificate c = {0};
  wm_live_temporal_action_feasibility_summary s = {0};
  q.struct_size = sizeof(q);
  c.struct_size = sizeof(c);
  s.struct_size = sizeof(s);
  return (q.struct_size && c.struct_size && s.struct_size) ? 0 : 1;
}
