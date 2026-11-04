#include "worldmodel_joint_evidence_cluster_persistence_audit.h"
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7, N = WM_MAX_NOVELTY_STRATA,
                   C = WM_MAX_CLUSTER_CLOSURE_TRAJECTORY_CYCLES;
thread_local wm_joint_evidence_cluster_persistence_certificate scratch;
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool evidence_ok(const wm_authenticated_remediation_persistence_certificate &c,
                 const wm_authenticated_remediation_persistence_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 173 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.complete + c.abstained == 1 && c.stratum_count &&
         c.stratum_count <= N && c.cycle_count && c.cycle_count <= C &&
         c.evaluation_id && c.manifest_identity &&
         !c.training_causality_proven && !c.future_persistence_proven &&
         !c.arbitrary_environment_generalization_proven &&
         !c.general_robotics_competence_proven && !c.safety_proven &&
         !c.controller_authorized && !c.runtime_active &&
         !c.hardware_approved && !c.execution_authorized &&
         !c.policy_authorized && !c.safety_authorized && !c.reserved0 &&
         !c.reserved1 && s.struct_size == sizeof(s) && s.abi_version == 173 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.cycle_count == c.cycle_count && s.stratum_count == c.stratum_count &&
         s.evaluation_id == c.evaluation_id && s.manifest_id == c.manifest_id &&
         !s.training_causality_proven && !s.future_persistence_proven &&
         !s.arbitrary_environment_generalization_proven &&
         !s.general_robotics_competence_proven && !s.safety_proven &&
         !s.execution_authorized;
}
bool cluster_ok(const wm_cluster_closure_persistence_trajectory_certificate &c,
                const wm_cluster_closure_persistence_trajectory_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 181 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.complete + c.abstained == 1 && c.stratum_count &&
         c.stratum_count <= N && c.cycle_count && c.cycle_count <= C &&
         c.audit_id && c.manifest_identity &&
         !c.statistical_independence_proven && !c.causal_sufficiency_proven &&
         !c.training_causality_proven && !c.future_persistence_proven &&
         !c.promotion_authorized &&
         !c.arbitrary_environment_generalization_proven &&
         !c.general_robotics_competence_proven && !c.safety_proven &&
         !c.controller_authorized && !c.runtime_active &&
         !c.hardware_approved && !c.execution_authorized &&
         !c.policy_authorized && !c.safety_authorized && !c.reserved0 &&
         !c.reserved1 && s.struct_size == sizeof(s) && s.abi_version == 181 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.cycle_count == c.cycle_count && s.stratum_count == c.stratum_count &&
         s.audit_id == c.audit_id && s.manifest_id == c.manifest_id &&
         !s.statistical_independence_proven && !s.causal_sufficiency_proven &&
         !s.training_causality_proven && !s.future_persistence_proven &&
         !s.promotion_authorized &&
         !s.arbitrary_environment_generalization_proven &&
         !s.general_robotics_competence_proven && !s.safety_proven &&
         !s.execution_authorized;
}
void fill(const wm_joint_evidence_cluster_persistence_certificate &c,
          wm_joint_evidence_cluster_persistence_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 182;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.cycle_count = c.cycle_count;
  s.evaluated_cycle_count = c.evaluated_cycle_count;
  s.stratum_count = c.stratum_count;
  s.evaluated_stratum_count = c.evaluated_stratum_count;
  s.joint_persistent_stratum_count = c.joint_persistent_stratum_count;
  s.evidence_only_stratum_count = c.evidence_only_stratum_count;
  s.cluster_only_stratum_count = c.cluster_only_stratum_count;
  s.neither_persistent_stratum_count = c.neither_persistent_stratum_count;
  s.evidence_regressed_stratum_count = c.evidence_regressed_stratum_count;
  s.cluster_regressed_stratum_count = c.cluster_regressed_stratum_count;
  s.chronological_alignment = c.chronological_alignment;
  s.exact_cycle_alignment = c.exact_cycle_alignment;
  s.distinct_post_nonreuse_certificates = c.distinct_post_nonreuse_certificates;
  s.family_joint_persistent = c.family_joint_persistent;
  s.valid_positive_joint_audit = c.valid_positive_joint_audit;
  s.valid_negative_joint_audit = c.valid_negative_joint_audit;
  s.audit_id = c.audit_id;
  s.evidence_evaluation_id = c.evidence_evaluation_id;
  s.evidence_manifest_id = c.evidence_manifest_id;
  s.cluster_audit_id = c.cluster_audit_id;
  s.cluster_manifest_id = c.cluster_manifest_id;
  s.alignment_manifest_id = c.alignment_manifest_id;
}
} // namespace
extern "C" uint32_t wm_audit_joint_evidence_cluster_persistence(
    const wm_joint_evidence_cluster_persistence_request *r,
    wm_joint_evidence_cluster_persistence_certificate *out,
    wm_joint_evidence_cluster_persistence_summary *summary) {
  if (!r || !out || !summary || !r->evidence_certificate ||
      !r->evidence_summary || !r->evidence_manifest ||
      !r->cluster_certificate || !r->cluster_summary || !r->cluster_manifest ||
      !r->alignment_manifest)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 182 ||
      r->proposal_only != 1 || !r->audit_revision ||
      !r->certificate_cycle_capacity || r->certificate_cycle_capacity > C ||
      !r->certificate_stratum_capacity || r->certificate_stratum_capacity > N ||
      r->reserved0 || r->reserved1 || !r->audit_evidence_hash || !r->audit_id ||
      !r->audit_provenance_hash || !r->expected_evidence_certificate_identity ||
      !r->expected_evidence_summary_identity ||
      !r->expected_evidence_manifest_identity ||
      !r->expected_cluster_certificate_identity ||
      !r->expected_cluster_summary_identity ||
      !r->expected_cluster_manifest_identity ||
      !r->expected_alignment_manifest_identity)
    return INVALID;
  const void *inputs[] = {r,
                          r->evidence_certificate,
                          r->evidence_summary,
                          r->evidence_manifest,
                          r->cluster_certificate,
                          r->cluster_summary,
                          r->cluster_manifest,
                          r->alignment_manifest};
  const size_t sizes[] = {sizeof(*r),
                          sizeof(*r->evidence_certificate),
                          sizeof(*r->evidence_summary),
                          sizeof(*r->evidence_manifest),
                          sizeof(*r->cluster_certificate),
                          sizeof(*r->cluster_summary),
                          sizeof(*r->cluster_manifest),
                          sizeof(*r->alignment_manifest)};
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (uint32_t i = 0; i < 8; ++i)
    if (overlap(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlap(summary, sizeof(*summary), inputs[i], sizes[i]))
      return ALIAS;
  const auto &ec = *r->evidence_certificate;
  const auto &es = *r->evidence_summary;
  const auto &em = *r->evidence_manifest;
  const auto &kc = *r->cluster_certificate;
  const auto &ks = *r->cluster_summary;
  const auto &km = *r->cluster_manifest;
  const auto &am = *r->alignment_manifest;
  if (!evidence_ok(ec, es) || !cluster_ok(kc, ks) ||
      cid(&ec, sizeof(ec)) != r->expected_evidence_certificate_identity ||
      cid(&es, sizeof(es)) != r->expected_evidence_summary_identity ||
      cid(&em, sizeof(em)) != r->expected_evidence_manifest_identity ||
      ec.manifest_identity != r->expected_evidence_manifest_identity ||
      cid(&kc, sizeof(kc)) != r->expected_cluster_certificate_identity ||
      cid(&ks, sizeof(ks)) != r->expected_cluster_summary_identity ||
      cid(&km, sizeof(km)) != r->expected_cluster_manifest_identity ||
      kc.manifest_identity != r->expected_cluster_manifest_identity ||
      ec.cycle_count != kc.cycle_count || ec.stratum_count != kc.stratum_count)
    return INVALID;
  if (em.struct_size != sizeof(em) || em.abi_version != 173 ||
      em.proposal_only != 1 || em.cycle_count != ec.cycle_count ||
      em.stratum_count != ec.stratum_count || em.reserved0 ||
      km.struct_size != sizeof(km) || km.abi_version != 181 ||
      km.proposal_only != 1 || km.cycle_count != kc.cycle_count ||
      km.stratum_count != kc.stratum_count || km.reserved0)
    return INVALID;
  if (am.struct_size != sizeof(am) || am.abi_version != 182 ||
      am.proposal_only != 1 || !am.manifest_revision ||
      am.cycle_count != ec.cycle_count ||
      am.stratum_count != ec.stratum_count || am.reserved0 || am.reserved1 ||
      !am.manifest_evidence_hash || !am.manifest_id ||
      !am.manifest_provenance_hash || !am.sealing_identity ||
      cid(&am, sizeof(am)) != r->expected_alignment_manifest_identity)
    return INVALID;
  for (uint32_t k = 0; k < am.cycle_count; ++k) {
    const auto &x = am.cycles[k];
    if (x.canonical_index != k || x.reserved0 || x.reserved1 || x.reserved2 ||
        !x.joint_cycle_id || !x.joint_evaluation_time ||
        x.evidence_cycle_id != em.cycles[k].cycle_id ||
        x.cluster_cycle_id != km.cycles[k].cycle_id ||
        x.post_nonreuse_certificate_identity !=
            km.cycles[k].post_nonreuse_certificate_identity)
      return INVALID;
    if (k &&
        (x.joint_cycle_id <= am.cycles[k - 1].joint_cycle_id ||
         x.joint_evaluation_time <= am.cycles[k - 1].joint_evaluation_time))
      return INVALID;
    for (uint32_t j = 0; j < k; ++j)
      if (x.post_nonreuse_certificate_identity ==
          am.cycles[j].post_nonreuse_certificate_identity)
        return INVALID;
  }
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 182;
  c.accepted = 1;
  c.audit_revision = r->audit_revision;
  c.cycle_count = ec.cycle_count;
  c.stratum_count = ec.stratum_count;
  c.audit_evidence_hash = r->audit_evidence_hash;
  c.audit_id = r->audit_id;
  c.audit_provenance_hash = r->audit_provenance_hash;
  c.evidence_certificate_identity = r->expected_evidence_certificate_identity;
  c.evidence_evaluation_id = ec.evaluation_id;
  c.evidence_manifest_identity = r->expected_evidence_manifest_identity;
  c.evidence_manifest_id = em.manifest_id;
  c.cluster_certificate_identity = r->expected_cluster_certificate_identity;
  c.cluster_audit_id = kc.audit_id;
  c.cluster_manifest_identity = r->expected_cluster_manifest_identity;
  c.cluster_manifest_id = km.manifest_id;
  c.alignment_manifest_identity = r->expected_alignment_manifest_identity;
  c.alignment_manifest_id = am.manifest_id;
  c.sealing_identity = am.sealing_identity;
  if (ec.cycle_count > r->certificate_cycle_capacity ||
      ec.stratum_count > r->certificate_stratum_capacity)
    c.abstention_reason = 2;
  else if (ec.abstained || kc.abstained)
    c.abstention_reason = 1;
  else {
    uint32_t failed = 0;
    for (uint32_t s = 0; s < ec.stratum_count; ++s) {
      auto &z = c.results[s];
      const auto &e = ec.rows[s];
      const auto &k = kc.results[s];
      if (e.canonical_index != s || k.canonical_index != s ||
          e.novelty_mask != k.novelty_mask || e.reserved0 || e.reserved1 ||
          k.reserved0 || k.reserved1)
        return INVALID;
      z.canonical_index = s;
      z.novelty_mask = e.novelty_mask;
      z.evidence_persistent = e.persistently_closed;
      z.cluster_persistent = k.persistent_closure;
      z.evidence_late_regression = e.late_regression;
      z.cluster_late_regression = k.late_regression;
      z.joint_persistent = z.evidence_persistent && z.cluster_persistent;
      if (z.joint_persistent)
        ++c.joint_persistent_stratum_count;
      else {
        c.failure_indices[failed++] = s;
        if (z.evidence_persistent)
          ++c.evidence_only_stratum_count;
        else if (z.cluster_persistent)
          ++c.cluster_only_stratum_count;
        else
          ++c.neither_persistent_stratum_count;
      }
      if (z.evidence_late_regression)
        ++c.evidence_regressed_stratum_count;
      if (z.cluster_late_regression)
        ++c.cluster_regressed_stratum_count;
      ++c.evaluated_stratum_count;
    }
    c.evaluated_cycle_count = ec.cycle_count;
    c.chronological_alignment = 1;
    c.exact_cycle_alignment = 1;
    c.distinct_post_nonreuse_certificates = 1;
    c.family_joint_persistent = !failed;
    c.valid_positive_joint_audit = !failed;
    c.valid_negative_joint_audit = failed ? 1u : 0u;
  }
  if (c.abstention_reason) {
    c.status = 2;
    c.abstained = 1;
  } else {
    c.status = 1;
    c.complete = 1;
  }
  wm_joint_evidence_cluster_persistence_summary s{};
  fill(c, s);
  *out = c;
  *summary = s;
  return 0;
}
