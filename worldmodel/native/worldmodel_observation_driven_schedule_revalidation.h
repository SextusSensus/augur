#ifndef WORLDMODEL_OBSERVATION_DRIVEN_SCHEDULE_REVALIDATION_H
#define WORLDMODEL_OBSERVATION_DRIVEN_SCHEDULE_REVALIDATION_H

#include "worldmodel_causal_start_time_wait_replan_decision.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_OBSERVATION_DRIVEN_REVALIDATION_ABI_VERSION UINT32_C(251)
#define WM_OBSERVATION_DRIVEN_REVALIDATION_COMPLETE UINT32_C(1)
#define WM_SCHEDULE_REVALIDATION_UNCHANGED UINT32_C(1)
#define WM_SCHEDULE_REVALIDATION_REVISED UINT32_C(2)
#define WM_SCHEDULE_REVALIDATION_CANCEL_REPLAN UINT32_C(3)

typedef struct wm_observation_driven_schedule_revalidation_request {
  uint32_t struct_size, abi_version, analysis_only, revision;
  uint32_t prior_epoch_sequence, updated_epoch_sequence;
  uint32_t reserved0, reserved1;
  uint64_t evidence_hash, revalidation_request_id, provenance_hash, sealing_identity;
  uint64_t robot_id, embodiment_id, updated_schedule_request_id;
  uint64_t expected_prior_schedule_request_identity;
  uint64_t expected_prior_schedule_certificate_identity;
  uint64_t expected_updated_moving_request_identity;
  uint64_t expected_updated_moving_certificate_identity;
  double revalidation_time_s, maximum_observation_lag_s;
  const wm_causal_start_time_decision_request *prior_schedule_request;
  const wm_causal_start_time_decision_certificate *prior_schedule_certificate;
  const wm_time_indexed_moving_obstacle_request *updated_moving_request;
  const wm_time_indexed_moving_obstacle_certificate *updated_moving_certificate;
} wm_observation_driven_schedule_revalidation_request;

typedef struct wm_observation_driven_schedule_revalidation_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t prior_epoch_sequence, updated_epoch_sequence;
  uint32_t revalidation_result, prior_decision, updated_decision;
  uint32_t proposal_semantically_unchanged, updated_proposal_admissible;
  uint32_t cancellation_proposed, fresh_evidence_recomputed;
  uint32_t sensor_authenticity_proven, perception_complete;
  uint32_t automatic_command_cancelled, continuous_feedback_active;
  uint32_t safety_authorized, hardware_approved, deployment_authorized;
  uint32_t runtime_active, execution_authorized, reserved0, reserved1;
  uint64_t evidence_hash, revalidation_request_id, provenance_hash;
  uint64_t robot_id, embodiment_id;
  uint64_t prior_schedule_request_identity, prior_schedule_certificate_identity;
  uint64_t updated_moving_request_identity, updated_moving_certificate_identity;
  uint64_t updated_schedule_request_identity, updated_schedule_certificate_identity;
  uint64_t input_content_identity, revalidation_certificate_id;
  uint64_t prior_selected_candidate_id, updated_selected_candidate_id;
  double prior_start_delay_s, updated_start_delay_s;
  wm_causal_start_time_decision_certificate updated_schedule_certificate;
} wm_observation_driven_schedule_revalidation_certificate;

typedef struct wm_observation_driven_schedule_revalidation_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t revalidation_result, prior_decision, updated_decision;
  uint32_t proposal_semantically_unchanged, cancellation_proposed;
  uint32_t execution_authorized, reserved0;
  uint64_t revalidation_request_id, revalidation_certificate_id;
  uint64_t updated_schedule_certificate_identity, updated_selected_candidate_id;
  double updated_start_delay_s;
} wm_observation_driven_schedule_revalidation_summary;

WM_API uint32_t wm_revalidate_schedule_with_observation(
    const wm_observation_driven_schedule_revalidation_request *,
    wm_observation_driven_schedule_revalidation_certificate *,
    wm_observation_driven_schedule_revalidation_summary *);

#ifdef __cplusplus
}
#endif
#endif
