#include "worldmodel_terminal_joint_persistence_lineage_renewal.h"
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7, N = WM_MAX_NOVELTY_STRATA;
thread_local wm_terminal_joint_persistence_lineage_certificate scratch;
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool joint_ok(const wm_joint_evidence_cluster_persistence_certificate &c,
              const wm_joint_evidence_cluster_persistence_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 182 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.complete + c.abstained == 1 && c.stratum_count &&
         c.stratum_count <= N && c.cycle_count && c.audit_id &&
         c.evidence_certificate_identity && c.evidence_manifest_identity &&
         c.cluster_manifest_identity && c.alignment_manifest_identity &&
         !c.statistical_independence_proven && !c.causal_sufficiency_proven &&
         !c.training_causality_proven && !c.future_persistence_proven &&
         !c.promotion_authorized &&
         !c.arbitrary_environment_generalization_proven &&
         !c.general_robotics_competence_proven && !c.safety_proven &&
         !c.controller_authorized && !c.runtime_active &&
         !c.hardware_approved && !c.execution_authorized &&
         !c.policy_authorized && !c.safety_authorized && !c.reserved0 &&
         !c.reserved1 && s.struct_size == sizeof(s) && s.abi_version == 182 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.cycle_count == c.cycle_count && s.stratum_count == c.stratum_count &&
         s.audit_id == c.audit_id && !s.statistical_independence_proven &&
         !s.causal_sufficiency_proven && !s.training_causality_proven &&
         !s.future_persistence_proven && !s.promotion_authorized &&
         !s.arbitrary_environment_generalization_proven &&
         !s.general_robotics_competence_proven && !s.safety_proven &&
         !s.execution_authorized;
}
bool nonreuse_ok(const wm_cross_cycle_evidence_nonreuse_certificate &c,
                 const wm_cross_cycle_evidence_nonreuse_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 174 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.complete + c.abstained == 1 && c.stratum_count &&
         c.stratum_count <= N && c.audit_id &&
         c.trajectory_certificate_identity && c.trajectory_manifest_identity &&
         c.acquisition_manifest_identity && c.nonreuse_policy_identity &&
         !c.statistical_independence_proven && !c.unbiased_sampling_proven &&
         !c.training_causality_proven && !c.future_persistence_proven &&
         !c.arbitrary_environment_generalization_proven &&
         !c.general_robotics_competence_proven && !c.safety_proven &&
         !c.controller_authorized && !c.runtime_active &&
         !c.hardware_approved && !c.execution_authorized &&
         !c.policy_authorized && !c.safety_authorized && !c.reserved0 &&
         !c.reserved1 && s.struct_size == sizeof(s) && s.abi_version == 174 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.stratum_count == c.stratum_count && s.audit_id == c.audit_id &&
         !s.statistical_independence_proven && !s.unbiased_sampling_proven &&
         !s.training_causality_proven && !s.future_persistence_proven &&
         !s.arbitrary_environment_generalization_proven &&
         !s.general_robotics_competence_proven && !s.safety_proven &&
         !s.execution_authorized;
}
bool cluster_ok(const wm_cross_cycle_dependence_cluster_certificate &c,
                const wm_cross_cycle_dependence_cluster_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 176 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.complete + c.abstained == 1 && c.stratum_count &&
         c.stratum_count <= N && c.audit_id &&
         c.nonreuse_certificate_identity && c.acquisition_manifest_identity &&
         c.nonreuse_policy_identity && c.cluster_manifest_identity &&
         c.cluster_policy_identity && !c.statistical_independence_proven &&
         !c.unbiased_sampling_proven && !c.causal_sufficiency_proven &&
         !c.training_causality_proven && !c.future_persistence_proven &&
         !c.arbitrary_environment_generalization_proven &&
         !c.general_robotics_competence_proven && !c.safety_proven &&
         !c.controller_authorized && !c.runtime_active &&
         !c.hardware_approved && !c.execution_authorized &&
         !c.policy_authorized && !c.safety_authorized && !c.reserved0 &&
         !c.reserved1 && s.struct_size == sizeof(s) && s.abi_version == 176 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.stratum_count == c.stratum_count && s.audit_id == c.audit_id &&
         !s.statistical_independence_proven && !s.unbiased_sampling_proven &&
         !s.causal_sufficiency_proven && !s.training_causality_proven &&
         !s.future_persistence_proven &&
         !s.arbitrary_environment_generalization_proven &&
         !s.general_robotics_competence_proven && !s.safety_proven &&
         !s.execution_authorized;
}
void fill(const wm_terminal_joint_persistence_lineage_certificate &c,
          wm_terminal_joint_persistence_lineage_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 183;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.stratum_count = c.stratum_count;
  s.evaluated_stratum_count = c.evaluated_stratum_count;
  s.renewal_eligible_stratum_count = c.renewal_eligible_stratum_count;
  s.renewal_blocked_stratum_count = c.renewal_blocked_stratum_count;
  s.terminal_cycle_index = c.terminal_cycle_index;
  s.terminal_cycle_bound = c.terminal_cycle_bound;
  s.evidence_trajectory_bound = c.evidence_trajectory_bound;
  s.nonreuse_trajectory_bound = c.nonreuse_trajectory_bound;
  s.acquisition_and_policy_bound = c.acquisition_and_policy_bound;
  s.cluster_nonreuse_bound = c.cluster_nonreuse_bound;
  s.terminal_cluster_bound = c.terminal_cluster_bound;
  s.policy_semantics_unchanged = c.policy_semantics_unchanged;
  s.family_renewal_eligible = c.family_renewal_eligible;
  s.valid_positive_renewal = c.valid_positive_renewal;
  s.valid_negative_renewal = c.valid_negative_renewal;
  s.evaluation_id = c.evaluation_id;
  s.joint_audit_id = c.joint_audit_id;
  s.evidence_manifest_id = c.evidence_manifest_id;
  s.cluster_trajectory_manifest_id = c.cluster_trajectory_manifest_id;
  s.alignment_manifest_id = c.alignment_manifest_id;
  s.nonreuse_audit_id = c.nonreuse_audit_id;
  s.cluster_audit_id = c.cluster_audit_id;
}
} // namespace
extern "C" uint32_t wm_verify_terminal_joint_persistence_lineage_renewal(
    const wm_terminal_joint_persistence_lineage_request *r,
    wm_terminal_joint_persistence_lineage_certificate *out,
    wm_terminal_joint_persistence_lineage_summary *summary) {
  if (!r || !out || !summary || !r->joint_certificate || !r->joint_summary ||
      !r->evidence_manifest || !r->cluster_trajectory_manifest ||
      !r->alignment_manifest || !r->nonreuse_certificate ||
      !r->nonreuse_summary || !r->acquisition_manifest || !r->nonreuse_policy ||
      !r->cluster_certificate || !r->cluster_summary || !r->cluster_manifest ||
      !r->cluster_policy)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 183 ||
      r->proposal_only != 1 || !r->evaluation_revision ||
      !r->certificate_stratum_capacity || r->certificate_stratum_capacity > N ||
      r->reserved0 || r->reserved1 || r->reserved2 ||
      !r->evaluation_evidence_hash || !r->evaluation_id ||
      !r->evaluation_provenance_hash)
    return INVALID;
  const uint64_t expected[] = {r->expected_joint_certificate_identity,
                               r->expected_joint_summary_identity,
                               r->expected_evidence_manifest_identity,
                               r->expected_cluster_trajectory_manifest_identity,
                               r->expected_alignment_manifest_identity,
                               r->expected_nonreuse_certificate_identity,
                               r->expected_nonreuse_summary_identity,
                               r->expected_acquisition_manifest_identity,
                               r->expected_nonreuse_policy_identity,
                               r->expected_nonreuse_policy_semantics_identity,
                               r->expected_cluster_certificate_identity,
                               r->expected_cluster_summary_identity,
                               r->expected_cluster_manifest_identity,
                               r->expected_cluster_policy_identity,
                               r->expected_cluster_policy_semantics_identity};
  for (uint32_t i = 0; i < 15; ++i)
    if (!expected[i])
      return INVALID;
  const void *inputs[] = {r,
                          r->joint_certificate,
                          r->joint_summary,
                          r->evidence_manifest,
                          r->cluster_trajectory_manifest,
                          r->alignment_manifest,
                          r->nonreuse_certificate,
                          r->nonreuse_summary,
                          r->acquisition_manifest,
                          r->nonreuse_policy,
                          r->cluster_certificate,
                          r->cluster_summary,
                          r->cluster_manifest,
                          r->cluster_policy};
  const size_t sizes[] = {sizeof(*r),
                          sizeof(*r->joint_certificate),
                          sizeof(*r->joint_summary),
                          sizeof(*r->evidence_manifest),
                          sizeof(*r->cluster_trajectory_manifest),
                          sizeof(*r->alignment_manifest),
                          sizeof(*r->nonreuse_certificate),
                          sizeof(*r->nonreuse_summary),
                          sizeof(*r->acquisition_manifest),
                          sizeof(*r->nonreuse_policy),
                          sizeof(*r->cluster_certificate),
                          sizeof(*r->cluster_summary),
                          sizeof(*r->cluster_manifest),
                          sizeof(*r->cluster_policy)};
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (uint32_t i = 0; i < 14; ++i)
    if (overlap(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlap(summary, sizeof(*summary), inputs[i], sizes[i]))
      return ALIAS;
  const auto &jc = *r->joint_certificate;
  const auto &js = *r->joint_summary;
  const auto &em = *r->evidence_manifest;
  const auto &km = *r->cluster_trajectory_manifest;
  const auto &am = *r->alignment_manifest;
  const auto &nc = *r->nonreuse_certificate;
  const auto &ns = *r->nonreuse_summary;
  const auto &acq = *r->acquisition_manifest;
  const auto &np = *r->nonreuse_policy;
  const auto &cc = *r->cluster_certificate;
  const auto &cs = *r->cluster_summary;
  const auto &cm = *r->cluster_manifest;
  const auto &cp = *r->cluster_policy;
  if (!joint_ok(jc, js) || !nonreuse_ok(nc, ns) || !cluster_ok(cc, cs) ||
      cid(&jc, sizeof(jc)) != expected[0] ||
      cid(&js, sizeof(js)) != expected[1] ||
      cid(&em, sizeof(em)) != expected[2] ||
      cid(&km, sizeof(km)) != expected[3] ||
      cid(&am, sizeof(am)) != expected[4] ||
      cid(&nc, sizeof(nc)) != expected[5] ||
      cid(&ns, sizeof(ns)) != expected[6] ||
      cid(&acq, sizeof(acq)) != expected[7] ||
      cid(&np, sizeof(np)) != expected[8] ||
      cid(np.strata, sizeof(np.strata)) != expected[9] ||
      cid(&cc, sizeof(cc)) != expected[10] ||
      cid(&cs, sizeof(cs)) != expected[11] ||
      cid(&cm, sizeof(cm)) != expected[12] ||
      cid(&cp, sizeof(cp)) != expected[13] ||
      cid(cp.strata, sizeof(cp.strata)) != expected[14])
    return INVALID;
  if (jc.evidence_manifest_identity != expected[2] ||
      jc.cluster_manifest_identity != expected[3] ||
      jc.alignment_manifest_identity != expected[4] ||
      em.cycle_count != jc.cycle_count || km.cycle_count != jc.cycle_count ||
      am.cycle_count != jc.cycle_count ||
      nc.stratum_count != jc.stratum_count ||
      cc.stratum_count != jc.stratum_count ||
      nc.trajectory_certificate_identity != jc.evidence_certificate_identity ||
      nc.trajectory_manifest_identity != expected[2] ||
      nc.acquisition_manifest_identity != expected[7] ||
      nc.nonreuse_policy_identity != expected[8] ||
      cc.nonreuse_certificate_identity != expected[5] ||
      cc.acquisition_manifest_identity != expected[7] ||
      cc.nonreuse_policy_identity != expected[8] ||
      cc.cluster_manifest_identity != expected[12] ||
      cc.cluster_policy_identity != expected[13])
    return INVALID;
  uint32_t terminal = jc.cycle_count - 1;
  const auto &kt = km.cycles[terminal];
  const auto &at = am.cycles[terminal];
  if (kt.post_cluster_certificate_identity != expected[10] ||
      kt.post_nonreuse_certificate_identity != expected[5] ||
      at.evidence_cycle_id != em.cycles[terminal].cycle_id ||
      at.cluster_cycle_id != kt.cycle_id ||
      at.post_nonreuse_certificate_identity != expected[5])
    return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 183;
  c.accepted = 1;
  c.evaluation_revision = r->evaluation_revision;
  c.stratum_count = jc.stratum_count;
  c.terminal_cycle_index = terminal;
  c.evaluation_evidence_hash = r->evaluation_evidence_hash;
  c.evaluation_id = r->evaluation_id;
  c.evaluation_provenance_hash = r->evaluation_provenance_hash;
  c.joint_certificate_identity = expected[0];
  c.joint_audit_id = jc.audit_id;
  c.evidence_manifest_identity = expected[2];
  c.evidence_manifest_id = em.manifest_id;
  c.cluster_trajectory_manifest_identity = expected[3];
  c.cluster_trajectory_manifest_id = km.manifest_id;
  c.alignment_manifest_identity = expected[4];
  c.alignment_manifest_id = am.manifest_id;
  c.nonreuse_certificate_identity = expected[5];
  c.nonreuse_audit_id = nc.audit_id;
  c.cluster_certificate_identity = expected[10];
  c.cluster_audit_id = cc.audit_id;
  c.sealing_identity = am.sealing_identity;
  if (jc.stratum_count > r->certificate_stratum_capacity)
    c.abstention_reason = 2;
  else if (jc.abstained || nc.abstained || cc.abstained)
    c.abstention_reason = 1;
  else {
    uint32_t failed = 0;
    for (uint32_t s = 0; s < jc.stratum_count; ++s) {
      auto &z = c.results[s];
      const auto &j = jc.results[s];
      if (j.canonical_index != s || nc.results[s].canonical_index != s ||
          cc.results[s].canonical_index != s ||
          j.novelty_mask != nc.results[s].novelty_mask ||
          j.novelty_mask != cc.results[s].novelty_mask)
        return INVALID;
      z.canonical_index = s;
      z.novelty_mask = j.novelty_mask;
      z.joint_persistent = j.joint_persistent;
      z.terminal_nonreuse_satisfied = nc.results[s].policy_satisfied;
      z.terminal_cluster_sufficient =
          cc.results[s].cluster_sufficiency_attained;
      z.renewal_eligible = z.joint_persistent &&
                           z.terminal_nonreuse_satisfied &&
                           z.terminal_cluster_sufficient;
      if (z.renewal_eligible)
        ++c.renewal_eligible_stratum_count;
      else
        c.failure_indices[failed++] = s;
      ++c.evaluated_stratum_count;
    }
    c.renewal_blocked_stratum_count = failed;
    c.terminal_cycle_bound = 1;
    c.evidence_trajectory_bound = 1;
    c.nonreuse_trajectory_bound = 1;
    c.acquisition_and_policy_bound = 1;
    c.cluster_nonreuse_bound = 1;
    c.terminal_cluster_bound = 1;
    c.policy_semantics_unchanged = 1;
    c.family_renewal_eligible = !failed;
    c.valid_positive_renewal = !failed;
    c.valid_negative_renewal = failed ? 1u : 0u;
  }
  if (c.abstention_reason) {
    c.status = 2;
    c.abstained = 1;
  } else {
    c.status = 1;
    c.complete = 1;
  }
  wm_terminal_joint_persistence_lineage_summary s{};
  fill(c, s);
  *out = c;
  *summary = s;
  return 0;
}
