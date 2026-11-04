#ifndef WORLDMODEL_NINE_AXIS_PROJECTION_H
#define WORLDMODEL_NINE_AXIS_PROJECTION_H
#include "worldmodel_full_lineage_reconstruction.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_NINE_AXIS_PROJECTION_ABI_VERSION UINT32_C(43)
#define WM_MAX_SEMANTIC_GENERATORS UINT32_C(9)
typedef struct wm_nine_axis_projection_request {
 uint32_t struct_size,abi_version,proposal_only,reserved0;
 uint64_t projection_evidence_hash;
 const wm_full_lineage_reconstruction_request* reconstruction_request;
} wm_nine_axis_projection_request;
typedef struct wm_nine_axis_projection_inputs {
 uint32_t struct_size,abi_version;
 const wm_full_lineage_reconstruction_inputs* reconstruction_inputs;
 const wm_full_lineage_reconstruction_certificate* reconstruction_certificate;
} wm_nine_axis_projection_inputs;
typedef struct wm_semantic_joint_residual_set {
 uint32_t struct_size,abi_version,generator_count,expanded_merge_count;
 uint64_t set_id,cell_id,partition_id,sensor_id,contact_id,provenance_hash;
 double center_q_m_s,center_j_m_s2,curvature_center_m_s3,curvature_radius_m_s3;
 uint64_t generator_ids[WM_MAX_SEMANTIC_GENERATORS];
 double generator_q_m_s[WM_MAX_SEMANTIC_GENERATORS];
 double generator_j_m_s2[WM_MAX_SEMANTIC_GENERATORS];
 uint64_t curvature_generator_id;
 uint32_t contact_frame,time_unit,velocity_unit,acceleration_unit,jerk_unit,reserved0;
} wm_semantic_joint_residual_set;
typedef struct wm_semantic_transition_result {
 uint32_t struct_size,abi_version,certified,matched_generator_count;
 uint64_t partition_id,from_set_id,to_set_id,sensor_id,contact_id;
} wm_semantic_transition_result;
typedef struct wm_nine_axis_projection_certificate {
 uint32_t struct_size,abi_version,accepted,projected;
 uint32_t set_count,transition_count,certified_count,zero_loss_prefix_count;
 uint64_t projection_evidence_hash,limiting_set_id;
 wm_semantic_joint_residual_set sets[WM_MAX_TAYLOR_TIME_CELLS];
 wm_semantic_transition_result transitions[WM_MAX_TAYLOR_TIME_CELLS];
 wm_full_lineage_reconstruction_certificate reconstruction;
} wm_nine_axis_projection_certificate;
typedef struct wm_nine_axis_projection_summary {
 uint32_t struct_size,abi_version,status,accepted,projected;
 uint32_t set_count,maximum_generator_count,transition_count,certified_count;
 uint32_t zero_loss_prefix_count,proposal_only,runtime_active,hardware_approved,execution_authorized,reserved0;
 uint64_t projection_evidence_hash,limiting_set_id;
} wm_nine_axis_projection_summary;
WM_KIN_API uint32_t wm_project_nine_axis_semantics(
 const wm_nine_axis_projection_request*,const wm_nine_axis_projection_inputs*,
 wm_nine_axis_projection_certificate*,wm_compliant_contact_input*,uint32_t,
 wm_nine_axis_projection_summary*);
#ifdef __cplusplus
}
#endif
#endif
