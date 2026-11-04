#include "worldmodel_offline_portable_inference_session.h"
#include <cmath>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_offline_portable_inference_session_certificate scratch;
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
bool registration_ok(
    const wm_promoted_model_artifact_registration_certificate &c,
    const wm_promoted_model_artifact_registration_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 185 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.complete + c.abstained == 1 && c.evaluation_id &&
         c.artifact_manifest_identity && c.world_state_schema_identity &&
         c.action_interface_schema_identity && !c.deployment_authorized &&
         !c.controller_authorized && !c.runtime_active && !c.model_loaded &&
         !c.hardware_approved && !c.execution_authorized &&
         !c.policy_authorized && !c.safety_authorized && !c.reserved0 &&
         !c.reserved1 && s.struct_size == sizeof(s) && s.abi_version == 185 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.evaluation_id == c.evaluation_id &&
         !s.deployment_authorized && !s.execution_authorized;
}
bool conformance_ok(const wm_embodiment_adapter_conformance_certificate &c,
                    const wm_embodiment_adapter_conformance_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 186 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.complete + c.abstained == 1 && c.evaluation_id &&
         c.registration_certificate_identity &&
         c.model_artifact_manifest_identity && c.adapter_manifest_identity &&
         !c.semantic_physical_correctness_proven &&
         !c.realtime_guarantee_proven && !c.safety_proven &&
         !c.deployment_authorized && !c.controller_authorized &&
         !c.runtime_active && !c.model_loaded && !c.hardware_approved &&
         !c.execution_authorized && !c.policy_authorized &&
         !c.safety_authorized && !c.reserved0 && !c.reserved1 &&
         s.struct_size == sizeof(s) && s.abi_version == 186 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.evaluation_id == c.evaluation_id &&
         s.adapter_conformant == c.adapter_conformant &&
         !s.semantic_physical_correctness_proven &&
         !s.realtime_guarantee_proven && !s.safety_proven &&
         !s.deployment_authorized && !s.execution_authorized;
}
void fill(const wm_offline_portable_inference_session_certificate &c,
          wm_offline_portable_inference_session_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 187;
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
  s.candidate_registered = c.candidate_registered;
  s.adapter_conformant = c.adapter_conformant;
  s.provider_contract_valid = c.provider_contract_valid;
  s.deterministic_replay_valid = c.deterministic_replay_valid;
  s.memory_chain_valid = c.memory_chain_valid;
  s.offline_session_valid = c.offline_session_valid;
  s.valid_positive_session = c.valid_positive_session;
  s.valid_negative_session = c.valid_negative_session;
  s.evaluation_id = c.evaluation_id;
  s.registration_evaluation_id = c.registration_evaluation_id;
  s.provider_manifest_id = c.provider_manifest_id;
  s.transcript_suite_id = c.transcript_suite_id;
  s.runtime_provider_identity = c.runtime_provider_identity;
  s.model_loader_identity = c.model_loader_identity;
}
} // namespace
extern "C" uint32_t wm_run_offline_portable_inference_session(
    const wm_offline_portable_inference_session_request *r,
    wm_offline_portable_inference_session_certificate *out,
    wm_offline_portable_inference_session_summary *summary) {
  if (!r || !out || !summary || !r->registration_certificate ||
      !r->registration_summary || !r->model_artifact_manifest ||
      !r->adapter_manifest || !r->adapter_conformance_certificate ||
      !r->adapter_conformance_summary || !r->provider_manifest ||
      !r->transcript_suite || !r->provider)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 187 ||
      r->proposal_only != 1 || !r->evaluation_revision ||
      !r->certificate_step_capacity ||
      r->certificate_step_capacity > WM_OFFLINE_INFERENCE_MAX_STEPS ||
      r->reserved0 || r->reserved1 || r->reserved2 ||
      !r->evaluation_evidence_hash || !r->evaluation_id ||
      !r->evaluation_provenance_hash)
    return INVALID;
  const uint64_t expected[] = {
      r->expected_registration_certificate_identity,
      r->expected_registration_summary_identity,
      r->expected_model_artifact_manifest_identity,
      r->expected_adapter_manifest_identity,
      r->expected_adapter_conformance_certificate_identity,
      r->expected_adapter_conformance_summary_identity,
      r->expected_provider_manifest_identity,
      r->expected_transcript_suite_identity,
      r->expected_runtime_provider_identity,
      r->expected_model_loader_identity,
      r->expected_tensor_layout_identity,
      r->expected_numerical_mode_identity};
  for (uint32_t i = 0; i < 12; ++i)
    if (!expected[i])
      return INVALID;
  const void *inputs[] = {r,
                          r->registration_certificate,
                          r->registration_summary,
                          r->model_artifact_manifest,
                          r->adapter_manifest,
                          r->adapter_conformance_certificate,
                          r->adapter_conformance_summary,
                          r->provider_manifest,
                          r->transcript_suite};
  const size_t sizes[] = {sizeof(*r),
                          sizeof(*r->registration_certificate),
                          sizeof(*r->registration_summary),
                          sizeof(*r->model_artifact_manifest),
                          sizeof(*r->adapter_manifest),
                          sizeof(*r->adapter_conformance_certificate),
                          sizeof(*r->adapter_conformance_summary),
                          sizeof(*r->provider_manifest),
                          sizeof(*r->transcript_suite)};
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (uint32_t i = 0; i < 9; ++i)
    if (overlap(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlap(summary, sizeof(*summary), inputs[i], sizes[i]))
      return ALIAS;
  const auto &rc = *r->registration_certificate;
  const auto &rs = *r->registration_summary;
  const auto &mm = *r->model_artifact_manifest;
  const auto &a = *r->adapter_manifest;
  const auto &cc = *r->adapter_conformance_certificate;
  const auto &cs = *r->adapter_conformance_summary;
  const auto &p = *r->provider_manifest;
  const auto &q = *r->transcript_suite;
  if (!registration_ok(rc, rs) || !conformance_ok(cc, cs) ||
      cid(&rc, sizeof(rc)) != expected[0] ||
      cid(&rs, sizeof(rs)) != expected[1] ||
      cid(&mm, sizeof(mm)) != expected[2] ||
      cid(&a, sizeof(a)) != expected[3] ||
      cid(&cc, sizeof(cc)) != expected[4] ||
      cid(&cs, sizeof(cs)) != expected[5] ||
      cid(&p, sizeof(p)) != expected[6] || cid(&q, sizeof(q)) != expected[7])
    return INVALID;
  if (mm.struct_size != sizeof(mm) || mm.abi_version != 185 ||
      mm.proposal_only != 1 || mm.immutable_content_addressed != 1 ||
      rc.artifact_manifest_identity != expected[2])
    return INVALID;
  if (a.struct_size != sizeof(a) || a.abi_version != 186 ||
      a.proposal_only != 1 || a.immutable_content_addressed != 1 ||
      a.registration_certificate_identity != expected[0] ||
      a.model_artifact_manifest_identity != expected[2] ||
      cc.registration_certificate_identity != expected[0] ||
      cc.model_artifact_manifest_identity != expected[2] ||
      cc.adapter_manifest_identity != expected[3] ||
      cc.target_class != a.target_class)
    return INVALID;
  if (p.struct_size != sizeof(p) || p.abi_version != 187 ||
      p.proposal_only != 1 || !p.revision || p.provider_available > 1 ||
      p.immutable_content_addressed != 1 || p.offline_only != 1 ||
      p.deterministic_required != 1 || !p.state_dimension ||
      p.state_dimension > WM_OFFLINE_INFERENCE_MAX_VALUES ||
      !p.action_dimension ||
      p.action_dimension > WM_OFFLINE_INFERENCE_MAX_VALUES ||
      p.memory_dimension > WM_OFFLINE_INFERENCE_MAX_VALUES ||
      p.numerical_mode != WM_OFFLINE_INFERENCE_NUMERICAL_BINARY64 ||
      p.tensor_layout != WM_OFFLINE_INFERENCE_LAYOUT_DENSE_ROW_MAJOR ||
      p.network_access || p.device_access || p.actuator_access ||
      p.controller_access || p.hardware_access || p.reserved0 || p.reserved1 ||
      !p.evidence_hash || !p.manifest_id || !p.provenance_hash ||
      !p.sealing_identity ||
      p.registration_certificate_identity != expected[0] ||
      p.model_artifact_manifest_identity != expected[2] ||
      p.adapter_manifest_identity != expected[3] ||
      p.adapter_conformance_certificate_identity != expected[4] ||
      p.runtime_provider_identity != expected[8] ||
      p.model_loader_identity != expected[9] ||
      p.tensor_layout_identity != expected[10] ||
      p.numerical_mode_identity != expected[11] ||
      !p.model_input_schema_identity || !p.model_output_schema_identity)
    return INVALID;
  if (q.struct_size != sizeof(q) || q.abi_version != 187 ||
      q.proposal_only != 1 || !q.revision || !q.step_count ||
      q.step_count > WM_OFFLINE_INFERENCE_MAX_STEPS || !q.state_dimension ||
      q.state_dimension > WM_OFFLINE_INFERENCE_MAX_VALUES ||
      !q.action_dimension ||
      q.action_dimension > WM_OFFLINE_INFERENCE_MAX_VALUES ||
      q.memory_dimension > WM_OFFLINE_INFERENCE_MAX_VALUES ||
      q.target_class < 1 || q.target_class > 4 || q.reserved0 || q.reserved1 ||
      q.reserved2 || !q.evidence_hash || !q.suite_id || !q.provenance_hash ||
      !q.sealing_identity || q.provider_manifest_identity != expected[6] ||
      q.adapter_manifest_identity != expected[3] ||
      q.tensor_layout_identity != expected[10] ||
      q.numerical_mode_identity != expected[11])
    return INVALID;
  for (uint32_t k = 0; k < q.step_count; ++k)
    if (q.steps[k].step_index != k || q.steps[k].reserved0 ||
        q.steps[k].reserved1 || q.steps[k].reserved2 ||
        !q.steps[k].source_state_snapshot_identity)
      return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 187;
  c.accepted = 1;
  c.evaluation_revision = r->evaluation_revision;
  c.target_class = q.target_class;
  c.step_count = q.step_count;
  c.candidate_registered = rc.candidate_registered;
  c.adapter_conformant = cc.adapter_conformant;
  c.evaluation_evidence_hash = r->evaluation_evidence_hash;
  c.evaluation_id = r->evaluation_id;
  c.evaluation_provenance_hash = r->evaluation_provenance_hash;
  c.registration_certificate_identity = expected[0];
  c.registration_evaluation_id = rc.evaluation_id;
  c.model_artifact_manifest_identity = expected[2];
  c.adapter_manifest_identity = expected[3];
  c.adapter_conformance_certificate_identity = expected[4];
  c.provider_manifest_identity = expected[6];
  c.provider_manifest_id = p.manifest_id;
  c.transcript_suite_identity = expected[7];
  c.transcript_suite_id = q.suite_id;
  c.runtime_provider_identity = expected[8];
  c.model_loader_identity = expected[9];
  c.tensor_layout_identity = expected[10];
  c.numerical_mode_identity = expected[11];
  c.sealing_identity = q.sealing_identity;
  if (q.step_count > r->certificate_step_capacity)
    c.abstention_reason = WM_OFFLINE_INFERENCE_ABSTAIN_CAPACITY;
  else if (rc.abstained || !mm.artifact_available || !a.adapter_available ||
           cc.abstained || !p.provider_available)
    c.abstention_reason = WM_OFFLINE_INFERENCE_ABSTAIN_ARTIFACT_UNAVAILABLE;
  else {
    c.identity_consistent = 1;
    c.dimensions_consistent = p.state_dimension == a.state_dimension &&
                              p.action_dimension == a.action_dimension &&
                              q.state_dimension == p.state_dimension &&
                              q.action_dimension == p.action_dimension &&
                              q.memory_dimension == p.memory_dimension &&
                              q.target_class == a.target_class;
    c.provider_contract_valid = 1;
    c.deterministic_replay_valid = 1;
    c.memory_chain_valid = 1;
    c.transcript_valid = 1;
    double carried[WM_OFFLINE_INFERENCE_MAX_VALUES] = {};
    bool have_carried = false;
    uint32_t failed = 0;
    const bool eligible = rc.candidate_registered && cc.adapter_conformant &&
                          c.dimensions_consistent;
    for (uint32_t k = 0; k < q.step_count; ++k) {
      const auto &z = q.steps[k];
      auto &x = c.results[k];
      x.step_index = k;
      bool state_ok = eligible, memory_ok = true;
      wm_offline_inference_provider_input in{};
      in.struct_size = sizeof(in);
      in.state_dimension = p.state_dimension;
      in.memory_dimension = p.memory_dimension;
      in.step_index = k;
      for (uint32_t i = 0; i < p.state_dimension; ++i) {
        if (!std::isfinite(z.source_state[i]) ||
            !std::isfinite(z.expected_canonical_state[i]))
          state_ok = false;
        uint32_t j = a.state_source_axis[i];
        if (j >= a.state_dimension)
          state_ok = false;
        else {
          in.canonical_state[i] = z.source_state[j] * a.state_si_scale[i] *
                                  static_cast<double>(a.state_sign[i]);
          if (!close(in.canonical_state[i], z.expected_canonical_state[i]))
            state_ok = false;
        }
        x.canonical_state[i] = in.canonical_state[i];
      }
      for (uint32_t i = 0; i < p.memory_dimension; ++i) {
        in.memory_in[i] = have_carried ? carried[i] : z.expected_memory_in[i];
        if (!close(in.memory_in[i], z.expected_memory_in[i]))
          memory_ok = false;
      }
      x.state_mapping_valid = state_ok;
      x.memory_chain_valid = memory_ok;
      if (!memory_ok)
        c.memory_chain_valid = 0;
      wm_offline_inference_provider_output o1{}, o2{};
      uint32_t e1 = 1, e2 = 1;
      if (eligible && state_ok && memory_ok) {
        x.provider_invoked = 1;
        e1 = r->provider(&in, &o1);
        e2 = r->provider(&in, &o2);
      }
      bool shape =
          x.provider_invoked && e1 == 0 && e2 == 0 &&
          o1.struct_size == sizeof(o1) && o2.struct_size == sizeof(o2) &&
          o1.status == 0 && o2.status == 0 &&
          o1.action_dimension == p.action_dimension &&
          o2.action_dimension == p.action_dimension &&
          o1.memory_dimension == p.memory_dimension &&
          o2.memory_dimension == p.memory_dimension && !o1.reserved0 &&
          !o1.reserved1 && !o1.reserved2 && !o1.reserved3 && !o2.reserved0 &&
          !o2.reserved1 && !o2.reserved2 && !o2.reserved3;
      x.provider_shape_valid = shape;
      bool finite = shape, deterministic = shape, canonical = shape,
           target = shape, bounds = shape;
      double mapped[WM_OFFLINE_INFERENCE_MAX_VALUES] = {};
      for (uint32_t i = 0; i < p.action_dimension; ++i) {
        if (!std::isfinite(o1.canonical_action[i]) ||
            !std::isfinite(o2.canonical_action[i]))
          finite = false;
        if (!close(o1.canonical_action[i], o2.canonical_action[i]))
          deterministic = false;
        if (!close(o1.canonical_action[i], z.expected_canonical_action[i]))
          canonical = false;
        x.canonical_action[i] = o1.canonical_action[i];
        if (a.action_target_axis[i] >= a.action_dimension)
          target = false;
        else
          mapped[a.action_target_axis[i]] =
              o1.canonical_action[i] * a.action_target_scale[i] *
              static_cast<double>(a.action_sign[i]);
      }
      for (uint32_t i = 0; i < p.memory_dimension; ++i) {
        if (!std::isfinite(o1.memory_out[i]) ||
            !std::isfinite(o2.memory_out[i]))
          finite = false;
        if (!close(o1.memory_out[i], o2.memory_out[i]))
          deterministic = false;
        if (!close(o1.memory_out[i], z.expected_memory_out[i]))
          canonical = false;
        x.memory_out[i] = o1.memory_out[i];
        carried[i] = o1.memory_out[i];
      }
      have_carried = shape && finite;
      for (uint32_t i = 0; i < p.action_dimension; ++i) {
        if (!std::isfinite(mapped[i]) ||
            !close(mapped[i], z.expected_target_action[i]))
          target = false;
        if (mapped[i] < a.action_lower_limit[i] ||
            mapped[i] > a.action_upper_limit[i])
          bounds = false;
        x.target_action[i] = mapped[i];
      }
      x.provider_finite = finite;
      x.provider_deterministic = deterministic;
      x.canonical_output_valid = canonical;
      x.target_mapping_valid = target;
      x.bounds_respected = bounds;
      x.step_valid = state_ok && memory_ok && shape && finite &&
                     deterministic && canonical && target && bounds;
      if (!deterministic)
        c.deterministic_replay_valid = 0;
      if (!canonical || !target)
        c.transcript_valid = 0;
      if (x.step_valid)
        ++c.passed_step_count;
      else
        c.failure_indices[failed++] = k;
      ++c.evaluated_step_count;
    }
    c.failed_step_count = failed;
    c.offline_session_valid =
        eligible && c.provider_contract_valid && c.transcript_valid &&
        c.deterministic_replay_valid && c.memory_chain_valid && !failed;
    c.valid_positive_session = c.offline_session_valid;
    c.valid_negative_session = !c.offline_session_valid;
  }
  if (c.abstention_reason) {
    c.status = WM_OFFLINE_INFERENCE_ABSTAINED;
    c.abstained = 1;
  } else {
    c.status = WM_OFFLINE_INFERENCE_COMPLETE;
    c.complete = 1;
  }
  wm_offline_portable_inference_session_summary s{};
  fill(c, s);
  *out = c;
  *summary = s;
  return 0;
}
