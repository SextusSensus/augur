#include "worldmodel_nonreuse_qualified_persistent_promotion_gate.h"
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7, N = WM_MAX_NOVELTY_STRATA;
thread_local wm_nonreuse_qualified_persistent_promotion_certificate scratch;
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool persistence_ok(
    const wm_authenticated_remediation_persistence_certificate &c,
    const wm_authenticated_remediation_persistence_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 173 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.complete + c.abstained == 1 && c.stratum_count &&
         c.stratum_count <= N && c.evaluation_id &&
         !c.training_causality_proven && !c.future_persistence_proven &&
         !c.arbitrary_environment_generalization_proven &&
         !c.general_robotics_competence_proven && !c.safety_proven &&
         !c.execution_authorized && !c.reserved0 && !c.reserved1 &&
         s.struct_size == sizeof(s) && s.abi_version == 173 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.stratum_count == c.stratum_count &&
         s.evaluation_id == c.evaluation_id && !s.training_causality_proven &&
         !s.future_persistence_proven &&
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
         c.trajectory_certificate_identity && c.nonreuse_policy_identity &&
         !c.statistical_independence_proven && !c.unbiased_sampling_proven &&
         !c.training_causality_proven && !c.future_persistence_proven &&
         !c.arbitrary_environment_generalization_proven &&
         !c.general_robotics_competence_proven && !c.safety_proven &&
         !c.execution_authorized && !c.reserved0 && !c.reserved1 &&
         s.struct_size == sizeof(s) && s.abi_version == 174 &&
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
bool nonreuse_abstention_ok(
    const wm_cross_cycle_evidence_nonreuse_certificate &c,
    const wm_cross_cycle_evidence_nonreuse_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 174 &&
         c.accepted == 1 && c.status == 2 && !c.complete && c.abstained &&
         c.abstention_reason && c.stratum_count && c.stratum_count <= N &&
         c.audit_id && c.trajectory_certificate_identity &&
         c.nonreuse_policy_identity && !c.statistical_independence_proven &&
         !c.unbiased_sampling_proven && !c.training_causality_proven &&
         !c.future_persistence_proven &&
         !c.arbitrary_environment_generalization_proven &&
         !c.general_robotics_competence_proven && !c.safety_proven &&
         !c.execution_authorized && !c.reserved0 && !c.reserved1 &&
         s.struct_size == sizeof(s) && s.abi_version == 174 && s.status == 2 &&
         s.accepted == 1 && !s.complete && s.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.stratum_count == c.stratum_count && s.audit_id == c.audit_id &&
         !s.statistical_independence_proven && !s.unbiased_sampling_proven &&
         !s.training_causality_proven && !s.future_persistence_proven &&
         !s.arbitrary_environment_generalization_proven &&
         !s.general_robotics_competence_proven && !s.safety_proven &&
         !s.execution_authorized;
}
uint32_t bits(uint32_t x) {
  uint32_t n = 0;
  for (; x; x >>= 1)
    n += x & 1u;
  return n;
}
void fill(const wm_nonreuse_qualified_persistent_promotion_certificate &c,
          wm_nonreuse_qualified_persistent_promotion_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 175;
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
  s.simultaneously_blocked_stratum_count =
      c.simultaneously_blocked_stratum_count;
  s.cross_layer_identity_consistent = c.cross_layer_identity_consistent;
  s.novelty_semantics_consistent = c.novelty_semantics_consistent;
  s.every_required_blocker_enforced = c.every_required_blocker_enforced;
  s.family_eligible = c.family_eligible;
  s.valid_positive_promotion = c.valid_positive_promotion;
  s.valid_negative_promotion = c.valid_negative_promotion;
  s.evaluation_id = c.evaluation_id;
  s.persistence_evaluation_id = c.persistence_evaluation_id;
  s.nonreuse_audit_id = c.nonreuse_audit_id;
  s.promotion_policy_id = c.promotion_policy_id;
}
} // namespace
extern "C" uint32_t wm_evaluate_nonreuse_qualified_persistent_promotion(
    const wm_nonreuse_qualified_persistent_promotion_request *r,
    wm_nonreuse_qualified_persistent_promotion_certificate *out,
    wm_nonreuse_qualified_persistent_promotion_summary *summary) {
  if (!r || !out || !summary || !r->persistence_certificate ||
      !r->persistence_summary || !r->nonreuse_certificate ||
      !r->nonreuse_summary || !r->nonreuse_policy || !r->policy)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 175 ||
      r->proposal_only != 1 || !r->evaluation_revision ||
      !r->certificate_stratum_capacity || r->certificate_stratum_capacity > N ||
      r->reserved0 || r->reserved1 || r->reserved2 ||
      !r->evaluation_evidence_hash || !r->evaluation_id ||
      !r->evaluation_provenance_hash ||
      !r->expected_persistence_certificate_identity ||
      !r->expected_persistence_summary_identity ||
      !r->expected_nonreuse_certificate_identity ||
      !r->expected_nonreuse_summary_identity ||
      !r->expected_nonreuse_policy_identity ||
      !r->expected_nonreuse_policy_semantics_identity ||
      !r->expected_policy_identity || !r->expected_policy_semantics_identity)
    return INVALID;
  const void *inputs[] = {r,
                          r->persistence_certificate,
                          r->persistence_summary,
                          r->nonreuse_certificate,
                          r->nonreuse_summary,
                          r->nonreuse_policy,
                          r->policy};
  const size_t sizes[] = {sizeof(*r),
                          sizeof(*r->persistence_certificate),
                          sizeof(*r->persistence_summary),
                          sizeof(*r->nonreuse_certificate),
                          sizeof(*r->nonreuse_summary),
                          sizeof(*r->nonreuse_policy),
                          sizeof(*r->policy)};
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (uint32_t i = 0; i < 7; ++i)
    if (overlap(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlap(summary, sizeof(*summary), inputs[i], sizes[i]))
      return ALIAS;
  const auto &pc = *r->persistence_certificate;
  const auto &ps = *r->persistence_summary;
  const auto &nc = *r->nonreuse_certificate;
  const auto &ns = *r->nonreuse_summary;
  const auto &np = *r->nonreuse_policy;
  const auto &p = *r->policy;
  if (nc.abstained) {
    if (!persistence_ok(pc, ps) || !nonreuse_abstention_ok(nc, ns) ||
        cid(&pc, sizeof(pc)) != r->expected_persistence_certificate_identity ||
        cid(&ps, sizeof(ps)) != r->expected_persistence_summary_identity ||
        cid(&nc, sizeof(nc)) != r->expected_nonreuse_certificate_identity ||
        cid(&ns, sizeof(ns)) != r->expected_nonreuse_summary_identity ||
        nc.trajectory_certificate_identity !=
            r->expected_persistence_certificate_identity ||
        nc.trajectory_evaluation_id != pc.evaluation_id ||
        nc.stratum_count != pc.stratum_count || np.struct_size != sizeof(np) ||
        np.abi_version != 174 || np.proposal_only != 1 ||
        np.stratum_count != pc.stratum_count ||
        cid(&np, sizeof(np)) != r->expected_nonreuse_policy_identity ||
        cid(np.strata, sizeof(np.strata)) !=
            r->expected_nonreuse_policy_semantics_identity ||
        nc.nonreuse_policy_identity != r->expected_nonreuse_policy_identity ||
        p.struct_size != sizeof(p) || p.abi_version != 175 ||
        p.proposal_only != 1 || p.stratum_count != pc.stratum_count ||
        cid(&p, sizeof(p)) != r->expected_policy_identity ||
        cid(p.strata, sizeof(p.strata)) !=
            r->expected_policy_semantics_identity)
      return INVALID;
    wm_nonreuse_qualified_persistent_promotion_certificate a{};
    a.struct_size = sizeof(a);
    a.abi_version = 175;
    a.accepted = 1;
    a.status = 2;
    a.abstained = 1;
    a.evaluation_revision = r->evaluation_revision;
    a.abstention_reason =
        pc.stratum_count > r->certificate_stratum_capacity ? 2u : 1u;
    a.stratum_count = pc.stratum_count;
    a.evaluation_evidence_hash = r->evaluation_evidence_hash;
    a.evaluation_id = r->evaluation_id;
    a.evaluation_provenance_hash = r->evaluation_provenance_hash;
    a.persistence_certificate_identity =
        r->expected_persistence_certificate_identity;
    a.persistence_evaluation_id = pc.evaluation_id;
    a.nonreuse_certificate_identity = r->expected_nonreuse_certificate_identity;
    a.nonreuse_audit_id = nc.audit_id;
    a.promotion_policy_identity = r->expected_policy_identity;
    a.promotion_policy_id = p.policy_id;
    a.sealing_identity = p.sealing_identity;
    wm_nonreuse_qualified_persistent_promotion_summary z{};
    fill(a, z);
    *out = a;
    *summary = z;
    return 0;
  }
  if (!persistence_ok(pc, ps) || !nonreuse_ok(nc, ns) ||
      cid(&pc, sizeof(pc)) != r->expected_persistence_certificate_identity ||
      cid(&ps, sizeof(ps)) != r->expected_persistence_summary_identity ||
      cid(&nc, sizeof(nc)) != r->expected_nonreuse_certificate_identity ||
      cid(&ns, sizeof(ns)) != r->expected_nonreuse_summary_identity ||
      nc.trajectory_certificate_identity !=
          r->expected_persistence_certificate_identity ||
      nc.trajectory_evaluation_id != pc.evaluation_id ||
      nc.stratum_count != pc.stratum_count)
    return INVALID;
  if (np.struct_size != sizeof(np) || np.abi_version != 174 ||
      np.proposal_only != 1 || !np.policy_revision ||
      np.stratum_count != pc.stratum_count || np.reserved0 || np.reserved1 ||
      np.reserved2 || !np.policy_evidence_hash || !np.policy_id ||
      !np.policy_provenance_hash || !np.sealing_identity ||
      cid(&np, sizeof(np)) != r->expected_nonreuse_policy_identity ||
      cid(np.strata, sizeof(np.strata)) !=
          r->expected_nonreuse_policy_semantics_identity ||
      nc.nonreuse_policy_identity != r->expected_nonreuse_policy_identity ||
      nc.nonreuse_policy_id != np.policy_id)
    return INVALID;
  if (p.struct_size != sizeof(p) || p.abi_version != 175 ||
      p.proposal_only != 1 || !p.policy_revision ||
      p.stratum_count != pc.stratum_count || p.reserved0 || p.reserved1 ||
      p.reserved2 || !p.policy_evidence_hash || !p.policy_id ||
      !p.policy_provenance_hash || !p.sealing_identity ||
      cid(&p, sizeof(p)) != r->expected_policy_identity ||
      cid(p.strata, sizeof(p.strata)) != r->expected_policy_semantics_identity)
    return INVALID;
  for (uint32_t i = 0; i < p.stratum_count; ++i) {
    const auto &q = p.strata[i];
    if (q.canonical_index != i || q.novelty_mask != pc.rows[i].novelty_mask ||
        q.novelty_mask != nc.results[i].novelty_mask ||
        !q.required_layer_mask ||
        (q.required_layer_mask & ~WM_EVIDENCE_LAYER_ALL) ||
        (q.required_layer_mask & np.strata[i].required_layer_mask) !=
            q.required_layer_mask ||
        q.require_persistent_closure > 1 || q.require_no_late_regression > 1 ||
        q.require_nonreuse_policy > 1 ||
        q.require_nonreuse_qualified_persistence > 1 || q.reserved0 ||
        q.reserved1)
      return INVALID;
  }
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 175;
  c.accepted = 1;
  c.evaluation_revision = r->evaluation_revision;
  c.stratum_count = pc.stratum_count;
  c.evaluation_evidence_hash = r->evaluation_evidence_hash;
  c.evaluation_id = r->evaluation_id;
  c.evaluation_provenance_hash = r->evaluation_provenance_hash;
  c.persistence_certificate_identity =
      r->expected_persistence_certificate_identity;
  c.persistence_evaluation_id = pc.evaluation_id;
  c.nonreuse_certificate_identity = r->expected_nonreuse_certificate_identity;
  c.nonreuse_audit_id = nc.audit_id;
  c.promotion_policy_identity = r->expected_policy_identity;
  c.promotion_policy_id = p.policy_id;
  c.sealing_identity = p.sealing_identity;
  if (pc.stratum_count > r->certificate_stratum_capacity)
    c.abstention_reason = 2;
  else if (pc.abstained || nc.abstained)
    c.abstention_reason = 1;
  else {
    uint32_t failed = 0;
    for (uint32_t i = 0; i < pc.stratum_count; ++i) {
      const auto &pr = pc.rows[i];
      const auto &nr = nc.results[i];
      const auto &policy = p.strata[i];
      auto &q = c.results[i];
      q.canonical_index = i;
      q.novelty_mask = pr.novelty_mask;
      q.persistent_closure = pr.persistently_closed;
      q.no_late_regression = !pr.late_regression;
      q.nonreuse_policy_satisfied = nr.policy_satisfied;
      q.nonreuse_qualified_persistence = nr.nonreuse_qualified_persistence;
      q.required_layers_covered = nr.every_cycle_covered;
      if (policy.require_persistent_closure && !q.persistent_closure)
        q.blocker_mask |= WM_PERSISTENT_PROMOTION_BLOCK_NOT_PERSISTENT;
      if (policy.require_no_late_regression && !q.no_late_regression)
        q.blocker_mask |= WM_PERSISTENT_PROMOTION_BLOCK_LATE_REGRESSION;
      if (policy.require_nonreuse_policy && !q.nonreuse_policy_satisfied)
        q.blocker_mask |= WM_PERSISTENT_PROMOTION_BLOCK_NONREUSE_POLICY;
      if (policy.require_nonreuse_qualified_persistence &&
          !q.nonreuse_qualified_persistence)
        q.blocker_mask |= WM_PERSISTENT_PROMOTION_BLOCK_NOT_NONREUSE_QUALIFIED;
      if (!q.required_layers_covered)
        q.blocker_mask |= WM_PERSISTENT_PROMOTION_BLOCK_LAYER_COVERAGE;
      q.eligible = !q.blocker_mask;
      if (q.eligible)
        ++c.eligible_stratum_count;
      else
        c.failure_indices[failed++] = i;
      if (bits(q.blocker_mask) > 1)
        ++c.simultaneously_blocked_stratum_count;
      ++c.evaluated_stratum_count;
    }
    c.blocked_stratum_count = failed;
    c.cross_layer_identity_consistent = 1;
    c.novelty_semantics_consistent = 1;
    c.every_required_blocker_enforced = 1;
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
  wm_nonreuse_qualified_persistent_promotion_summary s{};
  fill(c, s);
  *out = c;
  *summary = s;
  return 0;
}
