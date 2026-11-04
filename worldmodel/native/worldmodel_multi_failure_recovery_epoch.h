#ifndef WORLDMODEL_MULTI_FAILURE_RECOVERY_EPOCH_H
#define WORLDMODEL_MULTI_FAILURE_RECOVERY_EPOCH_H
#include "worldmodel_supervised_provider_restart_recovery.h"
#ifdef __cplusplus
extern "C" {
#endif

#define WM_RECOVERY_EPOCH_ABI_VERSION UINT32_C(192)
#define WM_RECOVERY_EPOCH_BOUNDARY_COUNT UINT32_C(6)
#define WM_RECOVERY_EPOCH_MAX_RECEIPTS UINT32_C(8)

#define WM_RECOVERY_BOUNDARY_PRECOMMIT UINT32_C(1)
#define WM_RECOVERY_BOUNDARY_POSTCOMMIT UINT32_C(2)
#define WM_RECOVERY_BOUNDARY_RESTORE UINT32_C(3)
#define WM_RECOVERY_BOUNDARY_REPLAY UINT32_C(4)
#define WM_RECOVERY_BOUNDARY_TERMINAL_CHECKPOINT UINT32_C(5)
#define WM_RECOVERY_BOUNDARY_SHUTDOWN UINT32_C(6)

#define WM_RECOVERY_EPOCH_COMPLETE UINT32_C(1)
#define WM_RECOVERY_EPOCH_ABSTAINED UINT32_C(2)
#define WM_RECOVERY_EPOCH_ABSTAIN_UNAVAILABLE UINT32_C(1)
#define WM_RECOVERY_EPOCH_ABSTAIN_CAPACITY UINT32_C(2)
#define WM_RECOVERY_EPOCH_ABSTAIN_BUDGET UINT32_C(3)
#define WM_RECOVERY_EPOCH_ABSTAIN_RESET UINT32_C(4)

typedef struct wm_recovery_boundary_receipt {
 uint32_t struct_size,abi_version,proposal_only,revision;
 uint32_t boundary,failed,terminated,reaped;
 uint32_t committed_steps,published_outputs,attempts,replays;
 uint32_t circuit_open,half_open_probe,probe_succeeded,reserved0;
 uint64_t old_epoch,new_epoch,provider_bundle_identity,session_identity;
 uint64_t fault_schedule_identity,logical_request_identity;
 uint64_t checkpoint_before_identity,checkpoint_after_identity;
 uint64_t receipt_identity,sealing_identity;
} wm_recovery_boundary_receipt;

typedef struct wm_presealed_recovery_epoch_policy {
 uint32_t struct_size,abi_version,proposal_only,revision;
 uint32_t available,boundary_count,max_epoch_attempts,max_epoch_replays;
 uint32_t max_lifetime_attempts,max_half_open_probes,require_strict_epoch;
 uint32_t require_terminate_reap,network_access,device_access,actuator_access;
 uint32_t controller_access,hardware_access,execution_access;
 uint32_t reserved0,reserved1,reserved2;
 uint64_t evidence_hash,policy_id,provenance_hash,sealing_identity;
 uint64_t prior_recovery_certificate_identity,provider_bundle_identity;
 uint64_t session_identity,fault_schedule_identity,epoch_authority_identity;
 uint64_t reset_decision_identity,supervisor_identity,toolchain_identity;
 uint64_t clock_identity,operating_system_policy_identity;
 uint64_t old_epoch,new_epoch,total_deadline_ms;
} wm_presealed_recovery_epoch_policy;

typedef struct wm_recovery_epoch_request {
 uint32_t struct_size,abi_version,proposal_only,revision;
 uint32_t receipt_count,receipt_capacity,reserved0,reserved1;
 uint64_t evidence_hash,evaluation_id,provenance_hash;
 uint64_t expected_prior_certificate_identity,expected_policy_identity;
 uint64_t expected_provider_bundle_identity,expected_session_identity;
 uint64_t expected_fault_schedule_identity,expected_epoch_authority_identity;
 uint64_t expected_reset_decision_identity,expected_supervisor_identity;
 uint64_t expected_toolchain_identity,expected_clock_identity;
 uint64_t expected_operating_system_policy_identity;
 const wm_provider_recovery_certificate* prior_recovery_certificate;
 const wm_presealed_recovery_epoch_policy* policy;
 const wm_recovery_boundary_receipt* receipts;
} wm_recovery_epoch_request;

typedef struct wm_recovery_epoch_certificate {
 uint32_t struct_size,abi_version,accepted,status,complete,abstained;
 uint32_t revision,abstention_reason,boundary_count,receipt_count;
 uint32_t predecessor_valid,identity_consistent,policy_valid,schedule_complete;
 uint32_t boundary_order_valid,commit_publish_valid,terminate_reap_valid;
 uint32_t epoch_budget_valid,lifetime_budget_valid,circuit_open_observed;
 uint32_t same_epoch_work_rejected,reset_authenticated,strict_epoch_advance;
 uint32_t one_half_open_probe,half_open_checkpoint_committed;
 uint32_t half_open_equivalent,circuit_closed,no_checkpoint_reuse;
 uint32_t no_request_reuse,no_duplicate_commit,no_duplicate_publish;
 uint32_t no_skipped_step,deterministic_receipts,host_survived;
 uint32_t distributed_exactly_once_proven,production_availability_proven;
 uint32_t semantic_physical_correctness_proven,realtime_guarantee_proven;
 uint32_t safety_proven,deployment_authorized,execution_authorized;
 uint32_t network_accessed,device_accessed,actuator_accessed;
 uint32_t reserved0,reserved1;
 uint64_t evidence_hash,evaluation_id,provenance_hash,prior_certificate_identity;
 uint64_t policy_identity,policy_id,provider_bundle_identity,session_identity;
 uint64_t fault_schedule_identity,epoch_authority_identity,reset_decision_identity;
 uint64_t supervisor_identity,toolchain_identity,clock_identity;
 uint64_t operating_system_policy_identity,old_epoch,new_epoch;
 uint64_t lifetime_attempts,lifetime_replays,first_checkpoint_identity;
 uint64_t terminal_checkpoint_identity,sealing_identity;
 wm_recovery_boundary_receipt receipts[WM_RECOVERY_EPOCH_MAX_RECEIPTS];
} wm_recovery_epoch_certificate;

typedef struct wm_recovery_epoch_summary {
 uint32_t struct_size,abi_version,status,accepted,complete,abstained;
 uint32_t proposal_only,abstention_reason,boundary_count,receipt_count;
 uint32_t schedule_complete,commit_publish_valid,terminate_reap_valid;
 uint32_t epoch_budget_valid,lifetime_budget_valid,circuit_open_observed;
 uint32_t reset_authenticated,strict_epoch_advance,one_half_open_probe;
 uint32_t circuit_closed,no_checkpoint_reuse,no_request_reuse;
 uint32_t no_duplicate_commit,no_duplicate_publish,no_skipped_step;
 uint32_t host_survived,production_availability_proven,safety_proven;
 uint32_t deployment_authorized,execution_authorized;
 uint64_t evaluation_id,policy_id,old_epoch,new_epoch,lifetime_attempts;
 uint64_t terminal_checkpoint_identity;
} wm_recovery_epoch_summary;

WM_KIN_API uint32_t wm_audit_multi_failure_recovery_epoch(
 const wm_recovery_epoch_request*,wm_recovery_epoch_certificate*,
 wm_recovery_epoch_summary*);
#ifdef __cplusplus
}
#endif
#endif
