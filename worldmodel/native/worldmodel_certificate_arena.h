#ifndef WORLDMODEL_CERTIFICATE_ARENA_H
#define WORLDMODEL_CERTIFICATE_ARENA_H
#include <stddef.h>
#include "worldmodel_hybrid_scenario_tree.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_CERTIFICATE_ARENA_ABI_VERSION UINT32_C(68)
#define WM_ARENA_KIND_HYBRID_BRANCH_FAMILY UINT32_C(1)
#define WM_ARENA_TREE_VALID UINT32_C(1)
#define WM_ARENA_TREE_ABSTAINED UINT32_C(2)
typedef struct wm_certificate_arena_entry {
 uint32_t struct_size,abi_version,kind,object_abi;
 uint64_t content_id;
 const wm_hybrid_branch_coverage_request* request;
 const wm_hybrid_branch_coverage_inputs* inputs;
 const wm_hybrid_branch_coverage_certificate* certificate;
} wm_certificate_arena_entry;
typedef struct wm_arena_tree_node_ref {uint64_t node_id,parent_node_id,parent_transition_id,content_id;uint32_t depth,kind,object_abi,reserved0;} wm_arena_tree_node_ref;
typedef struct wm_certificate_arena_request {
 uint32_t struct_size,abi_version,proposal_only,arena_revision,entry_count,node_count,leaf_count,maximum_depth;
 uint64_t arena_evidence_hash,arena_id,arena_provenance_hash,tree_id,root_node_id,clock_domain_id,embodiment_id,maximum_horizon;
} wm_certificate_arena_request;
typedef struct wm_certificate_arena_inputs {
 uint32_t struct_size,abi_version;
 const wm_certificate_arena_entry* entries;uint32_t entry_count,reserved0;
 const wm_arena_tree_node_ref* nodes;uint32_t node_count,reserved1;
 const uint64_t* leaf_transition_ids;uint32_t leaf_count,reserved2;
} wm_certificate_arena_inputs;
typedef struct wm_certificate_arena_certificate {
 uint32_t struct_size,abi_version,accepted,status,valid,abstained,arena_revision,entry_count,node_count,edge_count,leaf_count,observed_depth;
 uint64_t arena_evidence_hash,arena_id,arena_provenance_hash,tree_id,root_node_id,clock_domain_id,embodiment_id,candidate_id,action_space_id,first_event_time,last_event_time,total_horizon;
 uint64_t content_ids[WM_MAX_HYBRID_TREE_NODES],node_ids[WM_MAX_HYBRID_TREE_NODES],parent_node_ids[WM_MAX_HYBRID_TREE_NODES],parent_transition_ids[WM_MAX_HYBRID_TREE_NODES];
 uint32_t depths[WM_MAX_HYBRID_TREE_NODES];
 uint64_t edge_transition_ids[WM_MAX_HYBRID_TREE_EDGES],leaf_transition_ids[WM_MAX_HYBRID_TREE_EDGES];
} wm_certificate_arena_certificate;
typedef struct wm_certificate_arena_summary {
 uint32_t struct_size,abi_version,status,accepted,valid,abstained,proposal_only,runtime_active,hardware_approved,execution_authorized,arena_revision,entry_count,node_count,edge_count,leaf_count,observed_depth;
 uint64_t arena_evidence_hash,arena_id,tree_id,root_node_id,candidate_id,action_space_id,total_horizon,compact_certificate_bytes,arena_reference_bytes,external_replay_bytes;
} wm_certificate_arena_summary;
WM_KIN_API uint64_t wm_certificate_content_id(const void*,size_t);
WM_KIN_API uint32_t wm_validate_certificate_arena(const wm_certificate_arena_request*,const wm_certificate_arena_inputs*,wm_certificate_arena_certificate*,wm_certificate_arena_summary*);
#ifdef __cplusplus
}
#endif
#endif
