#ifndef WORLDMODEL_MEMORY_CONDITIONED_TRANSITION_H
#define WORLDMODEL_MEMORY_CONDITIONED_TRANSITION_H

#include "worldmodel_persistent_world_memory.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_MEMORY_CONDITIONED_TRANSITION_ABI_VERSION UINT32_C(228)

#define WM_MEMORY_CONDITIONED_TRANSITION_COMPLETE UINT32_C(1)
#define WM_MEMORY_CONDITIONED_TRANSITION_ABSTAINED UINT32_C(2)
#define WM_MEMORY_CONDITIONED_TRANSITION_ABSTAIN_INPUT UINT32_C(1)
#define WM_MEMORY_CONDITIONED_TRANSITION_ABSTAIN_LINEAGE UINT32_C(2)
#define WM_MEMORY_CONDITIONED_TRANSITION_ABSTAIN_PROVIDER UINT32_C(3)

typedef struct wm_memory_conditioned_transition_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t reference_model_kind, requested_alternative_capacity;
  uint32_t causal_intervention, reserved0;
  uint64_t evidence_hash, cycle_id, provenance_hash, sealing_identity;
  uint64_t expected_memory_certificate_identity, expected_action_identity;
  uint64_t expected_timing_identity, expected_provider_result_identity;
  uint64_t intervention_actor_entity_id, intervention_target_entity_id;
  uint64_t provider_id;
  const wm_persistent_world_memory_certificate *memory_certificate;
  const wm_observed_transition_action *action;
  const wm_exact_transition_timing *timing;
  const wm_unified_world_transition_provider_result *provider_result;
} wm_memory_conditioned_transition_request;

typedef struct wm_memory_conditioned_transition_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t complete, abstained, abstention_reason, revision;
  uint32_t memory_lineage_valid, memory_world_identity_valid;
  uint32_t memory_is_observation_anchor, prediction_hypotheses_only;
  uint32_t prediction_committed_to_memory;
  uint32_t observation_required_for_memory_update;
  uint32_t alternative_count, probability_envelope_valid;
  uint32_t canonical_order, memory_input_immutable;
  uint32_t perception_performed, association_inferred;
  uint32_t environment_complete, prediction_accuracy_proven;
  uint32_t calibrated_probability_proven, alternative_selected;
  uint32_t planning_performed, policy_authorized;
  uint32_t controller_authorized, collision_free, safety_authorized;
  uint32_t hardware_approved, deployment_authorized, runtime_active;
  uint32_t execution_authorized, image_processing_used;
  uint32_t video_processing_used, world_generation_used, reserved0;
  uint64_t evidence_hash, cycle_id, provenance_hash;
  uint64_t memory_certificate_identity, memory_world_identity;
  uint64_t memory_world_id, action_identity, action_id;
  uint64_t timing_identity, timing_id, provider_result_identity;
  uint64_t transition_content_identity, input_content_identity;
  wm_unified_physical_world_transition_certificate transition;
} wm_memory_conditioned_transition_certificate;

typedef struct wm_memory_conditioned_transition_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t complete, abstained, abstention_reason, proposal_only;
  uint32_t alternative_count, prediction_hypotheses_only;
  uint32_t prediction_committed_to_memory, execution_authorized;
  uint64_t cycle_id, memory_world_id, action_id, timing_id;
  uint64_t transition_content_identity;
} wm_memory_conditioned_transition_summary;

WM_KIN_API uint32_t wm_predict_from_persistent_world_memory(
    const wm_memory_conditioned_transition_request *,
    wm_memory_conditioned_transition_certificate *,
    wm_memory_conditioned_transition_summary *);

#ifdef __cplusplus
}
#endif
#endif

