#ifndef WORLDMODEL_ITERATIVE_REFINEMENT_H
#define WORLDMODEL_ITERATIVE_REFINEMENT_H
#include "worldmodel_refined_mesh_replay.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_ITERATIVE_REFINEMENT_ABI_VERSION UINT32_C(39)
enum wm_iterative_refinement_termination {
  WM_ITERATIVE_REFINEMENT_THRESHOLD = 1,
  WM_ITERATIVE_REFINEMENT_NO_PROGRESS = 2,
  WM_ITERATIVE_REFINEMENT_NO_PROPOSAL = 3,
  WM_ITERATIVE_REFINEMENT_DEPTH_EXHAUSTED = 4,
  WM_ITERATIVE_REFINEMENT_CAPACITY_EXHAUSTED = 5,
  WM_ITERATIVE_REFINEMENT_STEP_LIMIT = 6
};
typedef struct wm_iterative_refinement_request {
  uint32_t struct_size, abi_version, proposal_only, maximum_steps;
  uint64_t iteration_evidence_hash;
  const wm_refined_mesh_replay_request *replay_request;
} wm_iterative_refinement_request;
typedef struct wm_iterative_refinement_inputs {
  uint32_t struct_size, abi_version;
  const wm_refined_mesh_replay_inputs *replay_inputs;
} wm_iterative_refinement_inputs;
typedef struct wm_refinement_progress_step {
  uint32_t struct_size, abi_version, step_index, committed;
  uint64_t parent_cell_id, left_cell_id, right_cell_id, nested_replay_hash;
  uint32_t before_cell_count, after_cell_count, reserved0, reserved1;
  double before_maximum_inflation, after_maximum_inflation;
} wm_refinement_progress_step;
typedef struct wm_iterative_refinement_certificate {
  uint32_t struct_size, abi_version, accepted, termination_reason;
  uint32_t attempted_steps, committed_steps, final_cell_count, final_set_count;
  uint32_t useful, reserved0, reserved1, reserved2;
  uint64_t iteration_evidence_hash, limiting_cell_id;
  wm_refinement_progress_step steps[WM_MAX_TAYLOR_TIME_CELLS];
  wm_taylor_time_cell final_cells[WM_MAX_TAYLOR_TIME_CELLS];
  wm_extended_joint_residual_set final_sets[WM_MAX_TAYLOR_TIME_CELLS];
  wm_multistep_uncertainty_growth_certificate final_growth;
} wm_iterative_refinement_certificate;
typedef struct wm_iterative_refinement_summary {
  uint32_t struct_size, abi_version, status, accepted, termination_reason;
  uint32_t attempted_steps, committed_steps, final_cell_count, useful,
      proposal_only;
  uint32_t runtime_active, hardware_approved, execution_authorized, reserved0;
  uint64_t iteration_evidence_hash, limiting_cell_id;
  double initial_maximum_inflation, final_maximum_inflation;
} wm_iterative_refinement_summary;
WM_KIN_API uint32_t wm_iterate_refined_mesh(
    const wm_iterative_refinement_request *,
    const wm_iterative_refinement_inputs *,
    wm_iterative_refinement_certificate *, wm_compliant_contact_input *,
    uint32_t, wm_iterative_refinement_summary *);
#ifdef __cplusplus
}
#endif
#endif
