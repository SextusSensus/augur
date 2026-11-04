#include "worldmodel_terminal_lineage_qualified_promotion_gate.h"
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7, N = WM_MAX_NOVELTY_STRATA;
thread_local wm_terminal_lineage_qualified_promotion_certificate scratch;
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool promotion_ok(
    const wm_remediation_closure_qualified_promotion_certificate &c,
    const wm_remediation_closure_qualified_promotion_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 180 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.complete + c.abstained == 1 && c.stratum_count &&
         c.stratum_count <= N && c.evaluation_id &&
         c.shared_post_cluster_certificate_identity &&
         c.shared_post_cluster_audit_id && !c.statistical_independence_proven &&
         !c.causal_sufficiency_proven && !c.training_causality_proven &&
         !c.future_persistence_proven &&
         !c.arbitrary_environment_generalization_proven &&
         !c.general_robotics_competence_proven && !c.safety_proven &&
         !c.controller_authorized && !c.runtime_active &&
         !c.hardware_approved && !c.execution_authorized &&
         !c.policy_authorized && !c.safety_authorized && !c.reserved0 &&
         !c.reserved1 && s.struct_size == sizeof(s) && s.abi_version == 180 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.stratum_count == c.stratum_count &&
         s.evaluation_id == c.evaluation_id &&
         s.shared_post_cluster_audit_id == c.shared_post_cluster_audit_id &&
         !s.statistical_independence_proven && !s.causal_sufficiency_proven &&
         !s.training_causality_proven && !s.future_persistence_proven &&
         !s.arbitrary_environment_generalization_proven &&
         !s.general_robotics_competence_proven && !s.safety_proven &&
         !s.execution_authorized;
}
bool renewal_ok(const wm_terminal_joint_persistence_lineage_certificate &c,
                const wm_terminal_joint_persistence_lineage_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 183 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.complete + c.abstained == 1 && c.stratum_count &&
         c.stratum_count <= N && c.evaluation_id &&
         c.cluster_certificate_identity && c.cluster_audit_id &&
         !c.statistical_independence_proven && !c.causal_sufficiency_proven &&
         !c.training_causality_proven && !c.future_persistence_proven &&
         !c.action_promotion_authorized &&
         !c.arbitrary_environment_generalization_proven &&
         !c.general_robotics_competence_proven && !c.safety_proven &&
         !c.controller_authorized && !c.runtime_active &&
         !c.hardware_approved && !c.execution_authorized &&
         !c.policy_authorized && !c.safety_authorized && !c.reserved0 &&
         !c.reserved1 && s.struct_size == sizeof(s) && s.abi_version == 183 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.stratum_count == c.stratum_count &&
         s.evaluation_id == c.evaluation_id &&
         s.cluster_audit_id == c.cluster_audit_id &&
         !s.statistical_independence_proven && !s.causal_sufficiency_proven &&
         !s.training_causality_proven && !s.future_persistence_proven &&
         !s.action_promotion_authorized &&
         !s.arbitrary_environment_generalization_proven &&
         !s.general_robotics_competence_proven && !s.safety_proven &&
         !s.execution_authorized;
}
void fill(const wm_terminal_lineage_qualified_promotion_certificate &c,
          wm_terminal_lineage_qualified_promotion_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 184;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.stratum_count = c.stratum_count;
  s.evaluated_stratum_count = c.evaluated_stratum_count;
  s.eligible_stratum_count = c.eligible_stratum_count;
  s.blocked_stratum_count = c.blocked_stratum_count;
  s.renewed_stratum_count = c.renewed_stratum_count;
  s.unchanged_stratum_count = c.unchanged_stratum_count;
  s.unrelated_blocked_stratum_count = c.unrelated_blocked_stratum_count;
  s.cross_layer_identity_consistent = c.cross_layer_identity_consistent;
  s.novelty_semantics_consistent = c.novelty_semantics_consistent;
  s.every_clearance_scoped = c.every_clearance_scoped;
  s.every_unrelated_blocker_preserved = c.every_unrelated_blocker_preserved;
  s.family_eligible = c.family_eligible;
  s.valid_positive_promotion = c.valid_positive_promotion;
  s.valid_negative_promotion = c.valid_negative_promotion;
  s.evaluation_id = c.evaluation_id;
  s.promotion_evaluation_id = c.promotion_evaluation_id;
  s.renewal_evaluation_id = c.renewal_evaluation_id;
  s.blocker_manifest_id = c.blocker_manifest_id;
  s.shared_cluster_audit_id = c.shared_cluster_audit_id;
}
} // namespace
extern "C" uint32_t wm_evaluate_terminal_lineage_qualified_promotion(
    const wm_terminal_lineage_qualified_promotion_request *r,
    wm_terminal_lineage_qualified_promotion_certificate *out,
    wm_terminal_lineage_qualified_promotion_summary *summary) {
  if (!r || !out || !summary || !r->promotion_certificate ||
      !r->promotion_summary || !r->renewal_certificate || !r->renewal_summary ||
      !r->blocker_manifest)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 184 ||
      r->proposal_only != 1 || !r->evaluation_revision ||
      !r->certificate_stratum_capacity || r->certificate_stratum_capacity > N ||
      r->reserved0 || r->reserved1 || r->reserved2 ||
      !r->evaluation_evidence_hash || !r->evaluation_id ||
      !r->evaluation_provenance_hash ||
      !r->expected_promotion_certificate_identity ||
      !r->expected_promotion_summary_identity ||
      !r->expected_renewal_certificate_identity ||
      !r->expected_renewal_summary_identity ||
      !r->expected_blocker_manifest_identity ||
      !r->expected_clearance_semantics_identity)
    return INVALID;
  const void *inputs[] = {r,
                          r->promotion_certificate,
                          r->promotion_summary,
                          r->renewal_certificate,
                          r->renewal_summary,
                          r->blocker_manifest};
  const size_t sizes[] = {sizeof(*r),
                          sizeof(*r->promotion_certificate),
                          sizeof(*r->promotion_summary),
                          sizeof(*r->renewal_certificate),
                          sizeof(*r->renewal_summary),
                          sizeof(*r->blocker_manifest)};
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (uint32_t i = 0; i < 6; ++i)
    if (overlap(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlap(summary, sizeof(*summary), inputs[i], sizes[i]))
      return ALIAS;
  const auto &pc = *r->promotion_certificate;
  const auto &ps = *r->promotion_summary;
  const auto &rc = *r->renewal_certificate;
  const auto &rs = *r->renewal_summary;
  const auto &m = *r->blocker_manifest;
  const uint32_t semantics = WM_TERMINAL_PROMOTION_CLEARABLE_MASK;
  if (!promotion_ok(pc, ps) || !renewal_ok(rc, rs) ||
      cid(&pc, sizeof(pc)) != r->expected_promotion_certificate_identity ||
      cid(&ps, sizeof(ps)) != r->expected_promotion_summary_identity ||
      cid(&rc, sizeof(rc)) != r->expected_renewal_certificate_identity ||
      cid(&rs, sizeof(rs)) != r->expected_renewal_summary_identity ||
      cid(&m, sizeof(m)) != r->expected_blocker_manifest_identity ||
      cid(&semantics, sizeof(semantics)) !=
          r->expected_clearance_semantics_identity)
    return INVALID;
  if (m.struct_size != sizeof(m) || m.abi_version != 184 ||
      m.proposal_only != 1 || !m.revision ||
      m.stratum_count != pc.stratum_count ||
      m.stratum_count != rc.stratum_count || m.clearable_mask != semantics ||
      m.reserved0 || m.reserved1 || !m.evidence_hash || !m.manifest_id ||
      !m.provenance_hash || !m.sealing_identity ||
      m.promotion_certificate_identity !=
          r->expected_promotion_certificate_identity ||
      m.renewal_certificate_identity !=
          r->expected_renewal_certificate_identity ||
      pc.shared_post_cluster_certificate_identity !=
          rc.cluster_certificate_identity ||
      pc.shared_post_cluster_audit_id != rc.cluster_audit_id)
    return INVALID;
  for (uint32_t i = 0; i < m.stratum_count; ++i) {
    const auto &z = m.strata[i];
    if (z.canonical_index != i ||
        z.novelty_mask != pc.results[i].novelty_mask ||
        z.novelty_mask != rc.results[i].novelty_mask ||
        z.promotion_blocker_mask != pc.results[i].final_blocker_mask ||
        (z.pending_lineage_blocker_mask & ~semantics) ||
        (z.external_blocker_mask & semantics) || z.reserved0 || z.reserved1 ||
        z.reserved2)
      return INVALID;
    if (pc.complete && (pc.results[i].canonical_index != i ||
                        pc.results[i].reserved0 || pc.results[i].reserved1))
      return INVALID;
    const uint32_t eligible = (rc.results[i].joint_persistent &&
                               rc.results[i].terminal_nonreuse_satisfied &&
                               rc.results[i].terminal_cluster_sufficient)
                                  ? 1u
                                  : 0u;
    if (rc.complete && (rc.results[i].canonical_index != i ||
                        rc.results[i].renewal_eligible != eligible ||
                        rc.results[i].reserved0 || rc.results[i].reserved1))
      return INVALID;
  }
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 184;
  c.accepted = 1;
  c.evaluation_revision = r->evaluation_revision;
  c.stratum_count = pc.stratum_count;
  c.evaluation_evidence_hash = r->evaluation_evidence_hash;
  c.evaluation_id = r->evaluation_id;
  c.evaluation_provenance_hash = r->evaluation_provenance_hash;
  c.promotion_certificate_identity = r->expected_promotion_certificate_identity;
  c.promotion_evaluation_id = pc.evaluation_id;
  c.renewal_certificate_identity = r->expected_renewal_certificate_identity;
  c.renewal_evaluation_id = rc.evaluation_id;
  c.blocker_manifest_identity = r->expected_blocker_manifest_identity;
  c.blocker_manifest_id = m.manifest_id;
  c.shared_cluster_certificate_identity = rc.cluster_certificate_identity;
  c.shared_cluster_audit_id = rc.cluster_audit_id;
  c.sealing_identity = m.sealing_identity;
  if (pc.stratum_count > r->certificate_stratum_capacity)
    c.abstention_reason = 2;
  else if (pc.abstained || rc.abstained)
    c.abstention_reason = 1;
  else {
    uint32_t failed = 0;
    for (uint32_t i = 0; i < pc.stratum_count; ++i) {
      auto &z = c.results[i];
      const auto &mr = m.strata[i];
      z.canonical_index = i;
      z.novelty_mask = mr.novelty_mask;
      z.pre_renewal_blocker_mask = mr.promotion_blocker_mask |
                                   mr.pending_lineage_blocker_mask |
                                   mr.external_blocker_mask;
      z.renewal_eligible = rc.results[i].renewal_eligible;
      z.cleared_blocker_mask =
          z.renewal_eligible ? (z.pre_renewal_blocker_mask & semantics) : 0u;
      z.preserved_blocker_mask =
          z.pre_renewal_blocker_mask & ~z.cleared_blocker_mask;
      z.final_blocker_mask = z.preserved_blocker_mask;
      z.eligible = !z.final_blocker_mask;
      if (z.cleared_blocker_mask)
        ++c.renewed_stratum_count;
      else
        ++c.unchanged_stratum_count;
      if (z.final_blocker_mask & ~semantics)
        ++c.unrelated_blocked_stratum_count;
      if (z.eligible)
        ++c.eligible_stratum_count;
      else
        c.failure_indices[failed++] = i;
      ++c.evaluated_stratum_count;
    }
    c.blocked_stratum_count = failed;
    c.cross_layer_identity_consistent = 1;
    c.novelty_semantics_consistent = 1;
    c.every_clearance_scoped = 1;
    c.every_unrelated_blocker_preserved = 1;
    c.family_eligible = !failed;
    c.valid_positive_promotion = !failed;
    c.valid_negative_promotion = failed ? 1u : 0u;
  }
  if (c.abstention_reason) {
    c.status = 2;
    c.abstained = 1;
  } else {
    c.status = 1;
    c.complete = 1;
  }
  wm_terminal_lineage_qualified_promotion_summary s{};
  fill(c, s);
  *out = c;
  *summary = s;
  return 0;
}
