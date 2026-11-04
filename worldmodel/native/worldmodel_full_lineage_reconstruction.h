#ifndef WORLDMODEL_FULL_LINEAGE_RECONSTRUCTION_H
#define WORLDMODEL_FULL_LINEAGE_RECONSTRUCTION_H
#include "worldmodel_refined_mesh_replay.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_FULL_LINEAGE_RECONSTRUCTION_ABI_VERSION UINT32_C(42)
typedef struct wm_full_lineage_reconstruction_request {
 uint32_t struct_size,abi_version,proposal_only,reserved0;
 uint64_t reconstruction_evidence_hash;
 const wm_refined_mesh_replay_request* replay_request;
} wm_full_lineage_reconstruction_request;
typedef struct wm_full_lineage_reconstruction_inputs {
 uint32_t struct_size,abi_version;
 const wm_refined_mesh_replay_inputs* replay_inputs;
 const wm_refined_mesh_replay_certificate* replay_certificate;
} wm_full_lineage_reconstruction_inputs;
typedef struct wm_compatible_axis_merge {
 uint32_t struct_size,abi_version,axis,merged;
 uint64_t cell_id,generator_id,previous_role_id;
 double original_radius,added_radius,output_radius;
} wm_compatible_axis_merge;
typedef struct wm_full_lineage_reconstruction_certificate {
 uint32_t struct_size,abi_version,accepted,reconstructed;
 uint32_t cell_count,set_count,merge_count,useful;
 uint64_t reconstruction_evidence_hash,limiting_set_id;
 wm_taylor_time_cell cells[WM_MAX_TAYLOR_TIME_CELLS];
 wm_extended_joint_residual_set sets[WM_MAX_TAYLOR_TIME_CELLS];
 wm_compatible_axis_merge merges[WM_MAX_TAYLOR_TIME_CELLS*2];
 wm_multistep_uncertainty_growth_certificate growth;
 wm_refined_mesh_replay_certificate baseline;
} wm_full_lineage_reconstruction_certificate;
typedef struct wm_full_lineage_reconstruction_summary {
 uint32_t struct_size,abi_version,status,accepted,reconstructed;
 uint32_t cell_count,set_count,merge_count,useful,proposal_only;
 uint32_t runtime_active,hardware_approved,execution_authorized,reserved0;
 uint64_t reconstruction_evidence_hash,limiting_set_id;
 double maximum_observed_inflation,baseline_maximum_observed_inflation;
} wm_full_lineage_reconstruction_summary;
WM_KIN_API uint32_t wm_reconstruct_full_lineage_mesh(
 const wm_full_lineage_reconstruction_request*,
 const wm_full_lineage_reconstruction_inputs*,
 wm_full_lineage_reconstruction_certificate*,wm_compliant_contact_input*,uint32_t,
 wm_full_lineage_reconstruction_summary*);
#ifdef __cplusplus
}
#endif
#endif
