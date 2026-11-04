#ifndef WORLDMODEL_TEMPORAL_CHANNEL_ENVELOPE_H
#define WORLDMODEL_TEMPORAL_CHANNEL_ENVELOPE_H
#include "worldmodel_calibrated_axis_transform.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_TEMPORAL_CHANNEL_ENVELOPE_ABI_VERSION UINT32_C(58)
#define WM_TEMPORAL_ENVELOPE_VALID UINT32_C(1)
#define WM_TEMPORAL_ENVELOPE_ABSTAINED UINT32_C(2)
#define WM_DURATION_UNIT_SECOND UINT32_C(1)
typedef struct wm_channel_temporal_record {
 uint32_t struct_size,abi_version,reserved0,reserved1;
 uint64_t channel_id;
 double initial_lower,initial_upper;
 double initial_rate_lower,initial_rate_upper;
 double terminal_rate_lower,terminal_rate_upper;
 double rate_limit,acceleration_limit;
} wm_channel_temporal_record;
typedef struct wm_temporal_channel_envelope_request {
 uint32_t struct_size,abi_version,proposal_only,duration_unit;
 uint64_t envelope_evidence_hash,envelope_id,envelope_provenance_hash;
 uint64_t clock_domain_id,state_sample_id;
 double duration;
 const wm_calibrated_axis_transform_request* calibration_request;
} wm_temporal_channel_envelope_request;
typedef struct wm_temporal_channel_envelope_inputs {
 uint32_t struct_size,abi_version;
 const wm_calibrated_axis_transform_inputs* calibration_inputs;
 const wm_calibrated_axis_transform_certificate* calibration_certificate;
 const wm_channel_temporal_record* channels;
 uint32_t channel_count,reserved0;
} wm_temporal_channel_envelope_inputs;
typedef struct wm_temporal_channel_envelope_certificate {
 uint32_t struct_size,abi_version,accepted,status,valid,abstained,dimension,duration_unit;
 uint64_t envelope_evidence_hash,envelope_id,envelope_provenance_hash,clock_domain_id,state_sample_id,candidate_id,action_space_id;
 double duration;
 uint64_t channel_ids[WM_MAX_ACTION_INTENT_AXES];
 double initial_lower[WM_MAX_ACTION_INTENT_AXES],initial_upper[WM_MAX_ACTION_INTENT_AXES];
 double initial_rate_lower[WM_MAX_ACTION_INTENT_AXES],initial_rate_upper[WM_MAX_ACTION_INTENT_AXES];
 double terminal_rate_lower[WM_MAX_ACTION_INTENT_AXES],terminal_rate_upper[WM_MAX_ACTION_INTENT_AXES];
 double target_lower[WM_MAX_ACTION_INTENT_AXES],target_upper[WM_MAX_ACTION_INTENT_AXES];
 double required_rate_upper[WM_MAX_ACTION_INTENT_AXES],required_acceleration_upper[WM_MAX_ACTION_INTENT_AXES];
 double rate_limits[WM_MAX_ACTION_INTENT_AXES],acceleration_limits[WM_MAX_ACTION_INTENT_AXES];
 wm_calibrated_axis_transform_certificate calibration;
} wm_temporal_channel_envelope_certificate;
typedef struct wm_temporal_channel_envelope_summary {
 uint32_t struct_size,abi_version,status,accepted,valid,abstained,proposal_only;
 uint32_t runtime_active,hardware_approved,execution_authorized,dimension,duration_unit;
 uint64_t envelope_evidence_hash,envelope_id,envelope_provenance_hash,clock_domain_id,state_sample_id,candidate_id,action_space_id;
 double duration;
} wm_temporal_channel_envelope_summary;
WM_KIN_API uint32_t wm_validate_temporal_channel_envelope(const wm_temporal_channel_envelope_request*,const wm_temporal_channel_envelope_inputs*,wm_temporal_channel_envelope_certificate*,wm_temporal_channel_envelope_summary*);
#ifdef __cplusplus
}
#endif
#endif
