#ifndef WORLDMODEL_DYNAMIC_GRASP_STABILITY_H
#define WORLDMODEL_DYNAMIC_GRASP_STABILITY_H

#include "worldmodel_polyhedral_force_closure.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_DYNAMIC_GRASP_STABILITY_ABI_VERSION UINT32_C(240)
#define WM_DYNAMIC_GRASP_STABILITY_COMPLETE UINT32_C(1)

typedef struct wm_dynamic_grasp_stability_request {
  uint32_t struct_size, abi_version, proposal_only, revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t evidence_hash, dynamic_request_id, provenance_hash, sealing_identity;
  uint64_t expected_base_force_request_identity, world_frame_id, inertia_frame_id;
  double mass_kg, inertia_com_world_kg_m2[9];
  double gravity_world_m_s2[3], linear_acceleration_world_m_s2[3];
  double angular_velocity_world_rad_s[3], angular_acceleration_world_rad_s2[3];
  const wm_polyhedral_force_closure_request *base_force_request;
} wm_dynamic_grasp_stability_request;

typedef struct wm_dynamic_grasp_stability_certificate {
  uint32_t struct_size, abi_version, accepted, status;
  uint32_t static_limit, gyroscopic_term_present, grasp_stable;
  uint32_t attachment_transition_proposed;
  uint32_t instantaneous_only, trajectory_stability_proven, compliance_modeled;
  uint32_t slip_evolution_modeled;
  uint32_t controller_authorized, collision_free, safety_authorized;
  uint32_t hardware_approved;
  uint32_t deployment_authorized, runtime_active, execution_authorized;
  uint32_t reserved0;
  uint64_t evidence_hash, dynamic_request_id, provenance_hash;
  uint64_t input_content_identity, base_force_request_identity;
  uint64_t effective_force_request_identity, dynamic_certificate_id;
  double inertial_force_world_n[3], inertial_torque_world_nm[3];
  wm_force_closure_external_wrench
      effective_wrenches[WM_FORCE_CLOSURE_MAX_SCENARIOS];
  wm_polyhedral_force_closure_certificate force_certificate;
} wm_dynamic_grasp_stability_certificate;

typedef struct wm_dynamic_grasp_stability_summary {
  uint32_t struct_size, abi_version, status, accepted;
  uint32_t static_limit, gyroscopic_term_present, grasp_stable;
  uint32_t attachment_transition_proposed;
  uint32_t execution_authorized, reserved0, reserved1, reserved2;
  uint64_t dynamic_request_id, dynamic_certificate_id;
  uint64_t force_closure_certificate_id, proposal_id;
  double maximum_scenario_utilization;
} wm_dynamic_grasp_stability_summary;

WM_API uint32_t wm_certify_dynamic_grasp_stability(
    const wm_dynamic_grasp_stability_request *,
    wm_dynamic_grasp_stability_certificate *,
    wm_dynamic_grasp_stability_summary *);

#ifdef __cplusplus
}
#endif
#endif
