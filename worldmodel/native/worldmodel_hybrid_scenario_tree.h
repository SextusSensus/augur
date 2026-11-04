#ifndef WORLDMODEL_HYBRID_SCENARIO_TREE_H
#define WORLDMODEL_HYBRID_SCENARIO_TREE_H
#include "worldmodel_hybrid_branch_coverage.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_HYBRID_SCENARIO_TREE_ABI_VERSION UINT32_C(67)
#define WM_MAX_HYBRID_TREE_NODES UINT32_C(8)
#define WM_MAX_HYBRID_TREE_EDGES UINT32_C(32)
#define WM_MAX_HYBRID_TREE_DEPTH UINT32_C(4)
#define WM_HYBRID_TREE_VALID UINT32_C(1)
#define WM_HYBRID_TREE_ABSTAINED UINT32_C(2)
typedef struct wm_hybrid_tree_node {
 const wm_hybrid_branch_coverage_request* request;
 const wm_hybrid_branch_coverage_inputs* inputs;
 const wm_hybrid_branch_coverage_certificate* certificate;
 uint64_t node_id,parent_node_id,parent_transition_id;
 uint32_t depth,reserved0;
} wm_hybrid_tree_node;
typedef struct wm_hybrid_scenario_tree_request {
 uint32_t struct_size,abi_version,proposal_only,tree_revision,node_count,leaf_count,maximum_depth,reserved0;
 uint64_t tree_evidence_hash,tree_id,tree_provenance_hash,root_node_id,clock_domain_id,embodiment_id,maximum_horizon;
} wm_hybrid_scenario_tree_request;
typedef struct wm_hybrid_scenario_tree_inputs {
 uint32_t struct_size,abi_version;
 const wm_hybrid_tree_node* nodes;
 uint32_t node_count,reserved0;
 const uint64_t* leaf_transition_ids;
 uint32_t leaf_count,reserved1;
} wm_hybrid_scenario_tree_inputs;
typedef struct wm_hybrid_scenario_tree_certificate {
 uint32_t struct_size,abi_version,accepted,status,valid,abstained,tree_revision,node_count,edge_count,leaf_count,maximum_depth,observed_depth;
 uint64_t tree_evidence_hash,tree_id,tree_provenance_hash,root_node_id,clock_domain_id,embodiment_id,candidate_id,action_space_id,first_event_time,last_event_time,total_horizon;
 uint64_t node_ids[WM_MAX_HYBRID_TREE_NODES],parent_node_ids[WM_MAX_HYBRID_TREE_NODES],parent_transition_ids[WM_MAX_HYBRID_TREE_NODES];
 uint32_t depths[WM_MAX_HYBRID_TREE_NODES];
 uint64_t edge_transition_ids[WM_MAX_HYBRID_TREE_EDGES],leaf_transition_ids[WM_MAX_HYBRID_TREE_EDGES];
 wm_hybrid_branch_coverage_certificate nodes[WM_MAX_HYBRID_TREE_NODES];
} wm_hybrid_scenario_tree_certificate;
typedef struct wm_hybrid_scenario_tree_summary {
 uint32_t struct_size,abi_version,status,accepted,valid,abstained,proposal_only,runtime_active,hardware_approved,execution_authorized,tree_revision,node_count,edge_count,leaf_count,observed_depth,reserved0;
 uint64_t tree_evidence_hash,tree_id,root_node_id,clock_domain_id,embodiment_id,candidate_id,action_space_id,first_event_time,last_event_time,total_horizon;
} wm_hybrid_scenario_tree_summary;
WM_KIN_API uint32_t wm_validate_hybrid_scenario_tree(const wm_hybrid_scenario_tree_request*,const wm_hybrid_scenario_tree_inputs*,wm_hybrid_scenario_tree_certificate*,wm_hybrid_scenario_tree_summary*);
#ifdef __cplusplus
}
#endif
#endif

