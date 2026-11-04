#ifndef WORLDMODEL_PROVIDER_CAPABILITY_ROUTING_H
#define WORLDMODEL_PROVIDER_CAPABILITY_ROUTING_H
#include "worldmodel_multi_failure_recovery_epoch.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_PROVIDER_ROUTING_ABI_VERSION UINT32_C(193)
#define WM_PROVIDER_ROUTING_MAX_PROVIDERS UINT32_C(8)
#define WM_PROVIDER_TARGET_ROBOT UINT32_C(1)
#define WM_PROVIDER_TARGET_VIRTUAL UINT32_C(2)
#define WM_PROVIDER_REJECT_UNAVAILABLE UINT32_C(1)
#define WM_PROVIDER_REJECT_QUARANTINED UINT32_C(2)
#define WM_PROVIDER_REJECT_CIRCUIT UINT32_C(4)
#define WM_PROVIDER_REJECT_STALE UINT32_C(8)
#define WM_PROVIDER_REJECT_TARGET UINT32_C(16)
#define WM_PROVIDER_REJECT_SHAPE UINT32_C(32)
#define WM_PROVIDER_REJECT_NUMERICAL UINT32_C(64)
#define WM_PROVIDER_REJECT_ACTION_MODE UINT32_C(128)
#define WM_PROVIDER_REJECT_LATENCY UINT32_C(256)
#define WM_PROVIDER_REJECT_RECOVERY UINT32_C(512)
#define WM_PROVIDER_ROUTING_COMPLETE UINT32_C(1)
#define WM_PROVIDER_ROUTING_ABSTAINED UINT32_C(2)
#define WM_PROVIDER_ROUTING_ABSTAIN_CATALOG UINT32_C(1)
#define WM_PROVIDER_ROUTING_ABSTAIN_CAPACITY UINT32_C(2)
#define WM_PROVIDER_ROUTING_ABSTAIN_NO_COMPATIBLE UINT32_C(3)

typedef struct wm_provider_capability_descriptor {
 uint32_t struct_size,abi_version,proposal_only,revision;
 uint32_t available,quarantined,circuit_open,stale;
 uint32_t target_mask,state_dimension,action_dimension,memory_dimension;
 uint32_t numerical_mode,action_mode_mask,recovery_level,reserved0;
 uint64_t provider_identity,bundle_identity,descriptor_identity,adapter_identity;
 uint64_t recovery_identity,capability_identity,latency_bound_us;
 uint64_t recovery_epoch,sealing_identity;
} wm_provider_capability_descriptor;

typedef struct wm_provider_task_requirement {
 uint32_t struct_size,abi_version,proposal_only,revision;
 uint32_t target_class,state_dimension,action_dimension,memory_dimension;
 uint32_t numerical_mode,required_action_mode_mask,min_recovery_level,reserved0;
 uint64_t task_id,task_schema_identity,max_latency_us,min_recovery_epoch;
 uint64_t sealing_identity;
} wm_provider_task_requirement;

typedef struct wm_presealed_provider_routing_policy {
 uint32_t struct_size,abi_version,proposal_only,revision;
 uint32_t available,prefer_recovery,prefer_low_latency,stable_identity_tie_break;
 uint32_t explain_all_rejections,network_access,device_access,actuator_access;
 uint32_t controller_access,hardware_access,execution_access;
 uint32_t reserved0,reserved1,reserved2;
 uint64_t evidence_hash,policy_id,provenance_hash,sealing_identity;
 uint64_t recovery_weight,latency_weight,router_identity,toolchain_identity;
 uint64_t clock_identity,platform_identity;
} wm_presealed_provider_routing_policy;

typedef struct wm_provider_routing_request {
 uint32_t struct_size,abi_version,proposal_only,revision;
 uint32_t provider_count,decision_capacity,reserved0,reserved1;
 uint64_t evidence_hash,evaluation_id,provenance_hash;
 uint64_t expected_recovery_epoch_certificate_identity;
 uint64_t expected_catalog_identity,expected_task_identity,expected_policy_identity;
 uint64_t expected_router_identity,expected_toolchain_identity;
 uint64_t expected_clock_identity,expected_platform_identity;
 const wm_recovery_epoch_certificate* recovery_epoch_certificate;
 const wm_provider_capability_descriptor* providers;
 const wm_provider_task_requirement* task;
 const wm_presealed_provider_routing_policy* policy;
} wm_provider_routing_request;

typedef struct wm_provider_routing_decision {
 uint32_t rank,eligible,rejection_mask,selected;
 uint64_t provider_identity,bundle_identity,descriptor_identity,adapter_identity;
 uint64_t recovery_identity,preference_score,decision_identity;
} wm_provider_routing_decision;

typedef struct wm_provider_routing_certificate {
 uint32_t struct_size,abi_version,accepted,status,complete,abstained;
 uint32_t revision,abstention_reason,provider_count,decision_count;
 uint32_t predecessor_valid,identity_consistent,catalog_valid,task_valid;
 uint32_t policy_valid,hard_filter_before_score,all_rejections_explained;
 uint32_t compatible_count,selected_count,stable_tie_break;
 uint32_t permutation_invariant,selected_binding_valid,no_silent_weakening;
 uint32_t network_accessed,device_accessed,actuator_accessed;
 uint32_t controller_authorized,hardware_approved,execution_authorized;
 uint32_t provider_quality_proven,semantic_physical_correctness_proven;
 uint32_t realtime_guarantee_proven,safety_proven,deployment_authorized;
 uint32_t reserved0,reserved1;
 uint64_t evidence_hash,evaluation_id,provenance_hash;
 uint64_t recovery_epoch_certificate_identity,catalog_identity,task_identity;
 uint64_t policy_identity,policy_id,router_identity,toolchain_identity;
 uint64_t clock_identity,platform_identity,selected_provider_identity;
 uint64_t selected_bundle_identity,selected_descriptor_identity;
 uint64_t selected_adapter_identity,selected_recovery_identity;
 uint64_t selected_score,sealing_identity;
 wm_provider_routing_decision decisions[WM_PROVIDER_ROUTING_MAX_PROVIDERS];
} wm_provider_routing_certificate;

typedef struct wm_provider_routing_summary {
 uint32_t struct_size,abi_version,status,accepted,complete,abstained;
 uint32_t proposal_only,abstention_reason,provider_count,compatible_count;
 uint32_t selected_count,hard_filter_before_score,all_rejections_explained;
 uint32_t stable_tie_break,permutation_invariant,selected_binding_valid;
 uint32_t execution_authorized,safety_proven,deployment_authorized;
 uint64_t evaluation_id,policy_id,selected_provider_identity;
 uint64_t selected_bundle_identity,selected_score;
} wm_provider_routing_summary;

WM_KIN_API uint32_t wm_route_provider_capabilities(const wm_provider_routing_request*,
 wm_provider_routing_certificate*,wm_provider_routing_summary*);
#ifdef __cplusplus
}
#endif
#endif
