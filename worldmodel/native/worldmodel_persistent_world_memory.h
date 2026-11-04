#ifndef WORLDMODEL_PERSISTENT_WORLD_MEMORY_H
#define WORLDMODEL_PERSISTENT_WORLD_MEMORY_H

#include "worldmodel_structured_observation_world_state_ingress.h"
#include "worldmodel_unified_physical_world_transition.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_PERSISTENT_WORLD_MEMORY_ABI_VERSION UINT32_C(227)
#define WM_PERSISTENT_WORLD_MEMORY_MAX_RECEIPTS UINT32_C(192)

#define WM_MEMORY_EVIDENCE_OBSERVED UINT32_C(1)
#define WM_MEMORY_EVIDENCE_NEW UINT32_C(2)
#define WM_MEMORY_EVIDENCE_UNSEEN UINT32_C(3)
#define WM_MEMORY_EVIDENCE_DELETE UINT32_C(4)

#define WM_MEMORY_ASSOCIATION_EXPLICIT_ID UINT32_C(1)
#define WM_MEMORY_ASSOCIATION_EXTERNAL_TRACK UINT32_C(2)

#define WM_MEMORY_RECEIPT_OBSERVED UINT32_C(1)
#define WM_MEMORY_RECEIPT_CREATED UINT32_C(2)
#define WM_MEMORY_RECEIPT_OCCLUDED UINT32_C(3)
#define WM_MEMORY_RECEIPT_HYPOTHESIZED UINT32_C(4)
#define WM_MEMORY_RECEIPT_PERSISTED UINT32_C(5)
#define WM_MEMORY_RECEIPT_RETIRED UINT32_C(6)
#define WM_MEMORY_RECEIPT_REMOVED UINT32_C(7)
#define WM_MEMORY_RECORD_ENTITY UINT32_C(1)
#define WM_MEMORY_RECORD_RELATION UINT32_C(2)

#define WM_PERSISTENT_WORLD_MEMORY_COMPLETE UINT32_C(1)
#define WM_PERSISTENT_WORLD_MEMORY_ABSTAINED UINT32_C(2)

#define WM_PERSISTENT_WORLD_MEMORY_ABSTAIN_INPUT UINT32_C(1)
#define WM_PERSISTENT_WORLD_MEMORY_ABSTAIN_CONFLICT UINT32_C(2)
#define WM_PERSISTENT_WORLD_MEMORY_ABSTAIN_CAPACITY UINT32_C(3)
#define WM_PERSISTENT_WORLD_MEMORY_ABSTAIN_ENDPOINT UINT32_C(4)

typedef struct wm_persistent_entity_evidence {
  uint32_t struct_size, abi_version, evidence_status, association_kind;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t entity_id, prior_entity_id, source_id, external_track_id;
  uint64_t observation_tick, evidence_hash, provenance_hash, sealing_identity;
  wm_unified_world_entity entity;
} wm_persistent_entity_evidence;

typedef struct wm_persistent_relation_evidence {
  uint32_t struct_size, abi_version, evidence_status, association_kind;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t relation_id, prior_relation_id, source_id, external_track_id;
  uint64_t observation_tick, evidence_hash, provenance_hash, sealing_identity;
  wm_unified_world_relation relation;
} wm_persistent_relation_evidence;

typedef struct wm_persistent_memory_receipt {
  uint32_t record_kind, receipt_status, prior_index, output_index;
  uint32_t lifecycle, observed, persisted, reserved0;
  uint64_t record_id, prior_record_id, source_id, observation_tick;
  uint64_t age_ticks, evidence_hash, provenance_hash;
} wm_persistent_memory_receipt;

typedef struct wm_persistent_world_memory_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t entity_evidence_count, relation_evidence_count, reserved0, reserved1;
  uint64_t evidence_hash, update_id, provenance_hash, sealing_identity;
  uint64_t expected_prior_world_identity, expected_ingress_identity;
  uint64_t model_id, embodiment_id, action_space_id, canonical_frame_id;
  uint64_t clock_domain_id, current_tick, occlusion_horizon_ticks;
  uint64_t retirement_horizon_ticks;
  const wm_unified_physical_world_state *prior_world;
  const wm_structured_observation_ingress_certificate *ingress;
  const wm_persistent_entity_evidence *entity_evidence;
  const wm_persistent_relation_evidence *relation_evidence;
} wm_persistent_world_memory_request;

typedef struct wm_persistent_world_memory_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t complete, abstained, abstention_reason, revision;
  uint32_t observed_entity_count, created_entity_count, occluded_entity_count;
  uint32_t hypothesized_entity_count, persisted_entity_count, retired_entity_count;
  uint32_t observed_relation_count, created_relation_count;
  uint32_t hypothesized_relation_count, persisted_relation_count;
  uint32_t retired_relation_count, receipt_count, canonical_order;
  uint32_t prior_lineage_valid, ingress_lineage_valid, endpoint_integrity;
  uint32_t permutation_invariant, atomic_update, explicit_association_only;
  uint32_t perception_performed, association_inferred, environment_complete;
  uint32_t causality_proven, planning_performed, policy_authorized;
  uint32_t controller_authorized, collision_free, safety_authorized;
  uint32_t hardware_approved, deployment_authorized, runtime_active;
  uint32_t execution_authorized, image_processing_used, video_processing_used;
  uint32_t world_generation_used, reserved0;
  uint64_t evidence_hash, update_id, provenance_hash, prior_world_identity;
  uint64_t ingress_identity, output_world_identity, input_content_identity;
  wm_unified_physical_world_state world;
  wm_persistent_memory_receipt
      receipts[WM_PERSISTENT_WORLD_MEMORY_MAX_RECEIPTS];
} wm_persistent_world_memory_certificate;

typedef struct wm_persistent_world_memory_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t complete, abstained, abstention_reason, proposal_only;
  uint32_t entity_count, relation_count, observed_entity_count;
  uint32_t occluded_entity_count, hypothesized_entity_count;
  uint32_t retired_entity_count, receipt_count, environment_complete;
  uint32_t execution_authorized, reserved0;
  uint64_t update_id, world_state_id, observation_tick, output_world_identity;
} wm_persistent_world_memory_summary;

WM_KIN_API uint32_t wm_update_persistent_world_memory(
    const wm_persistent_world_memory_request *,
    wm_persistent_world_memory_certificate *,
    wm_persistent_world_memory_summary *);

#ifdef __cplusplus
}
#endif
#endif
