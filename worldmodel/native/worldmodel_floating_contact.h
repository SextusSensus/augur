#ifndef WORLDMODEL_FLOATING_CONTACT_H
#define WORLDMODEL_FLOATING_CONTACT_H
#include "worldmodel_kinematics.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_FLOATING_CONTACT_ABI_VERSION UINT32_C(14)
#define WM_MAX_SUPPORT_CONTACTS UINT32_C(16)
typedef enum wm_contact_solver_status {WM_CONTACT_SOLVER_CONVERGED=0,WM_CONTACT_SOLVER_ITERATION_LIMIT=1} wm_contact_solver_status;
typedef struct wm_floating_base_model {
 uint32_t struct_size,abi_version;uint64_t base_id;
 double base_to_world[16],mass_kg,center_of_mass_base_m[3],inertia_com_base_kg_m2[9];
 uint32_t base_frame,world_frame,position_unit,angle_unit;
} wm_floating_base_model;
typedef struct wm_floating_base_request {
 uint32_t struct_size,abi_version,time_unit,force_unit,torque_unit,proposal_only;
 uint64_t candidate_id,model_identity,trajectory_identity,input_evidence_hash;
 double gravity_world_m_s2[3],linear_acceleration_base_origin_world_m_s2[3];
 double angular_velocity_world_rad_s[3],angular_acceleration_world_rad_s2[3];
 double external_wrench_base_origin_world[6],articulated_wrench_base_origin_world[6];
 double balance_tolerance,solver_tolerance;uint32_t maximum_iterations,reserved0;
} wm_floating_base_request;
typedef struct wm_support_contact {
 uint32_t struct_size,abi_version;uint64_t contact_id,body_id;
 double point_from_base_origin_world_m[3],contact_to_world[9];
 double friction_coefficient,maximum_normal_force_n,cop_half_extent_x_m,cop_half_extent_y_m,torsion_coefficient_m;
 uint32_t contact_frame,world_frame,position_unit,force_unit,torque_unit,declared_stable;
} wm_support_contact;
typedef struct wm_contact_wrench_result {
 uint32_t struct_size,abi_version;uint64_t contact_id,body_id;
 double wrench_contact[6],wrench_base_origin_world[6];
 uint32_t cone_feasible,reserved0;
} wm_contact_wrench_result;
typedef struct wm_floating_contact_summary {
 uint32_t struct_size,abi_version,status,solver_status,feasible,contact_count,iterations,proposal_only;
 uint32_t runtime_active,hardware_approved,execution_authorized,reserved0;
 uint64_t candidate_id,model_identity,trajectory_identity,input_evidence_hash,base_id;
 double required_wrench_base_origin_world[6],achieved_wrench_base_origin_world[6];
 double balance_residual,projected_gradient_norm,maximum_cone_violation;
} wm_floating_contact_summary;
WM_KIN_API uint32_t wm_evaluate_floating_contact_feasibility(const wm_floating_base_request*request,const wm_floating_base_model*base,const wm_support_contact*contacts,uint32_t contact_count,wm_contact_wrench_result*results,uint32_t result_capacity,wm_floating_contact_summary*summary);
WM_KIN_API uint32_t wm_validate_prescribed_contact_wrenches(const wm_floating_base_request*request,const wm_floating_base_model*base,const wm_support_contact*contacts,uint32_t contact_count,const wm_contact_wrench_result*prescribed_wrenches,uint32_t wrench_count,wm_floating_contact_summary*summary);
#ifdef __cplusplus
}
#endif
#endif
