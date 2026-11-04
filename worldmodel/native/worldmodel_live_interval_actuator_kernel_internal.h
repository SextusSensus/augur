#ifndef WORLDMODEL_LIVE_INTERVAL_ACTUATOR_KERNEL_INTERNAL_H
#define WORLDMODEL_LIVE_INTERVAL_ACTUATOR_KERNEL_INTERNAL_H

#include "worldmodel_live_combined_interval_actuator_feasibility.h"

/* Private numerical contract shared by ABI v215, v216, and v218. This header is not
 * installed. It evaluates one effort--velocity rectangle for one already-validated
 * actuator model. Lineage, registry lookup, partition coverage, and union-level
 * exposure accounting remain the responsibility of the public ABI wrappers. */
struct wm_live_interval_actuator_kernel_input_internal {
  const wm_actuator_model* model;
  uint32_t result_index;
  uint32_t body_index;
  uint32_t joint_type;
  uint32_t dimension_kind;
  uint32_t effort_unit;
  uint32_t velocity_unit;
  uint64_t body_id;
  uint64_t joint_id;
  double nominal_effort;
  double effort_lower;
  double effort_upper;
  double nominal_velocity;
  double velocity_lower;
  double velocity_upper;
  double prior_peak_exposure_s;
  double elapsed_s;
};

struct wm_live_interval_actuator_kernel_output_internal {
  wm_live_combined_interval_actuator_result result;
  double maximum_constraint_ratio;
  uint32_t limiting_constraint;
  uint32_t above_continuous;
};

bool wm_evaluate_live_interval_actuator_kernel_internal(
    const wm_live_interval_actuator_kernel_input_internal&,
    wm_live_interval_actuator_kernel_output_internal&);

#endif
