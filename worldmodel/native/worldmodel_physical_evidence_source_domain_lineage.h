#ifndef WORLDMODEL_PHYSICAL_EVIDENCE_SOURCE_DOMAIN_LINEAGE_H
#define WORLDMODEL_PHYSICAL_EVIDENCE_SOURCE_DOMAIN_LINEAGE_H

#include "worldmodel_evidence_bound_regime_stratified_coverage.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WM_PHYSICAL_EVIDENCE_SOURCE_DOMAIN_LINEAGE_ABI_VERSION UINT32_C(138)
#define WM_PHYSICAL_EVIDENCE_SOURCE_DOMAIN_LINEAGE_COMPLETE UINT32_C(1)
#define WM_ACQUISITION_DOMAIN_REAL_HARDWARE UINT32_C(1)
#define WM_ACQUISITION_DOMAIN_SIMULATOR UINT32_C(2)
#define WM_ACQUISITION_DOMAIN_REPLAY UINT32_C(3)
#define WM_ACQUISITION_DOMAIN_SYNTHETIC_GENERATOR UINT32_C(4)
#define WM_ACQUISITION_DOMAIN_OPERATOR_DECLARATION UINT32_C(5)

typedef struct wm_physical_evidence_source_domain_record {
  uint32_t struct_size, abi_version, proposal_only, lineage_revision;
  uint32_t quantity_kind, receipt_source_kind, acquisition_domain, reserved0;
  uint64_t lineage_evidence_hash, lineage_id, lineage_provenance_hash;
  uint64_t receipt_identity, receipt_id, final_observation_identity;
  uint64_t embodiment_id, environment_id, session_id, platform_id;
  uint64_t device_or_source_id, simulator_or_generator_build_id;
  uint64_t configuration_id, seed_or_replay_id;
} wm_physical_evidence_source_domain_record;

typedef struct wm_physical_evidence_source_domain_lineage_request {
  uint32_t struct_size, abi_version, proposal_only, analysis_revision;
  uint32_t reserved0, reserved1, reserved2, reserved3;
  uint64_t analysis_evidence_hash, analysis_id, analysis_provenance_hash;
  uint64_t expected_descriptor_identity;
  uint64_t expected_receipt_identities[4];
  uint64_t expected_lineage_identities[4];
  const wm_evidence_bound_physical_regime_descriptor_certificate* descriptor;
  const wm_physical_regime_evidence_receipt* receipts;
  const wm_physical_evidence_source_domain_record* lineage_records;
} wm_physical_evidence_source_domain_lineage_request;

typedef struct wm_physical_evidence_source_domain_lineage_certificate {
  uint32_t struct_size, abi_version, accepted, status, complete, analysis_revision;
  uint32_t receipt_count, exact_receipt_pairing, observation_match;
  uint32_t source_kind_match, conditional_identity_complete;
  uint32_t unique_acquisition_domain_count, unique_environment_count;
  uint32_t unique_session_count, unique_platform_count;
  uint32_t repeated_environment, repeated_session, repeated_platform;
  uint32_t statistical_independence_proven, source_truth_proven;
  uint32_t calibration_correctness_proven, environment_complete_proven;
  uint32_t representative_domains_proven, reserved0;
  uint64_t analysis_evidence_hash, analysis_id, analysis_provenance_hash;
  uint64_t descriptor_identity, descriptor_id, evidence_bound_regime_key_identity;
  uint64_t final_observation_identity, embodiment_id, clock_domain_id;
  uint64_t observation_tick, final_evaluation_partition_id;
  uint64_t receipt_identities[4], receipt_ids[4], lineage_identities[4], lineage_ids[4];
  uint32_t receipt_source_kinds[4], acquisition_domains[4];
  uint64_t environment_ids[4], session_ids[4], platform_ids[4];
  uint64_t device_or_source_ids[4], build_ids[4], configuration_ids[4];
  uint64_t seed_or_replay_ids[4];
  wm_physical_regime_key key;
} wm_physical_evidence_source_domain_lineage_certificate;

typedef struct wm_physical_evidence_source_domain_lineage_summary {
  uint32_t struct_size, abi_version, status, accepted, complete, proposal_only;
  uint32_t receipt_count, unique_acquisition_domain_count;
  uint32_t unique_environment_count, unique_session_count, unique_platform_count;
  uint32_t repeated_environment, repeated_session, repeated_platform;
  uint32_t statistical_independence_proven, source_truth_proven;
  uint32_t calibration_correctness_proven, environment_complete_proven;
  uint32_t representative_domains_proven, controller_authorized, runtime_active;
  uint32_t hardware_approved, execution_authorized, policy_authorized, safety_authorized;
  uint64_t analysis_id, descriptor_id, evidence_bound_regime_key_identity;
  uint64_t final_observation_identity, final_evaluation_partition_id;
} wm_physical_evidence_source_domain_lineage_summary;

WM_KIN_API uint32_t wm_bind_physical_evidence_source_domains(
    const wm_physical_evidence_source_domain_lineage_request*,
    wm_physical_evidence_source_domain_lineage_certificate*,
    wm_physical_evidence_source_domain_lineage_summary*);

#ifdef __cplusplus
}
#endif
#endif
