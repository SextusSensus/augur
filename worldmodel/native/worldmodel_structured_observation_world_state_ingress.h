#ifndef WORLDMODEL_STRUCTURED_OBSERVATION_WORLD_STATE_INGRESS_H
#define WORLDMODEL_STRUCTURED_OBSERVATION_WORLD_STATE_INGRESS_H

#include "worldmodel_physical_state_snapshot_binding.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_STRUCTURED_OBSERVATION_INGRESS_ABI_VERSION UINT32_C(196)
#define WM_MAX_OBSERVATION_SOURCES UINT32_C(16)
#define WM_MAX_STRUCTURED_OBSERVATIONS UINT32_C(256)

#define WM_OBSERVATION_VALUE_OBSERVED UINT32_C(1)
#define WM_OBSERVATION_VALUE_MISSING UINT32_C(2)

#define WM_WORLD_STATE_INGRESS_COMPLETE UINT32_C(1)
#define WM_WORLD_STATE_INGRESS_ABSTAINED UINT32_C(2)

#define WM_WORLD_STATE_CHANNEL_OBSERVED UINT32_C(1)
#define WM_WORLD_STATE_CHANNEL_PERSISTED UINT32_C(2)
#define WM_WORLD_STATE_CHANNEL_MISSING UINT32_C(3)
#define WM_WORLD_STATE_CHANNEL_CONFLICTING UINT32_C(4)

#define WM_WORLD_STATE_INGRESS_ABSTAIN_MISSING UINT32_C(1)
#define WM_WORLD_STATE_INGRESS_ABSTAIN_CONFLICT UINT32_C(2)

typedef struct wm_observation_source_manifest {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t source_kind, reserved0, reserved1, reserved2;
  uint64_t source_id, adapter_id, schema_id, canonical_frame_id;
  uint64_t clock_domain_id, calibration_id, provenance_hash, sealing_identity;
  uint64_t minimum_sequence, maximum_age_ticks;
} wm_observation_source_manifest;

typedef struct wm_structured_observation_sample {
  uint32_t struct_size, abi_version, value_status, reserved0;
  uint32_t entity_kind, quantity_kind, component_index, unit;
  uint64_t source_id, sequence, observation_tick, entity_id;
  double nominal_value, lower_bound, upper_bound;
} wm_structured_observation_sample;

typedef struct wm_required_world_state_channel {
  uint32_t struct_size, abi_version, entity_kind, quantity_kind;
  uint32_t component_index, unit, required, reserved0;
  uint64_t entity_id;
  double maximum_drift_per_tick;
} wm_required_world_state_channel;

typedef struct wm_world_state_channel_receipt {
  uint32_t entity_kind, quantity_kind, component_index, unit;
  uint32_t status, contributing_source_count, used_prior, reserved0;
  uint64_t entity_id, limiting_source_id;
  double lower_bound, upper_bound;
} wm_world_state_channel_receipt;

typedef struct wm_structured_observation_ingress_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t source_count, observation_count, required_channel_count, reserved0;
  uint64_t evidence_hash, ingress_id, provenance_hash, sealing_identity;
  uint64_t snapshot_id, live_state_identity, embodiment_id, action_space_id;
  uint64_t canonical_frame_id, clock_domain_id, current_tick;
  uint64_t expected_prior_snapshot_identity, maximum_persistence_ticks;
  const wm_observation_source_manifest *sources;
  const wm_structured_observation_sample *observations;
  const wm_required_world_state_channel *required_channels;
  const wm_physical_state_snapshot *prior_snapshot;
} wm_structured_observation_ingress_request;

typedef struct wm_structured_observation_ingress_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t complete, abstained, abstention_reason, revision;
  uint32_t source_count, observation_count, channel_count, observed_count;
  uint32_t persisted_count, missing_count, conflicting_count, canonical_order;
  uint32_t interval_consistent, prior_lineage_valid, permutation_invariant;
  uint32_t perception_correctness_proven, environment_complete;
  uint32_t causality_proven, controller_authorized, runtime_active;
  uint32_t hardware_approved, safety_authorized, execution_authorized;
  uint32_t image_processing_used, video_processing_used, world_generation_used;
  uint32_t reserved0;
  uint64_t evidence_hash, ingress_id, provenance_hash, input_content_identity;
  uint64_t snapshot_identity, prior_snapshot_identity;
  wm_physical_state_snapshot snapshot;
  wm_world_state_channel_receipt receipts[WM_MAX_PHYSICAL_STATE_CHANNELS];
} wm_structured_observation_ingress_certificate;

typedef struct wm_structured_observation_ingress_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t complete, abstained, abstention_reason, proposal_only;
  uint32_t source_count, observation_count, channel_count, observed_count;
  uint32_t persisted_count, missing_count, conflicting_count;
  uint32_t perception_correctness_proven, environment_complete;
  uint32_t causality_proven, controller_authorized, runtime_active;
  uint32_t hardware_approved, safety_authorized, execution_authorized;
  uint64_t ingress_id, snapshot_id, live_state_identity, observation_tick;
} wm_structured_observation_ingress_summary;

WM_KIN_API uint32_t wm_ingest_structured_observations(
    const wm_structured_observation_ingress_request *,
    wm_structured_observation_ingress_certificate *,
    wm_structured_observation_ingress_summary *);

#ifdef __cplusplus
}
#endif
#endif
