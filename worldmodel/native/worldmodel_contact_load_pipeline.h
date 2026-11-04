#ifndef WORLDMODEL_CONTACT_LOAD_PIPELINE_H
#define WORLDMODEL_CONTACT_LOAD_PIPELINE_H
#include "worldmodel_compliant_contact.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_CONTACT_LOAD_PIPELINE_ABI_VERSION UINT32_C(19)
typedef struct wm_contact_body_transform {
 uint32_t struct_size,abi_version;uint64_t contact_id,body_id;
 double body_to_world[16];uint32_t body_frame,world_frame,position_unit,reserved0;
} wm_contact_body_transform;
typedef struct wm_contact_load_pipeline_request {
 uint32_t struct_size,abi_version,time_unit,proposal_only;
 uint64_t candidate_id,model_identity,trajectory_identity,input_evidence_hash;
 double timestamp_s;uint32_t require_all_contacts_stable,reserved0;
} wm_contact_load_pipeline_request;
typedef struct wm_contact_load_pipeline_inputs {
 uint32_t struct_size,abi_version;
 const wm_compliant_contact_request*compliant_request;
 const wm_compliant_contact_model*contact_models;uint32_t contact_count;
 const wm_compliant_contact_input*contact_inputs;
 const wm_compliant_contact_state*prior_contact_states;uint32_t prior_contact_count;
 const wm_coupled_impact_summary*mobility_certificate;
 const wm_contact_mode_policy*mode_policy;
 const wm_contact_mode_observation*mode_templates;
 const wm_contact_mode_state*prior_mode_states;uint32_t prior_mode_count;
 const wm_support_contact*support_geometry;uint32_t support_count;
 const wm_contact_body_transform*contact_body_transforms;uint32_t transform_count;
 const wm_floating_physical_request*physical_request;
 const wm_floating_physical_inputs*physical_inputs;
} wm_contact_load_pipeline_inputs;
typedef struct wm_contact_load_pipeline_certificate {
 uint32_t struct_size,abi_version,feasible,blocking_stage;
 uint64_t candidate_id,model_identity,trajectory_identity,input_evidence_hash;
 wm_compliant_contact_result contact_results[WM_MAX_COUPLED_CONTACTS];
 wm_compliant_contact_summary contact_summary;
 wm_contact_mode_result mode_results[WM_MAX_COUPLED_CONTACTS];
 wm_contact_mode_summary mode_summary;
 wm_contact_wrench_result derived_wrenches[WM_MAX_COUPLED_CONTACTS];
 wm_body_external_wrench external_wrenches[WM_MAX_COUPLED_CONTACTS];
 wm_floating_physical_certificate physical_certificate;
} wm_contact_load_pipeline_certificate;
typedef struct wm_contact_load_pipeline_summary {
 uint32_t struct_size,abi_version,status,feasible,blocking_stage,contact_count;
 uint32_t stable_contact_count,contact_state_advanced,downstream_state_committed,proposal_only;
 uint32_t runtime_active;
 uint32_t hardware_approved,execution_authorized;
 uint64_t candidate_id,model_identity,trajectory_identity,input_evidence_hash;
 double maximum_physics_residual,total_contact_work_j;
} wm_contact_load_pipeline_summary;
WM_KIN_API uint32_t wm_evaluate_contact_load_pipeline(
 const wm_contact_load_pipeline_request*request,
 const wm_contact_load_pipeline_inputs*inputs,
 wm_contact_load_pipeline_certificate*certificate,
 wm_compliant_contact_state*next_contact_states,uint32_t contact_state_capacity,
 wm_contact_mode_state*next_mode_states,uint32_t mode_state_capacity,
 wm_actuator_exposure_state*next_exposure_states,uint32_t exposure_capacity,
 wm_electrothermal_state*next_thermal_states,uint32_t thermal_capacity,
 wm_source_state*next_source_states,uint32_t source_capacity,
 wm_contact_load_pipeline_summary*summary);
#ifdef __cplusplus
}
#endif
#endif
