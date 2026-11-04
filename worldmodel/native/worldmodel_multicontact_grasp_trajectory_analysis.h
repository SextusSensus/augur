#ifndef WORLDMODEL_MULTICONTACT_GRASP_TRAJECTORY_ANALYSIS_H
#define WORLDMODEL_MULTICONTACT_GRASP_TRAJECTORY_ANALYSIS_H

#include "worldmodel_dynamic_grasp_stability.h"
#include "worldmodel_compliant_stick_slip_contact.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_MULTICONTACT_GRASP_TRAJECTORY_ABI_VERSION UINT32_C(242)
#define WM_MULTICONTACT_GRASP_TRAJECTORY_COMPLETE UINT32_C(1)
#define WM_GRASP_TRAJECTORY_MAX_CONTACTS UINT32_C(4)
#define WM_GRASP_TRAJECTORY_MAX_STEPS UINT32_C(8)
#define WM_GRASP_TRAJECTORY_FAILURE_NONE UINT32_C(0)
#define WM_GRASP_TRAJECTORY_FAILURE_SEPARATION UINT32_C(1)
#define WM_GRASP_TRAJECTORY_FAILURE_REQUIRED_STICK_LOST UINT32_C(2)
#define WM_GRASP_TRAJECTORY_FAILURE_WRENCH_RESISTANCE UINT32_C(3)

typedef struct wm_grasp_trajectory_contact_profile {
  uint32_t geometry_contact_index, require_stick, expected_initial_revision, reserved0;
  uint64_t contact_frame_id, profile_id, expected_initial_state_identity;
  double normal_stiffness_n_m, normal_damping_n_s_m;
  double tangential_stiffness_n_m, friction_coefficient, energy_tolerance_j;
  wm_stick_slip_contact_state initial_state;
  double normal_compression_rate_m_s[WM_GRASP_TRAJECTORY_MAX_STEPS];
  double tangential_relative_velocity_m_s[WM_GRASP_TRAJECTORY_MAX_STEPS][2];
} wm_grasp_trajectory_contact_profile;

typedef struct wm_grasp_trajectory_motion_step {
  uint32_t external_wrench_count, reserved0, reserved1, reserved2;
  uint64_t step_id;
  double step_s;
  double gravity_world_m_s2[3], linear_acceleration_world_m_s2[3];
  double angular_velocity_world_rad_s[3], angular_acceleration_world_rad_s2[3];
  wm_force_closure_external_wrench external_wrenches[WM_FORCE_CLOSURE_MAX_SCENARIOS];
} wm_grasp_trajectory_motion_step;

typedef struct wm_multicontact_grasp_trajectory_request {
  uint32_t struct_size, abi_version, analysis_only, revision;
  uint32_t contact_count, step_count, reserved0, reserved1;
  uint64_t evidence_hash, trajectory_request_id, provenance_hash, sealing_identity;
  uint64_t world_frame_id, inertia_frame_id, expected_base_template_identity;
  double mass_kg, inertia_com_world_kg_m2[9];
  wm_grasp_trajectory_contact_profile contacts[WM_GRASP_TRAJECTORY_MAX_CONTACTS];
  wm_grasp_trajectory_motion_step steps[WM_GRASP_TRAJECTORY_MAX_STEPS];
  wm_polyhedral_force_closure_request base_force_template;
} wm_multicontact_grasp_trajectory_request;

typedef struct wm_multicontact_grasp_trajectory_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t contact_count, step_count, analysis_complete, trajectory_viable;
  uint32_t first_failure_reason, first_failure_step, first_failure_contact;
  uint32_t bounded_supplied_motion_rollout_only;
  uint32_t candidate_compared, action_selected, perception_performed;
  uint32_t observed_state_mutated, collision_free, controller_authorized;
  uint32_t safety_authorized, hardware_approved, deployment_authorized;
  uint32_t runtime_active, execution_authorized, reserved0;
  uint64_t evidence_hash, trajectory_request_id, provenance_hash;
  uint64_t input_content_identity, base_template_identity;
  uint64_t trajectory_certificate_id;
  uint32_t dynamic_step_evaluated[WM_GRASP_TRAJECTORY_MAX_STEPS];
  uint32_t dynamic_step_stable[WM_GRASP_TRAJECTORY_MAX_STEPS];
  double maximum_step_utilization[WM_GRASP_TRAJECTORY_MAX_STEPS];
  wm_compliant_stick_slip_contact_certificate
      contact_transitions[WM_GRASP_TRAJECTORY_MAX_STEPS][WM_GRASP_TRAJECTORY_MAX_CONTACTS];
  wm_dynamic_grasp_stability_certificate
      dynamic_certificates[WM_GRASP_TRAJECTORY_MAX_STEPS];
  wm_stick_slip_contact_state final_contact_states[WM_GRASP_TRAJECTORY_MAX_CONTACTS];
} wm_multicontact_grasp_trajectory_certificate;

typedef struct wm_multicontact_grasp_trajectory_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t trajectory_viable, first_failure_reason, first_failure_step;
  uint32_t first_failure_contact;
  uint32_t steps_evaluated, contacts_evaluated, action_selected;
  uint32_t execution_authorized;
  uint64_t trajectory_request_id, trajectory_certificate_id;
  double peak_utilization, total_dissipation_j;
} wm_multicontact_grasp_trajectory_summary;

WM_API uint32_t wm_analyze_multicontact_grasp_trajectory(
    const wm_multicontact_grasp_trajectory_request *,
    wm_multicontact_grasp_trajectory_certificate *,
    wm_multicontact_grasp_trajectory_summary *);

#ifdef __cplusplus
}
#endif
#endif
