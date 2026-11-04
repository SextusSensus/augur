#ifndef WORLDMODEL_COMPLIANT_STICK_SLIP_CONTACT_H
#define WORLDMODEL_COMPLIANT_STICK_SLIP_CONTACT_H

#include "worldmodel_action_filter.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_COMPLIANT_STICK_SLIP_CONTACT_ABI_VERSION UINT32_C(241)
#define WM_COMPLIANT_STICK_SLIP_CONTACT_COMPLETE UINT32_C(1)
#define WM_COMPLIANT_CONTACT_SEPARATED UINT32_C(0)
#define WM_COMPLIANT_CONTACT_STICKING UINT32_C(1)
#define WM_COMPLIANT_CONTACT_SLIDING UINT32_C(2)

typedef struct wm_stick_slip_contact_state {
  uint32_t struct_size, abi_version, revision, mode;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t contact_frame_id, state_id;
  double normal_compression_m, normal_compression_rate_m_s;
  double tangential_spring_displacement_m[2];
  double stored_elastic_energy_j;
} wm_stick_slip_contact_state;

typedef struct wm_compliant_stick_slip_contact_request {
  uint32_t struct_size, abi_version, transition_only, expected_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t evidence_hash, transition_request_id, provenance_hash, sealing_identity;
  uint64_t contact_frame_id, expected_prior_state_identity;
  double step_s, normal_stiffness_n_m, normal_damping_n_s_m;
  double tangential_stiffness_n_m, friction_coefficient;
  double next_normal_compression_rate_m_s;
  double next_tangential_relative_velocity_m_s[2];
  double energy_tolerance_j;
  wm_stick_slip_contact_state prior_state;
} wm_compliant_stick_slip_contact_request;

typedef struct wm_compliant_stick_slip_contact_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t mode, separated, sticking, sliding;
  uint32_t radial_return_applied, energy_accounting_valid, local_contact_only;
  uint32_t whole_grasp_stability_proven;
  uint32_t continuum_contact_proven, controller_authorized, collision_free;
  uint32_t safety_authorized, hardware_approved, deployment_authorized;
  uint32_t runtime_active, execution_authorized, reserved0;
  uint64_t evidence_hash, transition_request_id, provenance_hash;
  uint64_t input_content_identity, prior_state_identity;
  uint64_t next_state_identity, transition_certificate_id;
  double normal_force_n, tangential_force_contact_n[2];
  double friction_limit_n, trial_tangential_force_norm_n;
  double plastic_slip_increment_m;
  double prior_stored_energy_j, next_stored_energy_j;
  double normal_damping_dissipation_j, friction_dissipation_j;
  double external_work_accounted_j, energy_balance_residual_j;
  wm_stick_slip_contact_state next_state;
} wm_compliant_stick_slip_contact_certificate;

typedef struct wm_compliant_stick_slip_contact_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t mode, separated, sticking, sliding;
  uint32_t energy_accounting_valid, execution_authorized, reserved0, reserved1;
  uint64_t transition_request_id, transition_certificate_id, next_state_identity;
  double normal_force_n, tangential_force_norm_n;
  double total_dissipation_j, energy_balance_residual_j;
} wm_compliant_stick_slip_contact_summary;

WM_API uint32_t wm_step_compliant_stick_slip_contact(
    const wm_compliant_stick_slip_contact_request *,
    wm_compliant_stick_slip_contact_certificate *,
    wm_compliant_stick_slip_contact_summary *);

#ifdef __cplusplus
}
#endif
#endif
