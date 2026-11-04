#include "worldmodel_trajectory_filter.h"
#include <stddef.h>
#include <stdio.h>
int main(void){printf("{\"abi\":%u,\"offsets\":[%zu,%zu],\"sizes\":[%zu,%zu]}\n",WM_TRAJECTORY_FILTER_ABI_VERSION,offsetof(wm_trajectory_filter_result,minimum_quadratic_margin),offsetof(wm_trajectory_filter_summary,proposal_only),sizeof(wm_trajectory_filter_result),sizeof(wm_trajectory_filter_summary));return 0;}
