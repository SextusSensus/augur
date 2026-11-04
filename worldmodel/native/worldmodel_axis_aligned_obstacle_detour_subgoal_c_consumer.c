#include "worldmodel_axis_aligned_obstacle_detour_subgoal.h"

#include <stddef.h>

_Static_assert(WM_AXIS_ALIGNED_OBSTACLE_DETOUR_SUBGOAL_ABI_VERSION == 234,
               "ABI version");
_Static_assert(offsetof(wm_axis_aligned_obstacle_detour_subgoal_request, memory) >
                   offsetof(wm_axis_aligned_obstacle_detour_subgoal_request,
                            expected_specification_identity),
               "request pointer order");
_Static_assert(offsetof(wm_axis_aligned_obstacle_detour_subgoal_certificate,
                        subgoal) >
                   offsetof(wm_axis_aligned_obstacle_detour_subgoal_certificate,
                            lower_route_length_m),
               "certificate goal order");

int main(void) {
  wm_axis_aligned_obstacle_detour_subgoal_request request = {0};
  wm_axis_aligned_obstacle_detour_subgoal_certificate certificate = {0};
  wm_axis_aligned_obstacle_detour_subgoal_summary summary = {0};
  (void)request;
  (void)certificate;
  (void)summary;
  return 0;
}
