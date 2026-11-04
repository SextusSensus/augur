#include "worldmodel_authenticated_live_provider_inference.h"
#include "worldmodel_authenticated_worker_handle_internal.h"
#include "worldmodel_live_provider_process_internal.h"

#include <cmath>
#include <cstdint>
#include <cstring>

namespace {
constexpr uint32_t invalid = 1, alias = 7;
thread_local uint64_t last_session = 0, last_request = 0, last_sequence = 0;

uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool zero(const void *p, size_t n) {
  const auto *b = static_cast<const unsigned char *>(p);
  for (size_t i = 0; i < n; ++i)
    if (b[i])
      return false;
  return true;
}
bool action_schema_valid(const wm_canonical_live_action_schema &s) {
  if (s.struct_size != sizeof(s) || s.abi_version != 198 ||
      s.proposal_only != 1 || !s.revision || !s.action_dimension ||
      s.action_dimension > WM_OFFLINE_INFERENCE_MAX_VALUES ||
      s.numerical_mode != WM_OFFLINE_INFERENCE_NUMERICAL_BINARY64 ||
      s.tensor_layout != WM_OFFLINE_INFERENCE_LAYOUT_DENSE_ROW_MAJOR ||
      s.reserved0 || !s.evidence_hash || !s.schema_id || !s.provenance_hash ||
      !s.sealing_identity)
    return false;
  for (uint32_t i = 0; i < WM_OFFLINE_INFERENCE_MAX_VALUES; ++i) {
    const auto &c = s.coordinates[i];
    if (i >= s.action_dimension) {
      if (!zero(&c, sizeof(c)))
        return false;
      continue;
    }
    if (c.struct_size != sizeof(c) || c.abi_version != 198 ||
        c.action_index != i || c.action_kind < WM_LIVE_ACTION_KIND_POSITION ||
        c.action_kind > WM_LIVE_ACTION_KIND_VIRTUAL_CONTROL || !c.entity_kind ||
        !c.unit || c.reserved0 || !c.entity_id || !c.coordinate_id ||
        !std::isfinite(c.lower_bound) || !std::isfinite(c.upper_bound) ||
        c.lower_bound > c.upper_bound)
      return false;
  }
  return true;
}
void summarize(const wm_authenticated_live_provider_inference_certificate &c,
               wm_authenticated_live_provider_inference_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 198;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.abstention_reason = c.abstention_reason;
  s.proposal_only = 1;
  s.target_class = c.target_class;
  s.exact_worker_used = c.exact_worker_used;
  s.protocol_valid = c.sequence_valid && c.length_valid && c.digest_valid &&
                     c.canaries_valid;
  s.finite_result = c.finite_result;
  s.worker_reaped = c.worker_reaped;
  s.inference_id = c.inference_id;
  s.session_identity = c.session_identity;
  s.request_identity = c.request_identity;
  s.request_sequence = c.request_sequence;
  s.provider_identity = c.provider_identity;
  s.bundle_identity = c.bundle_identity;
  s.result_identity = c.result_identity;
}
} // namespace

extern "C" uint32_t wm_run_authenticated_live_provider_inference(
    const wm_authenticated_live_provider_inference_request *r,
    wm_authenticated_live_provider_inference_certificate *out,
    wm_authenticated_live_provider_inference_summary *sum) {
  if (!r || !out || !sum || !r->tensor || !r->action_schema || !r->binding ||
      !r->activation_manifest || !r->process_request)
    return invalid;
  const void *inputs[] = {r, r->tensor, r->action_schema, r->binding,
                          r->activation_manifest, r->process_request};
  const size_t sizes[] = {sizeof(*r), sizeof(*r->tensor),
                          sizeof(*r->action_schema), sizeof(*r->binding),
                          sizeof(*r->activation_manifest),
                          sizeof(*r->process_request)};
  if (overlap(out, sizeof(*out), sum, sizeof(*sum)))
    return alias;
  for (size_t i = 0; i < 6; ++i)
    if (overlap(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlap(sum, sizeof(*sum), inputs[i], sizes[i]))
      return alias;
  if (r->struct_size != sizeof(*r) || r->abi_version != 198 ||
      r->proposal_only != 1 || !r->revision ||
      (r->target_class != 1 && r->target_class != 2) || r->reserved0 ||
      r->reserved1 || r->reserved2 || !r->evidence_hash || !r->inference_id ||
      !r->provenance_hash || !r->session_identity || !r->request_identity ||
      !r->request_sequence || !r->expected_tensor_identity ||
      !r->expected_action_schema_identity || !r->expected_binding_identity ||
      !r->expected_manifest_identity || !r->expected_process_request_identity ||
      !r->expected_plugin_descriptor_identity)
    return invalid;
  if (cid(r->tensor, sizeof(*r->tensor)) != r->expected_tensor_identity ||
      cid(r->action_schema, sizeof(*r->action_schema)) !=
          r->expected_action_schema_identity ||
      cid(r->binding, sizeof(*r->binding)) != r->expected_binding_identity ||
      cid(r->activation_manifest, sizeof(*r->activation_manifest)) !=
          r->expected_manifest_identity ||
      cid(r->process_request, sizeof(*r->process_request)) !=
          r->expected_process_request_identity)
    return invalid;
  const auto &tensor = *r->tensor;
  const auto &schema = *r->action_schema;
  const auto &binding = *r->binding;
  const auto &manifest = *r->activation_manifest;
  const auto &process_request = *r->process_request;
  if (tensor.struct_size != sizeof(tensor) || tensor.abi_version != 197 ||
      !tensor.accepted || tensor.status != WM_PROVIDER_STATE_TENSOR_MATERIALIZED ||
      !tensor.materialized || tensor.abstained || !tensor.state_dimension ||
      !tensor.exact_channel_identity || !tensor.affine_transform_verified ||
      !tensor.finite_output || !tensor.canonical_tensor_order ||
      cid(&tensor.provider_input, sizeof(tensor.provider_input)) !=
          tensor.input_content_identity ||
      !action_schema_valid(schema))
    return invalid;
  if (binding.struct_size != sizeof(binding) || binding.abi_version != 195 ||
      !binding.accepted || binding.status != WM_AUTHENTICATED_ACTIVATION_COMPLETE ||
      !binding.complete || binding.abstained || !binding.handle_open ||
      !binding.handle_noninheritable || !binding.deny_write_share ||
      !binding.deny_delete_share || !binding.canonical_path_valid ||
      !binding.length_valid || !binding.sha256_valid ||
      !binding.content_identity_valid || !binding.activation_token ||
      manifest.struct_size != sizeof(manifest) || manifest.abi_version != 195 ||
      manifest.proposal_only != 1 || manifest.target_class != r->target_class ||
      manifest.session_identity != r->session_identity ||
      manifest.provider_identity != binding.provider_identity ||
      manifest.bundle_identity != binding.bundle_identity ||
      manifest.expected_file_length != binding.file_length ||
      std::memcmp(manifest.expected_sha256, binding.observed_sha256, 32) ||
      manifest.process_request_identity != r->expected_process_request_identity ||
      process_request.struct_size != sizeof(process_request) ||
      process_request.abi_version != 190 || !process_request.loader_request ||
      !process_request.launch_manifest ||
      (process_request.launch_manifest != nullptr &&
       cid(process_request.launch_manifest,
           sizeof(*process_request.launch_manifest)) !=
           process_request.expected_launch_manifest_identity))
    return invalid;
  const auto &loader = *process_request.loader_request;
  if (!loader.plugin_descriptor ||
      cid(loader.plugin_descriptor, sizeof(*loader.plugin_descriptor)) !=
          r->expected_plugin_descriptor_identity ||
      manifest.descriptor_identity != r->expected_plugin_descriptor_identity)
    return invalid;
  const auto &descriptor = *loader.plugin_descriptor;
  if (descriptor.struct_size != sizeof(descriptor) || descriptor.abi_version != 188 ||
      !descriptor.plugin_available || descriptor.proposal_only != 1 ||
      descriptor.state_dimension != tensor.state_dimension ||
      descriptor.memory_dimension != tensor.memory_dimension ||
      descriptor.action_dimension != schema.action_dimension ||
      descriptor.tensor_schema_identity != tensor.schema_identity ||
      descriptor.network_capability || descriptor.device_capability ||
      descriptor.actuator_capability || descriptor.controller_capability ||
      descriptor.hardware_capability || descriptor.execution_capability ||
      last_request == r->request_identity ||
      (last_session == r->session_identity &&
       r->request_sequence <= last_sequence) ||
      !worldmodel::authenticated_worker::matches_active_binding(binding))
    return invalid;

  last_session = r->session_identity;
  last_request = r->request_identity;
  last_sequence = r->request_sequence;
  worldmodel::live_provider_process::Receipt receipt{};
  bool invoked = false;
#if defined(_WIN32)
  invoked = worldmodel::live_provider_process::run_windows_locked_path(
      binding.canonical_worker_path, *process_request.launch_manifest, descriptor,
      tensor.provider_input, r->session_identity, r->request_identity,
      r->request_sequence, receipt);
#elif defined(__linux__)
  int executable = -1;
  if (worldmodel::authenticated_worker::duplicate_active_snapshot(
          binding.bundle_identity, binding.file_length, binding.observed_sha256,
          32, executable))
    invoked = worldmodel::live_provider_process::run_linux_from_descriptor(
        executable, *process_request.launch_manifest, descriptor,
        tensor.provider_input, r->session_identity, r->request_identity,
        r->request_sequence, receipt);
#endif
  bool unchanged = false;
  const bool closed = worldmodel::authenticated_worker::finalize_active_snapshot(
      binding.activation_token, binding.bundle_identity, binding.file_length,
      binding.observed_sha256, 32, unchanged);

  wm_authenticated_live_provider_inference_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 198;
  c.accepted = 1;
  c.revision = r->revision;
  c.target_class = r->target_class;
  c.tensor_valid = 1;
  c.action_schema_valid = 1;
  c.binding_valid = 1;
  c.exact_worker_used = unchanged;
  c.worker_launched = receipt.worker_launched;
  c.request_sent = receipt.request_sent;
  c.response_received = receipt.response_received;
  c.sequence_valid = receipt.sequence_valid;
  c.length_valid = receipt.length_valid;
  c.digest_valid = receipt.digest_valid;
  c.canaries_valid = receipt.canaries_valid;
  c.worker_exited = receipt.worker_exited;
  c.worker_reaped = receipt.worker_reaped;
  c.resources_accounted = receipt.resources_accounted;
  c.lock_closed_exactly_once = closed;
  c.proposal_only = 1;
  c.evidence_hash = r->evidence_hash;
  c.inference_id = r->inference_id;
  c.provenance_hash = r->provenance_hash;
  c.session_identity = r->session_identity;
  c.request_identity = r->request_identity;
  c.request_sequence = r->request_sequence;
  c.tensor_identity = r->expected_tensor_identity;
  c.input_content_identity = tensor.input_content_identity;
  c.action_schema_identity = r->expected_action_schema_identity;
  c.binding_identity = r->expected_binding_identity;
  c.manifest_identity = r->expected_manifest_identity;
  c.process_request_identity = r->expected_process_request_identity;
  c.plugin_descriptor_identity = r->expected_plugin_descriptor_identity;
  c.provider_identity = binding.provider_identity;
  c.bundle_identity = binding.bundle_identity;
  c.process_identity = receipt.process_identity;
  c.elapsed_time_ns = receipt.elapsed_time_ns;
  c.peak_memory_bytes = receipt.peak_memory_bytes;

  uint32_t reason = 0;
  if (!invoked || !unchanged || !closed)
    reason = receipt.timed_out ? WM_LIVE_INFERENCE_ABSTAIN_TIMEOUT
                               : WM_LIVE_INFERENCE_ABSTAIN_CONTAINMENT;
  const auto &proposal = receipt.result.output;
  bool dimensions = proposal.struct_size == sizeof(proposal) &&
                    proposal.status == 0 &&
                    proposal.action_dimension == descriptor.action_dimension &&
                    proposal.memory_dimension == descriptor.memory_dimension &&
                    !proposal.reserved0 && !proposal.reserved1 &&
                    !proposal.reserved2 && !proposal.reserved3 &&
                    receipt.result.provider_state_bytes ==
                        descriptor.required_state_bytes;
  bool finite = dimensions, unused = dimensions, bounded = dimensions;
  for (uint32_t i = 0; i < WM_OFFLINE_INFERENCE_MAX_VALUES; ++i) {
    finite = finite &&
             (i >= proposal.action_dimension ||
              std::isfinite(proposal.canonical_action[i])) &&
             (i >= proposal.memory_dimension ||
              std::isfinite(proposal.memory_out[i]));
    unused = unused &&
             (i < proposal.action_dimension || proposal.canonical_action[i] == 0) &&
             (i < proposal.memory_dimension || proposal.memory_out[i] == 0);
    bounded = bounded &&
              (i >= proposal.action_dimension ||
               (proposal.canonical_action[i] >= schema.coordinates[i].lower_bound &&
                proposal.canonical_action[i] <= schema.coordinates[i].upper_bound));
  }
  c.dimensions_valid = dimensions;
  c.finite_result = finite;
  c.canonical_unused_zero = unused;
  if (!reason && (!receipt.response_received || !dimensions || !finite || !unused ||
                  !bounded))
    reason = WM_LIVE_INFERENCE_ABSTAIN_PROVIDER;
  if (!reason) {
    c.complete = 1;
    c.status = WM_LIVE_INFERENCE_COMPLETE;
    c.proposal = proposal;
    std::memcpy(c.provider_state_sha256,
                receipt.result.provider_state_sha256, 32);
    c.provider_state_identity =
        cid(c.provider_state_sha256, sizeof(c.provider_state_sha256));
    c.result_identity = cid(&receipt.result, sizeof(receipt.result));
  } else {
    c.abstained = 1;
    c.status = WM_LIVE_INFERENCE_ABSTAINED;
    c.abstention_reason = reason;
  }
  wm_authenticated_live_provider_inference_summary s{};
  summarize(c, s);
  *out = c;
  *sum = s;
  return 0;
}
