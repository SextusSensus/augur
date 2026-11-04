#ifndef WORLDMODEL_FORCE_AWARE_OBSERVED_GRASP_CYCLE_H
#define WORLDMODEL_FORCE_AWARE_OBSERVED_GRASP_CYCLE_H

#include "worldmodel_polyhedral_force_closure.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_FORCE_AWARE_OBSERVED_GRASP_CYCLE_ABI_VERSION UINT32_C(239)
#define WM_OBSERVED_GRASP_CYCLE_COMPLETE UINT32_C(1)
#define WM_OBSERVED_GRASP_CYCLE_QUARANTINED UINT32_C(2)

typedef struct wm_force_aware_observed_grasp_cycle_request {
  uint32_t struct_size, abi_version, proposal_only, base_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t evidence_hash, cycle_id, provenance_hash, sealing_identity;
  uint64_t expected_force_request_identity, expected_prior_memory_identity;
  uint64_t expected_next_observation_identity;
  const wm_polyhedral_force_closure_request *force_request;
  const wm_observed_attachment_memory_state *prior_memory;
  const wm_observed_attachment_relation *next_observation;
} wm_force_aware_observed_grasp_cycle_request;

typedef struct wm_force_aware_observed_grasp_cycle_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t complete, quarantined, memory_committed, retry_close;
  uint32_t force_certificate_valid, proposal_bound, reconciliation_derived;
  uint32_t memory_transaction_valid;
  uint32_t observation_only_mutation, prediction_committed, perception_performed;
  uint32_t sensor_authenticated;
  uint32_t controller_authorized, collision_free, safety_authorized;
  uint32_t hardware_approved;
  uint32_t deployment_authorized, runtime_active, execution_authorized;
  uint32_t reserved0;
  uint64_t evidence_hash, cycle_id, provenance_hash, input_content_identity;
  uint64_t force_request_identity, prior_memory_identity;
  uint64_t next_observation_identity, reconciliation_identity;
  uint64_t output_memory_identity, cycle_receipt_id;
  wm_polyhedral_force_closure_certificate force_certificate;
  wm_attachment_reconciliation_record reconciliation;
  wm_observed_attachment_memory_certificate memory_certificate;
} wm_force_aware_observed_grasp_cycle_certificate;

typedef struct wm_force_aware_observed_grasp_cycle_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t grasp_stable, attachment_transition_proposed, attachment_observed;
  uint32_t quarantined;
  uint32_t memory_committed, retry_close, prior_revision, result_revision;
  uint32_t execution_authorized, reserved0, reserved1, reserved2;
  uint64_t cycle_id, force_closure_certificate_id, proposal_id;
  uint64_t reconciliation_id, output_memory_identity, cycle_receipt_id;
} wm_force_aware_observed_grasp_cycle_summary;

WM_API uint32_t wm_run_force_aware_observed_grasp_cycle(
    const wm_force_aware_observed_grasp_cycle_request *,
    wm_force_aware_observed_grasp_cycle_certificate *,
    wm_force_aware_observed_grasp_cycle_summary *);

#ifdef __cplusplus
}
#endif
#endif
