#include "worldmodel_trajectory_cover.h"
#include <stddef.h>
#include <stdio.h>
int main(void){printf("{\"abi\":%u,\"offsets\":[%zu,%zu,%zu,%zu],\"sizes\":[%zu,%zu,%zu,%zu]}\n",WM_TRAJECTORY_COVER_ABI_VERSION,offsetof(wm_joint_trajectory_endpoint,start_value),offsetof(wm_cover_request,candidate_id),offsetof(wm_cover_sphere,center_world_m),offsetof(wm_cover_summary,proposal_only),sizeof(wm_joint_trajectory_endpoint),sizeof(wm_cover_request),sizeof(wm_cover_sphere),sizeof(wm_cover_summary));return 0;}
