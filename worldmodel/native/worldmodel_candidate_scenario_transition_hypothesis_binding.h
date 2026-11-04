#ifndef WORLDMODEL_CANDIDATE_SCENARIO_TRANSITION_HYPOTHESIS_BINDING_H
#define WORLDMODEL_CANDIDATE_SCENARIO_TRANSITION_HYPOTHESIS_BINDING_H

#include "worldmodel_evidence_bound_minimax_scenario_regime_coverage.h"
#include "worldmodel_physical_state_snapshot_binding.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_CANDIDATE_SCENARIO_TRANSITION_HYPOTHESIS_BINDING_ABI_VERSION UINT32_C(151)
#define WM_TRANSITION_HYPOTHESIS_COMPLETE UINT32_C(1)
#define WM_TRANSITION_SEMANTICS_BOUND UINT32_C(1)
#define WM_TRANSITION_SEMANTICS_ABSTAINED UINT32_C(2)
#define WM_TRANSITION_SEMANTICS_ABSTAIN_INCOMPLETE_CELLS UINT32_C(1)
#define WM_TRANSITION_SEMANTICS_ABSTAIN_SCENARIO_COVERAGE UINT32_C(2)
#define WM_TRANSITION_SEMANTICS_ABSTAIN_CURRENT_STATE UINT32_C(3)
#define WM_TRANSITION_SEMANTICS_ABSTAIN_ACTION_STATE_DIMENSIONS UINT32_C(4)

typedef struct wm_transition_candidate_action_descriptor {
  uint32_t struct_size, abi_version, proposal_only, descriptor_revision;
  uint32_t control_mode, channel_count, reserved0, reserved1;
  uint64_t descriptor_evidence_hash, descriptor_id, descriptor_provenance_hash;
  uint64_t candidate_id, embodiment_id, action_space_id, live_state_identity;
  uint64_t axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  double values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double lower_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
  double upper_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
} wm_transition_candidate_action_descriptor;

typedef struct wm_transition_candidate_action_catalog {
  uint32_t struct_size, abi_version, proposal_only, catalog_revision;
  uint32_t candidate_count, reserved0, reserved1, reserved2;
  uint64_t catalog_evidence_hash, catalog_id, catalog_provenance_hash;
  wm_transition_candidate_action_descriptor entries[WM_MAX_MINIMAX_CANDIDATES];
} wm_transition_candidate_action_catalog;

typedef struct wm_candidate_scenario_transition_hypothesis {
  uint32_t struct_size, abi_version, proposal_only, hypothesis_revision;
  uint32_t predicted_channel_count, reserved0, reserved1, reserved2;
  uint64_t hypothesis_evidence_hash, hypothesis_id, hypothesis_provenance_hash;
  uint64_t candidate_id, scenario_id, regime_key_identity;
  uint64_t initial_state_identity, action_descriptor_identity;
  uint64_t embodiment_id, action_space_id;
  uint64_t dynamics_model_id, dynamics_model_provenance_hash;
  uint64_t horizon_numerator, horizon_denominator;
  wm_physical_state_channel predicted_channels[WM_MAX_PHYSICAL_STATE_CHANNELS];
} wm_candidate_scenario_transition_hypothesis;

typedef struct wm_candidate_scenario_transition_hypothesis_binding_request {
  uint32_t struct_size, abi_version, proposal_only, binding_revision;
  uint32_t hypothesis_count, reserved0, reserved1, reserved2;
  uint64_t binding_evidence_hash, binding_id, binding_provenance_hash;
  uint64_t expected_coverage_identity, expected_current_action_identity;
  uint64_t expected_matrix_identity;
  uint64_t expected_state_identity, expected_catalog_identity;
  const wm_evidence_bound_minimax_scenario_regime_coverage_certificate* coverage;
  const wm_evidence_bound_minimax_scenario_regime_coverage_summary* coverage_summary;
  const wm_current_time_persistence_qualified_action_join_certificate* current_action;
  const wm_current_time_persistence_qualified_action_join_summary* current_action_summary;
  const wm_exact_finite_scenario_loss_matrix* matrix;
  const wm_physical_state_snapshot_binding_certificate* state;
  const wm_physical_state_snapshot_binding_summary* state_summary;
  const wm_transition_candidate_action_catalog* action_catalog;
  const wm_candidate_scenario_transition_hypothesis* hypotheses;
} wm_candidate_scenario_transition_hypothesis_binding_request;

typedef struct wm_candidate_scenario_transition_hypothesis_binding_certificate {
  uint32_t struct_size, abi_version, accepted, status, bound, abstained;
  uint32_t binding_revision, abstention_reason, candidate_count, scenario_count;
  uint32_t required_cell_count, supplied_cell_count, validated_cell_count;
  uint32_t state_channel_count, action_state_dimensions_compatible;
  uint32_t every_cell_bound, finite_transition_semantics_proven;
  uint32_t dynamics_model_truth_proven, rollout_calibration_proven;
  uint32_t loss_correctness_proven, causal_identification_proven;
  uint32_t physical_regime_completeness_proven, safety_proven, reserved0;
  uint64_t binding_evidence_hash, binding_id, binding_provenance_hash;
  uint64_t coverage_identity, coverage_audit_id, current_action_identity, current_action_join_id;
  uint64_t matrix_identity, matrix_id;
  uint64_t state_identity, state_binding_id, action_catalog_identity, action_catalog_id;
  uint64_t live_state_identity, embodiment_id, action_space_id, clock_domain_id;
  uint64_t candidate_ids[WM_MAX_MINIMAX_CANDIDATES];
  uint64_t candidate_action_descriptor_identities[WM_MAX_MINIMAX_CANDIDATES];
  uint64_t scenario_ids[WM_MAX_MINIMAX_SCENARIOS];
  uint64_t scenario_regime_key_identities[WM_MAX_MINIMAX_SCENARIOS];
  uint64_t transition_hypothesis_identities[WM_MAX_MINIMAX_CANDIDATES * WM_MAX_MINIMAX_SCENARIOS];
} wm_candidate_scenario_transition_hypothesis_binding_certificate;

typedef struct wm_candidate_scenario_transition_hypothesis_binding_summary {
  uint32_t struct_size, abi_version, status, accepted, bound, abstained;
  uint32_t proposal_only, abstention_reason, candidate_count, scenario_count;
  uint32_t required_cell_count, supplied_cell_count, validated_cell_count;
  uint32_t state_channel_count, finite_transition_semantics_proven;
  uint32_t dynamics_model_truth_proven, rollout_calibration_proven;
  uint32_t loss_correctness_proven, causal_identification_proven;
  uint32_t physical_regime_completeness_proven, safety_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint64_t binding_id, coverage_audit_id, matrix_id, state_binding_id, action_catalog_id;
} wm_candidate_scenario_transition_hypothesis_binding_summary;

WM_KIN_API uint32_t wm_bind_candidate_scenario_transition_hypotheses(
    const wm_candidate_scenario_transition_hypothesis_binding_request*,
    wm_candidate_scenario_transition_hypothesis_binding_certificate*,
    wm_candidate_scenario_transition_hypothesis_binding_summary*);

#ifdef __cplusplus
}
#endif
#endif
