#include "worldmodel_inverse_dynamics.h"
#include <stddef.h>
#include <stdio.h>
int main(void){printf("%u %zu %zu %zu %zu %zu\n",WM_INVERSE_DYNAMICS_ABI_VERSION,sizeof(wm_dynamics_config),sizeof(wm_rigid_body),sizeof(wm_joint_dynamics_state),sizeof(wm_joint_effort_result),sizeof(wm_inverse_dynamics_summary));return WM_INVERSE_DYNAMICS_ABI_VERSION==9?0:1;}
