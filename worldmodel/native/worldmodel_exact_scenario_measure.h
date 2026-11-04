#ifndef WORLDMODEL_EXACT_SCENARIO_MEASURE_H
#define WORLDMODEL_EXACT_SCENARIO_MEASURE_H
#include "worldmodel_canonical_hybrid_scenario_tree.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_EXACT_SCENARIO_MEASURE_ABI_VERSION UINT32_C(88)
#define WM_MAX_SCENARIO_MEASURE_DENOMINATOR UINT64_C(7131)
#define WM_SCENARIO_MEASURE_VALID UINT32_C(1)
#define WM_SCENARIO_MEASURE_ABSTAINED UINT32_C(2)
typedef struct wm_exact_scenario_measure_request {
 uint32_t struct_size,abi_version,proposal_only,measure_revision;
 uint64_t measure_evidence_hash,measure_id,measure_provenance_hash,denominator;
 const wm_hybrid_scenario_tree_certificate* tree;
} wm_exact_scenario_measure_request;
typedef struct wm_exact_scenario_measure_inputs {
 uint32_t struct_size,abi_version;
 const uint64_t* edge_transition_ids;
 const uint64_t* edge_mass_numerators;
 uint32_t edge_count,reserved0;
} wm_exact_scenario_measure_inputs;
typedef struct wm_exact_scenario_measure_certificate {
 uint32_t struct_size,abi_version,accepted,status,valid,abstained,measure_revision,node_count,edge_count,leaf_count,maximum_depth,reserved0;
 uint64_t measure_evidence_hash,measure_id,measure_provenance_hash,denominator,tree_id,tree_provenance_hash,tree_digest;
 uint64_t edge_transition_ids[WM_MAX_HYBRID_TREE_EDGES],edge_mass_numerators[WM_MAX_HYBRID_TREE_EDGES];
 uint64_t leaf_transition_ids[WM_MAX_HYBRID_TREE_EDGES],leaf_mass_numerators[WM_MAX_HYBRID_TREE_EDGES],leaf_mass_denominators[WM_MAX_HYBRID_TREE_EDGES];
 uint32_t leaf_path_lengths[WM_MAX_HYBRID_TREE_EDGES],leaf_reserved[WM_MAX_HYBRID_TREE_EDGES];
} wm_exact_scenario_measure_certificate;
typedef struct wm_exact_scenario_measure_summary {
 uint32_t struct_size,abi_version,status,accepted,valid,abstained,proposal_only,runtime_active,hardware_approved,execution_authorized,node_count,edge_count,leaf_count,maximum_depth;
 uint64_t measure_id,denominator,tree_id,tree_digest;
} wm_exact_scenario_measure_summary;
WM_KIN_API uint32_t wm_validate_exact_scenario_measure(const wm_exact_scenario_measure_request*,const wm_exact_scenario_measure_inputs*,wm_exact_scenario_measure_certificate*,wm_exact_scenario_measure_summary*);
#ifdef __cplusplus
}
#endif
#endif
