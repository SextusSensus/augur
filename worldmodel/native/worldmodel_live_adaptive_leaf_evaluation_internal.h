#ifndef WORLDMODEL_LIVE_ADAPTIVE_LEAF_EVALUATION_INTERNAL_H
#define WORLDMODEL_LIVE_ADAPTIVE_LEAF_EVALUATION_INTERNAL_H

#include "worldmodel_live_adaptive_state_partition_actuator_feasibility.h"
#include "worldmodel_live_interval_actuator_kernel_internal.h"

struct wm_live_adaptive_leaf_evaluation_input_internal {
  const wm_live_adaptive_state_partition_actuator_request* request;
  const wm_live_combined_interval_actuator_request* combined_request;
  const wm_live_partitioned_state_actuator_request* partition_request;
  const wm_live_inverse_dynamics_state_intervals_certificate* source;
  const wm_live_state_parameter_interval_dynamics_certificate* source_dynamics;
  const wm_live_actuator_model_registry* registry;
  uint32_t leaf_index, split_depth;
  uint64_t leaf_id, parent_leaf_id;
  double position_lower[WM_MAX_DYNAMICS_BODIES];
  double position_upper[WM_MAX_DYNAMICS_BODIES];
  double velocity_lower[WM_MAX_DYNAMICS_BODIES];
  double velocity_upper[WM_MAX_DYNAMICS_BODIES];
};

struct wm_live_adaptive_leaf_evaluation_output_internal {
  wm_live_adaptive_state_partition_leaf_result leaf;
  wm_live_interval_actuator_kernel_output_internal
      joints[WM_MAX_DYNAMICS_BODIES];
};

bool wm_evaluate_live_adaptive_leaf_internal(
    const wm_live_adaptive_leaf_evaluation_input_internal&,
    wm_live_adaptive_leaf_evaluation_output_internal&);

#endif
