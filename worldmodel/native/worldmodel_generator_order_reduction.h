#ifndef WORLDMODEL_GENERATOR_ORDER_REDUCTION_H
#define WORLDMODEL_GENERATOR_ORDER_REDUCTION_H
#include "worldmodel_joint_residual_set.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_GENERATOR_ORDER_REDUCTION_ABI_VERSION UINT32_C(34)
#define WM_MAX_EXTENDED_JOINT_GENERATORS UINT32_C(8)
typedef struct wm_extended_joint_residual_set {
 uint32_t struct_size,abi_version,generator_count,reserved0;
 uint64_t set_id,cell_id,partition_id,sensor_id,contact_id,provenance_hash;
 double center_q_m_s,center_j_m_s2,curvature_center_m_s3,curvature_radius_m_s3;
 uint64_t generator_ids[WM_MAX_EXTENDED_JOINT_GENERATORS];
 double generator_q_m_s[WM_MAX_EXTENDED_JOINT_GENERATORS],generator_j_m_s2[WM_MAX_EXTENDED_JOINT_GENERATORS];
 uint64_t curvature_generator_id,remainder_q_generator_id,remainder_j_generator_id;
 uint32_t contact_frame,time_unit,velocity_unit,acceleration_unit,jerk_unit,reserved1;
} wm_extended_joint_residual_set;
typedef struct wm_generator_order_reduction_request {
 uint32_t struct_size,abi_version,proposal_only,reserved0;
 uint64_t reduction_evidence_hash;
 double q_scale_m_s,j_scale_m_s2;
 const wm_partition_consistency_request* consistency_request;
} wm_generator_order_reduction_request;
typedef struct wm_generator_order_reduction_inputs {
 uint32_t struct_size,abi_version;
 const wm_partition_consistency_inputs* consistency_inputs;
 const wm_partition_consistency_certificate* consistency_certificate;
 const wm_extended_joint_residual_set* sets;
 uint32_t set_count,reserved0;
} wm_generator_order_reduction_inputs;
typedef struct wm_generator_reduction_result {
 uint32_t struct_size,abi_version,reduced,input_generator_count;
 uint32_t output_generator_count,preserved_count,discarded_count,reserved0;
 uint64_t source_set_id;
 double discarded_q_radius_m_s,discarded_j_radius_m_s2;
 wm_joint_residual_cell_set output;
} wm_generator_reduction_result;
typedef struct wm_generator_order_reduction_certificate {
 uint32_t struct_size,abi_version,accepted,set_count;
 uint64_t reduction_evidence_hash;
 wm_generator_reduction_result sets[WM_MAX_TAYLOR_TIME_CELLS];
 wm_partition_consistency_certificate consistency;
} wm_generator_order_reduction_certificate;
typedef struct wm_generator_order_reduction_summary {
 uint32_t struct_size,abi_version,status,accepted,set_count,reduced_count,proposal_only,runtime_active,hardware_approved,execution_authorized;
 uint64_t reduction_evidence_hash,limiting_set_id;
} wm_generator_order_reduction_summary;
WM_KIN_API uint32_t wm_reduce_joint_residual_generators(const wm_generator_order_reduction_request*,const wm_generator_order_reduction_inputs*,wm_generator_order_reduction_certificate*,wm_compliant_contact_input*,uint32_t,wm_generator_order_reduction_summary*);
#ifdef __cplusplus
}
#endif
#endif
