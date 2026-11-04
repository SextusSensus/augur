#ifndef WORLDMODEL_PHYSICAL_STATE_SNAPSHOT_BINDING_H
#define WORLDMODEL_PHYSICAL_STATE_SNAPSHOT_BINDING_H

#include "worldmodel_exact_current_time_freshness.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_PHYSICAL_STATE_SNAPSHOT_BINDING_ABI_VERSION UINT32_C(127)
#define WM_PHYSICAL_STATE_BOUND UINT32_C(1)
#define WM_PHYSICAL_STATE_EXPIRED UINT32_C(2)
#define WM_PHYSICAL_STATE_ABSTAINED UINT32_C(3)
#define WM_MAX_PHYSICAL_STATE_CHANNELS UINT32_C(128)

#define WM_STATE_ENTITY_ROBOT_JOINT UINT32_C(1)
#define WM_STATE_ENTITY_OBJECT UINT32_C(2)
#define WM_STATE_ENTITY_CONTACT UINT32_C(3)

#define WM_STATE_QUANTITY_JOINT_POSITION UINT32_C(1)
#define WM_STATE_QUANTITY_JOINT_VELOCITY UINT32_C(2)
#define WM_STATE_QUANTITY_OBJECT_POSITION UINT32_C(3)
#define WM_STATE_QUANTITY_OBJECT_ORIENTATION UINT32_C(4)
#define WM_STATE_QUANTITY_OBJECT_LINEAR_VELOCITY UINT32_C(5)
#define WM_STATE_QUANTITY_OBJECT_ANGULAR_VELOCITY UINT32_C(6)
#define WM_STATE_QUANTITY_CONTACT_GAP UINT32_C(7)
#define WM_STATE_QUANTITY_CONTACT_NORMAL_FORCE UINT32_C(8)
#define WM_STATE_QUANTITY_CONTACT_ACTIVE UINT32_C(9)

#define WM_STATE_UNIT_RADIAN UINT32_C(1)
#define WM_STATE_UNIT_METER UINT32_C(2)
#define WM_STATE_UNIT_RADIAN_PER_SECOND UINT32_C(3)
#define WM_STATE_UNIT_METER_PER_SECOND UINT32_C(4)
#define WM_STATE_UNIT_DIMENSIONLESS UINT32_C(5)
#define WM_STATE_UNIT_NEWTON UINT32_C(6)
#define WM_STATE_UNIT_BINARY UINT32_C(7)

typedef struct wm_physical_state_channel {
  uint64_t entity_id;
  uint32_t entity_kind, quantity_kind, component_index, unit;
  uint32_t reserved0, reserved1;
  double nominal_value, lower_bound, upper_bound;
} wm_physical_state_channel;

typedef struct wm_physical_state_snapshot {
  uint32_t struct_size, abi_version, proposal_only, snapshot_revision;
  uint32_t channel_count, reserved0, reserved1, reserved2;
  uint64_t snapshot_evidence_hash, snapshot_id, snapshot_provenance_hash;
  uint64_t live_state_identity, embodiment_id, action_space_id;
  uint64_t clock_domain_id, observation_tick;
  wm_physical_state_channel channels[WM_MAX_PHYSICAL_STATE_CHANNELS];
} wm_physical_state_snapshot;

typedef struct wm_physical_state_snapshot_binding_request {
  uint32_t struct_size, abi_version, proposal_only, binding_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t binding_evidence_hash, binding_id, binding_provenance_hash;
  uint64_t expected_freshness_identity, expected_snapshot_identity;
  const wm_exact_current_time_freshness_certificate* freshness;
  const wm_physical_state_snapshot* snapshot;
} wm_physical_state_snapshot_binding_request;

typedef struct wm_physical_state_snapshot_binding_certificate {
  uint32_t struct_size, abi_version, accepted, status, bound, current, expired, abstained;
  uint32_t binding_revision, control_mode, action_channel_count, state_channel_count;
  uint32_t joint_channel_count, object_channel_count, contact_channel_count;
  uint32_t canonical_order, interval_consistent, dimensional_consistency;
  uint32_t sensor_calibration_proven, estimator_correctness_proven;
  uint32_t environment_complete, causality_proven, reserved0;
  uint64_t binding_evidence_hash, binding_id, binding_provenance_hash;
  uint64_t freshness_identity, freshness_id, snapshot_identity, snapshot_id;
  uint64_t candidate_id, robust_context_identity, live_state_identity;
  uint64_t embodiment_id, action_space_id, clock_domain_id, observation_tick;
  uint64_t audit_dataset_id, audit_split_id, audit_partition_id, sensor_id;
  uint64_t assumption_declaration_id, family_delta_numerator, family_delta_denominator;
  uint64_t threshold_numerator, threshold_denominator, limiting_axis_id;
  wm_physical_state_channel state_channels[WM_MAX_PHYSICAL_STATE_CHANNELS];
  uint64_t action_axis_ids[WM_MAX_ROBUST_ACTION_CHANNELS];
  uint32_t action_axis_units[WM_MAX_ROBUST_ACTION_CHANNELS];
  double proposed_values[WM_MAX_ROBUST_ACTION_CHANNELS];
  double feasible_lower[WM_MAX_ROBUST_ACTION_CHANNELS];
  double feasible_upper[WM_MAX_ROBUST_ACTION_CHANNELS];
  double weakest_lower_bound, evidence_margin;
} wm_physical_state_snapshot_binding_certificate;

typedef struct wm_physical_state_snapshot_binding_summary {
  uint32_t struct_size, abi_version, status, accepted, bound, current, expired, abstained;
  uint32_t proposal_only, action_channel_count, state_channel_count;
  uint32_t joint_channel_count, object_channel_count, contact_channel_count;
  uint32_t sensor_calibration_proven, estimator_correctness_proven;
  uint32_t environment_complete, causality_proven, controller_authorized;
  uint32_t runtime_active, hardware_approved, execution_authorized;
  uint32_t policy_authorized, safety_authorized;
  uint64_t binding_id, candidate_id, live_state_identity;
  uint64_t embodiment_id, action_space_id, clock_domain_id, observation_tick;
} wm_physical_state_snapshot_binding_summary;

WM_KIN_API uint32_t wm_bind_physical_state_snapshot(
    const wm_physical_state_snapshot_binding_request*,
    wm_physical_state_snapshot_binding_certificate*,
    wm_physical_state_snapshot_binding_summary*);

#ifdef __cplusplus
}
#endif
#endif
