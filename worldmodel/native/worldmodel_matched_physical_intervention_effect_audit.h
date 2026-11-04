#ifndef WORLDMODEL_MATCHED_PHYSICAL_INTERVENTION_EFFECT_AUDIT_H
#define WORLDMODEL_MATCHED_PHYSICAL_INTERVENTION_EFFECT_AUDIT_H

#include "worldmodel_transition_grounded_minimax_proposal_join.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_MATCHED_PHYSICAL_INTERVENTION_EFFECT_AUDIT_ABI_VERSION UINT32_C(155)
#define WM_MAX_INTERVENTION_STRATA UINT32_C(16)
#define WM_MAX_INTERVENTION_OUTCOME_CHANNELS UINT32_C(16)
#define WM_MAX_INTERVENTION_OBSERVATIONS UINT32_C(128)
#define WM_INTERVENTION_GROUP_ACTION UINT32_C(1)
#define WM_INTERVENTION_GROUP_REFERENCE UINT32_C(2)
#define WM_ASSIGNMENT_RANDOMIZED UINT32_C(1)
#define WM_ASSIGNMENT_EXTERNALLY_CONTROLLED UINT32_C(2)
#define WM_ASSIGNMENT_OBSERVATIONAL UINT32_C(3)
#define WM_EVIDENCE_DOMAIN_REAL UINT32_C(1)
#define WM_EVIDENCE_DOMAIN_SIMULATOR UINT32_C(2)
#define WM_EVIDENCE_DOMAIN_VIRTUAL UINT32_C(3)
#define WM_MATCHED_INTERVENTION_EFFECT_PROVEN UINT32_C(1)
#define WM_MATCHED_INTERVENTION_EFFECT_ABSTAINED UINT32_C(2)
#define WM_MATCHED_INTERVENTION_ABSTAIN_INSUFFICIENT UINT32_C(1)
#define WM_MATCHED_INTERVENTION_ABSTAIN_OBSERVATIONAL UINT32_C(2)
#define WM_MATCHED_INTERVENTION_ABSTAIN_PROPOSAL_UNAVAILABLE UINT32_C(3)

typedef struct wm_intervention_outcome_channel_schema {
  uint64_t entity_id;
  uint32_t entity_kind, quantity_kind, component_index, unit;
  uint32_t fraction_bits, reserved0;
} wm_intervention_outcome_channel_schema;

typedef struct wm_intervention_outcome_schema {
  uint32_t struct_size, abi_version, proposal_only, schema_revision;
  uint32_t channel_count, reserved0, reserved1, reserved2;
  uint64_t schema_evidence_hash, schema_id, schema_provenance_hash;
  wm_intervention_outcome_channel_schema channels[WM_MAX_INTERVENTION_OUTCOME_CHANNELS];
} wm_intervention_outcome_schema;

typedef struct wm_intervention_stratum_declaration {
  uint64_t stratum_id, matching_schema_id, balance_evidence_id;
  uint32_t assignment_mechanism, matching_variables_pre_treatment;
  uint32_t minimum_action_count, minimum_reference_count;
  uint32_t reserved0, reserved1;
} wm_intervention_stratum_declaration;

typedef struct wm_intervention_design {
  uint32_t struct_size, abi_version, proposal_only, design_revision;
  uint32_t stratum_count, reserved0, reserved1, reserved2;
  uint64_t design_evidence_hash, design_id, design_provenance_hash;
  uint64_t horizon_numerator, horizon_denominator;
  wm_intervention_stratum_declaration strata[WM_MAX_INTERVENTION_STRATA];
} wm_intervention_design;

typedef struct wm_physical_intervention_observation {
  uint32_t struct_size, abi_version, proposal_only, observation_revision;
  uint32_t assignment_group, assignment_mechanism, evidence_domain, outcome_count;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t observation_evidence_hash, observation_id, observation_provenance_hash;
  uint64_t episode_id, source_id, evaluation_partition_id;
  uint64_t fitting_partition_id, calibration_partition_id;
  uint64_t initial_state_identity, action_descriptor_identity, stratum_id;
  uint64_t embodiment_id, action_space_id;
  uint64_t horizon_numerator, horizon_denominator;
  int64_t outcome_fixed[WM_MAX_INTERVENTION_OUTCOME_CHANNELS];
} wm_physical_intervention_observation;

typedef struct wm_matched_physical_intervention_effect_audit_request {
  uint32_t struct_size, abi_version, proposal_only, audit_revision;
  uint32_t observation_count, reserved0, reserved1, reserved2;
  uint64_t audit_evidence_hash, audit_id, audit_provenance_hash;
  uint64_t expected_proposal_identity, expected_action_descriptor_identity;
  uint64_t expected_reference_descriptor_identity, expected_schema_identity;
  uint64_t expected_design_identity;
  const wm_transition_grounded_minimax_proposal_join_certificate* proposal;
  const wm_transition_grounded_minimax_proposal_join_summary* proposal_summary;
  const wm_transition_candidate_action_descriptor* action_descriptor;
  const wm_transition_candidate_action_descriptor* reference_descriptor;
  const wm_intervention_outcome_schema* outcome_schema;
  const wm_intervention_design* design;
  const wm_physical_intervention_observation* observations;
} wm_matched_physical_intervention_effect_audit_request;

typedef struct wm_intervention_effect_result {
  uint64_t stratum_id, entity_id;
  uint32_t entity_kind, quantity_kind, component_index, unit, fraction_bits;
  uint32_t assignment_mechanism, evidence_domain;
  uint32_t action_count, reference_count;
  int64_t action_sum_fixed, reference_sum_fixed;
  int64_t effect_numerator;
  uint64_t effect_denominator;
  int32_t effect_sign;
  uint32_t count_sufficient, assignment_qualified, reserved0;
} wm_intervention_effect_result;

typedef struct wm_matched_physical_intervention_effect_audit_certificate {
  uint32_t struct_size, abi_version, accepted, status, proven, abstained;
  uint32_t audit_revision, abstention_reason, observation_count;
  uint32_t stratum_count, channel_count, result_count;
  uint32_t unique_lineage_verified, partition_nonreuse_verified;
  uint32_t pre_treatment_matching_verified, exact_checked_arithmetic;
  uint32_t every_count_sufficient, every_assignment_qualified;
  uint32_t real_observation_count, simulator_observation_count, virtual_observation_count;
  uint32_t finite_matched_intervention_effect_proven;
  uint32_t real_world_effect_proven, simulator_effect_proven, virtual_effect_proven;
  uint32_t population_transport_proven, no_unmeasured_confounding_proven;
  uint32_t dynamics_model_truth_proven, objective_validity_proven, safety_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized, reserved0;
  uint64_t audit_evidence_hash, audit_id, audit_provenance_hash;
  uint64_t proposal_identity, proposal_id;
  uint64_t action_descriptor_identity, action_descriptor_id;
  uint64_t reference_descriptor_identity, reference_descriptor_id;
  uint64_t schema_identity, schema_id, design_identity, design_id;
  uint64_t embodiment_id, action_space_id, horizon_numerator, horizon_denominator;
  uint64_t observation_identities[WM_MAX_INTERVENTION_OBSERVATIONS];
  wm_intervention_effect_result results[
      WM_MAX_INTERVENTION_STRATA * WM_MAX_INTERVENTION_OUTCOME_CHANNELS];
} wm_matched_physical_intervention_effect_audit_certificate;

typedef struct wm_matched_physical_intervention_effect_audit_summary {
  uint32_t struct_size, abi_version, status, accepted, proven, abstained;
  uint32_t proposal_only, abstention_reason, observation_count;
  uint32_t stratum_count, channel_count, result_count;
  uint32_t unique_lineage_verified, partition_nonreuse_verified;
  uint32_t pre_treatment_matching_verified, exact_checked_arithmetic;
  uint32_t every_count_sufficient, every_assignment_qualified;
  uint32_t real_observation_count, simulator_observation_count, virtual_observation_count;
  uint32_t finite_matched_intervention_effect_proven;
  uint32_t real_world_effect_proven, simulator_effect_proven, virtual_effect_proven;
  uint32_t population_transport_proven, no_unmeasured_confounding_proven;
  uint32_t dynamics_model_truth_proven, objective_validity_proven, safety_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint64_t audit_id, proposal_id, action_descriptor_id, reference_descriptor_id;
  uint64_t schema_id, design_id;
} wm_matched_physical_intervention_effect_audit_summary;

WM_KIN_API uint32_t wm_audit_matched_physical_intervention_effect(
    const wm_matched_physical_intervention_effect_audit_request*,
    wm_matched_physical_intervention_effect_audit_certificate*,
    wm_matched_physical_intervention_effect_audit_summary*);

#ifdef __cplusplus
}
#endif
#endif
