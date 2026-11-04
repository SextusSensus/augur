#ifndef WORLDMODEL_OBSERVED_ATTACHMENT_MEMORY_H
#define WORLDMODEL_OBSERVED_ATTACHMENT_MEMORY_H

#include "worldmodel_action_filter.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_OBSERVED_ATTACHMENT_MEMORY_ABI_VERSION UINT32_C(237)
#define WM_ATTACHMENT_RELATION_SOURCE_SUPPORT UINT32_C(1)
#define WM_ATTACHMENT_RELATION_ATTACHMENT UINT32_C(2)
#define WM_ATTACHMENT_RECONCILIATION_ACCEPTED UINT32_C(1)
#define WM_ATTACHMENT_RECONCILIATION_MISSED_RETRY UINT32_C(2)
#define WM_ATTACHMENT_RECONCILIATION_REJECTED_SUPPORTED UINT32_C(3)
#define WM_ATTACHMENT_RECONCILIATION_QUARANTINED UINT32_C(4)
#define WM_ATTACHMENT_MEMORY_COMPLETE UINT32_C(1)
#define WM_ATTACHMENT_MEMORY_QUARANTINED UINT32_C(2)

typedef struct wm_observed_attachment_memory_state {
  uint32_t struct_size, abi_version, revision, relation;
  uint32_t retry_close, event_count, proposal_only, reserved0;
  uint64_t robot_id, object_id, observed_tick, observation_id;
  uint64_t last_reconciliation_id, chain_head, provenance_hash, sealing_identity;
} wm_observed_attachment_memory_state;

typedef struct wm_force_aware_attachment_proposal {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t prior_relation, attachment_transition_proposed, memory_committed;
  uint32_t reserved0;
  uint64_t proposal_id, observation_id, action_id, contact_evidence_id;
  uint64_t robot_id, object_id, tick, force_closure_certificate_id;
  uint32_t within_grasp_distance, force_closure;
  uint32_t all_external_wrenches_resisted, reserved1;
} wm_force_aware_attachment_proposal;

typedef struct wm_observed_attachment_relation {
  uint32_t struct_size, abi_version, relation, reserved0;
  uint64_t observation_id, tick, robot_id, object_id, causal_action_id;
} wm_observed_attachment_relation;

typedef struct wm_attachment_reconciliation_record {
  uint32_t struct_size, abi_version, status, accepted_relation;
  uint32_t attachment_accepted, retry_close, prediction_committed;
  uint32_t fresh_observation_required;
  uint64_t reconciliation_id, proposal_id, next_observation_id;
  uint64_t causal_action_id;
} wm_attachment_reconciliation_record;

typedef struct wm_observed_attachment_memory_request {
  uint32_t struct_size, abi_version, proposal_only, base_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t evidence_hash, transaction_id, provenance_hash, sealing_identity;
  uint64_t expected_prior_memory_identity, expected_proposal_identity;
  uint64_t expected_observation_identity, expected_reconciliation_identity;
  const wm_observed_attachment_memory_state *prior_memory;
  const wm_force_aware_attachment_proposal *proposal;
  const wm_observed_attachment_relation *observation;
  const wm_attachment_reconciliation_record *reconciliation;
} wm_observed_attachment_memory_request;

typedef struct wm_observed_attachment_memory_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t complete, quarantined, memory_committed, atomic_update;
  uint32_t revision_checked, reconciliation_rederived, lineage_valid;
  uint32_t exact_once;
  uint32_t prediction_committed, perception_performed, controller_authorized;
  uint32_t collision_free;
  uint32_t safety_authorized, hardware_approved, deployment_authorized;
  uint32_t runtime_active;
  uint32_t execution_authorized, image_processing_used, video_processing_used;
  uint32_t world_generation_used;
  uint64_t evidence_hash, transaction_id, provenance_hash;
  uint64_t prior_memory_identity, proposal_identity, observation_identity;
  uint64_t reconciliation_identity, output_memory_identity, event_hash;
  uint64_t receipt_id;
  wm_observed_attachment_memory_state memory;
} wm_observed_attachment_memory_certificate;

typedef struct wm_observed_attachment_memory_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t quarantined, memory_committed, prior_revision, result_revision;
  uint32_t relation, retry_close, execution_authorized, reserved0;
  uint64_t transaction_id, reconciliation_id, output_memory_identity;
  uint64_t receipt_id;
} wm_observed_attachment_memory_summary;

WM_API uint32_t wm_apply_observed_attachment_memory(
    const wm_observed_attachment_memory_request *,
    wm_observed_attachment_memory_certificate *,
    wm_observed_attachment_memory_summary *);

#ifdef __cplusplus
}
#endif
#endif
