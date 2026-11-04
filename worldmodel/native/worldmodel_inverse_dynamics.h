#ifndef WORLDMODEL_INVERSE_DYNAMICS_H
#define WORLDMODEL_INVERSE_DYNAMICS_H
#include "worldmodel_kinematics.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_INVERSE_DYNAMICS_ABI_VERSION UINT32_C(9)
#define WM_MAX_DYNAMICS_BODIES UINT32_C(32)
typedef struct wm_dynamics_config {
 uint32_t struct_size,abi_version,position_unit,angle_unit;
 uint32_t time_unit,force_unit,torque_unit,world_frame;
 double gravity_world[3],base_spatial_acceleration_world[6];
 uint32_t proposal_only,reserved0;
} wm_dynamics_config;
typedef struct wm_rigid_body {
 uint32_t struct_size,abi_version;uint64_t body_id,parent_body_id,joint_id;
 uint32_t joint_type,coordinate_unit,body_frame,reserved0;
 double body_to_parent_home[16];double joint_axis_body[6];
 double mass_kg,center_of_mass_body_m[3],inertia_com_body_kg_m2[9];
} wm_rigid_body;
typedef struct wm_joint_dynamics_state {
 uint32_t struct_size,abi_version;uint64_t joint_id;
 double position,velocity,acceleration;
 uint32_t coordinate_unit,time_unit;
} wm_joint_dynamics_state;
typedef struct wm_body_external_wrench {
 uint32_t struct_size,abi_version;uint64_t body_id;
 double wrench_body[6];
 uint32_t body_frame,force_unit,torque_unit,reserved0;
} wm_body_external_wrench;
typedef struct wm_joint_effort_result {
 uint32_t struct_size,abi_version;uint64_t body_id,joint_id;
 uint32_t joint_type,effort_unit;double required_effort;
 double transmitted_wrench_body[6];
} wm_joint_effort_result;
typedef struct wm_inverse_dynamics_summary {
 uint32_t struct_size,abi_version,status,body_count,active_joint_count,proposal_only;
 uint32_t runtime_active,hardware_approved,execution_authorized,reserved0;
 uint64_t limiting_body_id,limiting_joint_id;double maximum_absolute_effort;
} wm_inverse_dynamics_summary;
WM_KIN_API uint32_t wm_evaluate_inverse_dynamics(
 const wm_dynamics_config*config,const wm_rigid_body*bodies,uint32_t body_count,
 const wm_joint_dynamics_state*states,uint32_t state_count,
 const wm_body_external_wrench*external_wrenches,uint32_t external_wrench_count,
 wm_joint_effort_result*results,uint32_t result_capacity,
 wm_inverse_dynamics_summary*summary);
#ifdef __cplusplus
}
#endif
#endif
