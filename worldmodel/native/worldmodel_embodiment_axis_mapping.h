#ifndef WORLDMODEL_EMBODIMENT_AXIS_MAPPING_H
#define WORLDMODEL_EMBODIMENT_AXIS_MAPPING_H
#include "worldmodel_typed_action_intent.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_EMBODIMENT_AXIS_MAPPING_ABI_VERSION UINT32_C(56)
#define WM_AXIS_MAPPING_VALID UINT32_C(1)
#define WM_AXIS_MAPPING_ABSTAINED UINT32_C(2)
typedef struct wm_embodiment_axis_manifest_entry {
 uint32_t struct_size,abi_version,logical_axis,control_mode;
 uint32_t native_unit,reserved0,reserved1,reserved2;
 uint64_t channel_id;
 double lower_limit,upper_limit;
} wm_embodiment_axis_manifest_entry;
typedef struct wm_embodiment_axis_mapping_request {
 uint32_t struct_size,abi_version,proposal_only,interface_revision;
 uint64_t mapping_evidence_hash,manifest_id,manifest_provenance_hash;
 uint64_t embodiment_id,schema_id;
 const wm_typed_action_intent_request* intent_request;
} wm_embodiment_axis_mapping_request;
typedef struct wm_embodiment_axis_mapping_inputs {
 uint32_t struct_size,abi_version;
 const wm_typed_action_intent_inputs* intent_inputs;
 const wm_typed_action_intent_certificate* intent_certificate;
 const wm_embodiment_axis_manifest_entry* axes;
 uint32_t axis_count,reserved0;
} wm_embodiment_axis_mapping_inputs;
typedef struct wm_embodiment_axis_mapping_certificate {
 uint32_t struct_size,abi_version,accepted,status,valid,abstained,dimension,interface_revision;
 uint64_t mapping_evidence_hash,manifest_id,manifest_provenance_hash,embodiment_id,schema_id,candidate_id,action_space_id;
 uint64_t channel_ids[WM_MAX_ACTION_INTENT_AXES];
 uint32_t axis_units[WM_MAX_ACTION_INTENT_AXES];
 double values[WM_MAX_ACTION_INTENT_AXES],lower_limits[WM_MAX_ACTION_INTENT_AXES],upper_limits[WM_MAX_ACTION_INTENT_AXES];
 wm_typed_action_intent_certificate intent;
} wm_embodiment_axis_mapping_certificate;
typedef struct wm_embodiment_axis_mapping_summary {
 uint32_t struct_size,abi_version,status,accepted,valid,abstained,proposal_only;
 uint32_t runtime_active,hardware_approved,execution_authorized,dimension,interface_revision;
 uint64_t mapping_evidence_hash,manifest_id,manifest_provenance_hash,embodiment_id,schema_id,candidate_id,action_space_id;
} wm_embodiment_axis_mapping_summary;
WM_KIN_API uint32_t wm_validate_embodiment_axis_mapping(const wm_embodiment_axis_mapping_request*,const wm_embodiment_axis_mapping_inputs*,wm_embodiment_axis_mapping_certificate*,wm_embodiment_axis_mapping_summary*);
#ifdef __cplusplus
}
#endif
#endif
