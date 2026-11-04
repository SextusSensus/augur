#ifndef WORLDMODEL_COVERAGE_GATE_CONTEXT_RECONSTRUCTION_H
#define WORLDMODEL_COVERAGE_GATE_CONTEXT_RECONSTRUCTION_H

#include "worldmodel_coverage_evidence_sufficiency_gate.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_COVERAGE_GATE_CONTEXT_RECONSTRUCTION_ABI_VERSION UINT32_C(122)
#define WM_COVERAGE_CONTEXT_SUFFICIENT UINT32_C(1)
#define WM_COVERAGE_CONTEXT_INSUFFICIENT UINT32_C(2)
#define WM_COVERAGE_CONTEXT_ABSTAINED UINT32_C(3)

typedef struct wm_coverage_gate_context_reconstruction_request {
  uint32_t struct_size, abi_version, proposal_only, reconstruction_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t reconstruction_evidence_hash, reconstruction_id, reconstruction_provenance_hash;
  uint64_t expected_gate_identity, expected_bound_identity, expected_audit_join_identity;
  const wm_coverage_evidence_sufficiency_gate_certificate* gate;
  const wm_simultaneous_coverage_lower_bound_certificate* bound;
  const wm_multiaxis_coverage_audit_join_certificate* audit_join;
} wm_coverage_gate_context_reconstruction_request;

typedef struct wm_coverage_gate_context_reconstruction_certificate {
  uint32_t struct_size, abi_version, accepted, status, reconstructed, abstained;
  uint32_t reconstruction_revision, axis_count, source_type, evidence_sufficient;
  uint32_t complete_identity_chain, complete_physical_context, iid_proven, reserved0;
  uint64_t reconstruction_evidence_hash, reconstruction_id, reconstruction_provenance_hash;
  uint64_t gate_identity, gate_id, bound_identity, bound_id;
  uint64_t audit_join_identity, audit_join_id;
  uint64_t audit_dataset_id, audit_split_id, audit_partition_id;
  uint64_t sensor_id, embodiment_id, action_space_id;
  uint64_t assumption_declaration_id;
  uint64_t family_delta_numerator, family_delta_denominator;
  uint64_t threshold_numerator, threshold_denominator, limiting_axis_id;
  uint64_t axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  double threshold, weakest_lower_bound, signed_margin;
} wm_coverage_gate_context_reconstruction_certificate;

typedef struct wm_coverage_gate_context_reconstruction_summary {
  uint32_t struct_size, abi_version, status, accepted, reconstructed, abstained, proposal_only;
  uint32_t axis_count, source_type, evidence_sufficient, complete_identity_chain;
  uint32_t complete_physical_context, proposal_compatible, live_state_matched, iid_proven;
  uint32_t controller_authorized, runtime_active, hardware_approved, execution_authorized;
  uint32_t policy_authorized, safety_authorized;
  uint64_t reconstruction_id, gate_id, embodiment_id, action_space_id, limiting_axis_id;
} wm_coverage_gate_context_reconstruction_summary;

WM_KIN_API uint32_t wm_reconstruct_coverage_gate_context(
    const wm_coverage_gate_context_reconstruction_request*,
    wm_coverage_gate_context_reconstruction_certificate*,
    wm_coverage_gate_context_reconstruction_summary*);

#ifdef __cplusplus
}
#endif
#endif

