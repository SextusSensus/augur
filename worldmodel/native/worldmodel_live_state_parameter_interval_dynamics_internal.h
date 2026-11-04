#ifndef WORLDMODEL_LIVE_STATE_PARAMETER_INTERVAL_DYNAMICS_INTERNAL_H
#define WORLDMODEL_LIVE_STATE_PARAMETER_INTERVAL_DYNAMICS_INTERNAL_H

#include "worldmodel_live_interval_inverse_dynamics.h"

struct wm_live_interval_dynamics_state_box_internal {
  uint32_t body_count;
  uint32_t active[WM_MAX_DYNAMICS_BODIES];
  uint64_t joint_id[WM_MAX_DYNAMICS_BODIES];
  double position_lower[WM_MAX_DYNAMICS_BODIES];
  double position_upper[WM_MAX_DYNAMICS_BODIES];
  double velocity_lower[WM_MAX_DYNAMICS_BODIES];
  double velocity_upper[WM_MAX_DYNAMICS_BODIES];
  double acceleration_lower[WM_MAX_DYNAMICS_BODIES];
  double acceleration_upper[WM_MAX_DYNAMICS_BODIES];
};

struct wm_live_interval_dynamics_body_internal {
  double effort_lower, effort_upper;
  double transmitted_wrench_lower[6], transmitted_wrench_upper[6];
};

struct wm_live_interval_dynamics_output_internal {
  uint32_t body_count, trigonometric_saturation_count;
  wm_live_interval_dynamics_body_internal bodies[WM_MAX_DYNAMICS_BODIES];
};

bool wm_evaluate_live_interval_dynamics_kernel_internal(
    const wm_live_inverse_dynamics_input_certificate&,
    const wm_live_dynamics_uncertainty_manifest&,
    const wm_live_interval_dynamics_state_box_internal&,
    wm_live_interval_dynamics_output_internal&);

#endif
