#ifndef WORLDMODEL_CALIBRATED_AXIS_TRANSFORM_H
#define WORLDMODEL_CALIBRATED_AXIS_TRANSFORM_H
#include "worldmodel_embodiment_axis_mapping.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_CALIBRATED_AXIS_TRANSFORM_ABI_VERSION UINT32_C(57)
#define WM_CALIBRATED_AXIS_VALID UINT32_C(1)
#define WM_CALIBRATED_AXIS_ABSTAINED UINT32_C(2)
typedef struct wm_axis_calibration_record {
 uint32_t struct_size,abi_version,reserved0,reserved1;
 uint64_t channel_id;
 double scale_lower,scale_upper,offset_lower,offset_upper;
} wm_axis_calibration_record;
typedef struct wm_calibrated_axis_transform_request {
 uint32_t struct_size,abi_version,proposal_only,calibration_revision;
 uint64_t calibration_evidence_hash,calibration_set_id,calibration_provenance_hash;
 uint64_t embodiment_id,schema_id;
 const wm_embodiment_axis_mapping_request* mapping_request;
} wm_calibrated_axis_transform_request;
typedef struct wm_calibrated_axis_transform_inputs {
 uint32_t struct_size,abi_version;
 const wm_embodiment_axis_mapping_inputs* mapping_inputs;
 const wm_embodiment_axis_mapping_certificate* mapping_certificate;
 const wm_axis_calibration_record* calibrations;
 uint32_t calibration_count,reserved0;
} wm_calibrated_axis_transform_inputs;
typedef struct wm_calibrated_axis_transform_certificate {
 uint32_t struct_size,abi_version,accepted,status,valid,abstained,dimension,calibration_revision;
 uint64_t calibration_evidence_hash,calibration_set_id,calibration_provenance_hash,embodiment_id,schema_id,candidate_id,action_space_id;
 uint64_t channel_ids[WM_MAX_ACTION_INTENT_AXES];
 double calibrated_lower[WM_MAX_ACTION_INTENT_AXES],calibrated_upper[WM_MAX_ACTION_INTENT_AXES];
 double channel_lower_limits[WM_MAX_ACTION_INTENT_AXES],channel_upper_limits[WM_MAX_ACTION_INTENT_AXES];
 wm_embodiment_axis_mapping_certificate mapping;
} wm_calibrated_axis_transform_certificate;
typedef struct wm_calibrated_axis_transform_summary {
 uint32_t struct_size,abi_version,status,accepted,valid,abstained,proposal_only;
 uint32_t runtime_active,hardware_approved,execution_authorized,dimension,calibration_revision;
 uint64_t calibration_evidence_hash,calibration_set_id,calibration_provenance_hash,embodiment_id,schema_id,candidate_id,action_space_id;
} wm_calibrated_axis_transform_summary;
WM_KIN_API uint32_t wm_validate_calibrated_axis_transform(const wm_calibrated_axis_transform_request*,const wm_calibrated_axis_transform_inputs*,wm_calibrated_axis_transform_certificate*,wm_calibrated_axis_transform_summary*);
#ifdef __cplusplus
}
#endif
#endif
