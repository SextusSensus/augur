#ifndef WORLDMODEL_HYBRID_SEQUENCE_H
#define WORLDMODEL_HYBRID_SEQUENCE_H
#include "worldmodel_hybrid_mode_reset.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_HYBRID_SEQUENCE_ABI_VERSION UINT32_C(65)
#define WM_MAX_HYBRID_TRANSITIONS UINT32_C(8)
#define WM_HYBRID_SEQUENCE_VALID UINT32_C(1)
#define WM_HYBRID_SEQUENCE_ABSTAINED UINT32_C(2)
#define WM_HYBRID_POLICY_ACYCLIC UINT32_C(1)
#define WM_HYBRID_POLICY_CYCLES_ALLOWED UINT32_C(2)
typedef struct wm_hybrid_sequence_component {const wm_hybrid_mode_reset_request* request;const wm_hybrid_mode_reset_inputs* inputs;const wm_hybrid_mode_reset_certificate* certificate;} wm_hybrid_sequence_component;
typedef struct wm_hybrid_sequence_request {
 uint32_t struct_size,abi_version,proposal_only,sequence_revision,cycle_policy,transition_count,reserved0,reserved1;
 uint64_t sequence_evidence_hash,sequence_id,sequence_provenance_hash,clock_domain_id,embodiment_id,state_sample_id,maximum_horizon;
} wm_hybrid_sequence_request;
typedef struct wm_hybrid_sequence_inputs {uint32_t struct_size,abi_version;const wm_hybrid_sequence_component* components;uint32_t component_count,reserved0;} wm_hybrid_sequence_inputs;
typedef struct wm_hybrid_sequence_certificate {
 uint32_t struct_size,abi_version,accepted,status,valid,abstained,sequence_revision,cycle_policy,transition_count,reserved0;
 uint64_t sequence_evidence_hash,sequence_id,sequence_provenance_hash,clock_domain_id,embodiment_id,state_sample_id,candidate_id,action_space_id,first_event_time,last_event_time,total_horizon;
 uint64_t transition_ids[WM_MAX_HYBRID_TRANSITIONS],source_modes[WM_MAX_HYBRID_TRANSITIONS],target_modes[WM_MAX_HYBRID_TRANSITIONS],event_times[WM_MAX_HYBRID_TRANSITIONS];
 wm_hybrid_mode_reset_certificate transitions[WM_MAX_HYBRID_TRANSITIONS];
} wm_hybrid_sequence_certificate;
typedef struct wm_hybrid_sequence_summary {
 uint32_t struct_size,abi_version,status,accepted,valid,abstained,proposal_only,runtime_active,hardware_approved,execution_authorized,sequence_revision,cycle_policy,transition_count,reserved0;
 uint64_t sequence_evidence_hash,sequence_id,clock_domain_id,embodiment_id,state_sample_id,candidate_id,action_space_id,first_event_time,last_event_time,total_horizon;
} wm_hybrid_sequence_summary;
WM_KIN_API uint32_t wm_validate_hybrid_sequence(const wm_hybrid_sequence_request*,const wm_hybrid_sequence_inputs*,wm_hybrid_sequence_certificate*,wm_hybrid_sequence_summary*);
#ifdef __cplusplus
}
#endif
#endif
