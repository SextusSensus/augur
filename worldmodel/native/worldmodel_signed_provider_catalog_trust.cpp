#include "worldmodel_signed_provider_catalog_trust.h"
#include "worldmodel_portable_sha256.h"
#include <array>
#include <cstdint>
#include <cstring>
#include <vector>
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <bcrypt.h>
#else
#include <openssl/bn.h>
#include <openssl/core_names.h>
#include <openssl/ec.h>
#include <openssl/evp.h>
#include <openssl/param_build.h>
#endif
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_signed_provider_catalog_certificate scratch;
uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a),
             y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool sha256(const unsigned char *p, size_t n, unsigned char out[32]) {
#ifdef _WIN32
  BCRYPT_ALG_HANDLE a = nullptr;
  BCRYPT_HASH_HANDLE h = nullptr;
  DWORD os = 0, got = 0;
  std::vector<unsigned char> obj;
  bool ok =
      BCryptOpenAlgorithmProvider(&a, BCRYPT_SHA256_ALGORITHM, nullptr, 0) >=
          0 &&
      BCryptGetProperty(a, BCRYPT_OBJECT_LENGTH, reinterpret_cast<PUCHAR>(&os),
                        sizeof(os), &got, 0) >= 0;
  if (ok) {
    obj.resize(os);
    ok = BCryptCreateHash(a, &h, obj.data(), os, nullptr, 0, 0) >= 0 &&
         BCryptHashData(h, const_cast<PUCHAR>(p), static_cast<ULONG>(n), 0) >=
             0 &&
         BCryptFinishHash(h, out, 32, 0) >= 0;
  }
  if (h)
    BCryptDestroyHash(h);
  if (a)
    BCryptCloseAlgorithmProvider(a, 0);
  return ok;
#else
  std::array<unsigned char, 32> digest{};
  if (!worldmodel::crypto::sha256(p, n, digest))
    return false;
  std::memcpy(out, digest.data(), digest.size());
  return true;
#endif
}
bool verify_p256(const wm_provider_publisher_trust_key &k,
                 const unsigned char hash[32], const unsigned char sig[64]) {
#ifdef _WIN32
  BCRYPT_ALG_HANDLE a = nullptr;
  BCRYPT_KEY_HANDLE key = nullptr;
  struct Blob {
    BCRYPT_ECCKEY_BLOB h;
    unsigned char xy[64];
  } b{};
  b.h.dwMagic = BCRYPT_ECDSA_PUBLIC_P256_MAGIC;
  b.h.cbKey = 32;
  std::memcpy(b.xy, k.public_x, 32);
  std::memcpy(b.xy + 32, k.public_y, 32);
  bool ok =
      BCryptOpenAlgorithmProvider(&a, BCRYPT_ECDSA_P256_ALGORITHM, nullptr,
                                  0) >= 0 &&
      BCryptImportKeyPair(a, nullptr, BCRYPT_ECCPUBLIC_BLOB, &key,
                          reinterpret_cast<PUCHAR>(&b), sizeof(b), 0) >= 0 &&
      BCryptVerifySignature(key, nullptr, const_cast<PUCHAR>(hash), 32,
                            const_cast<PUCHAR>(sig), 64, 0) >= 0;
  if (key)
    BCryptDestroyKey(key);
  if (a)
    BCryptCloseAlgorithmProvider(a, 0);
  return ok;
#else
  unsigned char public_key[65]{};
  public_key[0] = 4;
  std::memcpy(public_key + 1, k.public_x, 32);
  std::memcpy(public_key + 33, k.public_y, 32);
  EVP_PKEY_CTX *from = EVP_PKEY_CTX_new_from_name(nullptr, "EC", nullptr);
  OSSL_PARAM_BLD *builder = OSSL_PARAM_BLD_new();
  OSSL_PARAM *params = nullptr;
  EVP_PKEY *key = nullptr;
  bool ok = from && builder &&
            OSSL_PARAM_BLD_push_utf8_string(builder, OSSL_PKEY_PARAM_GROUP_NAME,
                                            "prime256v1", 0) &&
            OSSL_PARAM_BLD_push_octet_string(builder, OSSL_PKEY_PARAM_PUB_KEY,
                                             public_key, sizeof(public_key));
  if (ok) {
    params = OSSL_PARAM_BLD_to_param(builder);
    ok = params && EVP_PKEY_fromdata_init(from) > 0 &&
         EVP_PKEY_fromdata(from, &key, EVP_PKEY_PUBLIC_KEY, params) > 0;
  }
  ECDSA_SIG *decoded = ECDSA_SIG_new();
  BIGNUM *rr = BN_bin2bn(sig, 32, nullptr);
  BIGNUM *ss = BN_bin2bn(sig + 32, 32, nullptr);
  ok = ok && decoded && rr && ss && ECDSA_SIG_set0(decoded, rr, ss) > 0;
  if (ok) {
    rr = nullptr;
    ss = nullptr;
  }
  unsigned char *der = nullptr;
  const int der_size = ok ? i2d_ECDSA_SIG(decoded, &der) : 0;
  EVP_PKEY_CTX *verify = key ? EVP_PKEY_CTX_new(key, nullptr) : nullptr;
  ok =
      ok && der_size > 0 && verify && EVP_PKEY_verify_init(verify) > 0 &&
      EVP_PKEY_CTX_set_signature_md(verify, EVP_sha256()) > 0 &&
      EVP_PKEY_verify(verify, der, static_cast<size_t>(der_size), hash, 32) > 0;
  if (rr)
    BN_free(rr);
  if (ss)
    BN_free(ss);
  OPENSSL_free(der);
  ECDSA_SIG_free(decoded);
  EVP_PKEY_CTX_free(verify);
  EVP_PKEY_free(key);
  OSSL_PARAM_free(params);
  OSSL_PARAM_BLD_free(builder);
  EVP_PKEY_CTX_free(from);
  return ok;
#endif
}
uint64_t route_id(const wm_provider_routing_request &r) {
  const uint64_t v[] = {r.evidence_hash,
                        r.evaluation_id,
                        r.provenance_hash,
                        r.expected_recovery_epoch_certificate_identity,
                        r.expected_catalog_identity,
                        r.expected_task_identity,
                        r.expected_policy_identity,
                        r.expected_router_identity,
                        r.expected_toolchain_identity,
                        r.expected_clock_identity,
                        r.expected_platform_identity};
  return cid(v, sizeof(v));
}
void summarize(const wm_signed_provider_catalog_certificate &c,
               wm_signed_provider_catalog_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 194;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.signature_verified = c.signature_verified;
  s.publisher_authorized = c.publisher_authorized;
  s.revocation_checked = c.revocation_checked;
  s.routing_complete = c.routing_complete;
  s.evaluation_id = c.evaluation_id;
  s.key_identity = c.key_identity;
  s.catalog_sequence = c.catalog_sequence;
  s.next_high_water_sequence = c.next_high_water_sequence;
  s.selected_provider_identity =
      c.routing_certificate.selected_provider_identity;
  s.selected_bundle_identity = c.routing_certificate.selected_bundle_identity;
}
} // namespace
extern "C" uint32_t wm_verify_and_route_signed_provider_catalog(
    const wm_signed_provider_catalog_request *r,
    wm_signed_provider_catalog_certificate *out,
    wm_signed_provider_catalog_summary *sum) {
  if (!r || !out || !sum || !r->manifest || !r->trust_keys || !r->revocations ||
      !r->policy || !r->routing_request)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 194 ||
      r->proposal_only != 1 || !r->revision || !r->trust_key_count ||
      r->trust_key_count > 4 || !r->revocation_count ||
      r->revocation_count > 8 || r->reserved0 || r->reserved1 ||
      !r->evidence_hash || !r->evaluation_id || !r->provenance_hash ||
      !r->current_time_ns || !r->expected_manifest_identity ||
      !r->expected_trust_store_identity ||
      !r->expected_revocation_set_identity || !r->expected_policy_identity ||
      !r->expected_routing_request_identity)
    return INVALID;
  if (overlap(out, sizeof(*out), sum, sizeof(*sum)))
    return ALIAS;
  const void *in[] = {
      r,         r->manifest,       r->trust_keys, r->revocations,
      r->policy, r->routing_request};
  const size_t sz[] = {sizeof(*r),
                       sizeof(*r->manifest),
                       sizeof(*r->trust_keys) * r->trust_key_count,
                       sizeof(*r->revocations) * r->revocation_count,
                       sizeof(*r->policy),
                       sizeof(*r->routing_request)};
  for (size_t i = 0; i < 6; ++i)
    if (overlap(out, sizeof(*out), in[i], sz[i]) ||
        overlap(sum, sizeof(*sum), in[i], sz[i]))
      return ALIAS;
  const auto &m = *r->manifest;
  const auto &p = *r->policy;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 194;
  c.accepted = 1;
  c.revision = r->revision;
  c.evidence_hash = r->evidence_hash;
  c.evaluation_id = r->evaluation_id;
  c.provenance_hash = r->provenance_hash;
  c.manifest_identity = r->expected_manifest_identity;
  c.publisher_identity = m.publisher_identity;
  c.trust_domain_identity = m.trust_domain_identity;
  c.key_identity = m.key_identity;
  c.catalog_identity = m.catalog_identity;
  c.catalog_sequence = m.catalog_sequence;
  c.previous_high_water_sequence = r->persistent_high_water_sequence;
  c.trust_store_identity = r->expected_trust_store_identity;
  c.revocation_set_identity = r->expected_revocation_set_identity;
  c.policy_identity = r->expected_policy_identity;
  c.routing_request_identity = r->expected_routing_request_identity;
  c.toolchain_identity = p.toolchain_identity;
  c.platform_identity = p.platform_identity;
  c.sealing_identity = p.sealing_identity;
  auto abstain = [&](uint32_t why) {
    c.status = WM_SIGNED_PROVIDER_TRUST_ABSTAINED;
    c.abstained = 1;
    c.abstention_reason = why;
    wm_signed_provider_catalog_summary s{};
    summarize(c, s);
    *out = c;
    *sum = s;
    return uint32_t{0};
  };
  if (cid(&m, sizeof(m)) != r->expected_manifest_identity ||
      cid(r->trust_keys, sizeof(*r->trust_keys) * r->trust_key_count) !=
          r->expected_trust_store_identity ||
      cid(r->revocations, sizeof(*r->revocations) * r->revocation_count) !=
          r->expected_revocation_set_identity ||
      cid(&p, sizeof(p)) != r->expected_policy_identity ||
      route_id(*r->routing_request) != r->expected_routing_request_identity)
    return abstain(WM_SIGNED_PROVIDER_TRUST_ABSTAIN_MALFORMED);
  if (p.struct_size != sizeof(p) || p.abi_version != 194 ||
      p.proposal_only != 1 || !p.revision || p.available > 1 ||
      p.require_signature != 1 || p.require_monotonic_sequence != 1 ||
      p.require_validity_window != 1 ||
      p.require_publisher_authorization != 1 || p.require_revocation != 1 ||
      p.network_access || p.credential_fetch || p.device_access ||
      p.actuator_access || p.controller_access || p.hardware_access ||
      p.execution_access || p.reserved0 || p.reserved1 || !p.policy_identity ||
      !p.trust_domain_identity || !p.authorized_publisher_identity ||
      !p.clock_identity ||
      p.trust_store_identity != r->expected_trust_store_identity ||
      p.revocation_set_identity != r->expected_revocation_set_identity ||
      !p.toolchain_identity || !p.platform_identity || !p.sealing_identity ||
      p.clock_identity != r->routing_request->expected_clock_identity ||
      p.toolchain_identity != r->routing_request->expected_toolchain_identity ||
      p.platform_identity != r->routing_request->expected_platform_identity)
    return abstain(WM_SIGNED_PROVIDER_TRUST_ABSTAIN_MALFORMED);
  if (!p.available)
    return abstain(WM_SIGNED_PROVIDER_TRUST_ABSTAIN_UNTRUSTED);
  if (m.struct_size != sizeof(m) || m.abi_version != 194 ||
      m.proposal_only != 1 || !m.revision ||
      m.algorithm != WM_SIGNED_PROVIDER_TRUST_ECDSA_P256_SHA256 ||
      m.signature_size != 64 || m.reserved0 || !m.provider_count ||
      m.provider_count > 8 || !m.publisher_identity ||
      !m.trust_domain_identity || !m.key_identity || !m.catalog_sequence ||
      !m.not_before_ns || m.not_after_ns <= m.not_before_ns ||
      !m.catalog_identity || m.trust_policy_identity != p.policy_identity ||
      m.clock_identity != p.clock_identity ||
      m.revocation_set_identity != r->expected_revocation_set_identity ||
      !m.sealing_identity)
    return abstain(WM_SIGNED_PROVIDER_TRUST_ABSTAIN_MALFORMED);
  const auto &rr = *r->routing_request;
  if (rr.provider_count != m.provider_count || rr.providers == nullptr ||
      rr.expected_catalog_identity != m.catalog_identity)
    return abstain(WM_SIGNED_PROVIDER_TRUST_ABSTAIN_MALFORMED);
  unsigned char catalog_hash[32]{};
  if (!sha256(reinterpret_cast<const unsigned char *>(rr.providers),
              sizeof(*rr.providers) * rr.provider_count, catalog_hash))
    return abstain(WM_SIGNED_PROVIDER_TRUST_ABSTAIN_CRYPTO);
  if (std::memcmp(catalog_hash, m.catalog_sha256, 32) != 0 ||
      cid(rr.providers, sizeof(*rr.providers) * rr.provider_count) !=
          m.catalog_identity)
    return abstain(WM_SIGNED_PROVIDER_TRUST_ABSTAIN_MALFORMED);
  std::memcpy(c.catalog_sha256, catalog_hash, 32);
  const wm_provider_publisher_trust_key *key = nullptr;
  for (uint32_t i = 0; i < r->trust_key_count; ++i) {
    const auto &k = r->trust_keys[i];
    if (k.struct_size != sizeof(k) || k.abi_version != 194 ||
        k.proposal_only != 1 || !k.revision || k.algorithm != 1 ||
        k.authorized > 1 || k.reserved0 || k.reserved1 ||
        !k.publisher_identity || !k.trust_domain_identity || !k.key_identity ||
        !k.valid_from_ns || k.valid_until_ns <= k.valid_from_ns ||
        !k.authorization_identity || !k.sealing_identity)
      return abstain(WM_SIGNED_PROVIDER_TRUST_ABSTAIN_MALFORMED);
    if (k.key_identity == m.key_identity) {
      if (key)
        return abstain(WM_SIGNED_PROVIDER_TRUST_ABSTAIN_UNTRUSTED);
      key = &k;
    }
  }
  if (!key || !key->authorized ||
      key->publisher_identity != m.publisher_identity ||
      key->publisher_identity != p.authorized_publisher_identity ||
      key->trust_domain_identity != m.trust_domain_identity ||
      key->trust_domain_identity != p.trust_domain_identity)
    return abstain(WM_SIGNED_PROVIDER_TRUST_ABSTAIN_UNTRUSTED);
  c.publisher_authorized = 1;
  c.trust_domain_authorized = 1;
  for (uint32_t i = 0; i < r->revocation_count; ++i) {
    const auto &v = r->revocations[i];
    if (v.struct_size != sizeof(v) || v.abi_version != 194 ||
        v.proposal_only != 1 || !v.revision || (v.kind != 1 && v.kind != 2) ||
        v.reserved0 || v.reserved1 || v.reserved2 || !v.subject_identity ||
        !v.effective_sequence || !v.revocation_identity || !v.sealing_identity)
      return abstain(WM_SIGNED_PROVIDER_TRUST_ABSTAIN_MALFORMED);
    if (v.kind == 1 && v.subject_identity == m.key_identity &&
        m.catalog_sequence >= v.effective_sequence)
      return abstain(WM_SIGNED_PROVIDER_TRUST_ABSTAIN_REVOKED);
  }
  c.revocation_checked = 1;
  if (r->current_time_ns < m.not_before_ns ||
      r->current_time_ns > m.not_after_ns ||
      r->current_time_ns < key->valid_from_ns ||
      r->current_time_ns > key->valid_until_ns)
    return abstain(WM_SIGNED_PROVIDER_TRUST_ABSTAIN_STALE);
  c.validity_verified = 1;
  if (m.catalog_sequence <= r->persistent_high_water_sequence) {
    c.rollback_rejected = 1;
    return abstain(WM_SIGNED_PROVIDER_TRUST_ABSTAIN_ROLLBACK);
  }
  c.next_high_water_sequence = m.catalog_sequence;
  c.key_rotated =
      r->previous_key_identity && r->previous_key_identity != m.key_identity;
  wm_signed_provider_catalog_message msg{};
  msg.struct_size = sizeof(msg);
  msg.abi_version = 194;
  msg.proposal_only = 1;
  msg.revision = m.revision;
  msg.algorithm = m.algorithm;
  msg.provider_count = m.provider_count;
  msg.publisher_identity = m.publisher_identity;
  msg.trust_domain_identity = m.trust_domain_identity;
  msg.key_identity = m.key_identity;
  msg.catalog_sequence = m.catalog_sequence;
  msg.not_before_ns = m.not_before_ns;
  msg.not_after_ns = m.not_after_ns;
  msg.catalog_identity = m.catalog_identity;
  msg.trust_policy_identity = m.trust_policy_identity;
  msg.clock_identity = m.clock_identity;
  msg.revocation_set_identity = m.revocation_set_identity;
  msg.sealing_identity = m.sealing_identity;
  std::memcpy(msg.catalog_sha256, m.catalog_sha256, 32);
  unsigned char message_hash[32]{};
  if (!sha256(reinterpret_cast<const unsigned char *>(&msg), sizeof(msg),
              message_hash))
    return abstain(WM_SIGNED_PROVIDER_TRUST_ABSTAIN_CRYPTO);
  if (!verify_p256(*key, message_hash, m.signature))
    return abstain(WM_SIGNED_PROVIDER_TRUST_ABSTAIN_UNTRUSTED);
  c.signature_verified = 1;
  for (uint32_t i = 0; i < rr.provider_count; ++i)
    for (uint32_t j = 0; j < r->revocation_count; ++j)
      if (r->revocations[j].kind == 2 &&
          r->revocations[j].subject_identity ==
              rr.providers[i].provider_identity &&
          m.catalog_sequence >= r->revocations[j].effective_sequence)
        return abstain(WM_SIGNED_PROVIDER_TRUST_ABSTAIN_REVOKED);
  wm_provider_routing_summary rs{};
  c.routing_invoked = 1;
  const uint32_t st =
      wm_route_provider_capabilities(&rr, &c.routing_certificate, &rs);
  if (st != 0 || !c.routing_certificate.accepted)
    return abstain(WM_SIGNED_PROVIDER_TRUST_ABSTAIN_ROUTING);
  c.routing_certificate_identity =
      cid(&c.routing_certificate, sizeof(c.routing_certificate));
  if (c.routing_certificate.abstained)
    return abstain(c.routing_certificate.abstention_reason ==
                           WM_PROVIDER_ROUTING_ABSTAIN_CAPACITY
                       ? WM_SIGNED_PROVIDER_TRUST_ABSTAIN_CAPACITY
                       : WM_SIGNED_PROVIDER_TRUST_ABSTAIN_ROUTING);
  c.routing_complete = c.routing_certificate.complete;
  c.status = WM_SIGNED_PROVIDER_TRUST_COMPLETE;
  c.complete = 1;
  wm_signed_provider_catalog_summary s{};
  summarize(c, s);
  *out = c;
  *sum = s;
  return 0;
}
