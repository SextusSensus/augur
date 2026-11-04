#include "worldmodel_rate_feasibility.h"
#include <stddef.h>
#include <stdio.h>
int main(void){printf("{\"abi\":%u,\"offsets\":[%zu,%zu,%zu,%zu],\"sizes\":[%zu,%zu,%zu,%zu]}\n",WM_RATE_FEASIBILITY_ABI_VERSION,offsetof(wm_rate_request,chosen_duration_s),offsetof(wm_joint_rate_limit,maximum_velocity),offsetof(wm_joint_rate_certificate,chosen_duration_s),offsetof(wm_rate_geometric_certificate,rate_certificate),sizeof(wm_rate_request),sizeof(wm_joint_rate_limit),sizeof(wm_joint_rate_certificate),sizeof(wm_rate_geometric_certificate));return 0;}
