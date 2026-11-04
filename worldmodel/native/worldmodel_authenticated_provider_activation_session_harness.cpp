#include "worldmodel_authenticated_provider_activation_session.h"
#include "worldmodel_authenticated_live_provider_inference.h"
#include <array>
#include <cmath>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <vector>
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <bcrypt.h>
namespace {
uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
template <class T> uint64_t id(const T &x) { return cid(&x, sizeof(x)); }
bool bytes(const std::filesystem::path &p, std::vector<unsigned char> &v) {
  std::ifstream f(p, std::ios::binary);
  if (!f)
    return false;
  f.seekg(0, std::ios::end);
  auto n = f.tellg();
  if (n <= 0)
    return false;
  v.resize(static_cast<size_t>(n));
  f.seekg(0);
  return static_cast<bool>(f.read(reinterpret_cast<char *>(v.data()), n));
}
bool sha(const void *p, size_t n, unsigned char out[32]) {
  BCRYPT_ALG_HANDLE a = nullptr;
  BCRYPT_HASH_HANDLE h = nullptr;
  DWORD os = 0, got = 0;
  std::vector<unsigned char> o;
  bool ok =
      BCryptOpenAlgorithmProvider(&a, BCRYPT_SHA256_ALGORITHM, nullptr, 0) >=
          0 &&
      BCryptGetProperty(a, BCRYPT_OBJECT_LENGTH, reinterpret_cast<PUCHAR>(&os),
                        sizeof(os), &got, 0) >= 0;
  if (ok) {
    o.resize(os);
    ok = BCryptCreateHash(a, &h, o.data(), os, nullptr, 0, 0) >= 0 &&
         BCryptHashData(
             h, const_cast<PUCHAR>(static_cast<const unsigned char *>(p)),
             static_cast<ULONG>(n), 0) >= 0 &&
         BCryptFinishHash(h, out, 32, 0) >= 0;
  }
  if (h)
    BCryptDestroyHash(h);
  if (a)
    BCryptCloseAlgorithmProvider(a, 0);
  return ok;
}
struct ProcessFixture {
  wm_presealed_portable_model_provider_plugin_descriptor descriptor{};
  wm_presealed_offline_inference_transcript_suite suite{};
  wm_presealed_offline_plugin_bundle_manifest bundle{};
  wm_offline_plugin_loader_certificate loader_cert{};
  wm_offline_plugin_loader_summary loader_sum{};
  wm_offline_plugin_loader_request loader_req{};
  wm_presealed_provider_process_launch_manifest launch{};
  wm_provider_process_request request{};
};
void build_process(ProcessFixture &x, uint32_t target,
                   const std::filesystem::path &worker,
                   const std::vector<unsigned char> &raw, uint64_t worker_id) {
  auto &d = x.descriptor;
  d.struct_size = sizeof(d);
  d.abi_version = 188;
  d.proposal_only = 1;
  d.revision = 1;
  d.plugin_available = 1;
  d.immutable_content_addressed = 1;
  d.api_major = 1;
  d.function_table_size =
      sizeof(wm_portable_model_provider_plugin_function_table);
  d.required_state_bytes = 64;
  d.caller_owned_state = 1;
  d.caller_owned_io = 1;
  d.offline_only = 1;
  d.deterministic_required = 1;
  d.state_dimension = 4;
  d.action_dimension = 4;
  d.memory_dimension = 2;
  d.numerical_mode = 1;
  d.tensor_layout = 1;
  d.descriptor_id = 531101 + target;
  d.provider_manifest_identity = 531110 + target;
  d.transcript_suite_identity = 531120 + target;
  d.plugin_binary_identity = 531130 + target;
  d.build_toolchain_identity = 531140;
  d.model_loader_identity = 531141;
  d.tensor_schema_identity = 531142;
  d.function_table_identity = 52423;
  d.evidence_hash = 531144;
  d.provenance_hash = 531145;
  d.sealing_identity = 531146;
  auto &s = x.suite;
  s.struct_size = sizeof(s);
  s.abi_version = 187;
  s.proposal_only = 1;
  s.revision = 1;
  s.step_count = 2;
  s.state_dimension = 4;
  s.action_dimension = 4;
  s.memory_dimension = 2;
  s.target_class = target;
  s.evidence_hash = 531150;
  s.suite_id = 531151 + target;
  s.provenance_hash = 531152;
  s.sealing_identity = 531153;
  s.provider_manifest_identity = d.provider_manifest_identity;
  s.adapter_manifest_identity = d.model_loader_identity;
  s.tensor_layout_identity = d.tensor_schema_identity;
  s.numerical_mode_identity = 531154;
  double memory[2] = {.5, -.5};
  for (uint32_t k = 0; k < 2; ++k) {
    auto &z = s.steps[k];
    z.step_index = k;
    z.source_state_snapshot_identity = 531160 + target * 10 + k;
    for (uint32_t i = 0; i < 4; ++i) {
      z.source_state[i] = 1.0 + k * 4 + i;
      z.expected_canonical_state[i] = z.source_state[i];
    }
    for (uint32_t i = 0; i < 2; ++i)
      z.expected_memory_in[i] = memory[i];
    for (uint32_t i = 0; i < 4; ++i) {
      z.expected_canonical_action[i] =
          .1 * z.expected_canonical_state[i] + .01 * memory[0] + i;
      z.expected_target_action[i] = z.expected_canonical_action[i];
    }
    for (uint32_t i = 0; i < 2; ++i)
      z.expected_memory_out[i] =
          memory[i] + .05 * z.expected_canonical_state[i];
    memory[0] = z.expected_memory_out[0];
    memory[1] = z.expected_memory_out[1];
  }
  auto &b = x.bundle;
  b.struct_size = sizeof(b);
  b.abi_version = 189;
  b.proposal_only = 1;
  b.revision = 1;
  b.bundle_id = 531170 + target;
  b.sealing_identity = 531171;
  auto &lc = x.loader_cert;
  lc.struct_size = sizeof(lc);
  lc.abi_version = 189;
  lc.accepted = 1;
  lc.status = 1;
  lc.complete = 1;
  lc.target_class = target;
  lc.valid_positive_load = 1;
  lc.library_unloaded = 1;
  lc.file_unchanged = 1;
  lc.evaluation_id = 531180 + target;
  lc.provider_manifest_identity = d.provider_manifest_identity;
  lc.transcript_suite_identity = id(s);
  lc.plugin_descriptor_identity = id(d);
  auto &ls = x.loader_sum;
  ls.struct_size = sizeof(ls);
  ls.abi_version = 189;
  ls.status = lc.status;
  ls.accepted = 1;
  ls.complete = 1;
  ls.target_class = target;
  ls.valid_positive_load = 1;
  ls.evaluation_id = lc.evaluation_id;
  auto &lr = x.loader_req;
  lr.struct_size = sizeof(lr);
  lr.abi_version = 189;
  lr.proposal_only = 1;
  lr.evaluation_revision = 1;
  lr.expected_provider_manifest_identity = d.provider_manifest_identity;
  lr.expected_transcript_suite_identity = id(s);
  lr.expected_plugin_descriptor_identity = id(d);
  lr.expected_bundle_manifest_identity = id(b);
  lr.plugin_descriptor = &d;
  lr.transcript_suite = &s;
  lr.bundle_manifest = &b;
  auto &m = x.launch;
  m.struct_size = sizeof(m);
  m.abi_version = 190;
  m.proposal_only = 1;
  m.revision = 1;
  m.worker_available = 1;
  m.immutable_during_session = 1;
  m.platform = 1;
  m.protocol_major = 1;
  m.endpoint_count = 2;
  m.inherit_only_declared_endpoints = 1;
  m.environment_resolution_disabled = 1;
  m.directory_search_disabled = 1;
  m.working_directory_inheritance_disabled = 1;
  m.child_process_creation_disabled = 1;
  m.breakaway_disabled = 1;
  m.kill_on_host_close_requested = 1;
  m.memory_limit_requested = 1;
  m.active_process_limit_requested = 1;
  m.ui_restrictions_requested = 1;
  m.evidence_hash = 531190;
  m.launch_manifest_id = 531191 + target;
  m.provenance_hash = 531192;
  m.sealing_identity = 531193;
  m.loader_certificate_identity = id(lc);
  m.loader_summary_identity = id(ls);
  m.provider_bundle_identity = id(b);
  m.worker_binary_identity = worker_id;
  m.protocol_identity = 531194;
  m.launcher_implementation_identity = 531195;
  m.launcher_toolchain_identity = 531196;
  m.operating_system_policy_identity = 531197;
  m.resource_policy_identity = 531198;
  m.worker_file_length = raw.size();
  m.wall_clock_timeout_ms = 3000;
  m.process_memory_limit_bytes = 64 * 1024 * 1024;
  m.message_size_limit_bytes = sizeof(wm_provider_process_message);
  m.request_count_limit = 4;
  sha(raw.data(), raw.size(), m.worker_sha256);
  const auto root = worker.parent_path().string();
  std::memcpy(m.canonical_bundle_root, root.c_str(), root.size() + 1);
  const auto rel = worker.filename().string();
  std::memcpy(m.relative_worker_path, rel.c_str(), rel.size() + 1);
  auto &q = x.request;
  q.struct_size = sizeof(q);
  q.abi_version = 190;
  q.proposal_only = 1;
  q.evaluation_revision = 1;
  q.event_capacity = 8;
  q.message_capacity = 8;
  q.evaluation_evidence_hash = 531200;
  q.evaluation_id = 531201 + target;
  q.evaluation_provenance_hash = 531202;
  q.expected_loader_certificate_identity = id(lc);
  q.expected_loader_summary_identity = id(ls);
  q.expected_launch_manifest_identity = id(m);
  q.expected_provider_bundle_identity = id(b);
  q.expected_worker_binary_identity = worker_id;
  q.expected_protocol_identity = m.protocol_identity;
  q.expected_launcher_implementation_identity =
      m.launcher_implementation_identity;
  q.expected_launcher_toolchain_identity = m.launcher_toolchain_identity;
  q.expected_operating_system_policy_identity =
      m.operating_system_policy_identity;
  q.expected_resource_policy_identity = m.resource_policy_identity;
  q.loader_certificate = &lc;
  q.loader_summary = &ls;
  q.loader_request = &lr;
  q.launch_manifest = &m;
}
struct TrustFixture {
  wm_recovery_epoch_certificate epoch{};
  wm_provider_capability_descriptor provider{};
  wm_provider_task_requirement task{};
  wm_presealed_provider_routing_policy routing_policy{};
  wm_provider_routing_request routing_request{};
  wm_provider_publisher_trust_key key{};
  wm_provider_revocation_entry revocation{};
  wm_signed_provider_trust_policy trust_policy{};
  wm_signed_provider_catalog_manifest signed_manifest{};
  wm_signed_provider_catalog_request trust_request{};
  wm_signed_provider_catalog_certificate certificate{};
  wm_signed_provider_catalog_summary summary{};
};
bool build_trust(TrustFixture &x, uint32_t target, uint64_t worker_id,
                 const ProcessFixture &pf) {
  auto &e = x.epoch;
  e.struct_size = sizeof(e);
  e.abi_version = 192;
  e.accepted = 1;
  e.status = 1;
  e.complete = 1;
  e.revision = 1;
  e.schedule_complete = 1;
  e.commit_publish_valid = 1;
  e.terminate_reap_valid = 1;
  e.reset_authenticated = 1;
  e.strict_epoch_advance = 1;
  e.one_half_open_probe = 1;
  e.half_open_checkpoint_committed = 1;
  e.half_open_equivalent = 1;
  e.circuit_closed = 1;
  e.no_checkpoint_reuse = 1;
  e.no_request_reuse = 1;
  e.no_duplicate_commit = 1;
  e.no_duplicate_publish = 1;
  e.no_skipped_step = 1;
  e.host_survived = 1;
  e.evaluation_id = 531210;
  e.old_epoch = 531211;
  e.new_epoch = 531212;
  e.terminal_checkpoint_identity = 531213;
  e.sealing_identity = 531214;
  auto &d = x.provider;
  d.struct_size = sizeof(d);
  d.abi_version = 193;
  d.proposal_only = 1;
  d.revision = 1;
  d.available = 1;
  d.target_mask = target;
  d.state_dimension = 4;
  d.action_dimension = 4;
  d.memory_dimension = 2;
  d.numerical_mode = 1;
  d.action_mode_mask = 1;
  d.recovery_level = 3;
  d.provider_identity = pf.loader_req.expected_provider_manifest_identity;
  d.bundle_identity = worker_id;
  d.descriptor_identity = pf.loader_req.expected_plugin_descriptor_identity;
  d.adapter_identity = pf.descriptor.model_loader_identity;
  d.recovery_identity = id(e);
  d.capability_identity = 531220;
  d.latency_bound_us = 500;
  d.recovery_epoch = e.new_epoch;
  d.sealing_identity = 531221;
  auto &t = x.task;
  t.struct_size = sizeof(t);
  t.abi_version = 193;
  t.proposal_only = 1;
  t.revision = 1;
  t.target_class = target;
  t.state_dimension = 4;
  t.action_dimension = 4;
  t.memory_dimension = 2;
  t.numerical_mode = 1;
  t.required_action_mode_mask = 1;
  t.min_recovery_level = 2;
  t.task_id = 531230 + target;
  t.task_schema_identity = pf.loader_req.expected_transcript_suite_identity;
  t.max_latency_us = 1000;
  t.min_recovery_epoch = 531200;
  t.sealing_identity = 531231;
  auto &p = x.routing_policy;
  p.struct_size = sizeof(p);
  p.abi_version = 193;
  p.proposal_only = 1;
  p.revision = 1;
  p.available = 1;
  p.prefer_recovery = 1;
  p.prefer_low_latency = 1;
  p.stable_identity_tie_break = 1;
  p.explain_all_rejections = 1;
  p.evidence_hash = 531240;
  p.policy_id = 531241;
  p.provenance_hash = 531242;
  p.sealing_identity = 531243;
  p.recovery_weight = 1000;
  p.latency_weight = 1;
  p.router_identity = 531244;
  p.toolchain_identity = 531245;
  p.clock_identity = 531246;
  p.platform_identity = 531247;
  auto &rq = x.routing_request;
  rq.struct_size = sizeof(rq);
  rq.abi_version = 193;
  rq.proposal_only = 1;
  rq.revision = 1;
  rq.provider_count = 1;
  rq.decision_capacity = 8;
  rq.evidence_hash = 531250;
  rq.evaluation_id = 531251 + target;
  rq.provenance_hash = 531252;
  rq.expected_recovery_epoch_certificate_identity = id(e);
  rq.expected_catalog_identity = id(d);
  rq.expected_task_identity = id(t);
  rq.expected_policy_identity = id(p);
  rq.expected_router_identity = p.router_identity;
  rq.expected_toolchain_identity = p.toolchain_identity;
  rq.expected_clock_identity = p.clock_identity;
  rq.expected_platform_identity = p.platform_identity;
  rq.recovery_epoch_certificate = &e;
  rq.providers = &d;
  rq.task = &t;
  rq.policy = &p;
  BCRYPT_ALG_HANDLE alg = nullptr;
  BCRYPT_KEY_HANDLE private_key = nullptr;
  bool ok = BCryptOpenAlgorithmProvider(&alg, BCRYPT_ECDSA_P256_ALGORITHM,
                                        nullptr, 0) >= 0 &&
            BCryptGenerateKeyPair(alg, &private_key, 256, 0) >= 0 &&
            BCryptFinalizeKeyPair(private_key, 0) >= 0;
  DWORD blob_n = 0;
  if (ok)
    ok = BCryptExportKey(private_key, nullptr, BCRYPT_ECCPUBLIC_BLOB, nullptr,
                         0, &blob_n, 0) >= 0;
  std::vector<unsigned char> blob(blob_n);
  if (ok)
    ok = BCryptExportKey(private_key, nullptr, BCRYPT_ECCPUBLIC_BLOB,
                         blob.data(), blob_n, &blob_n, 0) >= 0 &&
         blob_n == sizeof(BCRYPT_ECCKEY_BLOB) + 64;
  auto &k = x.key;
  k.struct_size = sizeof(k);
  k.abi_version = 194;
  k.proposal_only = 1;
  k.revision = 1;
  k.algorithm = 1;
  k.authorized = 1;
  k.publisher_identity = 531260;
  k.trust_domain_identity = 531261;
  k.key_identity = 531262 + target;
  k.valid_from_ns = 100;
  k.valid_until_ns = 10000;
  k.authorization_identity = 531263;
  k.sealing_identity = 531264;
  if (ok) {
    std::memcpy(k.public_x, blob.data() + sizeof(BCRYPT_ECCKEY_BLOB), 32);
    std::memcpy(k.public_y, blob.data() + sizeof(BCRYPT_ECCKEY_BLOB) + 32, 32);
  }
  auto &v = x.revocation;
  v.struct_size = sizeof(v);
  v.abi_version = 194;
  v.proposal_only = 1;
  v.revision = 1;
  v.kind = 2;
  v.subject_identity = 999999;
  v.effective_sequence = 1;
  v.revocation_identity = 531270;
  v.sealing_identity = 531271;
  auto &tp = x.trust_policy;
  tp.struct_size = sizeof(tp);
  tp.abi_version = 194;
  tp.proposal_only = 1;
  tp.revision = 1;
  tp.available = 1;
  tp.require_signature = 1;
  tp.require_monotonic_sequence = 1;
  tp.require_validity_window = 1;
  tp.require_publisher_authorization = 1;
  tp.require_revocation = 1;
  tp.policy_identity = 531280;
  tp.trust_domain_identity = k.trust_domain_identity;
  tp.authorized_publisher_identity = k.publisher_identity;
  tp.clock_identity = p.clock_identity;
  tp.trust_store_identity = id(k);
  tp.revocation_set_identity = id(v);
  tp.toolchain_identity = p.toolchain_identity;
  tp.platform_identity = p.platform_identity;
  tp.sealing_identity = 531281;
  auto &m = x.signed_manifest;
  m.struct_size = sizeof(m);
  m.abi_version = 194;
  m.proposal_only = 1;
  m.revision = 1;
  m.algorithm = 1;
  m.provider_count = 1;
  m.signature_size = 64;
  m.publisher_identity = k.publisher_identity;
  m.trust_domain_identity = k.trust_domain_identity;
  m.key_identity = k.key_identity;
  m.catalog_sequence = 10;
  m.not_before_ns = 200;
  m.not_after_ns = 9000;
  m.catalog_identity = id(d);
  m.trust_policy_identity = tp.policy_identity;
  m.clock_identity = tp.clock_identity;
  m.revocation_set_identity = tp.revocation_set_identity;
  m.sealing_identity = 531290;
  sha(&d, sizeof(d), m.catalog_sha256);
  wm_signed_provider_catalog_message msg{};
  msg.struct_size = sizeof(msg);
  msg.abi_version = 194;
  msg.proposal_only = 1;
  msg.revision = m.revision;
  msg.algorithm = m.algorithm;
  msg.provider_count = 1;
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
  unsigned char digest[32]{};
  ok = ok && sha(&msg, sizeof(msg), digest);
  DWORD sig_n = 64;
  if (ok)
    ok = BCryptSignHash(private_key, nullptr, digest, 32, m.signature, 64,
                        &sig_n, 0) >= 0 &&
         sig_n == 64;
  if (private_key)
    BCryptDestroyKey(private_key);
  if (alg)
    BCryptCloseAlgorithmProvider(alg, 0);
  auto &tr = x.trust_request;
  tr.struct_size = sizeof(tr);
  tr.abi_version = 194;
  tr.proposal_only = 1;
  tr.revision = 1;
  tr.trust_key_count = 1;
  tr.revocation_count = 1;
  tr.evidence_hash = 531300;
  tr.evaluation_id = 531301 + target;
  tr.provenance_hash = 531302;
  tr.current_time_ns = 500;
  tr.persistent_high_water_sequence = 9;
  tr.expected_manifest_identity = id(m);
  tr.expected_trust_store_identity = id(k);
  tr.expected_revocation_set_identity = id(v);
  tr.expected_policy_identity = id(tp);
  const uint64_t fields[] = {rq.evidence_hash,
                             rq.evaluation_id,
                             rq.provenance_hash,
                             rq.expected_recovery_epoch_certificate_identity,
                             rq.expected_catalog_identity,
                             rq.expected_task_identity,
                             rq.expected_policy_identity,
                             rq.expected_router_identity,
                             rq.expected_toolchain_identity,
                             rq.expected_clock_identity,
                             rq.expected_platform_identity};
  tr.expected_routing_request_identity = cid(fields, sizeof(fields));
  tr.manifest = &m;
  tr.trust_keys = &k;
  tr.revocations = &v;
  tr.policy = &tp;
  tr.routing_request = &rq;
  return ok &&
         wm_verify_and_route_signed_provider_catalog(&tr, &x.certificate,
                                                     &x.summary) == 0 &&
         x.certificate.complete;
}
void fill_activation_manifest(wm_authenticated_provider_activation_manifest &m,
                              uint32_t target, uint64_t session,
                              const std::filesystem::path &worker,
                              const std::vector<unsigned char> &raw,
                              uint64_t worker_id, const ProcessFixture &pf,
                              const TrustFixture &tf) {
  std::memset(&m, 0, sizeof(m));
  m.struct_size = sizeof(m);
  m.abi_version = 195;
  m.proposal_only = 1;
  m.revision = 1;
  m.available = 1;
  m.target_class = target;
  m.canonical_absolute_path = 1;
  m.deny_write_share = 1;
  m.deny_delete_share = 1;
  m.hold_lock_until_finalize = 1;
  m.require_process_containment = 1;
  m.require_recovery_epoch = 1;
  m.manifest_id = 531310 + target;
  m.session_identity = session;
  m.task_identity = tf.certificate.routing_certificate.task_identity;
  m.transcript_identity = pf.loader_req.expected_transcript_suite_identity;
  m.catalog_sequence = tf.certificate.catalog_sequence;
  m.minimum_catalog_sequence = m.catalog_sequence;
  m.provider_identity =
      tf.certificate.routing_certificate.selected_provider_identity;
  m.bundle_identity = worker_id;
  m.descriptor_identity =
      tf.certificate.routing_certificate.selected_descriptor_identity;
  m.adapter_identity =
      tf.certificate.routing_certificate.selected_adapter_identity;
  m.recovery_identity = id(tf.epoch);
  m.catalog_identity = tf.certificate.routing_certificate.catalog_identity;
  m.trust_certificate_identity = id(tf.certificate);
  m.process_request_identity = id(pf.request);
  m.recovery_epoch_identity = id(tf.epoch);
  m.loader_identity = 531320;
  m.containment_identity = 531321;
  m.toolchain_identity = 531322;
  m.clock_identity = 531323;
  m.platform_identity = 531324;
  m.deadline_ns = UINT64_C(5000000000);
  m.sealing_identity = 531325;
  m.expected_file_length = raw.size();
  sha(raw.data(), raw.size(), m.expected_sha256);
  const auto path = worker.string();
  std::memcpy(m.canonical_worker_path, path.c_str(), path.size() + 1);
}
struct NegativeResults {
  bool path_swap = false, wrong_digest = false, wrong_provider = false,
       wrong_task = false, stale_receipt = false, revoked_receipt = false,
       cross_session = false, reserved = false, alias = false,
       unavailable = false, process_request = false, malformed_capacity = false,
       partial_output = false, deterministic = false, trust_class = false,
       capacity_class = false, containment_class = false,
       protocol_class = false, recovery_class = false, deadline_class = false,
       provider_result_class = false;
};
NegativeResults negative_cases(const std::filesystem::path &worker,
                               const std::vector<unsigned char> &raw,
                               uint64_t worker_id) {
  NegativeResults n;
  ProcessFixture pf;
  build_process(pf, 1, worker, raw, worker_id);
  TrustFixture tf;
  if (!build_trust(tf, 1, worker_id, pf))
    return n;
  auto run = [&](wm_authenticated_provider_activation_manifest &m,
                 wm_provider_process_request *process,
                 wm_authenticated_provider_bundle_binding *out = nullptr) {
    wm_authenticated_provider_activation_begin_request q{};
    q.struct_size = sizeof(q);
    q.abi_version = 195;
    q.proposal_only = 1;
    q.revision = 1;
    q.evidence_hash = 531350;
    q.evaluation_id = 531351;
    q.provenance_hash = 531352;
    q.expected_trust_certificate_identity = id(tf.certificate);
    q.expected_manifest_identity = id(m);
    q.trust_certificate = &tf.certificate;
    q.manifest = &m;
    q.process_request = process;
    wm_authenticated_provider_bundle_binding local{};
    return wm_begin_authenticated_provider_activation(&q, out ? out : &local);
  };
  wm_authenticated_provider_activation_manifest m{};
  fill_activation_manifest(m, 1, 531501, worker, raw, worker_id, pf, tf);
  m.expected_sha256[0] ^= 1;
  wm_authenticated_provider_bundle_binding untouched{};
  std::memset(&untouched, 0xA5, sizeof(untouched));
  const auto before_untouched = untouched;
  n.wrong_digest = run(m, &pf.request, &untouched) != 0;
  n.partial_output =
      n.wrong_digest &&
      !std::memcmp(&untouched, &before_untouched, sizeof(untouched));
  fill_activation_manifest(m, 1, 531502, worker, raw, worker_id, pf, tf);
  ++m.provider_identity;
  n.wrong_provider = run(m, &pf.request) != 0;
  fill_activation_manifest(m, 1, 531503, worker, raw, worker_id, pf, tf);
  ++m.task_identity;
  n.wrong_task = run(m, &pf.request) != 0;
  fill_activation_manifest(m, 1, 531504, worker, raw, worker_id, pf, tf);
  m.minimum_catalog_sequence = m.catalog_sequence + 1;
  n.stale_receipt = run(m, &pf.request) != 0;
  fill_activation_manifest(m, 1, 531504, worker, raw, worker_id, pf, tf);
  auto revoked = tf.certificate;
  revoked.complete = 0;
  revoked.accepted = 0;
  revoked.status = 2;
  wm_authenticated_provider_activation_begin_request revokedq{};
  revokedq.struct_size = sizeof(revokedq);
  revokedq.abi_version = 195;
  revokedq.proposal_only = 1;
  revokedq.revision = 1;
  revokedq.evidence_hash = 531356;
  revokedq.evaluation_id = 531357;
  revokedq.provenance_hash = 531358;
  revokedq.expected_trust_certificate_identity = id(revoked);
  m.trust_certificate_identity = revokedq.expected_trust_certificate_identity;
  revokedq.expected_manifest_identity = id(m);
  revokedq.trust_certificate = &revoked;
  revokedq.manifest = &m;
  revokedq.process_request = &pf.request;
  wm_authenticated_provider_bundle_binding revoked_out{};
  n.revoked_receipt =
      wm_begin_authenticated_provider_activation(&revokedq, &revoked_out) != 0;
  fill_activation_manifest(m, 1, 531505, worker, raw, worker_id, pf, tf);
  m.reserved0 = 1;
  n.reserved = run(m, &pf.request) != 0;
  fill_activation_manifest(m, 1, 531506, worker, raw, worker_id, pf, tf);
  auto bad_process = pf.request;
  ++bad_process.evaluation_id;
  n.process_request = run(m, &bad_process) != 0;
  fill_activation_manifest(m, 1, 531506, worker, raw, worker_id, pf, tf);
  bad_process = pf.request;
  bad_process.event_capacity = WM_PROVIDER_PROCESS_MAX_EVENTS + 1;
  m.process_request_identity = id(bad_process);
  n.malformed_capacity = run(m, &bad_process) != 0;
  fill_activation_manifest(m, 1, 531507, worker, raw, worker_id, pf, tf);
  m.available = 0;
  wm_authenticated_provider_bundle_binding unavailable{};
  n.unavailable = run(m, &pf.request, &unavailable) == 0 &&
                  unavailable.abstained &&
                  unavailable.abstention_reason ==
                      WM_AUTHENTICATED_ACTIVATION_ABSTAIN_UNAVAILABLE;
  fill_activation_manifest(m, 1, 531508, worker, raw, worker_id, pf, tf);
  wm_authenticated_provider_activation_begin_request aliasq{};
  aliasq.struct_size = sizeof(aliasq);
  aliasq.abi_version = 195;
  aliasq.proposal_only = 1;
  aliasq.revision = 1;
  aliasq.evidence_hash = 531353;
  aliasq.evaluation_id = 531354;
  aliasq.provenance_hash = 531355;
  aliasq.expected_trust_certificate_identity = id(tf.certificate);
  aliasq.expected_manifest_identity = id(m);
  aliasq.trust_certificate = &tf.certificate;
  aliasq.manifest = &m;
  aliasq.process_request = &pf.request;
  n.alias =
      wm_begin_authenticated_provider_activation(
          &aliasq, reinterpret_cast<wm_authenticated_provider_bundle_binding *>(
                       &aliasq)) == 7;
  fill_activation_manifest(m, 1, 531509, worker, raw, worker_id, pf, tf);
  wm_authenticated_provider_bundle_binding binding{};
  if (run(m, &pf.request, &binding) == 0 && binding.complete) {
    auto second = m;
    ++second.session_identity;
    n.cross_session = run(second, &pf.request) != 0;
    wm_abort_authenticated_provider_activation(binding.activation_token);
  }
  const auto alias_path =
      worker.parent_path() /
      "worldmodel_test_provider_worker_same_bytes_alias.exe";
  if (CopyFileA(worker.string().c_str(), alias_path.string().c_str(), FALSE)) {
    fill_activation_manifest(m, 1, 531510, worker, raw, worker_id, pf, tf);
    std::memset(m.canonical_worker_path, 0, sizeof(m.canonical_worker_path));
    const auto p = alias_path.string();
    std::memcpy(m.canonical_worker_path, p.c_str(), p.size() + 1);
    n.path_swap = run(m, &pf.request) != 0;
    DeleteFileA(alias_path.string().c_str());
  }
  auto classify = [&](uint32_t expected, uint32_t kind, uint64_t session) {
    fill_activation_manifest(m, 1, session, worker, raw, worker_id, pf, tf);
    wm_authenticated_provider_bundle_binding b{};
    if (run(m, &pf.request, &b) != 0 || !b.complete)
      return false;
    wm_provider_process_certificate pc{};
    pc.struct_size = sizeof(pc);
    pc.abi_version = 190;
    pc.accepted = 1;
    pc.complete = 1;
    pc.launch_manifest_valid = 1;
    pc.path_policy_valid = 1;
    pc.worker_launched = 1;
    pc.ready_received = 1;
    pc.request_sent = 1;
    pc.response_received = 1;
    pc.transcript_reproduced = 1;
    pc.shutdown_sent = 1;
    pc.worker_exited = 1;
    pc.worker_reaped = 1;
    pc.terminated_exactly_once = 1;
    pc.host_survived = 1;
    pc.protocol_valid = 1;
    pc.no_ambient_handle_inheritance = 1;
    pc.kill_on_host_close_applied = 1;
    pc.memory_limit_applied = 1;
    pc.active_process_limit_applied = 1;
    pc.ui_restrictions_applied = 1;
    pc.worker_binary_identity = worker_id;
    pc.process_identity = session + 100;
    wm_provider_process_summary ps{};
    ps.struct_size = sizeof(ps);
    ps.abi_version = 190;
    ps.accepted = 1;
    ps.complete = 1;
    auto ec = tf.epoch;
    if (kind == 1)
      ++pc.worker_binary_identity;
    else if (kind == 3) {
      pc.abstained = 1;
      pc.abstention_reason = WM_PROVIDER_PROCESS_ABSTAIN_CAPACITY;
    } else if (kind == 4)
      pc.complete = 0;
    else if (kind == 5)
      pc.protocol_valid = 0;
    else if (kind == 6)
      ec.no_request_reuse = 0;
    else if (kind == 7) {
      pc.abstained = 1;
      pc.abstention_reason = WM_PROVIDER_PROCESS_ABSTAIN_TIMEOUT;
    } else if (kind == 8)
      pc.transcript_reproduced = 0;
    wm_authenticated_provider_activation_finish_request fq{};
    fq.struct_size = sizeof(fq);
    fq.abi_version = 195;
    fq.proposal_only = 1;
    fq.revision = 1;
    fq.evidence_hash = 531360;
    fq.evaluation_id = session + 1;
    fq.provenance_hash = 531361;
    fq.activation_token = b.activation_token;
    fq.expected_binding_identity = id(b);
    fq.expected_manifest_identity = id(m);
    fq.expected_process_certificate_identity = id(pc);
    fq.expected_process_summary_identity = id(ps);
    fq.expected_process_request_identity = id(pf.request);
    fq.expected_recovery_epoch_identity = id(ec);
    fq.binding = &b;
    fq.manifest = &m;
    fq.process_certificate = &pc;
    fq.process_summary = &ps;
    fq.process_request = &pf.request;
    fq.recovery_epoch_certificate = &ec;
    wm_authenticated_provider_activation_certificate c{};
    wm_authenticated_provider_activation_summary s{};
    const bool called =
        wm_finish_authenticated_provider_activation(&fq, &c, &s) == 0;
    if (!called)
      wm_abort_authenticated_provider_activation(b.activation_token);
    return called && c.abstained && c.abstention_reason == expected &&
           c.lock_closed_exactly_once;
  };
  n.trust_class =
      classify(WM_AUTHENTICATED_ACTIVATION_ABSTAIN_TRUST, 1, 531520);
  n.capacity_class =
      classify(WM_AUTHENTICATED_ACTIVATION_ABSTAIN_CAPACITY, 3, 531521);
  n.containment_class =
      classify(WM_AUTHENTICATED_ACTIVATION_ABSTAIN_CONTAINMENT, 4, 531522);
  n.protocol_class =
      classify(WM_AUTHENTICATED_ACTIVATION_ABSTAIN_PROTOCOL, 5, 531523);
  n.recovery_class =
      classify(WM_AUTHENTICATED_ACTIVATION_ABSTAIN_RECOVERY, 6, 531524);
  n.deadline_class =
      classify(WM_AUTHENTICATED_ACTIVATION_ABSTAIN_DEADLINE, 7, 531525);
  n.provider_result_class =
      classify(WM_AUTHENTICATED_ACTIVATION_ABSTAIN_PROVIDER_RESULT, 8, 531526);
  auto positive_receipt =
      [&](wm_authenticated_provider_activation_certificate &c,
          wm_authenticated_provider_activation_summary &s) {
        fill_activation_manifest(m, 1, 531540, worker, raw, worker_id, pf, tf);
        wm_authenticated_provider_bundle_binding b{};
        if (run(m, &pf.request, &b) != 0 || !b.complete)
          return false;
        wm_provider_process_certificate pc{};
        pc.struct_size = sizeof(pc);
        pc.abi_version = 190;
        pc.accepted = 1;
        pc.complete = 1;
        pc.launch_manifest_valid = 1;
        pc.path_policy_valid = 1;
        pc.worker_launched = 1;
        pc.ready_received = 1;
        pc.request_sent = 1;
        pc.response_received = 1;
        pc.transcript_reproduced = 1;
        pc.shutdown_sent = 1;
        pc.worker_exited = 1;
        pc.worker_reaped = 1;
        pc.terminated_exactly_once = 1;
        pc.host_survived = 1;
        pc.protocol_valid = 1;
        pc.no_ambient_handle_inheritance = 1;
        pc.kill_on_host_close_applied = 1;
        pc.memory_limit_applied = 1;
        pc.active_process_limit_applied = 1;
        pc.ui_restrictions_applied = 1;
        pc.worker_binary_identity = worker_id;
        pc.process_identity = 531541;
        wm_provider_process_summary ps{};
        ps.struct_size = sizeof(ps);
        ps.abi_version = 190;
        ps.accepted = 1;
        ps.complete = 1;
        wm_authenticated_provider_activation_finish_request fq{};
        fq.struct_size = sizeof(fq);
        fq.abi_version = 195;
        fq.proposal_only = 1;
        fq.revision = 1;
        fq.evidence_hash = 531542;
        fq.evaluation_id = 531543;
        fq.provenance_hash = 531544;
        fq.activation_token = b.activation_token;
        fq.expected_binding_identity = id(b);
        fq.expected_manifest_identity = id(m);
        fq.expected_process_certificate_identity = id(pc);
        fq.expected_process_summary_identity = id(ps);
        fq.expected_process_request_identity = id(pf.request);
        fq.expected_recovery_epoch_identity = id(tf.epoch);
        fq.binding = &b;
        fq.manifest = &m;
        fq.process_certificate = &pc;
        fq.process_summary = &ps;
        fq.process_request = &pf.request;
        fq.recovery_epoch_certificate = &tf.epoch;
        const bool ok =
            wm_finish_authenticated_provider_activation(&fq, &c, &s) == 0 &&
            c.complete;
        if (!ok && b.activation_token)
          wm_abort_authenticated_provider_activation(b.activation_token);
        return ok;
      };
  wm_authenticated_provider_activation_certificate c1{}, c2{};
  wm_authenticated_provider_activation_summary s1{}, s2{};
  n.deterministic = positive_receipt(c1, s1) && positive_receipt(c2, s2) &&
                    !std::memcmp(&c1, &c2, sizeof(c1)) &&
                    !std::memcmp(&s1, &s2, sizeof(s1));
  return n;
}
struct Run {
  bool complete = false, locked = false;
  wm_authenticated_provider_activation_certificate cert{};
  wm_authenticated_provider_activation_manifest manifest{};
  wm_provider_process_certificate process{};
};
Run activate(uint32_t target, uint64_t session,
             const std::filesystem::path &worker,
             const std::vector<unsigned char> &raw, uint64_t worker_id) {
  Run z;
  ProcessFixture pf;
  build_process(pf, target, worker, raw, worker_id);
  TrustFixture tf;
  if (!build_trust(tf, target, worker_id, pf))
    return z;
  auto &m = z.manifest;
  m.struct_size = sizeof(m);
  m.abi_version = 195;
  m.proposal_only = 1;
  m.revision = 1;
  m.available = 1;
  m.target_class = target;
  m.canonical_absolute_path = 1;
  m.deny_write_share = 1;
  m.deny_delete_share = 1;
  m.hold_lock_until_finalize = 1;
  m.require_process_containment = 1;
  m.require_recovery_epoch = 1;
  m.manifest_id = 531310 + target;
  m.session_identity = session;
  m.task_identity = tf.certificate.routing_certificate.task_identity;
  m.transcript_identity = pf.loader_req.expected_transcript_suite_identity;
  m.catalog_sequence = tf.certificate.catalog_sequence;
  m.minimum_catalog_sequence = m.catalog_sequence;
  m.provider_identity =
      tf.certificate.routing_certificate.selected_provider_identity;
  m.bundle_identity = worker_id;
  m.descriptor_identity =
      tf.certificate.routing_certificate.selected_descriptor_identity;
  m.adapter_identity =
      tf.certificate.routing_certificate.selected_adapter_identity;
  m.recovery_identity = id(tf.epoch);
  m.catalog_identity = tf.certificate.routing_certificate.catalog_identity;
  m.trust_certificate_identity = id(tf.certificate);
  m.process_request_identity = id(pf.request);
  m.recovery_epoch_identity = id(tf.epoch);
  m.loader_identity = 531320;
  m.containment_identity = 531321;
  m.toolchain_identity = 531322;
  m.clock_identity = 531323;
  m.platform_identity = 531324;
  m.deadline_ns = UINT64_C(5000000000);
  m.sealing_identity = 531325;
  m.expected_file_length = raw.size();
  sha(raw.data(), raw.size(), m.expected_sha256);
  const auto path = worker.string();
  std::memcpy(m.canonical_worker_path, path.c_str(), path.size() + 1);
  wm_authenticated_provider_activation_begin_request bq{};
  bq.struct_size = sizeof(bq);
  bq.abi_version = 195;
  bq.proposal_only = 1;
  bq.revision = 1;
  bq.evidence_hash = 531330;
  bq.evaluation_id = session + 1;
  bq.provenance_hash = 531331;
  bq.expected_trust_certificate_identity = id(tf.certificate);
  bq.expected_manifest_identity = id(m);
  bq.trust_certificate = &tf.certificate;
  bq.manifest = &m;
  bq.process_request = &pf.request;
  wm_authenticated_provider_bundle_binding binding{};
  if (wm_begin_authenticated_provider_activation(&bq, &binding) != 0 ||
      !binding.complete)
    return z;
  HANDLE blocked =
      CreateFileA(path.c_str(), GENERIC_WRITE | DELETE,
                  FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                  nullptr, OPEN_EXISTING, 0, nullptr);
  z.locked = blocked == INVALID_HANDLE_VALUE;
  if (blocked != INVALID_HANDLE_VALUE)
    CloseHandle(blocked);
  wm_provider_process_summary ps{};
  if (wm_run_out_of_process_provider(&pf.request, &z.process, &ps) != 0) {
    wm_abort_authenticated_provider_activation(binding.activation_token);
    return z;
  }
  wm_authenticated_provider_activation_finish_request fq{};
  fq.struct_size = sizeof(fq);
  fq.abi_version = 195;
  fq.proposal_only = 1;
  fq.revision = 1;
  fq.evidence_hash = 531340;
  fq.evaluation_id = session + 2;
  fq.provenance_hash = 531341;
  fq.activation_token = binding.activation_token;
  fq.expected_binding_identity = id(binding);
  fq.expected_manifest_identity = id(m);
  fq.expected_process_certificate_identity = id(z.process);
  fq.expected_process_summary_identity = id(ps);
  fq.expected_process_request_identity = id(pf.request);
  fq.expected_recovery_epoch_identity = id(tf.epoch);
  fq.binding = &binding;
  fq.manifest = &m;
  fq.process_certificate = &z.process;
  fq.process_summary = &ps;
  fq.process_request = &pf.request;
  fq.recovery_epoch_certificate = &tf.epoch;
  wm_authenticated_provider_activation_summary as{};
  z.complete =
      wm_finish_authenticated_provider_activation(&fq, &z.cert, &as) == 0 &&
      z.cert.complete && z.locked;
  return z;
}

bool live_activate(uint32_t target, uint64_t session,
                   const std::filesystem::path &worker,
                   const std::vector<unsigned char> &raw,
                   uint64_t worker_id) {
  ProcessFixture pf;
  build_process(pf, target, worker, raw, worker_id);
  TrustFixture tf;
  if (!build_trust(tf, target, worker_id, pf))
    return false;
  wm_authenticated_provider_activation_manifest manifest{};
  fill_activation_manifest(manifest, target, session, worker, raw, worker_id,
                           pf, tf);
  wm_authenticated_provider_activation_begin_request begin{};
  begin.struct_size = sizeof(begin);
  begin.abi_version = 195;
  begin.proposal_only = 1;
  begin.revision = 1;
  begin.evidence_hash = 535110;
  begin.evaluation_id = session + 1;
  begin.provenance_hash = 535111;
  begin.expected_trust_certificate_identity = id(tf.certificate);
  begin.expected_manifest_identity = id(manifest);
  begin.trust_certificate = &tf.certificate;
  begin.manifest = &manifest;
  begin.process_request = &pf.request;
  wm_authenticated_provider_bundle_binding binding{};
  if (wm_begin_authenticated_provider_activation(&begin, &binding) != 0 ||
      !binding.complete)
    return false;

  wm_canonical_provider_state_tensor_certificate tensor{};
  tensor.struct_size = sizeof(tensor);
  tensor.abi_version = 197;
  tensor.accepted = 1;
  tensor.status = WM_PROVIDER_STATE_TENSOR_MATERIALIZED;
  tensor.materialized = 1;
  tensor.revision = 1;
  tensor.state_dimension = 4;
  tensor.memory_dimension = 2;
  tensor.mapped_feature_count = 4;
  tensor.exact_channel_identity = 1;
  tensor.affine_transform_verified = 1;
  tensor.finite_output = 1;
  tensor.canonical_tensor_order = 1;
  tensor.evidence_hash = 535120;
  tensor.materialization_id = session + 2;
  tensor.provenance_hash = 535121;
  tensor.ingress_identity = 535122;
  tensor.ingress_id = 535123;
  tensor.schema_identity = pf.descriptor.tensor_schema_identity;
  tensor.schema_id = 535124;
  tensor.provider_input.struct_size = sizeof(tensor.provider_input);
  tensor.provider_input.state_dimension = 4;
  tensor.provider_input.memory_dimension = 2;
  tensor.provider_input.step_index = 97;
  tensor.provider_input.canonical_state[0] = -8.125;
  tensor.provider_input.canonical_state[1] = 3.75;
  tensor.provider_input.canonical_state[2] = 0.0625;
  tensor.provider_input.canonical_state[3] = 41.5;
  tensor.provider_input.memory_in[0] = 0.375;
  tensor.provider_input.memory_in[1] = -0.625;
  tensor.input_content_identity = id(tensor.provider_input);

  wm_canonical_live_action_schema action_schema{};
  action_schema.struct_size = sizeof(action_schema);
  action_schema.abi_version = 198;
  action_schema.proposal_only = 1;
  action_schema.revision = 1;
  action_schema.action_dimension = 4;
  action_schema.numerical_mode = WM_OFFLINE_INFERENCE_NUMERICAL_BINARY64;
  action_schema.tensor_layout = WM_OFFLINE_INFERENCE_LAYOUT_DENSE_ROW_MAJOR;
  action_schema.evidence_hash = 535130;
  action_schema.schema_id = session + 3;
  action_schema.provenance_hash = 535131;
  action_schema.sealing_identity = 535132;
  for (uint32_t i = 0; i < action_schema.action_dimension; ++i) {
    auto &coordinate = action_schema.coordinates[i];
    coordinate.struct_size = sizeof(coordinate);
    coordinate.abi_version = 198;
    coordinate.action_index = i;
    coordinate.action_kind = target == 1 ? WM_LIVE_ACTION_KIND_VELOCITY
                                         : WM_LIVE_ACTION_KIND_VIRTUAL_CONTROL;
    coordinate.entity_kind = 1;
    coordinate.component_index = i;
    coordinate.unit = 1;
    coordinate.entity_id = 535140 + i;
    coordinate.coordinate_id = 535150 + i;
    coordinate.lower_bound = -1000;
    coordinate.upper_bound = 1000;
  }

  wm_authenticated_live_provider_inference_request request{};
  request.struct_size = sizeof(request);
  request.abi_version = 198;
  request.proposal_only = 1;
  request.revision = 1;
  request.target_class = target;
  request.evidence_hash = 535160;
  request.inference_id = session + 4;
  request.provenance_hash = 535161;
  request.session_identity = session;
  request.request_identity = session + 5;
  request.request_sequence = target + 10;
  request.expected_tensor_identity = id(tensor);
  request.expected_action_schema_identity = id(action_schema);
  request.expected_binding_identity = id(binding);
  request.expected_manifest_identity = id(manifest);
  request.expected_process_request_identity = id(pf.request);
  request.expected_plugin_descriptor_identity = id(pf.descriptor);
  request.tensor = &tensor;
  request.action_schema = &action_schema;
  request.binding = &binding;
  request.activation_manifest = &manifest;
  request.process_request = &pf.request;
  auto malformed = request;
  malformed.reserved0 = 1;
  wm_authenticated_live_provider_inference_certificate untouched{};
  wm_authenticated_live_provider_inference_summary untouched_summary{};
  std::memset(&untouched, 0xA5, sizeof(untouched));
  std::memset(&untouched_summary, 0x5A, sizeof(untouched_summary));
  const auto untouched_before = untouched;
  const auto untouched_summary_before = untouched_summary;
  const bool malformed_atomic =
      wm_run_authenticated_live_provider_inference(
          &malformed, &untouched, &untouched_summary) != 0 &&
      !std::memcmp(&untouched, &untouched_before, sizeof(untouched)) &&
      !std::memcmp(&untouched_summary, &untouched_summary_before,
                   sizeof(untouched_summary));
  alignas(wm_authenticated_live_provider_inference_certificate)
      unsigned char alias_buffer[sizeof(
          wm_authenticated_live_provider_inference_certificate)]{};
  const bool alias_rejected =
      wm_run_authenticated_live_provider_inference(
          &request,
          reinterpret_cast<wm_authenticated_live_provider_inference_certificate *>(
              alias_buffer),
          reinterpret_cast<wm_authenticated_live_provider_inference_summary *>(
              alias_buffer)) == 7;
  wm_authenticated_live_provider_inference_certificate certificate{};
  wm_authenticated_live_provider_inference_summary summary{};
  const uint32_t code = wm_run_authenticated_live_provider_inference(
      &request, &certificate, &summary);
  bool values = true;
  for (uint32_t i = 0; i < 4; ++i)
    values = values &&
             std::fabs(certificate.proposal.canonical_action[i] -
                       (.1 * tensor.provider_input.canonical_state[i] +
                        .01 * tensor.provider_input.memory_in[0] + i)) < 1e-12;
  const bool authority = !certificate.controller_authorized &&
                         !certificate.hardware_approved &&
                         !certificate.execution_authorized &&
                         !certificate.provider_quality_proven &&
                         !certificate.physical_correctness_proven &&
                         !certificate.realtime_guarantee_proven &&
                         !certificate.safety_proven &&
                         !certificate.deployment_authorized;
  const bool consumed =
      wm_abort_authenticated_provider_activation(binding.activation_token) != 0;
  return malformed_atomic && alias_rejected && code == 0 &&
         certificate.complete && summary.complete &&
         certificate.exact_worker_used && certificate.worker_reaped &&
         certificate.lock_closed_exactly_once && certificate.finite_result &&
         certificate.canonical_unused_zero && values && authority && consumed;
}
} // namespace
int main(int argc, char **argv) {
  if (argc != 2)
    return 2;
  std::filesystem::path worker = std::filesystem::weakly_canonical(argv[1]);
  std::vector<unsigned char> raw;
  if (!bytes(worker, raw))
    return 3;
  const uint64_t wid = cid(raw.data(), raw.size());
  Run robot = activate(1, 531401, worker, raw, wid),
      virtual_run = activate(2, 531402, worker, raw, wid),
      repeat = activate(1, 531403, worker, raw, wid);
  const NegativeResults negative = negative_cases(worker, raw, wid);
  const bool live_robot = live_activate(1, 535401, worker, raw, wid);
  const bool live_virtual = live_activate(2, 535402, worker, raw, wid);
  std::cerr << "robot process flags ready=" << robot.process.ready_received
            << " request=" << robot.process.request_sent
            << " response=" << robot.process.response_received
            << " protocol=" << robot.process.protocol_valid
            << " messages_sent=" << robot.process.messages_sent
            << " messages_received=" << robot.process.messages_received
            << " worker_exited=" << robot.process.worker_exited << '\n';
  const bool tuple = robot.cert.selected_tuple_bound && robot.cert.task_bound;
  const bool recovery =
      robot.cert.checkpoint_commit_valid && robot.cert.replay_boundary_valid &&
      robot.cert.recovery_epoch_valid && robot.cert.publication_after_commit &&
      robot.cert.no_duplicate_publication;
  const bool closed = robot.cert.lock_closed_exactly_once &&
                      virtual_run.cert.lock_closed_exactly_once &&
                      repeat.cert.lock_closed_exactly_once;
  const bool authority =
      !robot.cert.network_accessed && !robot.cert.device_accessed &&
      !robot.cert.actuator_accessed && !robot.cert.controller_authorized &&
      !robot.cert.hardware_approved && !robot.cert.execution_authorized &&
      !robot.cert.provider_quality_proven &&
      !robot.cert.semantic_physical_correctness_proven &&
      !robot.cert.realtime_guarantee_proven && !robot.cert.safety_proven &&
      !robot.cert.deployment_authorized;
  const bool taxonomy = negative.unavailable && negative.trust_class &&
                        negative.capacity_class && negative.containment_class &&
                        negative.protocol_class && negative.recovery_class &&
                        negative.deadline_class &&
                        negative.provider_result_class;
  const bool adversarial =
      negative.path_swap && negative.wrong_digest && negative.wrong_provider &&
      negative.wrong_task && negative.stale_receipt &&
      negative.revoked_receipt && negative.cross_session && negative.reserved &&
      negative.alias && negative.process_request &&
      negative.malformed_capacity && negative.partial_output &&
      negative.deterministic && taxonomy;
  const bool pass = robot.complete && virtual_run.complete && repeat.complete &&
                    live_robot && live_virtual &&
                    robot.locked && virtual_run.locked && tuple && recovery &&
                    closed && authority && adversarial;
  std::cout
      << "{\"round\":531,\"result\":\"" << (pass ? "PASS" : "FAIL")
      << "\",\"gates\":{\"robot_authenticated_locked_process_session\":"
      << (robot.complete ? "true" : "false")
      << ",\"virtual_authenticated_locked_process_session\":"
      << (virtual_run.complete ? "true" : "false")
      << ",\"robot_unknown_input_live_proposal\":"
      << (live_robot ? "true" : "false")
      << ",\"virtual_unknown_input_live_proposal\":"
      << (live_virtual ? "true" : "false")
      << ",\"write_delete_substitution_blocked\":"
      << ((robot.locked && virtual_run.locked) ? "true" : "false")
      << ",\"selected_tuple_and_task_bound\":" << (tuple ? "true" : "false")
      << ",\"checkpoint_replay_epoch_boundaries\":"
      << (recovery ? "true" : "false")
      << ",\"path_swap_rejected\":" << (negative.path_swap ? "true" : "false")
      << ",\"wrong_digest_rejected\":"
      << (negative.wrong_digest ? "true" : "false")
      << ",\"wrong_provider_rejected\":"
      << (negative.wrong_provider ? "true" : "false")
      << ",\"wrong_task_rejected\":" << (negative.wrong_task ? "true" : "false")
      << ",\"stale_receipt_rejected\":"
      << (negative.stale_receipt ? "true" : "false")
      << ",\"cross_session_reuse_rejected\":"
      << (negative.cross_session ? "true" : "false")
      << ",\"process_request_substitution_rejected\":"
      << (negative.process_request ? "true" : "false")
      << ",\"reserved_field_rejected\":"
      << (negative.reserved ? "true" : "false")
      << ",\"output_alias_rejected\":" << (negative.alias ? "true" : "false")
      << ",\"malformed_capacity_rejected\":"
      << (negative.malformed_capacity ? "true" : "false")
      << ",\"partial_output_unchanged\":"
      << (negative.partial_output ? "true" : "false")
      << ",\"receipt_byte_deterministic\":"
      << (negative.deterministic ? "true" : "false")
      << ",\"all_abstention_classes_distinct\":"
      << (taxonomy ? "true" : "false")
      << ",\"lock_closed_exactly_once\":" << (closed ? "true" : "false")
      << ",\"no_authority_overclaim\":" << (authority ? "true" : "false")
      << "},\"abstention_classes\":{\"trust\":"
      << (negative.trust_class ? "true" : "false")
      << ",\"availability\":" << (negative.unavailable ? "true" : "false")
      << ",\"capacity\":" << (negative.capacity_class ? "true" : "false")
      << ",\"containment\":" << (negative.containment_class ? "true" : "false")
      << ",\"protocol\":" << (negative.protocol_class ? "true" : "false")
      << ",\"recovery\":" << (negative.recovery_class ? "true" : "false")
      << ",\"deadline\":" << (negative.deadline_class ? "true" : "false")
      << ",\"provider_result\":"
      << (negative.provider_result_class ? "true" : "false")
      << "},\"robot\":{\"provider\":" << robot.cert.provider_identity
      << ",\"bundle\":" << robot.cert.bundle_identity
      << ",\"process\":" << robot.cert.process_identity
      << ",\"activation_reason\":" << robot.cert.abstention_reason
      << ",\"process_reason\":" << robot.process.abstention_reason
      << ",\"process_complete\":" << robot.process.complete
      << ",\"transcript_reproduced\":" << robot.process.transcript_reproduced
      << "},\"virtual\":{\"provider\":" << virtual_run.cert.provider_identity
      << ",\"bundle\":" << virtual_run.cert.bundle_identity
      << ",\"process\":" << virtual_run.cert.process_identity
      << ",\"activation_reason\":" << virtual_run.cert.abstention_reason
      << "},\"project_complete\":false}" << std::endl;
  return pass ? 0 : 1;
}
