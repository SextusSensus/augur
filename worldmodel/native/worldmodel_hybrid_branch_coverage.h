#ifndef WORLDMODEL_HYBRID_BRANCH_COVERAGE_H
#define WORLDMODEL_HYBRID_BRANCH_COVERAGE_H
#include "worldmodel_hybrid_mode_reset.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_HYBRID_BRANCH_COVERAGE_ABI_VERSION UINT32_C(66)
#define WM_MAX_HYBRID_BRANCHES UINT32_C(8)
#define WM_HYBRID_BRANCH_VALID UINT32_C(1)
#define WM_HYBRID_BRANCH_ABSTAINED UINT32_C(2)
#define WM_HYBRID_GUARDS_DISJOINT UINT32_C(1)
#define WM_HYBRID_GUARDS_OVERLAPPING UINT32_C(2)
#define WM_HYBRID_GUARDS_UNCOVERED UINT32_C(3)
typedef struct wm_hybrid_branch_component {
 const wm_hybrid_mode_reset_request* request;
 const wm_hybrid_mode_reset_inputs* inputs;
 const wm_hybrid_mode_reset_certificate* certificate;
 uint64_t guard_id;
 double guard_lower,guard_upper;
} wm_hybrid_branch_component;
typedef struct wm_hybrid_branch_coverage_request {
 uint32_t struct_size,abi_version,proposal_only,coverage_revision,branch_count,reserved0,reserved1,reserved2;
 uint64_t coverage_evidence_hash,branch_family_id,coverage_provenance_hash,guard_coordinate_id;
 uint64_t clock_domain_id,event_sample_id,event_time,embodiment_id,state_sample_id,source_mode_id;
 double domain_lower,domain_upper;
} wm_hybrid_branch_coverage_request;
typedef struct wm_hybrid_branch_coverage_inputs {
 uint32_t struct_size,abi_version;
 const wm_hybrid_branch_component* components;
 uint32_t component_count,reserved0;
} wm_hybrid_branch_coverage_inputs;
typedef struct wm_hybrid_branch_coverage_certificate {
 uint32_t struct_size,abi_version,accepted,status,valid,abstained,coverage_revision,branch_count,coverage_class,overlap_pair_count;
 uint64_t coverage_evidence_hash,branch_family_id,coverage_provenance_hash,guard_coordinate_id;
 uint64_t clock_domain_id,event_sample_id,event_time,embodiment_id,state_sample_id,source_mode_id,candidate_id,action_space_id;
 double domain_lower,domain_upper,covered_lower,covered_upper;
 uint64_t guard_ids[WM_MAX_HYBRID_BRANCHES],transition_ids[WM_MAX_HYBRID_BRANCHES],target_modes[WM_MAX_HYBRID_BRANCHES];
 double guard_lowers[WM_MAX_HYBRID_BRANCHES],guard_uppers[WM_MAX_HYBRID_BRANCHES];
 wm_hybrid_mode_reset_certificate transitions[WM_MAX_HYBRID_BRANCHES];
} wm_hybrid_branch_coverage_certificate;
typedef struct wm_hybrid_branch_coverage_summary {
 uint32_t struct_size,abi_version,status,accepted,valid,abstained,proposal_only,runtime_active,hardware_approved,execution_authorized;
 uint32_t coverage_revision,branch_count,coverage_class,overlap_pair_count;
 uint64_t coverage_evidence_hash,branch_family_id,guard_coordinate_id,source_mode_id,candidate_id,action_space_id;
 double domain_lower,domain_upper,covered_lower,covered_upper;
} wm_hybrid_branch_coverage_summary;
WM_KIN_API uint32_t wm_validate_hybrid_branch_coverage(const wm_hybrid_branch_coverage_request*,const wm_hybrid_branch_coverage_inputs*,wm_hybrid_branch_coverage_certificate*,wm_hybrid_branch_coverage_summary*);
#ifdef __cplusplus
}
#endif
#endif

