#include "worldmodel_embodiment_adapter_conformance.h"
#include <cmath>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_embodiment_adapter_conformance_certificate scratch;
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
         c.complete + c.abstained == 1 && c.stratum_count &&
         c.stratum_count <= WM_MAX_NOVELTY_STRATA && c.evaluation_id &&
         c.artifact_manifest_identity && c.model_artifact_identity &&
         c.world_state_schema_identity && c.action_interface_schema_identity &&
         !c.adapter_semantic_equivalence_proven &&
         !c.unseen_embodiment_compatibility_proven &&
         !c.causal_sufficiency_proven && !c.training_causality_proven &&
         !c.future_persistence_proven &&
         !c.arbitrary_environment_generalization_proven &&
         !c.general_robotics_competence_proven && !c.safety_proven &&
         !c.deployment_authorized && !c.controller_authorized &&
         !c.runtime_active && !c.model_loaded && !c.hardware_approved &&
         !c.execution_authorized && !c.policy_authorized &&
         !c.safety_authorized && !c.reserved0 && !c.reserved1 &&
         s.struct_size == sizeof(s) && s.abi_version == 185 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.stratum_count == c.stratum_count &&
         s.evaluation_id == c.evaluation_id &&
         !s.adapter_semantic_equivalence_proven &&
         !s.unseen_embodiment_compatibility_proven &&
         !s.causal_sufficiency_proven && !s.training_causality_proven &&
         !s.future_persistence_proven &&
         !s.arbitrary_environment_generalization_proven &&
         !s.general_robotics_competence_proven && !s.safety_proven &&
         !s.deployment_authorized && !s.execution_authorized;
}
void fill(const wm_embodiment_adapter_conformance_certificate &c,
          wm_embodiment_adapter_conformance_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 186;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.target_class = c.target_class;
  s.probe_count = c.probe_count;
  s.evaluated_probe_count = c.evaluated_probe_count;
  s.conformant_probe_count = c.conformant_probe_count;
  s.failed_probe_count = c.failed_probe_count;
  s.candidate_registered = c.candidate_registered;
  s.identity_consistent = c.identity_consistent;
  s.schema_consistent = c.schema_consistent;
  s.dimension_consistent = c.dimension_consistent;
  s.unit_scale_conformant = c.unit_scale_conformant;
  s.frame_conformant = c.frame_conformant;
  s.axis_order_conformant = c.axis_order_conformant;
  s.sign_conformant = c.sign_conformant;
  s.action_modes_conformant = c.action_modes_conformant;
  s.policies_conformant = c.policies_conformant;
  s.timing_declaration_valid = c.timing_declaration_valid;
  s.adapter_conformant = c.adapter_conformant;
  s.valid_positive_conformance = c.valid_positive_conformance;
  s.valid_negative_conformance = c.valid_negative_conformance;
  s.evaluation_id = c.evaluation_id;
  s.registration_evaluation_id = c.registration_evaluation_id;
  s.adapter_manifest_id = c.adapter_manifest_id;
  s.probe_suite_id = c.probe_suite_id;
  s.adapter_package_identity = c.adapter_package_identity;
  s.embodiment_descriptor_identity = c.embodiment_descriptor_identity;
}
} // namespace
extern "C" uint32_t wm_verify_embodiment_adapter_conformance(
    const wm_embodiment_adapter_conformance_request *r,
    wm_embodiment_adapter_conformance_certificate *out,
    wm_embodiment_adapter_conformance_summary *summary) {
  if (!r || !out || !summary || !r->registration_certificate ||
      !r->registration_summary || !r->model_artifact_manifest ||
      !r->adapter_manifest || !r->probe_suite)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 186 ||
      r->proposal_only != 1 || !r->evaluation_revision ||
      !r->certificate_probe_capacity ||
      r->certificate_probe_capacity > WM_ADAPTER_MAX_PROBES || r->reserved0 ||
      r->reserved1 || r->reserved2 || !r->evaluation_evidence_hash ||
      !r->evaluation_id || !r->evaluation_provenance_hash)
    return INVALID;
  const uint64_t expected[] = {r->expected_registration_certificate_identity,
                               r->expected_registration_summary_identity,
                               r->expected_model_artifact_manifest_identity,
                               r->expected_adapter_manifest_identity,
                               r->expected_probe_suite_identity,
                               r->expected_adapter_package_identity,
                               r->expected_embodiment_descriptor_identity,
                               r->expected_kinematic_model_identity,
                               r->expected_source_state_schema_identity,
                               r->expected_target_action_schema_identity};
  for (uint32_t i = 0; i < 10; ++i)
    if (!expected[i])
      return INVALID;
  const void *inputs[] = {r,
                          r->registration_certificate,
                          r->registration_summary,
                          r->model_artifact_manifest,
                          r->adapter_manifest,
                          r->probe_suite};
  const size_t sizes[] = {sizeof(*r),
                          sizeof(*r->registration_certificate),
                          sizeof(*r->registration_summary),
                          sizeof(*r->model_artifact_manifest),
                          sizeof(*r->adapter_manifest),
                          sizeof(*r->probe_suite)};
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (uint32_t i = 0; i < 6; ++i)
    if (overlap(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlap(summary, sizeof(*summary), inputs[i], sizes[i]))
      return ALIAS;
  const auto &rc = *r->registration_certificate;
  const auto &rs = *r->registration_summary;
  const auto &mm = *r->model_artifact_manifest;
  const auto &m = *r->adapter_manifest;
  const auto &q = *r->probe_suite;
  if (!registration_ok(rc, rs) || cid(&rc, sizeof(rc)) != expected[0] ||
      cid(&rs, sizeof(rs)) != expected[1] ||
      cid(&mm, sizeof(mm)) != expected[2] ||
      cid(&m, sizeof(m)) != expected[3] || cid(&q, sizeof(q)) != expected[4])
    return INVALID;
  if (mm.struct_size != sizeof(mm) || mm.abi_version != 185 ||
      mm.proposal_only != 1 || !mm.revision ||
      mm.immutable_content_addressed != 1 ||
      mm.promotion_certificate_identity != rc.promotion_certificate_identity ||
      mm.model_artifact_identity != rc.model_artifact_identity ||
      mm.world_state_schema_identity != rc.world_state_schema_identity ||
      mm.action_interface_schema_identity !=
          rc.action_interface_schema_identity ||
      rc.artifact_manifest_identity != expected[2])
    return INVALID;
  if (m.struct_size != sizeof(m) || m.abi_version != 186 ||
      m.proposal_only != 1 || !m.revision || m.adapter_available > 1 ||
      m.immutable_content_addressed != 1 || m.target_class < 1 ||
      m.target_class > 4 || !m.state_dimension ||
      m.state_dimension > WM_ADAPTER_MAX_CHANNELS || !m.action_dimension ||
      m.action_dimension > WM_ADAPTER_MAX_CHANNELS ||
      (m.action_mode_mask & ~WM_ADAPTER_ACTION_KNOWN_MASK) ||
      m.right_handed_frame > 1 || m.missing_data_policy > 1 ||
      m.saturation_policy > 1 || m.reserved0 || !m.evidence_hash ||
      !m.manifest_id || !m.provenance_hash || !m.sealing_identity ||
      m.registration_certificate_identity != expected[0] ||
      m.model_artifact_manifest_identity != expected[2] ||
      m.adapter_package_identity != expected[5] ||
      m.embodiment_descriptor_identity != expected[6] ||
      m.kinematic_model_identity != expected[7] ||
      m.source_state_schema_identity != expected[8] ||
      m.target_action_schema_identity != expected[9] ||
      m.canonical_world_state_schema_identity !=
          rc.world_state_schema_identity ||
      m.canonical_world_state_schema_identity !=
          mm.world_state_schema_identity ||
      m.canonical_action_schema_identity !=
          rc.action_interface_schema_identity ||
      m.canonical_action_schema_identity != mm.action_interface_schema_identity)
    return INVALID;
  if (q.struct_size != sizeof(q) || q.abi_version != 186 ||
      q.proposal_only != 1 || !q.revision || !q.probe_count ||
      q.probe_count > WM_ADAPTER_MAX_PROBES ||
      q.state_dimension > WM_ADAPTER_MAX_CHANNELS ||
      q.action_dimension > WM_ADAPTER_MAX_CHANNELS || q.reserved0 ||
      !q.evidence_hash || !q.suite_id || !q.provenance_hash ||
      !q.sealing_identity || q.adapter_manifest_identity != expected[3])
    return INVALID;
  for (uint32_t k = 0; k < q.probe_count; ++k)
    if (q.probes[k].canonical_index != k || q.probes[k].reserved0 ||
        q.probes[k].reserved1 || q.probes[k].reserved2)
      return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 186;
  c.accepted = 1;
  c.evaluation_revision = r->evaluation_revision;
  c.target_class = m.target_class;
  c.probe_count = q.probe_count;
  c.candidate_registered = rc.candidate_registered;
  c.evaluation_evidence_hash = r->evaluation_evidence_hash;
  c.evaluation_id = r->evaluation_id;
  c.evaluation_provenance_hash = r->evaluation_provenance_hash;
  c.registration_certificate_identity = expected[0];
  c.registration_evaluation_id = rc.evaluation_id;
  c.model_artifact_manifest_identity = expected[2];
  c.adapter_manifest_identity = expected[3];
  c.adapter_manifest_id = m.manifest_id;
  c.probe_suite_identity = expected[4];
  c.probe_suite_id = q.suite_id;
  c.adapter_package_identity = expected[5];
  c.embodiment_descriptor_identity = expected[6];
  c.kinematic_model_identity = expected[7];
  c.source_state_schema_identity = expected[8];
  c.target_action_schema_identity = expected[9];
  c.sealing_identity = q.sealing_identity;
  if (q.probe_count > r->certificate_probe_capacity)
    c.abstention_reason = 2;
  else if (rc.abstained || !mm.artifact_available || !m.adapter_available)
    c.abstention_reason = 1;
  else {
    c.identity_consistent = 1;
    c.schema_consistent = 1;
    c.dimension_consistent = (m.state_dimension == q.state_dimension &&
                              m.action_dimension == q.action_dimension);
    c.frame_conformant = m.right_handed_frame == 1;
    c.action_modes_conformant =
        m.action_mode_mask == WM_ADAPTER_ACTION_KNOWN_MASK;
    c.policies_conformant =
        m.missing_data_policy == WM_ADAPTER_MISSING_REJECT &&
        m.saturation_policy == WM_ADAPTER_SATURATION_REJECT;
    c.timing_declaration_valid =
        m.update_rate_millihz && m.latency_budget_microseconds &&
        static_cast<uint64_t>(m.latency_budget_microseconds) *
                m.update_rate_millihz <
            UINT64_C(1000000000);
    bool axes = true, signs = true, scales = true;
    bool seen_s[WM_ADAPTER_MAX_CHANNELS] = {},
         seen_a[WM_ADAPTER_MAX_CHANNELS] = {};
    for (uint32_t i = 0; i < m.state_dimension; ++i) {
      if (m.state_source_axis[i] >= m.state_dimension ||
          seen_s[m.state_source_axis[i]])
        axes = false;
      else
        seen_s[m.state_source_axis[i]] = true;
      if (m.state_sign[i] != 1 && m.state_sign[i] != -1)
        signs = false;
      if (!std::isfinite(m.state_si_scale[i]) || m.state_si_scale[i] <= 0)
        scales = false;
    }
    for (uint32_t i = 0; i < m.action_dimension; ++i) {
      if (m.action_target_axis[i] >= m.action_dimension ||
          seen_a[m.action_target_axis[i]])
        axes = false;
      else
        seen_a[m.action_target_axis[i]] = true;
      if (m.action_sign[i] != 1 && m.action_sign[i] != -1)
        signs = false;
      if (!std::isfinite(m.action_target_scale[i]) ||
          m.action_target_scale[i] <= 0 ||
          !std::isfinite(m.action_lower_limit[i]) ||
          !std::isfinite(m.action_upper_limit[i]) ||
          m.action_lower_limit[i] > m.action_upper_limit[i])
        scales = false;
    }
    c.axis_order_conformant = axes;
    c.sign_conformant = signs;
    c.unit_scale_conformant = scales;
    uint32_t failed = 0;
    for (uint32_t k = 0; k < q.probe_count; ++k) {
      auto &z = c.results[k];
      z.canonical_index = k;
      double state[WM_ADAPTER_MAX_CHANNELS] = {},
             action[WM_ADAPTER_MAX_CHANNELS] = {};
      bool finite = true,
           state_ok = c.dimension_consistent && axes && signs && scales,
           action_ok = state_ok, bounds = true;
      const auto &p = q.probes[k];
      for (uint32_t i = 0; i < m.state_dimension; ++i) {
        if (!std::isfinite(p.source_state[i]) ||
            !std::isfinite(p.expected_canonical_state[i]))
          finite = false;
        if (state_ok) {
          state[i] = p.source_state[m.state_source_axis[i]] *
                     m.state_si_scale[i] * static_cast<double>(m.state_sign[i]);
          if (!close(state[i], p.expected_canonical_state[i]))
            state_ok = false;
        }
      }
      for (uint32_t i = 0; i < m.action_dimension; ++i) {
        if (!std::isfinite(p.canonical_action[i]) ||
            !std::isfinite(p.expected_target_action[i]))
          finite = false;
        if (action_ok) {
          uint32_t j = m.action_target_axis[i];
          action[j] = p.canonical_action[i] * m.action_target_scale[i] *
                      static_cast<double>(m.action_sign[i]);
        }
      }
      for (uint32_t j = 0; j < m.action_dimension; ++j)
        if (action_ok) {
          if (!close(action[j], p.expected_target_action[j]))
            action_ok = false;
          if (action[j] < m.action_lower_limit[j] ||
              action[j] > m.action_upper_limit[j])
            bounds = false;
        }
      z.state_mapping_conformant = finite && state_ok;
      z.action_mapping_conformant = finite && action_ok;
      z.finite_values = finite;
      z.bounds_respected = bounds;
      z.probe_conformant = z.state_mapping_conformant &&
                           z.action_mapping_conformant && z.bounds_respected;
      if (z.probe_conformant)
        ++c.conformant_probe_count;
      else
        c.failure_indices[failed++] = k;
      ++c.evaluated_probe_count;
    }
    c.failed_probe_count = failed;
    c.adapter_conformant = rc.candidate_registered && c.dimension_consistent &&
                           c.frame_conformant && c.action_modes_conformant &&
                           c.policies_conformant &&
                           c.timing_declaration_valid && axes && signs &&
                           scales && !failed;
    c.valid_positive_conformance = c.adapter_conformant;
    c.valid_negative_conformance = !c.adapter_conformant;
  }
  if (c.abstention_reason) {
    c.status = 2;
    c.abstained = 1;
  } else {
    c.status = 1;
    c.complete = 1;
  }
  wm_embodiment_adapter_conformance_summary s{};
  fill(c, s);
  *out = c;
  *summary = s;
  return 0;
}
