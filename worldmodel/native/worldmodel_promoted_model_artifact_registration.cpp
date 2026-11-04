#include "worldmodel_promoted_model_artifact_registration.h"
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7, N = WM_MAX_NOVELTY_STRATA;
thread_local wm_promoted_model_artifact_registration_certificate scratch;
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool promotion_ok(const wm_terminal_lineage_qualified_promotion_certificate &c,
                  const wm_terminal_lineage_qualified_promotion_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 184 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.complete + c.abstained == 1 && c.stratum_count &&
         c.stratum_count <= N && c.evaluation_id &&
         c.promotion_certificate_identity && c.renewal_certificate_identity &&
         c.blocker_manifest_identity && !c.statistical_independence_proven &&
         !c.causal_sufficiency_proven && !c.training_causality_proven &&
         !c.future_persistence_proven &&
         !c.arbitrary_environment_generalization_proven &&
         !c.general_robotics_competence_proven && !c.safety_proven &&
         !c.controller_authorized && !c.runtime_active &&
         !c.hardware_approved && !c.execution_authorized &&
         !c.policy_authorized && !c.safety_authorized && !c.reserved0 &&
         !c.reserved1 && s.struct_size == sizeof(s) && s.abi_version == 184 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.stratum_count == c.stratum_count &&
         s.evaluation_id == c.evaluation_id &&
         !s.statistical_independence_proven && !s.causal_sufficiency_proven &&
         !s.training_causality_proven && !s.future_persistence_proven &&
         !s.arbitrary_environment_generalization_proven &&
         !s.general_robotics_competence_proven && !s.safety_proven &&
         !s.execution_authorized;
}
void fill(const wm_promoted_model_artifact_registration_certificate &c,
          wm_promoted_model_artifact_registration_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 185;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.stratum_count = c.stratum_count;
  s.evaluated_stratum_count = c.evaluated_stratum_count;
  s.registered_stratum_count = c.registered_stratum_count;
  s.blocked_stratum_count = c.blocked_stratum_count;
  s.candidate_registered = c.candidate_registered;
  s.immutable_artifact_bound = c.immutable_artifact_bound;
  s.training_configuration_bound = c.training_configuration_bound;
  s.dataset_lineage_bound = c.dataset_lineage_bound;
  s.world_state_schema_bound = c.world_state_schema_bound;
  s.action_interface_schema_bound = c.action_interface_schema_bound;
  s.toolchain_bound = c.toolchain_bound;
  s.deterministic_inference_declared = c.deterministic_inference_declared;
  s.capability_contract_bound = c.capability_contract_bound;
  s.adapter_semantic_equivalence_proven = c.adapter_semantic_equivalence_proven;
  s.unseen_embodiment_compatibility_proven =
      c.unseen_embodiment_compatibility_proven;
  s.valid_positive_registration = c.valid_positive_registration;
  s.valid_negative_registration = c.valid_negative_registration;
  s.evaluation_id = c.evaluation_id;
  s.promotion_evaluation_id = c.promotion_evaluation_id;
  s.artifact_manifest_id = c.artifact_manifest_id;
  s.model_artifact_identity = c.model_artifact_identity;
  s.world_state_schema_identity = c.world_state_schema_identity;
  s.action_interface_schema_identity = c.action_interface_schema_identity;
}
} // namespace
extern "C" uint32_t wm_register_promoted_model_artifact(
    const wm_promoted_model_artifact_registration_request *r,
    wm_promoted_model_artifact_registration_certificate *out,
    wm_promoted_model_artifact_registration_summary *summary) {
  if (!r || !out || !summary || !r->promotion_certificate ||
      !r->promotion_summary || !r->artifact_manifest)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 185 ||
      r->proposal_only != 1 || !r->evaluation_revision ||
      !r->certificate_stratum_capacity || r->certificate_stratum_capacity > N ||
      r->reserved0 || r->reserved1 || r->reserved2 ||
      !r->evaluation_evidence_hash || !r->evaluation_id ||
      !r->evaluation_provenance_hash)
    return INVALID;
  const uint64_t expected[] = {r->expected_promotion_certificate_identity,
                               r->expected_promotion_summary_identity,
                               r->expected_artifact_manifest_identity,
                               r->expected_model_artifact_identity,
                               r->expected_training_configuration_identity,
                               r->expected_dataset_manifest_identity,
                               r->expected_world_state_schema_identity,
                               r->expected_action_interface_schema_identity,
                               r->expected_producer_toolchain_identity};
  for (uint32_t i = 0; i < 9; ++i)
    if (!expected[i])
      return INVALID;
  const void *inputs[] = {r, r->promotion_certificate, r->promotion_summary,
                          r->artifact_manifest};
  const size_t sizes[] = {sizeof(*r), sizeof(*r->promotion_certificate),
                          sizeof(*r->promotion_summary),
                          sizeof(*r->artifact_manifest)};
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (uint32_t i = 0; i < 4; ++i)
    if (overlap(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlap(summary, sizeof(*summary), inputs[i], sizes[i]))
      return ALIAS;
  const auto &pc = *r->promotion_certificate;
  const auto &ps = *r->promotion_summary;
  const auto &m = *r->artifact_manifest;
  if (!promotion_ok(pc, ps) || cid(&pc, sizeof(pc)) != expected[0] ||
      cid(&ps, sizeof(ps)) != expected[1] || cid(&m, sizeof(m)) != expected[2])
    return INVALID;
  if (m.struct_size != sizeof(m) || m.abi_version != 185 ||
      m.proposal_only != 1 || !m.revision || m.artifact_available > 1 ||
      m.immutable_content_addressed != 1 ||
      m.model_format != WM_MODEL_FORMAT_PORTABLE_TENSOR_V1 ||
      (m.numerical_precision != WM_MODEL_PRECISION_FP32 &&
       m.numerical_precision != WM_MODEL_PRECISION_FP16) ||
      m.deterministic_inference_declared != 1 || !m.state_schema_version ||
      !m.action_schema_version ||
      (m.embodiment_capability_mask & ~WM_MODEL_CAP_KNOWN_MASK) ||
      (m.embodiment_capability_mask & WM_MODEL_CAP_REASONING_CORE_MASK) !=
          WM_MODEL_CAP_REASONING_CORE_MASK ||
      !(m.embodiment_capability_mask &
        (WM_MODEL_CAP_ROBOT_ADAPTER | WM_MODEL_CAP_VIRTUAL_ADAPTER)) ||
      m.reserved0 || m.reserved1 || m.reserved2 || m.reserved3 ||
      !m.evidence_hash || !m.manifest_id || !m.provenance_hash ||
      !m.sealing_identity || m.promotion_certificate_identity != expected[0] ||
      m.model_artifact_identity != expected[3] ||
      m.training_configuration_identity != expected[4] ||
      m.dataset_manifest_identity != expected[5] ||
      m.world_state_schema_identity != expected[6] ||
      m.action_interface_schema_identity != expected[7] ||
      m.producer_toolchain_identity != expected[8])
    return INVALID;
  if (pc.complete) {
    uint32_t eligible = 0, blocked = 0;
    for (uint32_t i = 0; i < pc.stratum_count; ++i) {
      const auto &z = pc.results[i];
      if (z.canonical_index != i ||
          z.eligible != (z.final_blocker_mask ? 0u : 1u) || z.reserved0 ||
          z.reserved1)
        return INVALID;
      if (z.eligible)
        ++eligible;
      else
        ++blocked;
    }
    if (pc.evaluated_stratum_count != pc.stratum_count ||
        pc.eligible_stratum_count != eligible ||
        pc.blocked_stratum_count != blocked ||
        pc.family_eligible != (blocked ? 0u : 1u))
      return INVALID;
  }
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 185;
  c.accepted = 1;
  c.evaluation_revision = r->evaluation_revision;
  c.stratum_count = pc.stratum_count;
  c.evaluation_evidence_hash = r->evaluation_evidence_hash;
  c.evaluation_id = r->evaluation_id;
  c.evaluation_provenance_hash = r->evaluation_provenance_hash;
  c.promotion_certificate_identity = expected[0];
  c.promotion_evaluation_id = pc.evaluation_id;
  c.artifact_manifest_identity = expected[2];
  c.artifact_manifest_id = m.manifest_id;
  c.model_artifact_identity = expected[3];
  c.training_configuration_identity = expected[4];
  c.dataset_manifest_identity = expected[5];
  c.world_state_schema_identity = expected[6];
  c.action_interface_schema_identity = expected[7];
  c.producer_toolchain_identity = expected[8];
  c.sealing_identity = m.sealing_identity;
  if (pc.stratum_count > r->certificate_stratum_capacity)
    c.abstention_reason = 2;
  else if (pc.abstained || !m.artifact_available)
    c.abstention_reason = 1;
  else {
    uint32_t failed = 0;
    for (uint32_t i = 0; i < pc.stratum_count; ++i) {
      auto &z = c.results[i];
      const auto &p = pc.results[i];
      z.canonical_index = i;
      z.novelty_mask = p.novelty_mask;
      z.promotion_eligible = p.eligible;
      z.blocker_mask = p.final_blocker_mask;
      z.artifact_bound = 1;
      z.state_schema_bound = 1;
      z.action_schema_bound = 1;
      z.registered = p.eligible;
      if (z.registered)
        ++c.registered_stratum_count;
      else
        c.failure_indices[failed++] = i;
      ++c.evaluated_stratum_count;
    }
    c.blocked_stratum_count = failed;
    c.candidate_registered = !failed;
    c.immutable_artifact_bound = 1;
    c.training_configuration_bound = 1;
    c.dataset_lineage_bound = 1;
    c.world_state_schema_bound = 1;
    c.action_interface_schema_bound = 1;
    c.toolchain_bound = 1;
    c.deterministic_inference_declared = 1;
    c.capability_contract_bound = 1;
    c.valid_positive_registration = !failed;
    c.valid_negative_registration = failed ? 1u : 0u;
  }
  if (c.abstention_reason) {
    c.status = 2;
    c.abstained = 1;
  } else {
    c.status = 1;
    c.complete = 1;
  }
  wm_promoted_model_artifact_registration_summary s{};
  fill(c, s);
  *out = c;
  *summary = s;
  return 0;
}
