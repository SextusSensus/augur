#include "worldmodel_activation_file_backend.h"
#include "worldmodel_authenticated_provider_activation_session.h"
#include "worldmodel_authenticated_live_provider_inference.h"
#include "worldmodel_linux_provider_process_internal.h"
#include "worldmodel_portable_sha256.h"

#include <cstring>
#include <filesystem>
#include <iostream>
#include <openssl/core_names.h>
#include <openssl/ec.h>
#include <openssl/evp.h>

#if defined(__linux__)
extern "C" uint64_t wm_certificate_content_id(const void *data, size_t length) {
  if (!data && length)
    return 0;
  uint64_t hash = UINT64_C(1469598103934665603);
  const auto *bytes = static_cast<const unsigned char *>(data);
  for (size_t i = 0; i < length; ++i) {
    hash ^= bytes[i];
    hash *= UINT64_C(1099511628211);
  }
  return hash ? hash : UINT64_C(1);
}
template <class T> uint64_t identity(const T &value) {
  return wm_certificate_content_id(&value, sizeof(value));
}
bool sign_p256(const unsigned char digest[32],
               wm_provider_publisher_trust_key &public_key,
               unsigned char signature[64]) {
  EVP_PKEY_CTX *generation = EVP_PKEY_CTX_new_from_name(nullptr, "EC", nullptr);
  EVP_PKEY *key = nullptr;
  bool ok = generation && EVP_PKEY_keygen_init(generation) > 0 &&
            EVP_PKEY_CTX_set_group_name(generation, "prime256v1") > 0 &&
            EVP_PKEY_generate(generation, &key) > 0;
  unsigned char encoded[65]{};
  size_t encoded_size = sizeof(encoded);
  ok = ok &&
       EVP_PKEY_get_octet_string_param(key, OSSL_PKEY_PARAM_PUB_KEY, encoded,
                                       sizeof(encoded), &encoded_size) > 0 &&
       encoded_size == 65 && encoded[0] == 4;
  if (ok) {
    std::memcpy(public_key.public_x, encoded + 1, 32);
    std::memcpy(public_key.public_y, encoded + 33, 32);
  }
  EVP_PKEY_CTX *signing = key ? EVP_PKEY_CTX_new(key, nullptr) : nullptr;
  size_t der_size = 0;
  unsigned char *der = nullptr;
  ok = ok && signing && EVP_PKEY_sign_init(signing) > 0 &&
       EVP_PKEY_CTX_set_signature_md(signing, EVP_sha256()) > 0 &&
       EVP_PKEY_sign(signing, nullptr, &der_size, digest, 32) > 0;
  if (ok)
    der = static_cast<unsigned char *>(OPENSSL_malloc(der_size));
  ok = ok && der && EVP_PKEY_sign(signing, der, &der_size, digest, 32) > 0;
  const unsigned char *cursor = der;
  ECDSA_SIG *decoded =
      ok ? d2i_ECDSA_SIG(nullptr, &cursor, static_cast<long>(der_size))
         : nullptr;
  const BIGNUM *r = nullptr, *s = nullptr;
  if (decoded)
    ECDSA_SIG_get0(decoded, &r, &s);
  ok = ok && r && s && BN_bn2binpad(r, signature, 32) == 32 &&
       BN_bn2binpad(s, signature + 32, 32) == 32;
  ECDSA_SIG_free(decoded);
  OPENSSL_free(der);
  EVP_PKEY_CTX_free(signing);
  EVP_PKEY_free(key);
  EVP_PKEY_CTX_free(generation);
  return ok;
}
int main(int argc, char **argv) {
  if (argc < 2 || argc > 3)
    return 2;
  const uint32_t target_class =
      argc == 2 ? 1u : (std::strcmp(argv[2], "robot") == 0
                            ? 1u
                            : (std::strcmp(argv[2], "virtual") == 0 ? 2u : 0u));
  if (!target_class)
    return 2;
  const std::filesystem::path worker = std::filesystem::canonical(argv[1]);
  const auto root = worker.parent_path();
  const auto relative = worker.filename().string();
  worldmodel::activation_file::Handle executable{};
  worldmodel::activation_file::Observation observation{};
  if (worldmodel::activation_file::open_declared_exact(
          root.string().c_str(), relative.c_str(), worker.string().c_str(),
          executable,
          observation) != worldmodel::activation_file::OpenResult::complete)
    return 3;

  wm_presealed_portable_model_provider_plugin_descriptor descriptor{};
  descriptor.struct_size = sizeof(descriptor);
  descriptor.abi_version = 188;
  descriptor.proposal_only = 1;
  descriptor.revision = 1;
  descriptor.plugin_available = 1;
  descriptor.immutable_content_addressed = 1;
  descriptor.api_major = 1;
  descriptor.function_table_size =
      sizeof(wm_portable_model_provider_plugin_function_table);
  descriptor.required_state_bytes = 64;
  descriptor.caller_owned_state = 1;
  descriptor.caller_owned_io = 1;
  descriptor.offline_only = 1;
  descriptor.deterministic_required = 1;
  descriptor.state_dimension = 4;
  descriptor.action_dimension = 4;
  descriptor.memory_dimension = 2;
  descriptor.numerical_mode = 1;
  descriptor.tensor_layout = 1;
  descriptor.function_table_identity = 52423;

  wm_presealed_offline_inference_transcript_suite suite{};
  suite.struct_size = sizeof(suite);
  suite.abi_version = 187;
  suite.proposal_only = 1;
  suite.revision = 1;
  suite.step_count = 2;
  suite.state_dimension = 4;
  suite.action_dimension = 4;
  suite.memory_dimension = 2;
  double memory[2]{.5, -.5};
  for (uint32_t step = 0; step < 2; ++step) {
    auto &entry = suite.steps[step];
    entry.step_index = step;
    for (uint32_t i = 0; i < 4; ++i) {
      entry.expected_canonical_state[i] = 1.0 + step * 4 + i;
    }
    for (uint32_t i = 0; i < 2; ++i)
      entry.expected_memory_in[i] = memory[i];
    for (uint32_t i = 0; i < 4; ++i)
      entry.expected_canonical_action[i] =
          .1 * entry.expected_canonical_state[i] + .01 * memory[0] + i;
    for (uint32_t i = 0; i < 2; ++i)
      entry.expected_memory_out[i] =
          memory[i] + .05 * entry.expected_canonical_state[i];
    memory[0] = entry.expected_memory_out[0];
    memory[1] = entry.expected_memory_out[1];
  }
  descriptor.provider_manifest_identity = 532410;
  descriptor.model_loader_identity = 532411;
  descriptor.tensor_schema_identity = 532412;
  suite.target_class = target_class;
  suite.provider_manifest_identity = descriptor.provider_manifest_identity;
  suite.adapter_manifest_identity = descriptor.model_loader_identity;
  suite.tensor_layout_identity = descriptor.tensor_schema_identity;
  wm_presealed_offline_plugin_bundle_manifest bundle{};
  bundle.struct_size = sizeof(bundle);
  bundle.abi_version = 189;
  bundle.proposal_only = 1;
  bundle.revision = 1;
  bundle.bundle_id = 532413;
  bundle.sealing_identity = 532414;
  wm_offline_plugin_loader_certificate loader_certificate{};
  loader_certificate.struct_size = sizeof(loader_certificate);
  loader_certificate.abi_version = 189;
  loader_certificate.accepted = 1;
  loader_certificate.status = 1;
  loader_certificate.complete = 1;
  loader_certificate.target_class = target_class;
  loader_certificate.valid_positive_load = 1;
  loader_certificate.library_unloaded = 1;
  loader_certificate.file_unchanged = 1;
  loader_certificate.evaluation_id = 532415;
  loader_certificate.provider_manifest_identity =
      descriptor.provider_manifest_identity;
  loader_certificate.transcript_suite_identity = identity(suite);
  loader_certificate.plugin_descriptor_identity = identity(descriptor);
  wm_offline_plugin_loader_summary loader_summary{};
  loader_summary.struct_size = sizeof(loader_summary);
  loader_summary.abi_version = 189;
  loader_summary.status = 1;
  loader_summary.accepted = 1;
  loader_summary.complete = 1;
  loader_summary.target_class = target_class;
  loader_summary.valid_positive_load = 1;
  loader_summary.evaluation_id = loader_certificate.evaluation_id;
  wm_offline_plugin_loader_request loader{};
  loader.struct_size = sizeof(loader);
  loader.abi_version = 189;
  loader.proposal_only = 1;
  loader.evaluation_revision = 1;
  loader.expected_provider_manifest_identity =
      descriptor.provider_manifest_identity;
  loader.expected_transcript_suite_identity = identity(suite);
  loader.expected_plugin_descriptor_identity = identity(descriptor);
  loader.expected_bundle_manifest_identity = identity(bundle);
  loader.plugin_descriptor = &descriptor;
  loader.transcript_suite = &suite;
  loader.bundle_manifest = &bundle;
  wm_presealed_provider_process_launch_manifest manifest{};
  manifest.struct_size = sizeof(manifest);
  manifest.abi_version = 190;
  manifest.proposal_only = 1;
  manifest.revision = 1;
  manifest.worker_available = 1;
  manifest.immutable_during_session = 1;
  manifest.platform = WM_PROVIDER_PROCESS_PLATFORM_LINUX;
  manifest.protocol_major = 1;
  manifest.endpoint_count = 2;
  manifest.inherit_only_declared_endpoints = 1;
  manifest.environment_resolution_disabled = 1;
  manifest.directory_search_disabled = 1;
  manifest.working_directory_inheritance_disabled = 1;
  manifest.child_process_creation_disabled = 1;
  manifest.breakaway_disabled = 1;
  manifest.kill_on_host_close_requested = 1;
  manifest.memory_limit_requested = 1;
  manifest.active_process_limit_requested = 1;
  manifest.ui_restrictions_requested = 1;
  manifest.evidence_hash = 532416;
  manifest.launch_manifest_id = 532417;
  manifest.provenance_hash = 532418;
  manifest.sealing_identity = 532419;
  manifest.loader_certificate_identity = identity(loader_certificate);
  manifest.loader_summary_identity = identity(loader_summary);
  manifest.provider_bundle_identity = identity(bundle);
  manifest.protocol_identity = 532420;
  manifest.launcher_implementation_identity = 532421;
  manifest.launcher_toolchain_identity = 532422;
  manifest.operating_system_policy_identity = 532423;
  manifest.resource_policy_identity = 532424;
  manifest.wall_clock_timeout_ms = 10000;
  manifest.process_memory_limit_bytes = UINT64_C(67108864);
  manifest.worker_file_length = observation.length;
  manifest.worker_binary_identity = wm_certificate_content_id(
      observation.bytes.data(), observation.bytes.size());
  manifest.message_size_limit_bytes = sizeof(wm_provider_process_message);
  manifest.request_count_limit = 4;
  std::memcpy(manifest.worker_sha256, observation.sha256.data(),
              observation.sha256.size());
  const auto root_text = root.string(),
             relative_text = worker.filename().string();
  std::memcpy(manifest.canonical_bundle_root, root_text.c_str(),
              root_text.size() + 1);
  std::memcpy(manifest.relative_worker_path, relative_text.c_str(),
              relative_text.size() + 1);
  wm_provider_process_request request{};
  request.struct_size = sizeof(request);
  request.abi_version = 190;
  request.proposal_only = 1;
  request.evaluation_revision = 1;
  request.event_capacity = 8;
  request.message_capacity = 8;
  request.evaluation_evidence_hash = 532425;
  request.evaluation_id = 532401;
  request.evaluation_provenance_hash = 532426;
  request.expected_loader_certificate_identity = identity(loader_certificate);
  request.expected_loader_summary_identity = identity(loader_summary);
  request.expected_launch_manifest_identity = identity(manifest);
  request.expected_provider_bundle_identity = identity(bundle);
  request.expected_worker_binary_identity = manifest.worker_binary_identity;
  request.expected_protocol_identity = manifest.protocol_identity;
  request.expected_launcher_implementation_identity =
      manifest.launcher_implementation_identity;
  request.expected_launcher_toolchain_identity =
      manifest.launcher_toolchain_identity;
  request.expected_operating_system_policy_identity =
      manifest.operating_system_policy_identity;
  request.expected_resource_policy_identity = manifest.resource_policy_identity;
  request.loader_certificate = &loader_certificate;
  request.loader_summary = &loader_summary;
  request.loader_request = &loader;
  request.launch_manifest = &manifest;

  wm_recovery_epoch_certificate recovery{};
  recovery.struct_size = sizeof(recovery);
  recovery.abi_version = 192;
  recovery.accepted = 1;
  recovery.status = 1;
  recovery.complete = 1;
  recovery.reset_authenticated = 1;
  recovery.strict_epoch_advance = 1;
  recovery.one_half_open_probe = 1;
  recovery.half_open_checkpoint_committed = 1;
  recovery.half_open_equivalent = 1;
  recovery.circuit_closed = 1;
  recovery.commit_publish_valid = 1;
  recovery.no_checkpoint_reuse = 1;
  recovery.no_request_reuse = 1;
  recovery.no_duplicate_commit = 1;
  recovery.no_duplicate_publish = 1;
  recovery.no_skipped_step = 1;
  recovery.host_survived = 1;
  recovery.terminal_checkpoint_identity = 532427;
  recovery.new_epoch = 20;
  wm_provider_capability_descriptor provider{};
  provider.struct_size = sizeof(provider);
  provider.abi_version = 193;
  provider.proposal_only = 1;
  provider.revision = 1;
  provider.available = 1;
  provider.target_mask = target_class;
  provider.state_dimension = 4;
  provider.action_dimension = 4;
  provider.memory_dimension = 2;
  provider.numerical_mode = 1;
  provider.action_mode_mask = 1;
  provider.recovery_level = 3;
  provider.provider_identity = descriptor.provider_manifest_identity;
  provider.bundle_identity = manifest.worker_binary_identity;
  provider.descriptor_identity = identity(descriptor);
  provider.adapter_identity = descriptor.model_loader_identity;
  provider.recovery_identity = identity(recovery);
  provider.capability_identity = 532428;
  provider.latency_bound_us = 500;
  provider.recovery_epoch = recovery.new_epoch;
  provider.sealing_identity = 532429;
  wm_provider_task_requirement task{};
  task.struct_size = sizeof(task);
  task.abi_version = 193;
  task.proposal_only = 1;
  task.revision = 1;
  task.target_class = target_class;
  task.state_dimension = 4;
  task.action_dimension = 4;
  task.memory_dimension = 2;
  task.numerical_mode = 1;
  task.required_action_mode_mask = 1;
  task.min_recovery_level = 2;
  task.task_id = 532430;
  task.task_schema_identity = identity(suite);
  task.max_latency_us = 1000;
  task.min_recovery_epoch = 10;
  task.sealing_identity = 532431;
  wm_presealed_provider_routing_policy routing_policy{};
  routing_policy.struct_size = sizeof(routing_policy);
  routing_policy.abi_version = 193;
  routing_policy.proposal_only = 1;
  routing_policy.revision = 1;
  routing_policy.available = 1;
  routing_policy.prefer_recovery = 1;
  routing_policy.prefer_low_latency = 1;
  routing_policy.stable_identity_tie_break = 1;
  routing_policy.explain_all_rejections = 1;
  routing_policy.evidence_hash = 532432;
  routing_policy.policy_id = 532433;
  routing_policy.provenance_hash = 532434;
  routing_policy.sealing_identity = 532435;
  routing_policy.recovery_weight = 1000;
  routing_policy.latency_weight = 1;
  routing_policy.router_identity = 532436;
  routing_policy.toolchain_identity = 532437;
  routing_policy.clock_identity = 532438;
  routing_policy.platform_identity = 532439;
  wm_provider_routing_request routing_request{};
  routing_request.struct_size = sizeof(routing_request);
  routing_request.abi_version = 193;
  routing_request.proposal_only = 1;
  routing_request.revision = 1;
  routing_request.provider_count = 1;
  routing_request.decision_capacity = 8;
  routing_request.evidence_hash = 532440;
  routing_request.evaluation_id = 532441;
  routing_request.provenance_hash = 532442;
  routing_request.expected_recovery_epoch_certificate_identity =
      identity(recovery);
  routing_request.expected_catalog_identity = identity(provider);
  routing_request.expected_task_identity = identity(task);
  routing_request.expected_policy_identity = identity(routing_policy);
  routing_request.expected_router_identity = routing_policy.router_identity;
  routing_request.expected_toolchain_identity =
      routing_policy.toolchain_identity;
  routing_request.expected_clock_identity = routing_policy.clock_identity;
  routing_request.expected_platform_identity = routing_policy.platform_identity;
  routing_request.recovery_epoch_certificate = &recovery;
  routing_request.providers = &provider;
  routing_request.task = &task;
  routing_request.policy = &routing_policy;
  wm_provider_publisher_trust_key trust_key{};
  trust_key.struct_size = sizeof(trust_key);
  trust_key.abi_version = 194;
  trust_key.proposal_only = 1;
  trust_key.revision = 1;
  trust_key.algorithm = 1;
  trust_key.authorized = 1;
  trust_key.publisher_identity = 532443;
  trust_key.trust_domain_identity = 532444;
  trust_key.key_identity = 532445;
  trust_key.valid_from_ns = 100;
  trust_key.valid_until_ns = 10000;
  trust_key.authorization_identity = 532446;
  trust_key.sealing_identity = 532447;
  wm_provider_revocation_entry revocation{};
  revocation.struct_size = sizeof(revocation);
  revocation.abi_version = 194;
  revocation.proposal_only = 1;
  revocation.revision = 1;
  revocation.kind = 2;
  revocation.subject_identity = 999999;
  revocation.effective_sequence = 1;
  revocation.revocation_identity = 532448;
  revocation.sealing_identity = 532449;
  wm_signed_provider_trust_policy trust_policy{};
  trust_policy.struct_size = sizeof(trust_policy);
  trust_policy.abi_version = 194;
  trust_policy.proposal_only = 1;
  trust_policy.revision = 1;
  trust_policy.available = 1;
  trust_policy.require_signature = 1;
  trust_policy.require_monotonic_sequence = 1;
  trust_policy.require_validity_window = 1;
  trust_policy.require_publisher_authorization = 1;
  trust_policy.require_revocation = 1;
  trust_policy.policy_identity = 532450;
  trust_policy.trust_domain_identity = trust_key.trust_domain_identity;
  trust_policy.authorized_publisher_identity = trust_key.publisher_identity;
  trust_policy.clock_identity = routing_policy.clock_identity;
  trust_policy.trust_store_identity = identity(trust_key);
  trust_policy.revocation_set_identity = identity(revocation);
  trust_policy.toolchain_identity = routing_policy.toolchain_identity;
  trust_policy.platform_identity = routing_policy.platform_identity;
  trust_policy.sealing_identity = 532451;
  wm_signed_provider_catalog_manifest signed_manifest{};
  signed_manifest.struct_size = sizeof(signed_manifest);
  signed_manifest.abi_version = 194;
  signed_manifest.proposal_only = 1;
  signed_manifest.revision = 1;
  signed_manifest.algorithm = 1;
  signed_manifest.provider_count = 1;
  signed_manifest.signature_size = 64;
  signed_manifest.publisher_identity = trust_key.publisher_identity;
  signed_manifest.trust_domain_identity = trust_key.trust_domain_identity;
  signed_manifest.key_identity = trust_key.key_identity;
  signed_manifest.catalog_sequence = 10;
  signed_manifest.not_before_ns = 200;
  signed_manifest.not_after_ns = 9000;
  signed_manifest.catalog_identity = identity(provider);
  signed_manifest.trust_policy_identity = trust_policy.policy_identity;
  signed_manifest.clock_identity = trust_policy.clock_identity;
  signed_manifest.revocation_set_identity =
      trust_policy.revocation_set_identity;
  signed_manifest.sealing_identity = 532452;
  std::array<unsigned char, 32> catalog_digest{};
  worldmodel::crypto::sha256(reinterpret_cast<const unsigned char *>(&provider),
                             sizeof(provider), catalog_digest);
  std::memcpy(signed_manifest.catalog_sha256, catalog_digest.data(),
              catalog_digest.size());
  wm_signed_provider_catalog_message signed_message{};
  signed_message.struct_size = sizeof(signed_message);
  signed_message.abi_version = 194;
  signed_message.proposal_only = 1;
  signed_message.revision = signed_manifest.revision;
  signed_message.algorithm = 1;
  signed_message.provider_count = 1;
  signed_message.publisher_identity = signed_manifest.publisher_identity;
  signed_message.trust_domain_identity = signed_manifest.trust_domain_identity;
  signed_message.key_identity = signed_manifest.key_identity;
  signed_message.catalog_sequence = signed_manifest.catalog_sequence;
  signed_message.not_before_ns = signed_manifest.not_before_ns;
  signed_message.not_after_ns = signed_manifest.not_after_ns;
  signed_message.catalog_identity = signed_manifest.catalog_identity;
  signed_message.trust_policy_identity = signed_manifest.trust_policy_identity;
  signed_message.clock_identity = signed_manifest.clock_identity;
  signed_message.revocation_set_identity =
      signed_manifest.revocation_set_identity;
  signed_message.sealing_identity = signed_manifest.sealing_identity;
  std::memcpy(signed_message.catalog_sha256, signed_manifest.catalog_sha256,
              32);
  std::array<unsigned char, 32> message_digest{};
  worldmodel::crypto::sha256(
      reinterpret_cast<const unsigned char *>(&signed_message),
      sizeof(signed_message), message_digest);
  const bool catalog_signed =
      sign_p256(message_digest.data(), trust_key, signed_manifest.signature);
  trust_policy.trust_store_identity = identity(trust_key);
  wm_signed_provider_catalog_request trust_request{};
  trust_request.struct_size = sizeof(trust_request);
  trust_request.abi_version = 194;
  trust_request.proposal_only = 1;
  trust_request.revision = 1;
  trust_request.trust_key_count = 1;
  trust_request.revocation_count = 1;
  trust_request.evidence_hash = 532453;
  trust_request.evaluation_id = 532454;
  trust_request.provenance_hash = 532455;
  trust_request.current_time_ns = 500;
  trust_request.persistent_high_water_sequence = 9;
  trust_request.expected_manifest_identity = identity(signed_manifest);
  trust_request.expected_trust_store_identity = identity(trust_key);
  trust_request.expected_revocation_set_identity = identity(revocation);
  trust_request.expected_policy_identity = identity(trust_policy);
  const uint64_t route_fields[] = {
      routing_request.evidence_hash,
      routing_request.evaluation_id,
      routing_request.provenance_hash,
      routing_request.expected_recovery_epoch_certificate_identity,
      routing_request.expected_catalog_identity,
      routing_request.expected_task_identity,
      routing_request.expected_policy_identity,
      routing_request.expected_router_identity,
      routing_request.expected_toolchain_identity,
      routing_request.expected_clock_identity,
      routing_request.expected_platform_identity};
  trust_request.expected_routing_request_identity =
      wm_certificate_content_id(route_fields, sizeof(route_fields));
  trust_request.manifest = &signed_manifest;
  trust_request.trust_keys = &trust_key;
  trust_request.revocations = &revocation;
  trust_request.policy = &trust_policy;
  trust_request.routing_request = &routing_request;
  wm_signed_provider_catalog_certificate trust{};
  wm_signed_provider_catalog_summary trust_summary{};
  const bool trust_verified =
      catalog_signed &&
      wm_verify_and_route_signed_provider_catalog(&trust_request, &trust,
                                                  &trust_summary) == 0 &&
      trust.complete && trust.signature_verified;
  wm_authenticated_provider_activation_manifest activation{};
  activation.struct_size = sizeof(activation);
  activation.abi_version = 195;
  activation.proposal_only = 1;
  activation.revision = 1;
  activation.available = 1;
  activation.target_class = target_class;
  activation.canonical_absolute_path = 1;
  activation.deny_write_share = 1;
  activation.deny_delete_share = 1;
  activation.hold_lock_until_finalize = 1;
  activation.require_process_containment = 1;
  activation.require_recovery_epoch = 1;
  activation.manifest_id = 532460;
  activation.session_identity = 532461;
  activation.task_identity = trust.routing_certificate.task_identity;
  activation.transcript_identity = loader.expected_transcript_suite_identity;
  activation.catalog_sequence = trust.catalog_sequence;
  activation.minimum_catalog_sequence = trust.catalog_sequence;
  activation.provider_identity =
      trust.routing_certificate.selected_provider_identity;
  activation.bundle_identity = manifest.worker_binary_identity;
  activation.descriptor_identity =
      trust.routing_certificate.selected_descriptor_identity;
  activation.adapter_identity =
      trust.routing_certificate.selected_adapter_identity;
  activation.recovery_identity = identity(recovery);
  activation.catalog_identity = trust.routing_certificate.catalog_identity;
  activation.trust_certificate_identity = identity(trust);
  activation.process_request_identity = identity(request);
  activation.recovery_epoch_identity = identity(recovery);
  activation.loader_identity = 532432;
  activation.containment_identity = 532433;
  activation.toolchain_identity = 532434;
  activation.clock_identity = 532435;
  activation.platform_identity = 532436;
  activation.deadline_ns = UINT64_C(5000000000);
  activation.sealing_identity = 532437;
  activation.expected_file_length = observation.length;
  std::memcpy(activation.expected_sha256, observation.sha256.data(),
              observation.sha256.size());
  const auto worker_text = worker.string();
  std::memcpy(activation.canonical_worker_path, worker_text.c_str(),
              worker_text.size() + 1);
  worldmodel::activation_file::close(executable);

  wm_authenticated_provider_activation_begin_request begin{};
  begin.struct_size = sizeof(begin);
  begin.abi_version = 195;
  begin.proposal_only = 1;
  begin.revision = 1;
  begin.evidence_hash = 532438;
  begin.evaluation_id = 532439;
  begin.provenance_hash = 532440;
  begin.expected_trust_certificate_identity = identity(trust);
  begin.expected_manifest_identity = identity(activation);
  begin.trust_certificate = &trust;
  begin.manifest = &activation;
  begin.process_request = &request;
  wm_authenticated_provider_bundle_binding binding{};
  const bool began =
      trust_verified &&
      wm_begin_authenticated_provider_activation(&begin, &binding) == 0 &&
      binding.complete;
  wm_provider_process_certificate certificate{};
  wm_provider_process_summary process_summary{};
  const bool called =
      began && wm_run_out_of_process_provider(&request, &certificate,
                                              &process_summary) == 0;
  wm_authenticated_provider_activation_certificate finalized{};
  wm_authenticated_provider_activation_summary activation_summary{};
  bool finished = false;
  if (called) {
    wm_authenticated_provider_activation_finish_request finish{};
    finish.struct_size = sizeof(finish);
    finish.abi_version = 195;
    finish.proposal_only = 1;
    finish.revision = 1;
    finish.evidence_hash = 532441;
    finish.evaluation_id = 532442;
    finish.provenance_hash = 532443;
    finish.activation_token = binding.activation_token;
    finish.expected_binding_identity = identity(binding);
    finish.expected_manifest_identity = identity(activation);
    finish.expected_process_certificate_identity = identity(certificate);
    finish.expected_process_summary_identity = identity(process_summary);
    finish.expected_process_request_identity = identity(request);
    finish.expected_recovery_epoch_identity = identity(recovery);
    finish.binding = &binding;
    finish.manifest = &activation;
    finish.process_certificate = &certificate;
    finish.process_summary = &process_summary;
    finish.process_request = &request;
    finish.recovery_epoch_certificate = &recovery;
    finished = wm_finish_authenticated_provider_activation(
                   &finish, &finalized, &activation_summary) == 0 &&
               finalized.complete;
  }
  if (began && !finished)
    wm_abort_authenticated_provider_activation(binding.activation_token);
  auto live_begin = begin;
  live_begin.evaluation_id += 535000 + target_class;
  wm_authenticated_provider_bundle_binding live_binding{};
  const bool live_began =
      finished && wm_begin_authenticated_provider_activation(
                      &live_begin, &live_binding) == 0 &&
      live_binding.complete;
  wm_canonical_provider_state_tensor_certificate tensor{};
  tensor.struct_size = sizeof(tensor);
  tensor.abi_version = 197;
  tensor.accepted = 1;
  tensor.status = WM_PROVIDER_STATE_TENSOR_MATERIALIZED;
  tensor.materialized = 1;
  tensor.revision = 1;
  tensor.state_dimension = descriptor.state_dimension;
  tensor.memory_dimension = descriptor.memory_dimension;
  tensor.mapped_feature_count = descriptor.state_dimension;
  tensor.exact_channel_identity = 1;
  tensor.affine_transform_verified = 1;
  tensor.finite_output = 1;
  tensor.canonical_tensor_order = 1;
  tensor.evidence_hash = 535210;
  tensor.materialization_id = 535211 + target_class;
  tensor.provenance_hash = 535212;
  tensor.ingress_identity = 535213;
  tensor.ingress_id = 535214;
  tensor.schema_identity = descriptor.tensor_schema_identity;
  tensor.schema_id = 535215;
  tensor.provider_input.struct_size = sizeof(tensor.provider_input);
  tensor.provider_input.state_dimension = descriptor.state_dimension;
  tensor.provider_input.memory_dimension = descriptor.memory_dimension;
  tensor.provider_input.step_index = 113;
  tensor.provider_input.canonical_state[0] = -19.25;
  tensor.provider_input.canonical_state[1] = 6.5;
  tensor.provider_input.canonical_state[2] = .0078125;
  tensor.provider_input.canonical_state[3] = 87.75;
  tensor.provider_input.memory_in[0] = -.375;
  tensor.provider_input.memory_in[1] = .625;
  tensor.input_content_identity = identity(tensor.provider_input);
  wm_canonical_live_action_schema action_schema{};
  action_schema.struct_size = sizeof(action_schema);
  action_schema.abi_version = 198;
  action_schema.proposal_only = 1;
  action_schema.revision = 1;
  action_schema.action_dimension = descriptor.action_dimension;
  action_schema.numerical_mode = WM_OFFLINE_INFERENCE_NUMERICAL_BINARY64;
  action_schema.tensor_layout = WM_OFFLINE_INFERENCE_LAYOUT_DENSE_ROW_MAJOR;
  action_schema.evidence_hash = 535220;
  action_schema.schema_id = 535221 + target_class;
  action_schema.provenance_hash = 535222;
  action_schema.sealing_identity = 535223;
  for (uint32_t index = 0; index < action_schema.action_dimension; ++index) {
    auto &coordinate = action_schema.coordinates[index];
    coordinate.struct_size = sizeof(coordinate);
    coordinate.abi_version = 198;
    coordinate.action_index = index;
    coordinate.action_kind = target_class == 1
                                 ? WM_LIVE_ACTION_KIND_VELOCITY
                                 : WM_LIVE_ACTION_KIND_VIRTUAL_CONTROL;
    coordinate.entity_kind = 1;
    coordinate.component_index = index;
    coordinate.unit = 1;
    coordinate.entity_id = 535230 + index;
    coordinate.coordinate_id = 535240 + index;
    coordinate.lower_bound = -1000;
    coordinate.upper_bound = 1000;
  }
  wm_authenticated_live_provider_inference_request live_request{};
  live_request.struct_size = sizeof(live_request);
  live_request.abi_version = 198;
  live_request.proposal_only = 1;
  live_request.revision = 1;
  live_request.target_class = target_class;
  live_request.evidence_hash = 535250;
  live_request.inference_id = 535251 + target_class;
  live_request.provenance_hash = 535252;
  live_request.session_identity = activation.session_identity;
  live_request.request_identity = 535253 + target_class;
  live_request.request_sequence = 20 + target_class;
  live_request.expected_tensor_identity = identity(tensor);
  live_request.expected_action_schema_identity = identity(action_schema);
  live_request.expected_binding_identity = identity(live_binding);
  live_request.expected_manifest_identity = identity(activation);
  live_request.expected_process_request_identity = identity(request);
  live_request.expected_plugin_descriptor_identity = identity(descriptor);
  live_request.tensor = &tensor;
  live_request.action_schema = &action_schema;
  live_request.binding = &live_binding;
  live_request.activation_manifest = &activation;
  live_request.process_request = &request;
  wm_authenticated_live_provider_inference_certificate live_certificate{};
  wm_authenticated_live_provider_inference_summary live_summary{};
  const bool live_complete =
      live_began && wm_run_authenticated_live_provider_inference(
                         &live_request, &live_certificate, &live_summary) == 0 &&
      live_certificate.complete && live_summary.complete &&
      live_certificate.exact_worker_used && live_certificate.worker_reaped &&
      live_certificate.lock_closed_exactly_once &&
      live_certificate.finite_result &&
      !live_certificate.execution_authorized &&
      !live_certificate.hardware_approved && !live_certificate.safety_proven;
  if (live_began && !live_complete)
    wm_abort_authenticated_provider_activation(live_binding.activation_token);
  const bool pass =
      began && called && finished && live_complete && certificate.worker_launched &&
      certificate.ready_received && certificate.request_sent &&
      certificate.response_received && certificate.transcript_reproduced &&
      certificate.protocol_valid && certificate.worker_exited &&
      certificate.worker_reaped && certificate.terminated_exactly_once &&
      certificate.resource_accounting_valid &&
      certificate.no_ambient_handle_inheritance &&
      certificate.kill_on_host_close_applied &&
      certificate.memory_limit_applied &&
      certificate.active_process_limit_applied &&
      certificate.ui_restrictions_applied && !certificate.abstention_reason;
  std::cout
      << "{\"round\":532,\"result\":\"" << (pass ? "PASS" : "FAIL")
      << "\",\"openssl_catalog_signature_verified\":"
      << (trust_verified ? "true" : "false")
      << ",\"catalog_signed\":" << (catalog_signed ? "true" : "false")
      << ",\"trust_status\":" << trust.status
      << ",\"trust_abstention_reason\":" << trust.abstention_reason
      << ",\"signature_verified\":"
      << (trust.signature_verified ? "true" : "false")
      << ",\"routing_complete\":" << (trust.routing_complete ? "true" : "false")
      << ",\"certified_predecessor_binding_complete\":"
      << (began ? "true" : "false")
      << ",\"fexecve_authenticated_snapshot\":" << (called ? "true" : "false")
      << ",\"path_policy_valid\":"
      << (certificate.path_policy_valid ? "true" : "false")
      << ",\"before_length_valid\":"
      << (certificate.before_length_valid ? "true" : "false")
      << ",\"before_sha256_valid\":"
      << (certificate.before_sha256_valid ? "true" : "false")
      << ",\"worker_launched\":"
      << (certificate.worker_launched ? "true" : "false")
      << ",\"ready_received\":"
      << (certificate.ready_received ? "true" : "false")
      << ",\"request_sent\":" << (certificate.request_sent ? "true" : "false")
      << ",\"response_received\":"
      << (certificate.response_received ? "true" : "false")
      << ",\"messages_sent\":" << certificate.messages_sent
      << ",\"messages_received\":" << certificate.messages_received
      << ",\"protocol_valid\":"
      << (certificate.protocol_valid ? "true" : "false")
      << ",\"transcript_reproduced\":"
      << (certificate.transcript_reproduced ? "true" : "false")
      << ",\"worker_reaped\":" << (certificate.worker_reaped ? "true" : "false")
      << ",\"resource_accounting_valid\":"
      << (certificate.resource_accounting_valid ? "true" : "false")
      << ",\"activation_finalized\":" << (finished ? "true" : "false")
      << ",\"unknown_input_live_proposal\":"
      << (live_complete ? "true" : "false")
      << ",\"abstention_reason\":" << certificate.abstention_reason
      << ",\"project_complete\":false}" << std::endl;
  return pass ? 0 : 1;
}
#else
int main() { return 77; }
#endif
