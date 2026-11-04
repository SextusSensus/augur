#ifndef WORLDMODEL_CAUSAL_START_TIME_WAIT_REPLAN_DECISION_H
#define WORLDMODEL_CAUSAL_START_TIME_WAIT_REPLAN_DECISION_H

#include "worldmodel_time_indexed_moving_obstacle_uncertainty.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_CAUSAL_START_TIME_DECISION_ABI_VERSION UINT32_C(250)
#define WM_CAUSAL_START_TIME_COMPLETE UINT32_C(1)
#define WM_CAUSAL_START_TIME_MAX_SCHEDULES UINT32_C(4)
#define WM_START_TIME_DECISION_EXECUTE_NOW UINT32_C(1)
#define WM_START_TIME_DECISION_WAIT_THEN_EXECUTE UINT32_C(2)
#define WM_START_TIME_DECISION_REPLAN UINT32_C(3)
#define WM_START_TIME_SCHEDULE_SAFE UINT32_C(1)
#define WM_START_TIME_SCHEDULE_COLLISION UINT32_C(2)
#define WM_START_TIME_SCHEDULE_UNRESOLVED UINT32_C(3)

typedef struct wm_start_time_schedule_result {
  uint32_t schedule_index, status, admissible, selected_candidate_index;
  uint32_t safe_candidate_count, collision_candidate_count;
  uint32_t unresolved_candidate_count, reserved0;
  uint64_t selected_candidate_id, derived_prediction_identity;
  double start_delay_s, completion_time_s, minimum_tube_separation_m;
  double path_score, wait_cost, risk_cost, total_cost;
} wm_start_time_schedule_result;

typedef struct wm_causal_start_time_decision_request {
  uint32_t struct_size, abi_version, analysis_only, revision;
  uint32_t schedule_count, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, schedule_request_id, provenance_hash, sealing_identity;
  uint64_t robot_id, embodiment_id, prediction_epoch_id;
  uint64_t expected_moving_request_identity, expected_moving_certificate_identity;
  double wait_weight, risk_weight, risk_distance_floor_m, cost_tie_tolerance;
  double start_delays_s[WM_CAUSAL_START_TIME_MAX_SCHEDULES];
  const wm_time_indexed_moving_obstacle_request *moving_request;
  const wm_time_indexed_moving_obstacle_certificate *moving_certificate;
} wm_causal_start_time_decision_request;

typedef struct wm_causal_start_time_decision_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t schedule_count, admissible_schedule_count, collision_schedule_count;
  uint32_t unresolved_schedule_count, recommendation_emitted, abstained;
  uint32_t selected_schedule_index, decision;
  uint32_t start_time_counterfactuals_evaluated, prediction_lineage_preserved;
  uint32_t autonomous_execution_authorized, feedback_reaction_proven;
  uint32_t perception_complete, learned_motion_calibrated;
  uint32_t safety_authorized, hardware_approved, deployment_authorized;
  uint32_t runtime_active, execution_authorized, reserved0, reserved1;
  uint64_t evidence_hash, schedule_request_id, provenance_hash;
  uint64_t robot_id, embodiment_id, prediction_epoch_id;
  uint64_t moving_request_identity, moving_certificate_identity;
  uint64_t input_content_identity, schedule_certificate_id;
  uint64_t selected_candidate_id;
  double selected_start_delay_s, selected_completion_time_s;
  double selected_total_cost;
  wm_start_time_schedule_result schedules[WM_CAUSAL_START_TIME_MAX_SCHEDULES];
} wm_causal_start_time_decision_certificate;

typedef struct wm_causal_start_time_decision_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t schedule_count, admissible_schedule_count, recommendation_emitted;
  uint32_t abstained, selected_schedule_index, decision, execution_authorized;
  uint64_t schedule_request_id, schedule_certificate_id, selected_candidate_id;
  double selected_start_delay_s, selected_completion_time_s, selected_total_cost;
} wm_causal_start_time_decision_summary;

WM_API uint32_t wm_evaluate_causal_start_time_decision(
    const wm_causal_start_time_decision_request *,
    wm_causal_start_time_decision_certificate *,
    wm_causal_start_time_decision_summary *);

#ifdef __cplusplus
}
#endif
#endif
