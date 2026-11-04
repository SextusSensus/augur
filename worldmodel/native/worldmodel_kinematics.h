#ifndef WORLDMODEL_KINEMATICS_H
#define WORLDMODEL_KINEMATICS_H
#include <stdint.h>
#if defined(_WIN32) && defined(WM_ACTION_FILTER_BUILD)
#define WM_KIN_API __declspec(dllexport)
#elif defined(_WIN32)
#define WM_KIN_API __declspec(dllimport)
#elif defined(__GNUC__) || defined(__clang__)
#define WM_KIN_API __attribute__((visibility("default")))
#else
#define WM_KIN_API
#endif
#ifdef __cplusplus
extern "C" {
#endif
#define WM_KINEMATICS_ABI_VERSION UINT32_C(3)
#define WM_MAX_KINEMATIC_JOINTS UINT32_C(32)
#define WM_MAX_KINEMATIC_LINKS UINT32_C(32)
typedef enum wm_joint_type {WM_JOINT_FIXED=0,WM_JOINT_REVOLUTE=1,WM_JOINT_PRISMATIC=2} wm_joint_type;
typedef struct wm_kinematics_config {
 uint32_t struct_size,abi_version;double model_to_world[16];
 uint32_t position_unit,angle_unit,world_frame,model_frame,proposal_only,reserved0;
} wm_kinematics_config;
typedef struct wm_kinematic_joint {
 uint32_t struct_size,abi_version;uint64_t joint_id,parent_link_id,child_link_id;
 uint32_t joint_type,coordinate_unit,reserved0,reserved1;
 double space_screw_model[6],lower_limit,upper_limit;
} wm_kinematic_joint;
typedef struct wm_kinematic_link {
 uint32_t struct_size,abi_version;uint64_t link_id,parent_joint_id;
 double home_link_to_model[16];double capsule_start_link_m[3],capsule_end_link_m[3],capsule_radius_m;
} wm_kinematic_link;
typedef struct wm_joint_coordinate {
 uint32_t struct_size,abi_version;uint64_t joint_id;double value;
 uint32_t coordinate_unit,reserved0;
} wm_joint_coordinate;
typedef struct wm_link_kinematics_result {
 uint32_t struct_size,abi_version;uint64_t link_id;double link_to_world[16];
 double capsule_start_world_m[3],capsule_end_world_m[3],capsule_radius_m;
 uint32_t jacobian_columns,reserved0;
 double spatial_jacobian[6*WM_MAX_KINEMATIC_JOINTS];
 double body_jacobian[6*WM_MAX_KINEMATIC_JOINTS];
} wm_link_kinematics_result;
typedef struct wm_kinematics_summary {
 uint32_t struct_size,abi_version,status,joint_count,link_count,proposal_only;
 uint32_t hardware_approved,execution_authorized;
 uint64_t joint_column_ids[WM_MAX_KINEMATIC_JOINTS];
} wm_kinematics_summary;
WM_KIN_API uint32_t wm_evaluate_forward_kinematics(
 const wm_kinematics_config*config,
 const wm_kinematic_joint*joints,uint32_t joint_count,
 const wm_kinematic_link*links,uint32_t link_count,
 const wm_joint_coordinate*coordinates,uint32_t coordinate_count,
 wm_link_kinematics_result*results,uint32_t result_capacity,
 wm_kinematics_summary*summary);
#ifdef __cplusplus
}
#endif
#endif
