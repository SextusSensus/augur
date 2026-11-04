#ifndef WORLDMODEL_TYPED_ACTION_INTENT_H
#define WORLDMODEL_TYPED_ACTION_INTENT_H
#include "worldmodel_live_state_revalidation.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_TYPED_ACTION_INTENT_ABI_VERSION UINT32_C(55)
#define WM_MAX_ACTION_CATALOG_ENTRIES UINT32_C(32)
#define WM_MAX_ACTION_INTENT_AXES UINT32_C(32)
#define WM_ACTION_INTENT_MATERIALIZED UINT32_C(1)
#define WM_ACTION_INTENT_ABSTAINED UINT32_C(2)
#define WM_CONTROL_JOINT_POSITION UINT32_C(1)
#define WM_CONTROL_JOINT_VELOCITY UINT32_C(2)
#define WM_CONTROL_JOINT_TORQUE UINT32_C(3)
#define WM_CONTROL_GRIPPER_NORMALIZED UINT32_C(4)
#define WM_ACTION_UNIT_RADIAN UINT32_C(1)
#define WM_ACTION_UNIT_METER UINT32_C(2)
#define WM_ACTION_UNIT_RADIAN_PER_SECOND UINT32_C(3)
#define WM_ACTION_UNIT_METER_PER_SECOND UINT32_C(4)
#define WM_ACTION_UNIT_NEWTON_METER UINT32_C(5)
#define WM_ACTION_UNIT_NORMALIZED UINT32_C(6)
typedef struct wm_action_catalog_entry {
 uint32_t struct_size,abi_version,control_mode,dimension;
 uint64_t candidate_id,action_space_id,embodiment_id,schema_id,catalog_provenance_hash;
 uint32_t axis_units[WM_MAX_ACTION_INTENT_AXES];
 double values[WM_MAX_ACTION_INTENT_AXES];
} wm_action_catalog_entry;
typedef struct wm_typed_action_intent_request {
 uint32_t struct_size,abi_version,proposal_only,reserved0;
 uint64_t intent_evidence_hash,catalog_id;
 const wm_live_state_revalidation_request* revalidation_request;
} wm_typed_action_intent_request;
typedef struct wm_typed_action_intent_inputs {
 uint32_t struct_size,abi_version;
 const wm_live_state_revalidation_inputs* revalidation_inputs;
 const wm_live_state_revalidation_certificate* revalidation_certificate;
 const wm_action_catalog_entry* catalog;
 uint32_t catalog_count,reserved0;
} wm_typed_action_intent_inputs;
typedef struct wm_typed_action_intent_certificate {
 uint32_t struct_size,abi_version,accepted,status,materialized,abstained,control_mode,dimension;
 uint64_t intent_evidence_hash,catalog_id,candidate_id,action_space_id,embodiment_id,schema_id,catalog_provenance_hash;
 uint32_t axis_units[WM_MAX_ACTION_INTENT_AXES];
 double values[WM_MAX_ACTION_INTENT_AXES];
 wm_live_state_revalidation_certificate revalidation;
} wm_typed_action_intent_certificate;
typedef struct wm_typed_action_intent_summary {
 uint32_t struct_size,abi_version,status,accepted,materialized,abstained,proposal_only;
 uint32_t runtime_active,hardware_approved,execution_authorized,control_mode,dimension;
 uint64_t intent_evidence_hash,catalog_id,candidate_id,action_space_id,embodiment_id,schema_id,catalog_provenance_hash;
} wm_typed_action_intent_summary;
WM_KIN_API uint32_t wm_materialize_typed_action_intent(const wm_typed_action_intent_request*,const wm_typed_action_intent_inputs*,wm_typed_action_intent_certificate*,wm_typed_action_intent_summary*);
#ifdef __cplusplus
}
#endif
#endif
