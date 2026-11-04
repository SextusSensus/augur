#ifndef WORLDMODEL_DIMENSIONED_LEAF_OUTCOME_H
#define WORLDMODEL_DIMENSIONED_LEAF_OUTCOME_H
#include "worldmodel_exact_scenario_measure.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_DIMENSIONED_LEAF_OUTCOME_ABI_VERSION UINT32_C(89)
#define WM_SI_BASE_DIMENSIONS UINT32_C(7)
#define WM_LEAF_OUTCOME_QUANTITY_COUNT UINT32_C(6)
#define WM_MAX_LEAF_OUTCOME_ROWS UINT32_C(192)
#define WM_OUTCOME_POSITION_ERROR UINT32_C(1)
#define WM_OUTCOME_VELOCITY_MAGNITUDE UINT32_C(2)
#define WM_OUTCOME_FORCE_EXPOSURE UINT32_C(3)
#define WM_OUTCOME_IMPULSE_EXPOSURE UINT32_C(4)
#define WM_OUTCOME_ENERGY UINT32_C(5)
#define WM_OUTCOME_TERMINAL_LOSS UINT32_C(6)
#define WM_COST_INCREASING UINT32_C(1)
#define WM_COST_DECREASING UINT32_C(2)
#define WM_LEAF_OUTCOME_VALID UINT32_C(1)
#define WM_LEAF_OUTCOME_ABSTAINED UINT32_C(2)
typedef struct wm_dimensioned_outcome_row {
 uint32_t struct_size,abi_version,quantity_kind,cost_direction;
 uint64_t leaf_transition_id,quantity_id,provenance_hash;
 int8_t si_exponents[WM_SI_BASE_DIMENSIONS];uint8_t reserved0;
 double lower,upper,upper_limit;
} wm_dimensioned_outcome_row;
typedef struct wm_dimensioned_leaf_outcome_request {
 uint32_t struct_size,abi_version,proposal_only,outcome_revision;
 uint64_t outcome_evidence_hash,outcome_id,outcome_provenance_hash,expected_measure_identity;
 const wm_exact_scenario_measure_certificate* measure;
} wm_dimensioned_leaf_outcome_request;
typedef struct wm_dimensioned_leaf_outcome_inputs {
 uint32_t struct_size,abi_version;
 const wm_dimensioned_outcome_row* rows;
 uint32_t row_count,reserved0;
} wm_dimensioned_leaf_outcome_inputs;
typedef struct wm_dimensioned_leaf_outcome_certificate {
 uint32_t struct_size,abi_version,accepted,status,valid,abstained,outcome_revision,leaf_count,row_count,quantity_count,violation_possible_count,violation_certain_count;
 uint64_t outcome_evidence_hash,outcome_id,outcome_provenance_hash,measure_id,tree_id,measure_identity;
 uint64_t leaf_transition_ids[WM_MAX_LEAF_OUTCOME_ROWS],quantity_ids[WM_MAX_LEAF_OUTCOME_ROWS],row_provenance_hashes[WM_MAX_LEAF_OUTCOME_ROWS];
 uint32_t quantity_kinds[WM_MAX_LEAF_OUTCOME_ROWS],cost_directions[WM_MAX_LEAF_OUTCOME_ROWS];
 int8_t si_exponents[WM_MAX_LEAF_OUTCOME_ROWS][WM_SI_BASE_DIMENSIONS];uint8_t row_reserved[WM_MAX_LEAF_OUTCOME_ROWS];
 double outcome_lowers[WM_MAX_LEAF_OUTCOME_ROWS],outcome_uppers[WM_MAX_LEAF_OUTCOME_ROWS],upper_limits[WM_MAX_LEAF_OUTCOME_ROWS],cost_lowers[WM_MAX_LEAF_OUTCOME_ROWS],cost_uppers[WM_MAX_LEAF_OUTCOME_ROWS];
 uint32_t violation_possible[WM_MAX_LEAF_OUTCOME_ROWS],violation_certain[WM_MAX_LEAF_OUTCOME_ROWS];
} wm_dimensioned_leaf_outcome_certificate;
typedef struct wm_dimensioned_leaf_outcome_summary {
 uint32_t struct_size,abi_version,status,accepted,valid,abstained,proposal_only,runtime_active,hardware_approved,execution_authorized,leaf_count,row_count,violation_possible_count,violation_certain_count,aggregation_authorized,reserved0;
 uint64_t outcome_id,measure_id,tree_id,measure_identity;
} wm_dimensioned_leaf_outcome_summary;
WM_KIN_API uint32_t wm_validate_dimensioned_leaf_outcomes(const wm_dimensioned_leaf_outcome_request*,const wm_dimensioned_leaf_outcome_inputs*,wm_dimensioned_leaf_outcome_certificate*,wm_dimensioned_leaf_outcome_summary*);
#ifdef __cplusplus
}
#endif
#endif
