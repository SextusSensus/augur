#ifndef WORLDMODEL_TRANSIENT_ENERGY_BUDGET_H
#define WORLDMODEL_TRANSIENT_ENERGY_BUDGET_H
#include "worldmodel_continuous_actuator_derating.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_TRANSIENT_ENERGY_BUDGET_ABI_VERSION UINT32_C(61)
#define WM_TRANSIENT_ENERGY_VALID UINT32_C(1)
#define WM_TRANSIENT_ENERGY_ABSTAINED UINT32_C(2)
#define WM_ENERGY_UNIT_JOULE UINT32_C(1)
typedef struct wm_channel_energy_membership {
 uint32_t struct_size,abi_version,reserved0,reserved1;
 uint64_t channel_id,bus_id,thermal_node_id;
 double conversion_lower,resistance_upper,supply_voltage_upper;
} wm_channel_energy_membership;
typedef struct wm_shared_energy_budget_record {
 uint32_t struct_size,abi_version,energy_unit,reserved0;
 uint64_t resource_id;
 double remaining_energy;
} wm_shared_energy_budget_record;
typedef struct wm_transient_energy_budget_request {
 uint32_t struct_size,abi_version,proposal_only,energy_unit;
 uint64_t budget_evidence_hash,budget_set_id,budget_provenance_hash,budget_sample_id;
 uint64_t embodiment_id,state_sample_id;
 const wm_continuous_actuator_derating_request* actuator_request;
} wm_transient_energy_budget_request;
typedef struct wm_transient_energy_budget_inputs {
 uint32_t struct_size,abi_version;
 const wm_continuous_actuator_derating_inputs* actuator_inputs;
 const wm_continuous_actuator_derating_certificate* actuator_certificate;
 const wm_channel_energy_membership* memberships;
 uint32_t membership_count,reserved0;
 const wm_shared_energy_budget_record* bus_budgets;
 uint32_t bus_budget_count,reserved1;
 const wm_shared_energy_budget_record* thermal_budgets;
 uint32_t thermal_budget_count,reserved2;
} wm_transient_energy_budget_inputs;
typedef struct wm_transient_energy_budget_certificate {
 uint32_t struct_size,abi_version,accepted,status,valid,abstained,dimension,energy_unit;
 uint32_t bus_count,thermal_count,reserved0,reserved1;
 uint64_t budget_evidence_hash,budget_set_id,budget_provenance_hash,budget_sample_id,embodiment_id,state_sample_id,candidate_id,action_space_id;
 uint64_t channel_ids[WM_MAX_ACTION_INTENT_AXES],bus_ids[WM_MAX_ACTION_INTENT_AXES],thermal_node_ids[WM_MAX_ACTION_INTENT_AXES];
 double conversion_lower[WM_MAX_ACTION_INTENT_AXES],resistance_upper[WM_MAX_ACTION_INTENT_AXES],supply_voltage_upper[WM_MAX_ACTION_INTENT_AXES];
 double required_current_upper[WM_MAX_ACTION_INTENT_AXES],electrical_energy_upper[WM_MAX_ACTION_INTENT_AXES],copper_heat_upper[WM_MAX_ACTION_INTENT_AXES];
 uint64_t bus_resource_ids[WM_MAX_ACTION_INTENT_AXES],thermal_resource_ids[WM_MAX_ACTION_INTENT_AXES];
 double bus_aggregate_upper[WM_MAX_ACTION_INTENT_AXES],bus_remaining[WM_MAX_ACTION_INTENT_AXES];
 double thermal_aggregate_upper[WM_MAX_ACTION_INTENT_AXES],thermal_remaining[WM_MAX_ACTION_INTENT_AXES];
 wm_continuous_actuator_derating_certificate actuator;
} wm_transient_energy_budget_certificate;
typedef struct wm_transient_energy_budget_summary {
 uint32_t struct_size,abi_version,status,accepted,valid,abstained,proposal_only;
 uint32_t runtime_active,hardware_approved,execution_authorized,dimension,energy_unit;
 uint64_t budget_evidence_hash,budget_set_id,budget_provenance_hash,budget_sample_id,embodiment_id,state_sample_id,candidate_id,action_space_id;
} wm_transient_energy_budget_summary;
WM_KIN_API uint32_t wm_validate_transient_energy_budget(const wm_transient_energy_budget_request*,const wm_transient_energy_budget_inputs*,wm_transient_energy_budget_certificate*,wm_transient_energy_budget_summary*);
#ifdef __cplusplus
}
#endif
#endif
