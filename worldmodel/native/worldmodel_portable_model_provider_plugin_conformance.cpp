#include "worldmodel_portable_model_provider_plugin_conformance.h"
#include <cmath>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
constexpr unsigned char CANARY = 0xC7;
thread_local wm_portable_model_provider_plugin_conformance_certificate scratch;
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool close(double a, double b) {
  return std::isfinite(a) && std::isfinite(b) && std::fabs(a - b) <= 1e-12;
}
template <class A, class B> bool same_function(A a, B b) {
  static_assert(sizeof(A) == sizeof(B),
                "provider function pointers must share one ABI representation");
  return std::memcmp(&a, &b, sizeof(a)) == 0;
}
template <class T> struct Guarded {
  unsigned char pre[WM_PROVIDER_PLUGIN_CANARY_BYTES];
  T value;
  unsigned char post[WM_PROVIDER_PLUGIN_CANARY_BYTES];
};
template <class T> void init(Guarded<T> &g) {
  std::memset(&g, 0, sizeof(g));
  std::memset(g.pre, CANARY, sizeof(g.pre));
  std::memset(g.post, CANARY, sizeof(g.post));
}
template <class T> bool guarded(const Guarded<T> &g) {
  for (unsigned char x : g.pre)
    if (x != CANARY)
      return false;
  for (unsigned char x : g.post)
    if (x != CANARY)
      return false;
  return true;
}
struct State {
  unsigned char bytes[WM_PROVIDER_PLUGIN_MAX_STATE_BYTES];
};
bool predecessor_ok(const wm_offline_portable_inference_session_certificate &c,
                    const wm_offline_portable_inference_session_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 187 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.complete + c.abstained == 1 && c.evaluation_id &&
         c.provider_manifest_identity && c.transcript_suite_identity &&
         !c.semantic_physical_correctness_proven &&
         !c.causal_sufficiency_proven && !c.realtime_guarantee_proven &&
         !c.safety_proven && !c.deployment_authorized &&
         !c.controller_authorized && !c.runtime_active && !c.model_loaded &&
         !c.hardware_approved && !c.execution_authorized &&
         !c.policy_authorized && !c.safety_authorized && !c.network_accessed &&
         !c.device_accessed && !c.actuator_accessed && !c.reserved0 &&
         !c.reserved1 && s.struct_size == sizeof(s) && s.abi_version == 187 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.evaluation_id == c.evaluation_id &&
         s.offline_session_valid == c.offline_session_valid &&
         !s.semantic_physical_correctness_proven &&
         !s.causal_sufficiency_proven && !s.realtime_guarantee_proven &&
         !s.safety_proven && !s.deployment_authorized &&
         !s.execution_authorized && !s.network_accessed && !s.device_accessed &&
         !s.actuator_accessed;
}
void fill(const wm_portable_model_provider_plugin_conformance_certificate &c,
          wm_portable_model_provider_plugin_conformance_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 188;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.target_class = c.target_class;
  s.step_count = c.step_count;
  s.evaluated_step_count = c.evaluated_step_count;
  s.passed_step_count = c.passed_step_count;
  s.failed_step_count = c.failed_step_count;
  s.predecessor_session_valid = c.predecessor_session_valid;
  s.descriptor_valid = c.descriptor_valid;
  s.table_version_valid = c.table_version_valid;
  s.table_entries_valid = c.table_entries_valid;
  s.inspection_valid = c.inspection_valid;
  s.lifecycle_valid = c.create_valid && c.reset_valid &&
                      c.destroy_exactly_once_valid &&
                      c.use_after_destroy_rejected && c.double_destroy_rejected;
  s.replay_valid = c.replay_valid;
  s.caller_ownership_valid = c.caller_ownership_valid;
  s.canaries_intact = c.canaries_intact;
  s.plugin_conformant = c.plugin_conformant;
  s.valid_positive_conformance = c.valid_positive_conformance;
  s.valid_negative_conformance = c.valid_negative_conformance;
  s.evaluation_id = c.evaluation_id;
  s.session_evaluation_id = c.session_evaluation_id;
  s.plugin_descriptor_id = c.plugin_descriptor_id;
  s.function_table_identity = c.function_table_identity;
  s.plugin_binary_identity = c.plugin_binary_identity;
  s.build_toolchain_identity = c.build_toolchain_identity;
}
} // namespace
extern "C" uint32_t wm_verify_portable_model_provider_plugin_conformance(
    const wm_portable_model_provider_plugin_conformance_request *r,
    wm_portable_model_provider_plugin_conformance_certificate *out,
    wm_portable_model_provider_plugin_conformance_summary *summary) {
  if (!r || !out || !summary || !r->session_certificate ||
      !r->session_summary || !r->provider_manifest || !r->transcript_suite ||
      !r->plugin_descriptor || !r->function_table)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 188 ||
      r->proposal_only != 1 || !r->evaluation_revision ||
      !r->certificate_step_capacity ||
      r->certificate_step_capacity > WM_OFFLINE_INFERENCE_MAX_STEPS ||
      r->reserved0 || r->reserved1 || r->reserved2 ||
      !r->evaluation_evidence_hash || !r->evaluation_id ||
      !r->evaluation_provenance_hash)
    return INVALID;
  const uint64_t expected[] = {r->expected_session_certificate_identity,
                               r->expected_session_summary_identity,
                               r->expected_provider_manifest_identity,
                               r->expected_transcript_suite_identity,
                               r->expected_plugin_descriptor_identity,
                               r->expected_function_table_identity,
                               r->expected_plugin_binary_identity,
                               r->expected_build_toolchain_identity,
                               r->expected_model_loader_identity,
                               r->expected_tensor_schema_identity};
  for (uint32_t i = 0; i < 10; ++i)
    if (!expected[i])
      return INVALID;
  const void *inputs[] = {r,
                          r->session_certificate,
                          r->session_summary,
                          r->provider_manifest,
                          r->transcript_suite,
                          r->plugin_descriptor,
                          r->function_table};
  const size_t sizes[] = {sizeof(*r),
                          sizeof(*r->session_certificate),
                          sizeof(*r->session_summary),
                          sizeof(*r->provider_manifest),
                          sizeof(*r->transcript_suite),
                          sizeof(*r->plugin_descriptor),
                          sizeof(*r->function_table)};
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (uint32_t i = 0; i < 7; ++i)
    if (overlap(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlap(summary, sizeof(*summary), inputs[i], sizes[i]))
      return ALIAS;
  const auto &sc = *r->session_certificate;
  const auto &ss = *r->session_summary;
  const auto &p = *r->provider_manifest;
  const auto &q = *r->transcript_suite;
  const auto &d = *r->plugin_descriptor;
  const auto &t = *r->function_table;
  if (!predecessor_ok(sc, ss) || cid(&sc, sizeof(sc)) != expected[0] ||
      cid(&ss, sizeof(ss)) != expected[1] ||
      cid(&p, sizeof(p)) != expected[2] || cid(&q, sizeof(q)) != expected[3] ||
      cid(&d, sizeof(d)) != expected[4])
    return INVALID;
  if (p.struct_size != sizeof(p) || p.abi_version != 187 ||
      p.proposal_only != 1 || p.immutable_content_addressed != 1 ||
      q.struct_size != sizeof(q) || q.abi_version != 187 ||
      q.proposal_only != 1 || sc.provider_manifest_identity != expected[2] ||
      sc.transcript_suite_identity != expected[3])
    return INVALID;
  if (d.struct_size != sizeof(d) || d.abi_version != 188 ||
      d.proposal_only != 1 || !d.revision || d.plugin_available > 1 ||
      d.immutable_content_addressed != 1 ||
      d.api_major != WM_PROVIDER_PLUGIN_API_MAJOR ||
      d.api_minor != WM_PROVIDER_PLUGIN_API_MINOR ||
      d.function_table_size != sizeof(t) || !d.required_state_bytes ||
      d.required_state_bytes > WM_PROVIDER_PLUGIN_MAX_STATE_BYTES ||
      d.caller_owned_state != 1 || d.caller_owned_io != 1 ||
      d.retains_input_pointer || d.retains_output_pointer ||
      d.offline_only != 1 || d.deterministic_required != 1 ||
      !d.state_dimension ||
      d.state_dimension > WM_OFFLINE_INFERENCE_MAX_VALUES ||
      !d.action_dimension ||
      d.action_dimension > WM_OFFLINE_INFERENCE_MAX_VALUES ||
      d.memory_dimension > WM_OFFLINE_INFERENCE_MAX_VALUES ||
      d.numerical_mode != WM_OFFLINE_INFERENCE_NUMERICAL_BINARY64 ||
      d.tensor_layout != WM_OFFLINE_INFERENCE_LAYOUT_DENSE_ROW_MAJOR ||
      d.network_capability || d.device_capability || d.actuator_capability ||
      d.controller_capability || d.hardware_capability ||
      d.execution_capability || d.reserved0 || !d.evidence_hash ||
      !d.descriptor_id || !d.provenance_hash || !d.sealing_identity ||
      d.offline_session_certificate_identity != expected[0] ||
      d.provider_manifest_identity != expected[2] ||
      d.transcript_suite_identity != expected[3] ||
      d.plugin_binary_identity != expected[6] ||
      d.build_toolchain_identity != expected[7] ||
      d.model_loader_identity != expected[8] ||
      d.tensor_schema_identity != expected[9] ||
      d.function_table_identity != expected[5])
    return INVALID;
  if (t.struct_size != sizeof(t) || t.api_major != 1 || t.api_minor != 0 ||
      t.reserved0 || t.function_table_identity != expected[5] || !t.inspect ||
      !t.create || !t.reset || !t.infer || !t.destroy ||
      same_function(t.inspect, t.create) || same_function(t.reset, t.destroy))
    return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 188;
  c.accepted = 1;
  c.evaluation_revision = r->evaluation_revision;
  c.target_class = q.target_class;
  c.step_count = q.step_count;
  c.predecessor_session_valid = sc.offline_session_valid;
  c.evaluation_evidence_hash = r->evaluation_evidence_hash;
  c.evaluation_id = r->evaluation_id;
  c.evaluation_provenance_hash = r->evaluation_provenance_hash;
  c.session_certificate_identity = expected[0];
  c.session_evaluation_id = sc.evaluation_id;
  c.provider_manifest_identity = expected[2];
  c.transcript_suite_identity = expected[3];
  c.plugin_descriptor_identity = expected[4];
  c.plugin_descriptor_id = d.descriptor_id;
  c.function_table_identity = expected[5];
  c.plugin_binary_identity = expected[6];
  c.build_toolchain_identity = expected[7];
  c.model_loader_identity = expected[8];
  c.tensor_schema_identity = expected[9];
  c.sealing_identity = d.sealing_identity;
  c.identity_consistent = 1;
  c.descriptor_valid = 1;
  c.table_version_valid = 1;
  c.table_entries_valid = 1;
  if (q.step_count > r->certificate_step_capacity)
    c.abstention_reason = WM_PROVIDER_PLUGIN_ABSTAIN_CAPACITY;
  else if (sc.abstained || !p.provider_available || !d.plugin_available)
    c.abstention_reason = WM_PROVIDER_PLUGIN_ABSTAIN_ARTIFACT_UNAVAILABLE;
  else if (!sc.offline_session_valid) {
    c.valid_negative_conformance = 1;
  } else {
    Guarded<wm_provider_plugin_inspection> ig;
    init(ig);
    uint32_t ie = t.inspect(&d, &ig.value);
    c.inspection_valid =
        ie == 0 && guarded(ig) && ig.value.struct_size == sizeof(ig.value) &&
        ig.value.status == 0 && ig.value.api_major == 1 &&
        ig.value.api_minor == 0 && ig.value.function_table_size == sizeof(t) &&
        ig.value.required_state_bytes == d.required_state_bytes &&
        ig.value.state_dimension == d.state_dimension &&
        ig.value.action_dimension == d.action_dimension &&
        ig.value.memory_dimension == d.memory_dimension &&
        ig.value.numerical_mode == d.numerical_mode &&
        ig.value.tensor_layout == d.tensor_layout &&
        ig.value.offline_only == 1 && ig.value.deterministic == 1 &&
        !ig.value.reserved0 && !ig.value.reserved1 &&
        ig.value.descriptor_id == d.descriptor_id &&
        ig.value.function_table_identity == expected[5] &&
        ig.value.plugin_binary_identity == expected[6];
    Guarded<State> sg;
    init(sg);
    uint32_t used = 0;
    c.create_valid = t.create(&d, sg.value.bytes,
                              WM_PROVIDER_PLUGIN_MAX_STATE_BYTES, &used) == 0 &&
                     used == d.required_state_bytes && guarded(sg);
    unsigned char first_state[WM_OFFLINE_INFERENCE_MAX_STEPS]
                             [WM_PROVIDER_PLUGIN_MAX_STATE_BYTES]{};
    wm_offline_inference_provider_output
        first_output[WM_OFFLINE_INFERENCE_MAX_STEPS]{};
    c.reset_valid =
        c.create_valid && t.reset(sg.value.bytes, used) == 0 && guarded(sg);
    c.canaries_intact = c.inspection_valid && guarded(sg);
    c.caller_ownership_valid = 1;
    c.replay_valid = 1;
    c.state_evolution_valid = 1;
    c.inference_valid = 1;
    uint32_t failed = 0;
    for (uint32_t pass = 0; pass < 2; ++pass) {
      if (pass == 1 && t.reset(sg.value.bytes, used) != 0)
        c.reset_valid = 0;
      for (uint32_t k = 0; k < q.step_count; ++k) {
        auto &z = q.steps[k];
        auto &x = c.results[k];
        x.step_index = k;
        Guarded<wm_offline_inference_provider_input> in;
        Guarded<wm_offline_inference_provider_output> o;
        init(in);
        init(o);
        in.value.struct_size = sizeof(in.value);
        in.value.state_dimension = q.state_dimension;
        in.value.memory_dimension = q.memory_dimension;
        in.value.step_index = k;
        for (uint32_t i = 0; i < q.state_dimension; ++i)
          in.value.canonical_state[i] = z.expected_canonical_state[i];
        for (uint32_t i = 0; i < q.memory_dimension; ++i)
          in.value.memory_in[i] = z.expected_memory_in[i];
        const auto before = in.value;
        uint32_t e = t.infer(sg.value.bytes, used, &in.value, &o.value);
        bool can = guarded(sg) && guarded(in) && guarded(o);
        bool unchanged = std::memcmp(&before, &in.value, sizeof(before)) == 0;
        bool shape = e == 0 && o.value.struct_size == sizeof(o.value) &&
                     o.value.status == 0 &&
                     o.value.action_dimension == q.action_dimension &&
                     o.value.memory_dimension == q.memory_dimension &&
                     !o.value.reserved0 && !o.value.reserved1 &&
                     !o.value.reserved2 && !o.value.reserved3;
        bool finite = shape, match = shape;
        for (uint32_t i = 0; i < q.action_dimension; ++i) {
          if (!std::isfinite(o.value.canonical_action[i]))
            finite = false;
          if (!close(o.value.canonical_action[i],
                     z.expected_canonical_action[i]))
            match = false;
        }
        for (uint32_t i = 0; i < q.memory_dimension; ++i) {
          if (!std::isfinite(o.value.memory_out[i]))
            finite = false;
          if (!close(o.value.memory_out[i], z.expected_memory_out[i]))
            match = false;
        }
        if (pass == 0) {
          x.first_infer_ok = e == 0;
          x.first_shape_valid = shape;
          x.first_finite = finite;
          x.first_transcript_match = match;
          x.input_unchanged = unchanged;
          x.buffer_canaries_intact = can;
          first_output[k] = o.value;
          std::memcpy(first_state[k], sg.value.bytes, used);
        } else {
          x.replay_infer_ok = e == 0;
          x.replay_shape_valid = shape;
          x.replay_finite = finite;
          x.replay_transcript_match = match;
          x.replay_byte_identical =
              std::memcmp(&first_output[k], &o.value, sizeof(o.value)) == 0;
          x.state_evolution_identical =
              std::memcmp(first_state[k], sg.value.bytes, used) == 0;
          x.step_valid = x.first_infer_ok && x.first_shape_valid &&
                         x.first_finite && x.first_transcript_match &&
                         x.replay_infer_ok && x.replay_shape_valid &&
                         x.replay_finite && x.replay_transcript_match &&
                         x.replay_byte_identical &&
                         x.state_evolution_identical && x.input_unchanged &&
                         x.buffer_canaries_intact && unchanged && can;
          if (x.step_valid)
            ++c.passed_step_count;
          else
            c.failure_indices[failed++] = k;
          ++c.evaluated_step_count;
        }
        if (!unchanged)
          c.caller_ownership_valid = 0;
        if (!can)
          c.canaries_intact = 0;
        if (!shape || !finite || !match)
          c.inference_valid = 0;
        if (pass &&
            std::memcmp(first_output + k, &o.value, sizeof(o.value)) != 0)
          c.replay_valid = 0;
        if (pass && std::memcmp(first_state[k], sg.value.bytes, used) != 0)
          c.state_evolution_valid = 0;
      }
    }
    c.failed_step_count = failed;
    c.destroy_exactly_once_valid =
        t.destroy(sg.value.bytes, used) == 0 && guarded(sg);
    wm_offline_inference_provider_input deadin{};
    deadin.struct_size = sizeof(deadin);
    deadin.state_dimension = q.state_dimension;
    deadin.memory_dimension = q.memory_dimension;
    Guarded<wm_offline_inference_provider_output> deadout;
    init(deadout);
    auto deadbefore = deadout.value;
    c.use_after_destroy_rejected =
        t.infer(sg.value.bytes, used, &deadin, &deadout.value) ==
            WM_PROVIDER_PLUGIN_ERROR_INVALID_LIFECYCLE &&
        std::memcmp(&deadbefore, &deadout.value, sizeof(deadbefore)) == 0 &&
        guarded(deadout) && guarded(sg);
    c.double_destroy_rejected =
        t.destroy(sg.value.bytes, used) ==
            WM_PROVIDER_PLUGIN_ERROR_INVALID_LIFECYCLE &&
        guarded(sg);
    c.plugin_conformant =
        c.inspection_valid && c.create_valid && c.reset_valid &&
        c.inference_valid && c.replay_valid && c.caller_ownership_valid &&
        c.canaries_intact && c.state_evolution_valid &&
        c.destroy_exactly_once_valid && c.use_after_destroy_rejected &&
        c.double_destroy_rejected && !failed;
    c.valid_positive_conformance = c.plugin_conformant;
    c.valid_negative_conformance = !c.plugin_conformant;
  }
  if (c.abstention_reason) {
    c.status = WM_PROVIDER_PLUGIN_ABSTAINED;
    c.abstained = 1;
  } else {
    c.status = WM_PROVIDER_PLUGIN_COMPLETE;
    c.complete = 1;
  }
  wm_portable_model_provider_plugin_conformance_summary s{};
  fill(c, s);
  *out = c;
  *summary = s;
  return 0;
}
