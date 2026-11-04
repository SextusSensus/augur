#ifndef WORLDMODEL_PERSISTENCE_QUALIFIED_ROBUST_ACTION_CONTEXT_JOIN_H
#define WORLDMODEL_PERSISTENCE_QUALIFIED_ROBUST_ACTION_CONTEXT_JOIN_H

#include "worldmodel_persistent_evidence_physical_context_reconstruction.h"
#include "worldmodel_robust_typed_action_proposal.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_PERSISTENCE_QUALIFIED_ROBUST_ACTION_CONTEXT_JOIN_ABI_VERSION UINT32_C(147)
#define WM_PERSISTENCE_ACTION_JOIN_COMPLETE UINT32_C(1)
#define WM_PERSISTENCE_ACTION_ADMITTED UINT32_C(1)
#define WM_PERSISTENCE_ACTION_ABSTAINED UINT32_C(2)
#define WM_PERSISTENCE_ACTION_ABSTAIN_CONTEXT_MISMATCH UINT32_C(1)
#define WM_PERSISTENCE_ACTION_ABSTAIN_INSUFFICIENT_PERSISTENCE UINT32_C(2)
#define WM_PERSISTENCE_ACTION_ABSTAIN_ACTION_UNAVAILABLE UINT32_C(3)

typedef struct wm_persistence_qualified_robust_action_context_join_request {
  uint32_t struct_size, abi_version, proposal_only, join_revision;
  uint32_t required_persistence_threshold, reserved0, reserved1, reserved2;
  uint64_t join_evidence_hash, join_id, join_provenance_hash;
  uint64_t expected_context_identity, expected_action_identity;
  const wm_persistent_evidence_physical_context_reconstruction_certificate* context;
  const wm_persistent_evidence_physical_context_reconstruction_summary* context_summary;
  const wm_robust_typed_action_proposal_certificate* action;
  const wm_robust_typed_action_proposal_summary* action_summary;
} wm_persistence_qualified_robust_action_context_join_request;

typedef struct wm_persistence_qualified_robust_action_context_join_certificate {
  uint32_t struct_size, abi_version, accepted, status, admitted, abstained;
  uint32_t join_revision, abstention_reason, required_persistence_threshold;
  uint32_t threshold_index, context_match, persistence_match, action_available;
  uint32_t all_regimes_qualified, control_mode, channel_count, reserved0;
  uint32_t clock_compatibility_proven, current_freshness_proven;
  uint32_t minimax_optimality_proven, safety_proven, reserved1;
  uint64_t join_evidence_hash, join_id, join_provenance_hash;
  uint64_t context_identity, reconstruction_id, sensitivity_audit_id;
  uint64_t action_identity, action_id, action_schema_id;
  uint64_t candidate_id, action_context_identity, live_state_identity;
  uint64_t embodiment_id, action_space_id, clock_domain_id;
  uint64_t calibration_identity, final_evaluation_partition_id;
  uint64_t axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  double values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double lower_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
  double upper_bounds[WM_MAX_ROBUST_ACTION_CHANNELS];
} wm_persistence_qualified_robust_action_context_join_certificate;

typedef struct wm_persistence_qualified_robust_action_context_join_summary {
  uint32_t struct_size, abi_version, status, accepted, admitted, abstained;
  uint32_t proposal_only, abstention_reason, required_persistence_threshold;
  uint32_t context_match, persistence_match, action_available;
  uint32_t control_mode, channel_count, clock_compatibility_proven;
  uint32_t current_freshness_proven, minimax_optimality_proven, safety_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved;
  uint32_t execution_authorized, policy_authorized, safety_authorized;
  uint64_t join_id, reconstruction_id, action_id, candidate_id;
  uint64_t embodiment_id, action_space_id, live_state_identity;
} wm_persistence_qualified_robust_action_context_join_summary;

WM_KIN_API uint32_t wm_join_persistence_qualified_robust_action_context(
    const wm_persistence_qualified_robust_action_context_join_request*,
    wm_persistence_qualified_robust_action_context_join_certificate*,
    wm_persistence_qualified_robust_action_context_join_summary*);

#ifdef __cplusplus
}
#endif
#endif

