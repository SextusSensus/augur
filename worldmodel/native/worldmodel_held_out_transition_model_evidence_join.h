#ifndef WORLDMODEL_HELD_OUT_TRANSITION_MODEL_EVIDENCE_JOIN_H
#define WORLDMODEL_HELD_OUT_TRANSITION_MODEL_EVIDENCE_JOIN_H

#include "worldmodel_candidate_scenario_transition_hypothesis_binding.h"
#include "worldmodel_final_partition_conformal_dynamics_audit.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_HELD_OUT_TRANSITION_MODEL_EVIDENCE_JOIN_ABI_VERSION UINT32_C(152)
#define WM_TRANSITION_MODEL_EVIDENCE_COMPLETE UINT32_C(1)
#define WM_TRANSITION_MODEL_EVIDENCE_QUALIFIED UINT32_C(1)
#define WM_TRANSITION_MODEL_EVIDENCE_ABSTAINED UINT32_C(2)
#define WM_TRANSITION_MODEL_EVIDENCE_ABSTAIN_INCOMPLETE UINT32_C(1)
#define WM_TRANSITION_MODEL_EVIDENCE_ABSTAIN_AUDIT_COUNT UINT32_C(2)
#define WM_TRANSITION_MODEL_EVIDENCE_ABSTAIN_CONTAINMENT UINT32_C(3)
#define WM_TRANSITION_MODEL_EVIDENCE_ABSTAIN_TRANSITIONS_UNAVAILABLE UINT32_C(4)
#define WM_MAX_TRANSITION_MODEL_KEYS UINT32_C(64)
#define WM_MAX_MODEL_AUDITS_PER_KEY UINT32_C(8)

typedef struct wm_transition_model_evidence_key_row {
  uint64_t dynamics_model_id, candidate_id, regime_key_identity;
  uint32_t audit_reference_count, reserved0, reserved1, reserved2;
  uint32_t audit_indices[WM_MAX_MODEL_AUDITS_PER_KEY];
} wm_transition_model_evidence_key_row;

typedef struct wm_transition_model_evidence_correspondence {
  uint32_t struct_size, abi_version, proposal_only, correspondence_revision;
  uint32_t key_count, audit_count, minimum_audit_count, reserved0;
  uint64_t correspondence_evidence_hash, correspondence_id;
  uint64_t correspondence_provenance_hash;
  uint64_t minimum_simultaneous_containment_numerator;
  uint64_t minimum_simultaneous_containment_denominator;
  wm_transition_model_evidence_key_row rows[WM_MAX_TRANSITION_MODEL_KEYS];
} wm_transition_model_evidence_correspondence;

typedef struct wm_transition_model_evidence_key_result {
  uint64_t dynamics_model_id, candidate_id, regime_key_identity;
  uint32_t supporting_hypothesis_count, audit_count;
  uint32_t simultaneous_success_count, audit_count_sufficient;
  uint32_t simultaneous_containment_sufficient, qualified, reserved0, reserved1;
  uint64_t simultaneous_containment_numerator;
  uint64_t simultaneous_containment_denominator;
} wm_transition_model_evidence_key_result;

typedef struct wm_held_out_transition_model_evidence_join_request {
  uint32_t struct_size, abi_version, proposal_only, join_revision;
  uint32_t hypothesis_count, audit_count, reserved0, reserved1;
  uint64_t join_evidence_hash, join_id, join_provenance_hash;
  uint64_t expected_transition_binding_identity, expected_correspondence_identity;
  uint64_t expected_final_audit_identities[WM_MAX_DYNAMICS_AUDIT_SAMPLES];
  const wm_candidate_scenario_transition_hypothesis_binding_certificate* transition_binding;
  const wm_candidate_scenario_transition_hypothesis_binding_summary* transition_binding_summary;
  const wm_candidate_scenario_transition_hypothesis* hypotheses;
  const wm_transition_model_evidence_correspondence* correspondence;
  const wm_final_partition_conformal_dynamics_audit_certificate* final_audits;
  const wm_final_partition_conformal_dynamics_audit_summary* final_audit_summaries;
} wm_held_out_transition_model_evidence_join_request;

typedef struct wm_held_out_transition_model_evidence_join_certificate {
  uint32_t struct_size, abi_version, accepted, status, qualified, abstained;
  uint32_t join_revision, abstention_reason, hypothesis_count, audit_count;
  uint32_t required_key_count, correspondence_key_count, qualified_key_count;
  uint32_t every_hypothesis_supported, every_row_used;
  uint32_t exact_simultaneous_arithmetic;
  uint32_t finite_transition_model_evidence_proven;
  uint32_t exchangeability_proven, repeated_future_coverage_proven;
  uint32_t dynamics_model_truth_proven, loss_correctness_proven;
  uint32_t causal_identification_proven, physical_regime_completeness_proven;
  uint32_t safety_proven, reserved0;
  uint64_t join_evidence_hash, join_id, join_provenance_hash;
  uint64_t transition_binding_identity, transition_binding_id;
  uint64_t correspondence_identity, correspondence_id;
  uint64_t embodiment_id, action_space_id, live_state_identity;
  uint64_t minimum_simultaneous_containment_numerator;
  uint64_t minimum_simultaneous_containment_denominator;
  wm_transition_model_evidence_key_result results[WM_MAX_TRANSITION_MODEL_KEYS];
} wm_held_out_transition_model_evidence_join_certificate;

typedef struct wm_held_out_transition_model_evidence_join_summary {
  uint32_t struct_size, abi_version, status, accepted, qualified, abstained;
  uint32_t proposal_only, abstention_reason, hypothesis_count, audit_count;
  uint32_t required_key_count, qualified_key_count;
  uint32_t finite_transition_model_evidence_proven;
  uint32_t exchangeability_proven, repeated_future_coverage_proven;
  uint32_t dynamics_model_truth_proven, loss_correctness_proven;
  uint32_t causal_identification_proven, physical_regime_completeness_proven;
  uint32_t safety_proven, controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint64_t join_id, transition_binding_id, correspondence_id;
} wm_held_out_transition_model_evidence_join_summary;

WM_KIN_API uint32_t wm_join_held_out_transition_model_evidence(
    const wm_held_out_transition_model_evidence_join_request*,
    wm_held_out_transition_model_evidence_join_certificate*,
    wm_held_out_transition_model_evidence_join_summary*);

#ifdef __cplusplus
}
#endif
#endif
