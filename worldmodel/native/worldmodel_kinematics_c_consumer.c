#include "worldmodel_kinematics.h"
#include <stddef.h>
#include <stdio.h>
int main(void){
 printf("{\"abi\":%u,\"offsets\":[%zu,%zu,%zu,%zu,%zu,%zu],\"sizes\":[%zu,%zu,%zu,%zu,%zu,%zu]}\n",WM_KINEMATICS_ABI_VERSION,offsetof(wm_kinematics_config,model_to_world),offsetof(wm_kinematic_joint,space_screw_model),offsetof(wm_kinematic_link,home_link_to_model),offsetof(wm_joint_coordinate,value),offsetof(wm_link_kinematics_result,spatial_jacobian),offsetof(wm_kinematics_summary,joint_column_ids),sizeof(wm_kinematics_config),sizeof(wm_kinematic_joint),sizeof(wm_kinematic_link),sizeof(wm_joint_coordinate),sizeof(wm_link_kinematics_result),sizeof(wm_kinematics_summary));
 return WM_KINEMATICS_ABI_VERSION==3?0:1;
}
