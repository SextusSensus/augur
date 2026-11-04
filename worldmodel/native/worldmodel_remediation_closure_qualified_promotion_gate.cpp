#include "worldmodel_remediation_closure_qualified_promotion_gate.h"
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7, N = WM_MAX_NOVELTY_STRATA;
thread_local wm_remediation_closure_qualified_promotion_certificate scratch;
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool promotion_ok(
    const wm_cluster_qualified_persistent_promotion_certificate &c,
    const wm_cluster_qualified_persistent_promotion_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 177 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.complete + c.abstained == 1 && c.stratum_count &&
         c.stratum_count <= N && c.evaluation_id &&
         c.cluster_certificate_identity && c.cluster_audit_id &&
         !c.statistical_independence_proven && !c.causal_sufficiency_proven &&
         !c.training_causality_proven && !c.future_persistence_proven &&
         !c.arbitrary_environment_generalization_proven &&
         !c.general_robotics_competence_proven && !c.safety_proven &&
         !c.controller_authorized && !c.runtime_active &&
         !c.hardware_approved && !c.execution_authorized &&
         !c.policy_authorized && !c.safety_authorized && !c.reserved0 &&
         !c.reserved1 && s.struct_size == sizeof(s) && s.abi_version == 177 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.stratum_count == c.stratum_count &&
         s.evaluation_id == c.evaluation_id &&
         s.cluster_audit_id == c.cluster_audit_id &&
         !s.statistical_independence_proven && !s.causal_sufficiency_proven &&
         !s.training_causality_proven && !s.future_persistence_proven &&
         !s.arbitrary_environment_generalization_proven &&
         !s.general_robotics_competence_proven && !s.safety_proven &&
         !s.execution_authorized;
}
bool closure_ok(const wm_dependence_cluster_remediation_closure_certificate &c,
                const wm_dependence_cluster_remediation_closure_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 179 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.complete + c.abstained == 1 && c.stratum_count &&
         c.stratum_count <= N && c.audit_id && c.post_certificate_identity &&
         c.post_audit_id && !c.longitudinal_persistence_proven &&
         !c.statistical_independence_proven && !c.causal_sufficiency_proven &&
         !c.training_causality_proven && !c.promotion_authorized &&
         !c.arbitrary_environment_generalization_proven &&
         !c.general_robotics_competence_proven && !c.safety_proven &&
         !c.controller_authorized && !c.runtime_active &&
         !c.hardware_approved && !c.execution_authorized &&
         !c.policy_authorized && !c.safety_authorized && !c.reserved0 &&
         !c.reserved1 && s.struct_size == sizeof(s) && s.abi_version == 179 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.stratum_count == c.stratum_count && s.audit_id == c.audit_id &&
         s.post_audit_id == c.post_audit_id &&
         !s.longitudinal_persistence_proven &&
         !s.statistical_independence_proven && !s.causal_sufficiency_proven &&
         !s.training_causality_proven && !s.promotion_authorized &&
         !s.arbitrary_environment_generalization_proven &&
         !s.general_robotics_competence_proven && !s.safety_proven &&
         !s.execution_authorized;
}
void fill(const wm_remediation_closure_qualified_promotion_certificate &c,
          wm_remediation_closure_qualified_promotion_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 180;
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
  s.closure_blocked_stratum_count = c.closure_blocked_stratum_count;
  s.independently_blocked_stratum_count = c.independently_blocked_stratum_count;
  s.simultaneously_blocked_stratum_count =
      c.simultaneously_blocked_stratum_count;
  s.post_cluster_identity_consistent = c.post_cluster_identity_consistent;
  s.novelty_semantics_consistent = c.novelty_semantics_consistent;
  s.every_post_blocker_preserved = c.every_post_blocker_preserved;
  s.every_closure_blocker_enforced = c.every_closure_blocker_enforced;
  s.family_eligible = c.family_eligible;
  s.valid_positive_promotion = c.valid_positive_promotion;
  s.valid_negative_promotion = c.valid_negative_promotion;
  s.evaluation_id = c.evaluation_id;
  s.post_promotion_evaluation_id = c.post_promotion_evaluation_id;
  s.closure_audit_id = c.closure_audit_id;
  s.shared_post_cluster_audit_id = c.shared_post_cluster_audit_id;
}
} // namespace
extern "C" uint32_t wm_evaluate_remediation_closure_qualified_promotion(
    const wm_remediation_closure_qualified_promotion_request *r,
    wm_remediation_closure_qualified_promotion_certificate *out,
    wm_remediation_closure_qualified_promotion_summary *summary) {
  if (!r || !out || !summary || !r->post_promotion_certificate ||
      !r->post_promotion_summary || !r->closure_certificate ||
      !r->closure_summary)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 180 ||
      r->proposal_only != 1 || !r->evaluation_revision ||
      !r->certificate_stratum_capacity || r->certificate_stratum_capacity > N ||
      r->reserved0 || r->reserved1 || r->reserved2 ||
      !r->evaluation_evidence_hash || !r->evaluation_id ||
      !r->evaluation_provenance_hash ||
      !r->expected_post_promotion_certificate_identity ||
      !r->expected_post_promotion_summary_identity ||
      !r->expected_closure_certificate_identity ||
      !r->expected_closure_summary_identity)
    return INVALID;
  const void *inputs[] = {r, r->post_promotion_certificate,
                          r->post_promotion_summary, r->closure_certificate,
                          r->closure_summary};
  const size_t sizes[] = {sizeof(*r), sizeof(*r->post_promotion_certificate),
                          sizeof(*r->post_promotion_summary),
                          sizeof(*r->closure_certificate),
                          sizeof(*r->closure_summary)};
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (uint32_t i = 0; i < 5; ++i)
    if (overlap(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlap(summary, sizeof(*summary), inputs[i], sizes[i]))
      return ALIAS;
  const auto &pc = *r->post_promotion_certificate;
  const auto &ps = *r->post_promotion_summary;
  const auto &cc = *r->closure_certificate;
  const auto &cs = *r->closure_summary;
  if (!promotion_ok(pc, ps) || !closure_ok(cc, cs) ||
      cid(&pc, sizeof(pc)) != r->expected_post_promotion_certificate_identity ||
      cid(&ps, sizeof(ps)) != r->expected_post_promotion_summary_identity ||
      cid(&cc, sizeof(cc)) != r->expected_closure_certificate_identity ||
      cid(&cs, sizeof(cs)) != r->expected_closure_summary_identity ||
      pc.stratum_count != cc.stratum_count ||
      pc.cluster_certificate_identity != cc.post_certificate_identity ||
      pc.cluster_audit_id != cc.post_audit_id)
    return INVALID;
  if (pc.complete && cc.complete)
    for (uint32_t i = 0; i < pc.stratum_count; ++i)
      if (pc.results[i].canonical_index != i ||
          cc.results[i].canonical_index != i ||
          pc.results[i].novelty_mask != cc.results[i].novelty_mask ||
          pc.results[i].reserved0 || pc.results[i].reserved1 ||
          cc.results[i].reserved0 || cc.results[i].reserved1)
        return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 180;
  c.accepted = 1;
  c.evaluation_revision = r->evaluation_revision;
  c.stratum_count = pc.stratum_count;
  c.evaluation_evidence_hash = r->evaluation_evidence_hash;
  c.evaluation_id = r->evaluation_id;
  c.evaluation_provenance_hash = r->evaluation_provenance_hash;
  c.post_promotion_certificate_identity =
      r->expected_post_promotion_certificate_identity;
  c.post_promotion_evaluation_id = pc.evaluation_id;
  c.closure_certificate_identity = r->expected_closure_certificate_identity;
  c.closure_audit_id = cc.audit_id;
  c.shared_post_cluster_certificate_identity = pc.cluster_certificate_identity;
  c.shared_post_cluster_audit_id = pc.cluster_audit_id;
  c.sealing_identity = r->expected_closure_certificate_identity;
  if (pc.stratum_count > r->certificate_stratum_capacity)
    c.abstention_reason = 2;
  else if (pc.abstained || cc.abstained)
    c.abstention_reason = 1;
  else {
    uint32_t failed = 0;
    for (uint32_t i = 0; i < pc.stratum_count; ++i) {
      auto &z = c.results[i];
      const auto &p = pc.results[i];
      const auto &cl = cc.results[i];
      z.canonical_index = i;
      z.novelty_mask = p.novelty_mask;
      z.post_promotion_blocker_mask = p.combined_blocker_mask;
      z.post_cluster_axis_blocker_mask = p.failed_cluster_axis_mask;
      z.closure_required = cl.required_axis_mask ? 1u : 0u;
      z.closure_attained = cl.closure_attained;
      z.final_blocker_mask = p.combined_blocker_mask |
                             ((z.closure_required && !z.closure_attained)
                                  ? WM_REMEDIATION_CLOSURE_BLOCK_NOT_ATTAINED
                                  : 0u);
      z.eligible = !z.final_blocker_mask;
      if (z.eligible)
        ++c.eligible_stratum_count;
      else {
        c.failure_indices[failed++] = i;
        if (z.closure_required && !z.closure_attained)
          ++c.closure_blocked_stratum_count;
        if (p.combined_blocker_mask)
          ++c.independently_blocked_stratum_count;
        if (p.combined_blocker_mask && z.closure_required &&
            !z.closure_attained)
          ++c.simultaneously_blocked_stratum_count;
      }
      ++c.evaluated_stratum_count;
    }
    c.blocked_stratum_count = failed;
    c.post_cluster_identity_consistent = 1;
    c.novelty_semantics_consistent = 1;
    c.every_post_blocker_preserved = 1;
    c.every_closure_blocker_enforced = 1;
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
  wm_remediation_closure_qualified_promotion_summary s{};
  fill(c, s);
  *out = c;
  *summary = s;
  return 0;
}
