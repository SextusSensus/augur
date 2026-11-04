#include "worldmodel_live_robust_kinematic_reachability.h"
#include <stddef.h>
_Static_assert(WM_LIVE_ROBUST_KINEMATIC_REACHABILITY_ABI_VERSION==203,"ABI");
_Static_assert(offsetof(wm_live_kinematic_channel_result,required_absolute_speed)>offsetof(wm_live_kinematic_channel_result,target_value),"layout");
int main(void){wm_live_robust_kinematic_reachability_request q={0};wm_live_robust_kinematic_reachability_certificate c={0};return sizeof(q)&&sizeof(c)?0:1;}
