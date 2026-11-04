#include "worldmodel_action_filter.h"
#include <stddef.h>
#include <stdio.h>
int main(void){
 printf("{\"articulated_abi\":%u,\"offsets\":[%zu,%zu,%zu,%zu],\"sizes\":[%zu,%zu,%zu,%zu],\"v1_abi\":%u}\n",WM_ARTICULATED_ABI_VERSION,offsetof(wm_articulated_action,first_body_index),offsetof(wm_swept_body_segment,radius_m),offsetof(wm_articulated_filter_result,minimum_quadratic_margin),offsetof(wm_articulated_filter_summary,evaluated_pairs),sizeof(wm_articulated_action),sizeof(wm_swept_body_segment),sizeof(wm_articulated_filter_result),sizeof(wm_articulated_filter_summary),wm_action_filter_abi_version());
 return WM_ABI_VERSION==1&&WM_ARTICULATED_ABI_VERSION==2?0:1;
}
