#ifndef WORLDMODEL_UNIFIED_PHYSICAL_WORLD_TRANSITION_H
#define WORLDMODEL_UNIFIED_PHYSICAL_WORLD_TRANSITION_H

#include "worldmodel_physical_transition_sample.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_UNIFIED_PHYSICAL_WORLD_TRANSITION_ABI_VERSION UINT32_C(226)
#define WM_UNIFIED_WORLD_MAX_ENTITIES UINT32_C(32)
#define WM_UNIFIED_WORLD_MAX_RELATIONS UINT32_C(64)
#define WM_UNIFIED_WORLD_MAX_ALTERNATIVES UINT32_C(4)
#define WM_UNIFIED_WORLD_MAX_EFFECTS UINT32_C(64)

#define WM_UNIFIED_ENTITY_ROBOT UINT32_C(1)
#define WM_UNIFIED_ENTITY_RIGID_OBJECT UINT32_C(2)
#define WM_UNIFIED_ENTITY_ARTICULATED_OBJECT UINT32_C(3)
#define WM_UNIFIED_ENTITY_SURFACE UINT32_C(4)
#define WM_UNIFIED_ENTITY_TOOL UINT32_C(5)
#define WM_UNIFIED_ENTITY_AGENT UINT32_C(6)
#define WM_UNIFIED_ENTITY_VIRTUAL UINT32_C(7)

#define WM_UNIFIED_ENTITY_ACTIVE UINT32_C(1)
#define WM_UNIFIED_ENTITY_OCCLUDED UINT32_C(2)
#define WM_UNIFIED_ENTITY_HYPOTHESIZED UINT32_C(3)

#define WM_UNIFIED_GEOMETRY_UNKNOWN UINT32_C(1)
#define WM_UNIFIED_GEOMETRY_POINT UINT32_C(2)
#define WM_UNIFIED_GEOMETRY_SPHERE UINT32_C(3)
#define WM_UNIFIED_GEOMETRY_BOX UINT32_C(4)
#define WM_UNIFIED_GEOMETRY_CAPSULE UINT32_C(5)
#define WM_UNIFIED_GEOMETRY_PLANE UINT32_C(6)
#define WM_UNIFIED_GEOMETRY_ARTICULATED UINT32_C(7)

#define WM_UNIFIED_RELATION_SUPPORT UINT32_C(1)
#define WM_UNIFIED_RELATION_CONTACT UINT32_C(2)
#define WM_UNIFIED_RELATION_CONTAINMENT UINT32_C(3)
#define WM_UNIFIED_RELATION_ATTACHMENT UINT32_C(4)
#define WM_UNIFIED_RELATION_ARTICULATION UINT32_C(5)
#define WM_UNIFIED_RELATION_PROXIMITY UINT32_C(6)
#define WM_UNIFIED_RELATION_OWNERSHIP UINT32_C(7)

#define WM_UNIFIED_RELATION_ACTIVE UINT32_C(1)
#define WM_UNIFIED_RELATION_INACTIVE UINT32_C(2)
#define WM_UNIFIED_RELATION_HYPOTHESIZED UINT32_C(3)

#define WM_UNIFIED_REFERENCE_CONSTANT_VELOCITY UINT32_C(1)
#define WM_UNIFIED_REFERENCE_SUPPORT_PERSISTENCE UINT32_C(2)
#define WM_UNIFIED_REFERENCE_KINEMATIC_PUSH UINT32_C(3)
#define WM_UNIFIED_REFERENCE_EXTERNAL_RESULT UINT32_C(4)

#define WM_UNIFIED_PROVIDER_ANALYTIC UINT32_C(1)
#define WM_UNIFIED_PROVIDER_LEARNED UINT32_C(2)
#define WM_UNIFIED_PROVIDER_HYBRID UINT32_C(3)

#define WM_UNIFIED_EFFECT_PERSISTED UINT32_C(1)
#define WM_UNIFIED_EFFECT_MOVED UINT32_C(2)
#define WM_UNIFIED_EFFECT_RELATION_CREATED UINT32_C(3)
#define WM_UNIFIED_EFFECT_RELATION_REMOVED UINT32_C(4)
#define WM_UNIFIED_EFFECT_CONTACT_CHANGED UINT32_C(5)
#define WM_UNIFIED_EFFECT_ENTITY_CREATED UINT32_C(6)
#define WM_UNIFIED_EFFECT_ENTITY_DELETED UINT32_C(7)
#define WM_UNIFIED_EFFECT_OCCLUDED UINT32_C(8)
#define WM_UNIFIED_EFFECT_UNRESOLVED UINT32_C(9)

#define WM_UNIFIED_TRANSITION_COMPLETE UINT32_C(1)
#define WM_UNIFIED_TRANSITION_ABSTAINED UINT32_C(2)
#define WM_UNIFIED_TRANSITION_ABSTAIN_INPUT UINT32_C(1)
#define WM_UNIFIED_TRANSITION_ABSTAIN_PROVIDER UINT32_C(2)
#define WM_UNIFIED_TRANSITION_ABSTAIN_CAPACITY UINT32_C(3)
#define WM_UNIFIED_TRANSITION_ABSTAIN_UNRESOLVED UINT32_C(4)

typedef struct wm_unified_interval {
  double lower, nominal, upper;
} wm_unified_interval;

typedef struct wm_unified_world_entity {
  uint32_t struct_size, abi_version, entity_index, entity_kind;
  uint32_t lifecycle, geometry_kind, observed, persisted;
  uint32_t physical_properties_known, reserved0, reserved1, reserved2;
  uint64_t entity_id, parent_entity_id, canonical_frame_id, geometry_schema_id;
  uint64_t observation_source_id, last_observed_tick, provenance_hash;
  wm_unified_interval position_m[3];
  wm_unified_interval orientation_xyzw[4];
  wm_unified_interval linear_velocity_m_s[3];
  wm_unified_interval angular_velocity_rad_s[3];
  wm_unified_interval extent_m[3];
  wm_unified_interval mass_kg, friction_coefficient, restitution_coefficient;
} wm_unified_world_entity;

typedef struct wm_unified_world_relation {
  uint32_t struct_size, abi_version, relation_index, relation_kind;
  uint32_t relation_state, observed, persisted, reserved0;
  uint64_t relation_id, subject_entity_id, object_entity_id;
  uint64_t relation_frame_id, observation_source_id, last_observed_tick;
  uint64_t provenance_hash;
  wm_unified_interval probability;
  wm_unified_interval signed_gap_m;
  wm_unified_interval normal_force_n;
} wm_unified_world_relation;

typedef struct wm_unified_physical_world_state {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t entity_count, relation_count, canonical_order, reserved0;
  uint64_t evidence_hash, world_state_id, provenance_hash, sealing_identity;
  uint64_t live_state_identity, model_id, embodiment_id, action_space_id;
  uint64_t canonical_frame_id, clock_domain_id, observation_tick;
  uint64_t physical_snapshot_identity;
  wm_physical_state_snapshot physical_snapshot;
  wm_unified_world_entity entities[WM_UNIFIED_WORLD_MAX_ENTITIES];
  wm_unified_world_relation relations[WM_UNIFIED_WORLD_MAX_RELATIONS];
} wm_unified_physical_world_state;

typedef struct wm_unified_causal_effect {
  uint32_t struct_size, abi_version, effect_index, effect_kind;
  uint32_t component_index, unit, resolved, reserved0;
  uint64_t effect_id, subject_entity_id, object_entity_id, relation_id;
  uint64_t action_id, parent_effect_id, provenance_hash;
  wm_unified_interval before_value, after_value, delta;
} wm_unified_causal_effect;

typedef struct wm_unified_world_transition_alternative {
  uint32_t struct_size, abi_version, alternative_index, provider_kind;
  uint32_t effect_count, complete_next_world, causal_attribution_proven;
  uint32_t calibrated_probability_proven;
  uint64_t alternative_id, provider_id, provider_result_id, provenance_hash;
  wm_unified_interval probability;
  wm_unified_interval epistemic_uncertainty;
  wm_unified_interval aleatoric_uncertainty;
  wm_unified_physical_world_state next_world;
  wm_unified_causal_effect effects[WM_UNIFIED_WORLD_MAX_EFFECTS];
} wm_unified_world_transition_alternative;

typedef struct wm_unified_world_transition_provider_result {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t provider_kind, alternative_count, canonical_order, reserved0;
  uint64_t evidence_hash, result_id, provenance_hash, provider_id;
  uint64_t input_world_identity, action_identity, timing_identity;
  wm_unified_world_transition_alternative
      alternatives[WM_UNIFIED_WORLD_MAX_ALTERNATIVES];
} wm_unified_world_transition_provider_result;

typedef struct wm_unified_physical_world_transition_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t reference_model_kind, requested_alternative_capacity;
  uint32_t causal_intervention, reserved0;
  uint64_t evidence_hash, transition_id, provenance_hash;
  uint64_t expected_input_world_identity, expected_action_identity;
  uint64_t expected_timing_identity, expected_provider_result_identity;
  uint64_t intervention_actor_entity_id, intervention_target_entity_id;
  uint64_t provider_id;
  const wm_unified_physical_world_state *input_world;
  const wm_observed_transition_action *action;
  const wm_exact_transition_timing *timing;
  const wm_unified_world_transition_provider_result *provider_result;
} wm_unified_physical_world_transition_request;

typedef struct wm_unified_physical_world_transition_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t complete, abstained, abstention_reason, revision;
  uint32_t reference_model_kind, provider_kind, alternative_count;
  uint32_t probability_envelope_valid;
  uint32_t input_world_valid, action_valid, timing_valid, provider_result_valid;
  uint32_t canonical_order, entity_persistence_explicit;
  uint32_t relation_persistence_explicit, uncertainty_explicit;
  uint32_t image_processing_used, video_processing_used, world_generation_used;
  uint32_t perception_performed, learned_generalization_proven;
  uint32_t environment_complete, calibrated_probability_proven;
  uint32_t planning_performed, policy_authorized, controller_authorized;
  uint32_t collision_free, safety_authorized, hardware_approved;
  uint32_t deployment_authorized, runtime_active, execution_authorized;
  uint32_t reserved0;
  uint64_t evidence_hash, transition_id, provenance_hash;
  uint64_t input_world_identity, input_world_id, action_identity, action_id;
  uint64_t timing_identity, timing_id, provider_result_identity, provider_id;
  uint64_t output_content_identity;
  wm_unified_world_transition_alternative
      alternatives[WM_UNIFIED_WORLD_MAX_ALTERNATIVES];
} wm_unified_physical_world_transition_certificate;

typedef struct wm_unified_physical_world_transition_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t complete, abstained, abstention_reason, proposal_only;
  uint32_t reference_model_kind, provider_kind, alternative_count;
  uint32_t probability_envelope_valid, execution_authorized;
  uint64_t transition_id, input_world_id, action_id, timing_id;
  uint64_t output_content_identity;
} wm_unified_physical_world_transition_summary;

WM_KIN_API uint32_t wm_predict_unified_physical_world_transition(
    const wm_unified_physical_world_transition_request *,
    wm_unified_physical_world_transition_certificate *,
    wm_unified_physical_world_transition_summary *);

#ifdef __cplusplus
}
#endif
#endif
