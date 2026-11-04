#include "worldmodel_self_collision.h"
#include <stddef.h>
#include <stdio.h>
int main(void){printf("{\"abi\":%u,\"offsets\":[%zu,%zu,%zu],\"sizes\":[%zu,%zu,%zu]}\n",WM_SELF_COLLISION_ABI_VERSION,offsetof(wm_link_pair_exemption,lower_link_id),offsetof(wm_self_collision_result,minimum_signed_separation_m),offsetof(wm_self_collision_summary,proposal_only),sizeof(wm_link_pair_exemption),sizeof(wm_self_collision_result),sizeof(wm_self_collision_summary));return 0;}
