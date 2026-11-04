#ifndef WORLDMODEL_DYNAMIC_ENVELOPE_COUPLING_H
#define WORLDMODEL_DYNAMIC_ENVELOPE_COUPLING_H
#include "worldmodel_temporal_channel_envelope.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_DYNAMIC_ENVELOPE_COUPLING_ABI_VERSION UINT32_C(59)
#define WM_DYNAMIC_ENVELOPE_VALID UINT32_C(1)
#define WM_DYNAMIC_ENVELOPE_ABSTAINED UINT32_C(2)
#define WM_FORCE_UNIT_NEWTON_METER UINT32_C(1)
#define WM_DYNAMICS_ALL_TERMS_PRESENT UINT32_C(31)
typedef struct wm_channel_dynamics_record {
 uint32_t struct_size,abi_version,force_unit,presence_mask;
 uint64_t channel_id;
 double mass_lower[WM_MAX_ACTION_INTENT_AXES],mass_upper[WM_MAX_ACTION_INTENT_AXES];
 double bias_lower,bias_upper,gravity_lower,gravity_upper,contact_lower,contact_upper,disturbance_lower,disturbance_upper;
 double force_limit_lower,force_limit_upper;
} wm_channel_dynamics_record;
typedef struct wm_dynamic_envelope_coupling_request {
 uint32_t struct_size,abi_version,proposal_only,force_unit;
 uint64_t dynamics_evidence_hash,dynamics_model_id,parameter_set_id,dynamics_provenance_hash;
 uint64_t embodiment_id,state_sample_id;
 const wm_temporal_channel_envelope_request* temporal_request;
} wm_dynamic_envelope_coupling_request;
typedef struct wm_dynamic_envelope_coupling_inputs {
 uint32_t struct_size,abi_version;
 const wm_temporal_channel_envelope_inputs* temporal_inputs;
 const wm_temporal_channel_envelope_certificate* temporal_certificate;
 const wm_channel_dynamics_record* channels;
 uint32_t channel_count,reserved0;
} wm_dynamic_envelope_coupling_inputs;
typedef struct wm_dynamic_envelope_coupling_certificate {
 uint32_t struct_size,abi_version,accepted,status,valid,abstained,dimension,force_unit;
 uint64_t dynamics_evidence_hash,dynamics_model_id,parameter_set_id,dynamics_provenance_hash,embodiment_id,state_sample_id,candidate_id,action_space_id;
 uint64_t channel_ids[WM_MAX_ACTION_INTENT_AXES];
 double mass_lower[WM_MAX_ACTION_INTENT_AXES][WM_MAX_ACTION_INTENT_AXES];
 double mass_upper[WM_MAX_ACTION_INTENT_AXES][WM_MAX_ACTION_INTENT_AXES];
 double bias_lower[WM_MAX_ACTION_INTENT_AXES],bias_upper[WM_MAX_ACTION_INTENT_AXES];
 double gravity_lower[WM_MAX_ACTION_INTENT_AXES],gravity_upper[WM_MAX_ACTION_INTENT_AXES];
 double contact_lower[WM_MAX_ACTION_INTENT_AXES],contact_upper[WM_MAX_ACTION_INTENT_AXES];
 double disturbance_lower[WM_MAX_ACTION_INTENT_AXES],disturbance_upper[WM_MAX_ACTION_INTENT_AXES];
 double force_lower[WM_MAX_ACTION_INTENT_AXES],force_upper[WM_MAX_ACTION_INTENT_AXES];
 double force_limit_lower[WM_MAX_ACTION_INTENT_AXES],force_limit_upper[WM_MAX_ACTION_INTENT_AXES];
 wm_temporal_channel_envelope_certificate temporal;
} wm_dynamic_envelope_coupling_certificate;
typedef struct wm_dynamic_envelope_coupling_summary {
 uint32_t struct_size,abi_version,status,accepted,valid,abstained,proposal_only;
 uint32_t runtime_active,hardware_approved,execution_authorized,dimension,force_unit;
 uint64_t dynamics_evidence_hash,dynamics_model_id,parameter_set_id,dynamics_provenance_hash,embodiment_id,state_sample_id,candidate_id,action_space_id;
} wm_dynamic_envelope_coupling_summary;
WM_KIN_API uint32_t wm_validate_dynamic_envelope_coupling(const wm_dynamic_envelope_coupling_request*,const wm_dynamic_envelope_coupling_inputs*,wm_dynamic_envelope_coupling_certificate*,wm_dynamic_envelope_coupling_summary*);
#ifdef __cplusplus
}
#endif
#endif
