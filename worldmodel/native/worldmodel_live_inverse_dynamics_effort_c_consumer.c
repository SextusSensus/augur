#include "worldmodel_live_inverse_dynamics_effort.h"
#include <stddef.h>
_Static_assert(WM_LIVE_INVERSE_DYNAMICS_EFFORT_ABI_VERSION==209,"ABI");
_Static_assert(offsetof(wm_live_inverse_dynamics_body_effort,required_effort)>offsetof(wm_live_inverse_dynamics_body_effort,joint_id),"layout");
int main(void){wm_live_inverse_dynamics_effort_request q={0};wm_live_inverse_dynamics_effort_certificate c={0};return sizeof(q)&&sizeof(c)?0:1;}
