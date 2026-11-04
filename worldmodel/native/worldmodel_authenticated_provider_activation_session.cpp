#include "worldmodel_authenticated_provider_activation_session.h"
#include "worldmodel_activation_file_backend.h"
#include "worldmodel_authenticated_worker_handle_internal.h"
#include <array>
#include <cstdint>
#include <cstring>
#include <filesystem>
#include <string>
#include <vector>
#if defined(__linux__)
#include <fcntl.h>
#endif
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
struct Active {
  worldmodel::activation_file::Handle file{};
  uint64_t token = 0, trust_identity = 0, manifest_identity = 0;
  wm_authenticated_provider_bundle_binding binding{};
};
thread_local Active active;
thread_local wm_authenticated_provider_activation_certificate scratch;
uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a),
             y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool terminated(const char *p, size_t n) {
  return std::memchr(p, 0, n) != nullptr;
}
bool close_active() {
  const bool ok = worldmodel::activation_file::close(active.file);
  active.token = 0;
  return ok;
}
void summarize(const wm_authenticated_provider_activation_certificate &c,
               wm_authenticated_provider_activation_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 195;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.target_class = c.target_class;
  s.trust_valid = c.trust_valid;
  s.binding_valid = c.binding_valid;
  s.file_lock_held = c.file_lock_held;
  s.process_containment_valid = c.process_containment_valid;
  s.protocol_valid = c.protocol_valid;
  s.recovery_epoch_valid = c.recovery_epoch_valid;
  s.worker_reaped = c.worker_reaped;
  s.evaluation_id = c.evaluation_id;
  s.session_identity = c.session_identity;
  s.provider_identity = c.provider_identity;
  s.bundle_identity = c.bundle_identity;
  s.process_identity = c.process_identity;
  s.activation_token = c.activation_token;
}
} // namespace

namespace worldmodel::authenticated_worker {
bool matches_active_binding(
    const wm_authenticated_provider_bundle_binding &binding) noexcept {
  return active.token && activation_file::is_open(active.file) &&
         active.token == binding.activation_token &&
         !std::memcmp(&active.binding, &binding, sizeof(binding));
}

bool finalize_active_snapshot(uint64_t activation_token,
                              uint64_t bundle_identity,
                              uint64_t expected_length,
                              const unsigned char *expected_sha256,
                              std::size_t sha256_length,
                              bool &unchanged) noexcept {
  unchanged = false;
  if (!active.token || active.token != activation_token ||
      !activation_file::is_open(active.file) || !expected_sha256 ||
      sha256_length != 32 || active.binding.bundle_identity != bundle_identity ||
      active.binding.file_length != expected_length ||
      std::memcmp(active.binding.observed_sha256, expected_sha256, 32))
    return false;
  activation_file::Observation observed{};
  unchanged = activation_file::observe(active.file, observed) &&
              observed.device == active.binding.volume_serial &&
              observed.file == active.binding.file_index &&
              observed.length == expected_length &&
              !std::memcmp(observed.sha256.data(), expected_sha256, 32) &&
              cid(observed.bytes.data(), observed.bytes.size()) == bundle_identity;
  return close_active();
}

bool duplicate_active_snapshot(uint64_t bundle_identity,
                               uint64_t expected_length,
                               const unsigned char *expected_sha256,
                               std::size_t sha256_length,
                               int &descriptor) noexcept {
  descriptor = -1;
#if defined(__linux__)
  if (!active.token || !activation_file::is_open(active.file) ||
      !expected_sha256 || sha256_length != 32 ||
      active.binding.bundle_identity != bundle_identity ||
      active.binding.file_length != expected_length ||
      std::memcmp(active.binding.observed_sha256, expected_sha256, 32))
    return false;
  const int duplicated =
      fcntl(static_cast<int>(active.file.native), F_DUPFD_CLOEXEC, 3);
  if (duplicated < 0)
    return false;
  descriptor = duplicated;
  return true;
#else
  (void)bundle_identity;
  (void)expected_length;
  (void)expected_sha256;
  (void)sha256_length;
  return false;
#endif
}
} // namespace worldmodel::authenticated_worker
extern "C" uint32_t wm_begin_authenticated_provider_activation(
    const wm_authenticated_provider_activation_begin_request *r,
    wm_authenticated_provider_bundle_binding *out) {
  if (!r || !out || !r->trust_certificate || !r->manifest ||
      !r->process_request)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 195 ||
      r->proposal_only != 1 || !r->revision || r->reserved0 || r->reserved1 ||
      r->reserved2 || r->reserved3 || !r->evidence_hash || !r->evaluation_id ||
      !r->provenance_hash || !r->expected_trust_certificate_identity ||
      !r->expected_manifest_identity)
    return INVALID;
  if (overlap(out, sizeof(*out), r, sizeof(*r)) ||
      overlap(out, sizeof(*out), r->trust_certificate,
              sizeof(*r->trust_certificate)) ||
      overlap(out, sizeof(*out), r->manifest, sizeof(*r->manifest)) ||
      overlap(out, sizeof(*out), r->process_request,
              sizeof(*r->process_request)))
    return ALIAS;
  if (active.token)
    return INVALID;
  const auto &t = *r->trust_certificate;
  const auto &m = *r->manifest;
  if (cid(&t, sizeof(t)) != r->expected_trust_certificate_identity ||
      cid(&m, sizeof(m)) != r->expected_manifest_identity)
    return INVALID;
  if (t.struct_size != sizeof(t) || t.abi_version != 194 || !t.complete ||
      !t.signature_verified || !t.publisher_authorized ||
      !t.trust_domain_authorized || !t.validity_verified ||
      !t.revocation_checked || !t.routing_complete ||
      !t.routing_certificate.complete || t.execution_authorized ||
      t.safety_proven || t.deployment_authorized)
    return INVALID;
  if (m.struct_size != sizeof(m) || m.abi_version != 195 ||
      m.proposal_only != 1 || !m.revision || m.available > 1 ||
      (m.target_class != 1 && m.target_class != 2) ||
      m.canonical_absolute_path != 1 || m.deny_write_share != 1 ||
      m.deny_delete_share != 1 || m.hold_lock_until_finalize != 1 ||
      m.require_process_containment != 1 || m.require_recovery_epoch != 1 ||
      m.network_access || m.device_access || m.actuator_access ||
      m.controller_access || m.hardware_access || m.execution_access ||
      m.reserved0 || m.reserved1 || !m.manifest_id || !m.session_identity ||
      !m.task_identity || !m.transcript_identity || !m.catalog_sequence ||
      !m.minimum_catalog_sequence ||
      m.catalog_sequence < m.minimum_catalog_sequence ||
      m.catalog_sequence != t.catalog_sequence || !m.provider_identity ||
      !m.bundle_identity || !m.descriptor_identity || !m.adapter_identity ||
      !m.recovery_identity || !m.catalog_identity ||
      m.trust_certificate_identity != r->expected_trust_certificate_identity ||
      !m.process_request_identity ||
      m.recovery_epoch_identity != m.recovery_identity || !m.loader_identity ||
      !m.containment_identity || !m.toolchain_identity || !m.clock_identity ||
      !m.platform_identity || !m.deadline_ns || !m.sealing_identity ||
      !m.expected_file_length ||
      !terminated(m.canonical_worker_path, sizeof(m.canonical_worker_path)))
    return INVALID;
  const auto &rc = t.routing_certificate;
  if (rc.selected_provider_identity != m.provider_identity ||
      rc.selected_bundle_identity != m.bundle_identity ||
      rc.selected_descriptor_identity != m.descriptor_identity ||
      rc.selected_adapter_identity != m.adapter_identity ||
      rc.selected_recovery_identity != m.recovery_identity ||
      rc.task_identity != m.task_identity ||
      rc.catalog_identity != m.catalog_identity)
    return INVALID;
  if (!m.available) {
    wm_authenticated_provider_bundle_binding b{};
    b.struct_size = sizeof(b);
    b.abi_version = 195;
    b.accepted = 1;
    b.status = WM_AUTHENTICATED_ACTIVATION_ABSTAINED;
    b.abstained = 1;
    b.revision = r->revision;
    b.abstention_reason = WM_AUTHENTICATED_ACTIVATION_ABSTAIN_UNAVAILABLE;
    b.evaluation_id = r->evaluation_id;
    b.manifest_identity = r->expected_manifest_identity;
    b.session_identity = m.session_identity;
    b.provider_identity = m.provider_identity;
    b.bundle_identity = m.bundle_identity;
    b.task_identity = m.task_identity;
    b.catalog_identity = m.catalog_identity;
    b.sealing_identity = m.sealing_identity;
    *out = b;
    return 0;
  }
  const auto &pr = *r->process_request;
  if (pr.struct_size != sizeof(pr) || pr.abi_version != 190 ||
      !pr.launch_manifest || !pr.event_capacity ||
      pr.event_capacity > WM_PROVIDER_PROCESS_MAX_EVENTS ||
      !pr.message_capacity ||
      pr.message_capacity > WM_PROVIDER_PROCESS_MAX_MESSAGES || pr.reserved0 ||
      pr.reserved1 || cid(&pr, sizeof(pr)) != m.process_request_identity)
    return INVALID;
  const auto &lm = *pr.launch_manifest;
  if (lm.struct_size != sizeof(lm) || lm.abi_version != 190 ||
      !terminated(lm.canonical_bundle_root, sizeof(lm.canonical_bundle_root)) ||
      !terminated(lm.relative_worker_path, sizeof(lm.relative_worker_path)) ||
      lm.worker_binary_identity != m.bundle_identity ||
      lm.worker_file_length != m.expected_file_length ||
      std::memcmp(lm.worker_sha256, m.expected_sha256, 32))
    return INVALID;
  worldmodel::activation_file::Handle h{};
  worldmodel::activation_file::Observation observed{};
  const auto opened = worldmodel::activation_file::open_declared_exact(
      lm.canonical_bundle_root, lm.relative_worker_path,
      m.canonical_worker_path, h, observed);
  if (opened == worldmodel::activation_file::OpenResult::unavailable ||
      opened ==
          worldmodel::activation_file::OpenResult::containment_unavailable) {
    if (worldmodel::activation_file::is_open(h))
      worldmodel::activation_file::close(h);
    wm_authenticated_provider_bundle_binding b{};
    b.struct_size = sizeof(b);
    b.abi_version = 195;
    b.accepted = 1;
    b.status = WM_AUTHENTICATED_ACTIVATION_ABSTAINED;
    b.abstained = 1;
    b.revision = r->revision;
    b.abstention_reason =
        opened == worldmodel::activation_file::OpenResult::unavailable
            ? WM_AUTHENTICATED_ACTIVATION_ABSTAIN_UNAVAILABLE
            : WM_AUTHENTICATED_ACTIVATION_ABSTAIN_CONTAINMENT;
    b.evaluation_id = r->evaluation_id;
    b.manifest_identity = r->expected_manifest_identity;
    b.session_identity = m.session_identity;
    b.provider_identity = m.provider_identity;
    b.bundle_identity = m.bundle_identity;
    b.task_identity = m.task_identity;
    b.catalog_identity = m.catalog_identity;
    b.sealing_identity = m.sealing_identity;
    *out = b;
    return 0;
  }
  if (opened != worldmodel::activation_file::OpenResult::complete ||
      observed.length != m.expected_file_length ||
      std::memcmp(observed.sha256.data(), m.expected_sha256, 32) ||
      cid(observed.bytes.data(), observed.bytes.size()) != m.bundle_identity) {
    if (worldmodel::activation_file::is_open(h))
      worldmodel::activation_file::close(h);
    return INVALID;
  }
  wm_authenticated_provider_bundle_binding b{};
  b.struct_size = sizeof(b);
  b.abi_version = 195;
  b.accepted = 1;
  b.status = WM_AUTHENTICATED_ACTIVATION_COMPLETE;
  b.complete = 1;
  b.revision = r->revision;
  b.handle_open = 1;
  b.handle_noninheritable = observed.noninheritable;
  b.deny_write_share = observed.write_excluded;
  b.deny_delete_share = observed.delete_excluded;
  b.canonical_path_valid = 1;
  b.length_valid = 1;
  b.sha256_valid = 1;
  b.content_identity_valid = 1;
  b.evaluation_id = r->evaluation_id;
  b.manifest_identity = r->expected_manifest_identity;
  b.session_identity = m.session_identity;
  b.provider_identity = m.provider_identity;
  b.bundle_identity = m.bundle_identity;
  b.task_identity = m.task_identity;
  b.catalog_identity = m.catalog_identity;
  b.volume_serial = observed.device;
  b.file_index = observed.file;
  b.file_length = observed.length;
  b.sealing_identity = m.sealing_identity;
  std::memcpy(b.observed_sha256, observed.sha256.data(), 32);
  std::memcpy(b.canonical_worker_path, m.canonical_worker_path,
              sizeof(b.canonical_worker_path));
  const uint64_t token_fields[] = {r->evaluation_id,
                                   r->expected_trust_certificate_identity,
                                   r->expected_manifest_identity,
                                   m.session_identity,
                                   observed.device,
                                   observed.file,
                                   m.bundle_identity};
  b.activation_token = cid(token_fields, sizeof(token_fields));
  if (!b.activation_token)
    b.activation_token = 1;
  active.file = h;
  active.token = b.activation_token;
  active.trust_identity = r->expected_trust_certificate_identity;
  active.manifest_identity = r->expected_manifest_identity;
  active.binding = b;
  *out = b;
  return 0;
}
extern "C" uint32_t wm_finish_authenticated_provider_activation(
    const wm_authenticated_provider_activation_finish_request *r,
    wm_authenticated_provider_activation_certificate *out,
    wm_authenticated_provider_activation_summary *sum) {
  if (!r || !out || !sum || !r->binding || !r->manifest ||
      !r->process_certificate || !r->process_summary || !r->process_request ||
      !r->recovery_epoch_certificate)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 195 ||
      r->proposal_only != 1 || !r->revision || r->reserved0 || r->reserved1 ||
      r->reserved2 || r->reserved3 || !r->evidence_hash || !r->evaluation_id ||
      !r->provenance_hash || !r->activation_token ||
      !r->expected_binding_identity || !r->expected_manifest_identity ||
      !r->expected_process_certificate_identity ||
      !r->expected_process_summary_identity ||
      !r->expected_process_request_identity ||
      !r->expected_recovery_epoch_identity)
    return INVALID;
  if (overlap(out, sizeof(*out), sum, sizeof(*sum)))
    return ALIAS;
  const void *in[] = {r,
                      r->binding,
                      r->manifest,
                      r->process_certificate,
                      r->process_summary,
                      r->process_request,
                      r->recovery_epoch_certificate};
  const size_t sz[] = {sizeof(*r),
                       sizeof(*r->binding),
                       sizeof(*r->manifest),
                       sizeof(*r->process_certificate),
                       sizeof(*r->process_summary),
                       sizeof(*r->process_request),
                       sizeof(*r->recovery_epoch_certificate)};
  for (size_t i = 0; i < 7; ++i)
    if (overlap(out, sizeof(*out), in[i], sz[i]) ||
        overlap(sum, sizeof(*sum), in[i], sz[i]))
      return ALIAS;
  if (active.token != r->activation_token ||
      std::memcmp(&active.binding, r->binding, sizeof(active.binding)) ||
      active.manifest_identity != r->expected_manifest_identity ||
      cid(r->binding, sizeof(*r->binding)) != r->expected_binding_identity ||
      cid(r->manifest, sizeof(*r->manifest)) != r->expected_manifest_identity ||
      cid(r->process_certificate, sizeof(*r->process_certificate)) !=
          r->expected_process_certificate_identity ||
      cid(r->process_summary, sizeof(*r->process_summary)) !=
          r->expected_process_summary_identity ||
      cid(r->process_request, sizeof(*r->process_request)) !=
          r->expected_process_request_identity ||
      cid(r->recovery_epoch_certificate,
          sizeof(*r->recovery_epoch_certificate)) !=
          r->expected_recovery_epoch_identity)
    return INVALID;
  const auto &m = *r->manifest;
  const auto &pc = *r->process_certificate;
  const auto &ps = *r->process_summary;
  const auto &pr = *r->process_request;
  const auto &ec = *r->recovery_epoch_certificate;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 195;
  c.accepted = 1;
  c.revision = r->revision;
  c.target_class = m.target_class;
  c.trust_valid = 1;
  c.binding_valid = 1;
  c.file_lock_held = 1;
  c.evidence_hash = r->evidence_hash;
  c.evaluation_id = r->evaluation_id;
  c.provenance_hash = r->provenance_hash;
  c.activation_token = r->activation_token;
  c.binding_identity = r->expected_binding_identity;
  c.manifest_identity = r->expected_manifest_identity;
  c.trust_certificate_identity = active.trust_identity;
  c.process_certificate_identity = r->expected_process_certificate_identity;
  c.process_request_identity = r->expected_process_request_identity;
  c.recovery_epoch_identity = r->expected_recovery_epoch_identity;
  c.session_identity = m.session_identity;
  c.task_identity = m.task_identity;
  c.transcript_identity = m.transcript_identity;
  c.provider_identity = m.provider_identity;
  c.bundle_identity = m.bundle_identity;
  c.descriptor_identity = m.descriptor_identity;
  c.adapter_identity = m.adapter_identity;
  c.recovery_identity = m.recovery_identity;
  c.catalog_identity = m.catalog_identity;
  c.process_identity = pc.process_identity;
  c.toolchain_identity = m.toolchain_identity;
  c.clock_identity = m.clock_identity;
  c.platform_identity = m.platform_identity;
  c.sealing_identity = m.sealing_identity;
  std::memcpy(c.locked_sha256, r->binding->observed_sha256, 32);
  uint32_t reason = 0;
  if (pc.struct_size != sizeof(pc) || pc.abi_version != 190 || !pc.accepted ||
      ps.struct_size != sizeof(ps) || ps.abi_version != 190 || !ps.accepted ||
      pr.struct_size != sizeof(pr) || pr.abi_version != 190 ||
      !pr.loader_request || !pr.launch_manifest)
    reason = WM_AUTHENTICATED_ACTIVATION_ABSTAIN_CONTAINMENT;
  else {
    const auto &lr = *pr.loader_request;
    const auto &lm = *pr.launch_manifest;
    if (!lr.plugin_descriptor ||
        lr.expected_provider_manifest_identity != m.provider_identity ||
        lr.expected_plugin_descriptor_identity != m.descriptor_identity ||
        lr.expected_transcript_suite_identity != m.transcript_identity ||
        lr.plugin_descriptor->model_loader_identity != m.adapter_identity ||
        lm.worker_binary_identity != m.bundle_identity ||
        pc.worker_binary_identity != m.bundle_identity ||
        lm.worker_file_length != r->binding->file_length ||
        std::memcmp(lm.worker_sha256, r->binding->observed_sha256, 32))
      reason = WM_AUTHENTICATED_ACTIVATION_ABSTAIN_TRUST;
    else
      c.selected_tuple_bound = 1;
  }
  if (!reason && pc.abstained &&
      pc.abstention_reason == WM_PROVIDER_PROCESS_ABSTAIN_CAPACITY)
    reason = WM_AUTHENTICATED_ACTIVATION_ABSTAIN_CAPACITY;
  else if (!reason && pc.abstained &&
           pc.abstention_reason == WM_PROVIDER_PROCESS_ABSTAIN_TIMEOUT)
    reason = WM_AUTHENTICATED_ACTIVATION_ABSTAIN_DEADLINE;
  else if (!reason &&
           (!pc.complete || !pc.launch_manifest_valid ||
            !pc.path_policy_valid || !pc.worker_launched ||
            !pc.no_ambient_handle_inheritance ||
            !pc.kill_on_host_close_applied || !pc.memory_limit_applied ||
            !pc.active_process_limit_applied || !pc.ui_restrictions_applied ||
            !pc.host_survived))
    reason = WM_AUTHENTICATED_ACTIVATION_ABSTAIN_CONTAINMENT;
  else if (!reason)
    c.process_containment_valid = 1;
  if (!reason &&
      (!pc.protocol_valid || !pc.ready_received || !pc.response_received))
    reason = WM_AUTHENTICATED_ACTIVATION_ABSTAIN_PROTOCOL;
  else if (!reason && !pc.transcript_reproduced)
    reason = WM_AUTHENTICATED_ACTIVATION_ABSTAIN_PROVIDER_RESULT;
  else if (!reason) {
    c.protocol_valid = 1;
    c.provider_result_valid = 1;
  }
  if (!reason && pc.elapsed_time_ms * UINT64_C(1000000) > m.deadline_ns)
    reason = WM_AUTHENTICATED_ACTIVATION_ABSTAIN_DEADLINE;
  if (!reason &&
      (ec.struct_size != sizeof(ec) || ec.abi_version != 192 || !ec.complete ||
       !ec.reset_authenticated || !ec.strict_epoch_advance ||
       !ec.one_half_open_probe || !ec.half_open_checkpoint_committed ||
       !ec.half_open_equivalent || !ec.circuit_closed ||
       !ec.commit_publish_valid || !ec.no_checkpoint_reuse ||
       !ec.no_request_reuse || !ec.no_duplicate_commit ||
       !ec.no_duplicate_publish || !ec.no_skipped_step || !ec.host_survived ||
       r->expected_recovery_epoch_identity != m.recovery_identity))
    reason = WM_AUTHENTICATED_ACTIVATION_ABSTAIN_RECOVERY;
  else if (!reason) {
    c.recovery_epoch_valid = 1;
    c.checkpoint_commit_valid = 1;
    c.replay_boundary_valid = 1;
    c.publication_after_commit = 1;
    c.no_duplicate_publication = 1;
    c.terminal_checkpoint_identity = ec.terminal_checkpoint_identity;
  }
  worldmodel::activation_file::Observation observed{};
  const bool unchanged =
      worldmodel::activation_file::observe(active.file, observed) &&
      observed.device == r->binding->volume_serial &&
      observed.file == r->binding->file_index &&
      observed.length == r->binding->file_length &&
      !std::memcmp(observed.sha256.data(), r->binding->observed_sha256, 32) &&
      cid(observed.bytes.data(), observed.bytes.size()) == m.bundle_identity;
  c.file_identity_unchanged = unchanged;
  c.file_digest_unchanged = unchanged;
  if (unchanged)
    std::memcpy(c.finalized_sha256, observed.sha256.data(), 32);
  else if (!reason)
    reason = WM_AUTHENTICATED_ACTIVATION_ABSTAIN_TRUST;
  c.task_bound = c.selected_tuple_bound && m.task_identity != 0 &&
                 m.transcript_identity != 0;
  c.worker_exited = pc.worker_exited;
  c.worker_reaped = pc.worker_reaped;
  if (!reason && (!c.worker_exited || !c.worker_reaped))
    reason = WM_AUTHENTICATED_ACTIVATION_ABSTAIN_CONTAINMENT;
  const bool closed = close_active();
  c.lock_closed_exactly_once = closed;
  c.file_lock_held = unchanged;
  c.host_survived = pc.host_survived;
  if (!closed && !reason)
    reason = WM_AUTHENTICATED_ACTIVATION_ABSTAIN_CONTAINMENT;
  if (reason) {
    c.status = WM_AUTHENTICATED_ACTIVATION_ABSTAINED;
    c.abstained = 1;
    c.abstention_reason = reason;
  } else {
    c.status = WM_AUTHENTICATED_ACTIVATION_COMPLETE;
    c.complete = 1;
  }
  wm_authenticated_provider_activation_summary s{};
  summarize(c, s);
  *out = c;
  *sum = s;
  return 0;
}
extern "C" uint32_t wm_abort_authenticated_provider_activation(uint64_t token) {
  if (!token || active.token != token)
    return INVALID;
  return close_active() ? 0 : INVALID;
}
