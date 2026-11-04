#ifndef WORLDMODEL_REFINED_MESH_REPLAY_H
#define WORLDMODEL_REFINED_MESH_REPLAY_H
#include "worldmodel_adaptive_partition_refinement.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_REFINED_MESH_REPLAY_ABI_VERSION UINT32_C(38)
typedef struct wm_refined_mesh_replay_request {
 uint32_t struct_size,abi_version,proposal_only,reserved0;
 uint64_t replay_evidence_hash;
 const wm_adaptive_partition_refinement_request* refinement_request;
} wm_refined_mesh_replay_request;
typedef struct wm_refined_mesh_replay_inputs {
 uint32_t struct_size,abi_version;
 const wm_adaptive_partition_refinement_inputs* refinement_inputs;
 const wm_adaptive_partition_refinement_certificate* refinement_certificate;
} wm_refined_mesh_replay_inputs;
typedef struct wm_refined_mesh_replay_certificate {
 uint32_t struct_size,abi_version,accepted,constructed;
 uint32_t candidate_cell_count,candidate_set_count,useful,reserved0;
 uint64_t replay_evidence_hash,parent_cell_id,left_cell_id,right_cell_id;
 wm_taylor_time_cell candidate_cells[WM_MAX_TAYLOR_TIME_CELLS];
 wm_extended_joint_residual_set candidate_sets[WM_MAX_TAYLOR_TIME_CELLS];
 wm_multistep_uncertainty_growth_certificate growth;
 wm_adaptive_partition_refinement_certificate refinement;
} wm_refined_mesh_replay_certificate;
typedef struct wm_refined_mesh_replay_summary {
 uint32_t struct_size,abi_version,status,accepted,constructed,useful,proposal_only,runtime_active,hardware_approved,execution_authorized;
 uint64_t replay_evidence_hash,limiting_cell_id;
} wm_refined_mesh_replay_summary;
WM_KIN_API uint32_t wm_replay_refined_mesh(const wm_refined_mesh_replay_request*,const wm_refined_mesh_replay_inputs*,wm_refined_mesh_replay_certificate*,wm_compliant_contact_input*,uint32_t,wm_refined_mesh_replay_summary*);
#ifdef __cplusplus
}
#endif
#endif
