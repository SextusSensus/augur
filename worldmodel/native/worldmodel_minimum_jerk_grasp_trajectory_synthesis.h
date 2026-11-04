#ifndef WORLDMODEL_MINIMUM_JERK_GRASP_TRAJECTORY_SYNTHESIS_H
#define WORLDMODEL_MINIMUM_JERK_GRASP_TRAJECTORY_SYNTHESIS_H

#include "worldmodel_physical_grasp_trajectory_decision.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_MINIMUM_JERK_GRASP_SYNTHESIS_ABI_VERSION UINT32_C(244)
#define WM_MINIMUM_JERK_GRASP_SYNTHESIS_COMPLETE UINT32_C(1)
#define WM_MINIMUM_JERK_GRASP_SYNTHESIS_STEPS UINT32_C(8)

typedef struct wm_minimum_jerk_grasp_contact_seed {
  uint32_t geometry_contact_index, require_stick, expected_initial_revision, reserved0;
  uint64_t contact_frame_id, profile_id, expected_initial_state_identity;
  double normal_stiffness_n_m, normal_damping_n_s_m;
  double tangential_stiffness_n_m, friction_coefficient, energy_tolerance_j;
  wm_stick_slip_contact_state initial_state;
} wm_minimum_jerk_grasp_contact_seed;

typedef struct wm_minimum_jerk_grasp_synthesis_request {
  uint32_t struct_size, abi_version, synthesis_only, revision;
  uint32_t candidate_count, contact_count, external_wrench_count, reserved0;
  uint64_t evidence_hash, synthesis_request_id, provenance_hash, sealing_identity;
  uint64_t world_frame_id, inertia_frame_id, expected_base_template_identity;
  double mass_kg, inertia_com_world_kg_m2[9];
  double translation_delta_world_m[3];
  double rotation_axis_world[3], rotation_angle_rad;
  double minimum_duration_s, maximum_duration_s;
  double gravity_world_m_s2[3];
  double goal_weight, utilization_weight, dissipation_weight;
  double energy_reference_j, cost_tie_tolerance;
  wm_force_closure_external_wrench external_wrenches[WM_FORCE_CLOSURE_MAX_SCENARIOS];
  wm_minimum_jerk_grasp_contact_seed contacts[WM_GRASP_TRAJECTORY_MAX_CONTACTS];
  wm_polyhedral_force_closure_request base_force_template;
} wm_minimum_jerk_grasp_synthesis_request;

typedef struct wm_minimum_jerk_grasp_synthesis_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t candidate_count, generated_step_count, trajectories_generated;
  uint32_t recommendation_emitted;
  uint32_t abstained, selected_candidate_index, analytic_endpoint_constraints_satisfied;
  uint32_t rigid_grasp_relative_velocity_assumption;
  uint32_t robot_kinematic_feasibility_proven, collision_free, perception_performed;
  uint32_t observed_state_mutated, controller_authorized, safety_authorized;
  uint32_t hardware_approved, deployment_authorized, runtime_active;
  uint32_t execution_authorized, reserved0, reserved1, reserved2;
  uint64_t evidence_hash, synthesis_request_id, provenance_hash;
  uint64_t input_content_identity, generated_decision_request_identity;
  uint64_t synthesis_certificate_id;
  double generated_durations_s[WM_PHYSICAL_GRASP_TRAJECTORY_MAX_CANDIDATES];
  double selected_duration_s;
  wm_physical_grasp_trajectory_decision_request generated_decision_request;
  wm_physical_grasp_trajectory_decision_certificate decision_certificate;
} wm_minimum_jerk_grasp_synthesis_certificate;

typedef struct wm_minimum_jerk_grasp_synthesis_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t candidate_count, recommendation_emitted, abstained, selected_candidate_index;
  uint32_t execution_authorized, reserved0, reserved1, reserved2;
  uint64_t synthesis_request_id, synthesis_certificate_id;
  uint64_t selected_candidate_id, decision_certificate_id;
  double selected_duration_s, selected_score, selected_peak_utilization;
} wm_minimum_jerk_grasp_synthesis_summary;

WM_API uint32_t wm_synthesize_minimum_jerk_grasp_trajectory(
    const wm_minimum_jerk_grasp_synthesis_request *,
    wm_minimum_jerk_grasp_synthesis_certificate *,
    wm_minimum_jerk_grasp_synthesis_summary *);

#ifdef __cplusplus
}
#endif
#endif
