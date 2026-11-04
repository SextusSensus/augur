#ifndef WORLDMODEL_SIGNED_PROVIDER_CATALOG_TRUST_H
#define WORLDMODEL_SIGNED_PROVIDER_CATALOG_TRUST_H
#include "worldmodel_provider_capability_routing.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_SIGNED_PROVIDER_TRUST_ABI_VERSION UINT32_C(194)
#define WM_SIGNED_PROVIDER_TRUST_MAX_KEYS UINT32_C(4)
#define WM_SIGNED_PROVIDER_TRUST_MAX_REVOCATIONS UINT32_C(8)
#define WM_SIGNED_PROVIDER_TRUST_SHA256_BYTES UINT32_C(32)
#define WM_SIGNED_PROVIDER_TRUST_P256_COORD_BYTES UINT32_C(32)
#define WM_SIGNED_PROVIDER_TRUST_P256_SIGNATURE_BYTES UINT32_C(64)
#define WM_SIGNED_PROVIDER_TRUST_ECDSA_P256_SHA256 UINT32_C(1)
#define WM_SIGNED_PROVIDER_TRUST_COMPLETE UINT32_C(1)
#define WM_SIGNED_PROVIDER_TRUST_ABSTAINED UINT32_C(2)
#define WM_SIGNED_PROVIDER_TRUST_ABSTAIN_MALFORMED UINT32_C(1)
#define WM_SIGNED_PROVIDER_TRUST_ABSTAIN_UNTRUSTED UINT32_C(2)
#define WM_SIGNED_PROVIDER_TRUST_ABSTAIN_REVOKED UINT32_C(3)
#define WM_SIGNED_PROVIDER_TRUST_ABSTAIN_STALE UINT32_C(4)
#define WM_SIGNED_PROVIDER_TRUST_ABSTAIN_ROLLBACK UINT32_C(5)
#define WM_SIGNED_PROVIDER_TRUST_ABSTAIN_CAPACITY UINT32_C(6)
#define WM_SIGNED_PROVIDER_TRUST_ABSTAIN_ROUTING UINT32_C(7)
#define WM_SIGNED_PROVIDER_TRUST_ABSTAIN_CRYPTO UINT32_C(8)
#define WM_SIGNED_PROVIDER_REVOKE_KEY UINT32_C(1)
#define WM_SIGNED_PROVIDER_REVOKE_PROVIDER UINT32_C(2)

typedef struct wm_provider_publisher_trust_key {
 uint32_t struct_size,abi_version,proposal_only,revision;
 uint32_t algorithm,authorized,reserved0,reserved1;
 uint64_t publisher_identity,trust_domain_identity,key_identity;
 uint64_t valid_from_ns,valid_until_ns,authorization_identity,sealing_identity;
 unsigned char public_x[WM_SIGNED_PROVIDER_TRUST_P256_COORD_BYTES];
 unsigned char public_y[WM_SIGNED_PROVIDER_TRUST_P256_COORD_BYTES];
} wm_provider_publisher_trust_key;

typedef struct wm_provider_revocation_entry {
 uint32_t struct_size,abi_version,proposal_only,revision;
 uint32_t kind,reserved0,reserved1,reserved2;
 uint64_t subject_identity,effective_sequence,revocation_identity,sealing_identity;
} wm_provider_revocation_entry;

typedef struct wm_signed_provider_catalog_manifest {
 uint32_t struct_size,abi_version,proposal_only,revision;
 uint32_t algorithm,provider_count,signature_size,reserved0;
 uint64_t publisher_identity,trust_domain_identity,key_identity,catalog_sequence;
 uint64_t not_before_ns,not_after_ns,catalog_identity,trust_policy_identity;
 uint64_t clock_identity,revocation_set_identity,sealing_identity;
 unsigned char catalog_sha256[WM_SIGNED_PROVIDER_TRUST_SHA256_BYTES];
 unsigned char signature[WM_SIGNED_PROVIDER_TRUST_P256_SIGNATURE_BYTES];
} wm_signed_provider_catalog_manifest;

/* Exact zero-initialized bytes of this structure are SHA-256 hashed and verified. */
typedef struct wm_signed_provider_catalog_message {
 uint32_t struct_size,abi_version,proposal_only,revision;
 uint32_t algorithm,provider_count,reserved0,reserved1;
 uint64_t publisher_identity,trust_domain_identity,key_identity,catalog_sequence;
 uint64_t not_before_ns,not_after_ns,catalog_identity,trust_policy_identity;
 uint64_t clock_identity,revocation_set_identity,sealing_identity;
 unsigned char catalog_sha256[WM_SIGNED_PROVIDER_TRUST_SHA256_BYTES];
} wm_signed_provider_catalog_message;

typedef struct wm_signed_provider_trust_policy {
 uint32_t struct_size,abi_version,proposal_only,revision;
 uint32_t available,require_signature,require_monotonic_sequence;
 uint32_t require_validity_window,require_publisher_authorization;
 uint32_t require_revocation,network_access,credential_fetch;
 uint32_t device_access,actuator_access,controller_access,hardware_access;
 uint32_t execution_access,reserved0,reserved1;
 uint64_t policy_identity,trust_domain_identity,authorized_publisher_identity;
 uint64_t clock_identity,trust_store_identity,revocation_set_identity;
 uint64_t toolchain_identity,platform_identity,sealing_identity;
} wm_signed_provider_trust_policy;

typedef struct wm_signed_provider_catalog_request {
 uint32_t struct_size,abi_version,proposal_only,revision;
 uint32_t trust_key_count,revocation_count,reserved0,reserved1;
 uint64_t evidence_hash,evaluation_id,provenance_hash,current_time_ns;
 uint64_t persistent_high_water_sequence,previous_key_identity;
 uint64_t expected_manifest_identity;
 uint64_t expected_trust_store_identity,expected_revocation_set_identity;
 uint64_t expected_policy_identity,expected_routing_request_identity;
 const wm_signed_provider_catalog_manifest* manifest;
 const wm_provider_publisher_trust_key* trust_keys;
 const wm_provider_revocation_entry* revocations;
 const wm_signed_provider_trust_policy* policy;
 const wm_provider_routing_request* routing_request;
} wm_signed_provider_catalog_request;

typedef struct wm_signed_provider_catalog_certificate {
 uint32_t struct_size,abi_version,accepted,status,complete,abstained;
 uint32_t revision,abstention_reason,signature_verified,publisher_authorized;
 uint32_t trust_domain_authorized,validity_verified,rollback_rejected;
 uint32_t revocation_checked,key_rotated,routing_invoked,routing_complete;
 uint32_t network_accessed,credential_fetched,device_accessed,actuator_accessed;
 uint32_t controller_authorized,hardware_approved,execution_authorized;
 uint32_t provider_quality_proven,semantic_physical_correctness_proven;
 uint32_t safety_proven,deployment_authorized,reserved0,reserved1;
 uint64_t evidence_hash,evaluation_id,provenance_hash,manifest_identity;
 uint64_t publisher_identity,trust_domain_identity,key_identity,catalog_identity;
 uint64_t catalog_sequence,previous_high_water_sequence,next_high_water_sequence;
 uint64_t trust_store_identity,revocation_set_identity,policy_identity;
 uint64_t routing_request_identity,routing_certificate_identity;
 uint64_t toolchain_identity,platform_identity,sealing_identity;
 unsigned char catalog_sha256[WM_SIGNED_PROVIDER_TRUST_SHA256_BYTES];
 wm_provider_routing_certificate routing_certificate;
} wm_signed_provider_catalog_certificate;

typedef struct wm_signed_provider_catalog_summary {
 uint32_t struct_size,abi_version,status,accepted,complete,abstained;
 uint32_t proposal_only,abstention_reason,signature_verified;
 uint32_t publisher_authorized,revocation_checked,routing_complete;
 uint32_t execution_authorized,safety_proven,deployment_authorized,reserved0;
 uint64_t evaluation_id,key_identity,catalog_sequence,next_high_water_sequence;
 uint64_t selected_provider_identity,selected_bundle_identity;
} wm_signed_provider_catalog_summary;

WM_KIN_API uint32_t wm_verify_and_route_signed_provider_catalog(
 const wm_signed_provider_catalog_request*,wm_signed_provider_catalog_certificate*,
 wm_signed_provider_catalog_summary*);
#ifdef __cplusplus
}
#endif
#endif
