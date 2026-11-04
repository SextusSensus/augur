#include "worldmodel_cluster_qualified_persistent_promotion_gate.h"
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7, N = WM_MAX_NOVELTY_STRATA;
thread_local wm_cluster_qualified_persistent_promotion_certificate scratch;
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool promotion_ok(
    const wm_nonreuse_qualified_persistent_promotion_certificate &c,
    const wm_nonreuse_qualified_persistent_promotion_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 175 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.complete + c.abstained == 1 && c.stratum_count &&
         c.stratum_count <= N && c.evaluation_id &&
         c.nonreuse_certificate_identity && c.nonreuse_audit_id &&
         !c.statistical_independence_proven && !c.training_causality_proven &&
         !c.future_persistence_proven &&
         !c.arbitrary_environment_generalization_proven &&
         !c.general_robotics_competence_proven && !c.safety_proven &&
         !c.controller_authorized && !c.runtime_active &&
         !c.hardware_approved && !c.execution_authorized &&
         !c.policy_authorized && !c.safety_authorized && !c.reserved0 &&
         !c.reserved1 && s.struct_size == sizeof(s) && s.abi_version == 175 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.stratum_count == c.stratum_count &&
         s.evaluated_stratum_count == c.evaluated_stratum_count &&
         s.eligible_stratum_count == c.eligible_stratum_count &&
         s.blocked_stratum_count == c.blocked_stratum_count &&
         s.simultaneously_blocked_stratum_count ==
             c.simultaneously_blocked_stratum_count &&
         s.family_eligible == c.family_eligible &&
         s.evaluation_id == c.evaluation_id &&
         s.nonreuse_audit_id == c.nonreuse_audit_id &&
         !s.statistical_independence_proven && !s.training_causality_proven &&
         !s.future_persistence_proven &&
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
         c.nonreuse_certificate_identity && c.nonreuse_audit_id &&
         !c.statistical_independence_proven && !c.unbiased_sampling_proven &&
         !c.causal_sufficiency_proven && !c.training_causality_proven &&
         !c.future_persistence_proven &&
         !c.arbitrary_environment_generalization_proven &&
         !c.general_robotics_competence_proven && !c.safety_proven &&
         !c.controller_authorized && !c.runtime_active &&
         !c.hardware_approved && !c.execution_authorized &&
         !c.policy_authorized && !c.safety_authorized && !c.reserved0 &&
         !c.reserved1 && s.struct_size == sizeof(s) && s.abi_version == 176 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.stratum_count == c.stratum_count &&
         s.evaluated_stratum_count == c.evaluated_stratum_count &&
         s.sufficient_stratum_count == c.sufficient_stratum_count &&
         s.insufficient_stratum_count == c.insufficient_stratum_count &&
         s.simultaneously_insufficient_stratum_count ==
             c.simultaneously_insufficient_stratum_count &&
         s.family_cluster_sufficient == c.family_cluster_sufficient &&
         s.audit_id == c.audit_id &&
         s.nonreuse_audit_id == c.nonreuse_audit_id &&
         !s.statistical_independence_proven && !s.unbiased_sampling_proven &&
         !s.causal_sufficiency_proven && !s.training_causality_proven &&
         !s.future_persistence_proven &&
         !s.arbitrary_environment_generalization_proven &&
         !s.general_robotics_competence_proven && !s.safety_proven &&
         !s.execution_authorized;
}
void fill(const wm_cluster_qualified_persistent_promotion_certificate &c,
          wm_cluster_qualified_persistent_promotion_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 177;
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
  s.cluster_only_blocked_stratum_count = c.cluster_only_blocked_stratum_count;
  s.simultaneously_blocked_stratum_count =
      c.simultaneously_blocked_stratum_count;
  s.cross_layer_identity_consistent = c.cross_layer_identity_consistent;
  s.novelty_semantics_consistent = c.novelty_semantics_consistent;
  s.every_required_blocker_enforced = c.every_required_blocker_enforced;
  s.family_eligible = c.family_eligible;
  s.valid_positive_promotion = c.valid_positive_promotion;
  s.valid_negative_promotion = c.valid_negative_promotion;
  s.evaluation_id = c.evaluation_id;
  s.promotion_evaluation_id = c.promotion_evaluation_id;
  s.cluster_audit_id = c.cluster_audit_id;
  s.shared_nonreuse_audit_id = c.shared_nonreuse_audit_id;
}
} // namespace
extern "C" uint32_t wm_evaluate_cluster_qualified_persistent_promotion(
    const wm_cluster_qualified_persistent_promotion_request *r,
    wm_cluster_qualified_persistent_promotion_certificate *out,
    wm_cluster_qualified_persistent_promotion_summary *summary) {
  if (!r || !out || !summary || !r->promotion_certificate ||
      !r->promotion_summary || !r->cluster_certificate || !r->cluster_summary)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 177 ||
      r->proposal_only != 1 || !r->evaluation_revision ||
      !r->certificate_stratum_capacity || r->certificate_stratum_capacity > N ||
      r->reserved0 || r->reserved1 || r->reserved2 ||
      !r->evaluation_evidence_hash || !r->evaluation_id ||
      !r->evaluation_provenance_hash ||
      !r->expected_promotion_certificate_identity ||
      !r->expected_promotion_summary_identity ||
      !r->expected_cluster_certificate_identity ||
      !r->expected_cluster_summary_identity)
    return INVALID;
  const void *inputs[] = {r, r->promotion_certificate, r->promotion_summary,
                          r->cluster_certificate, r->cluster_summary};
  const size_t sizes[] = {sizeof(*r), sizeof(*r->promotion_certificate),
                          sizeof(*r->promotion_summary),
                          sizeof(*r->cluster_certificate),
                          sizeof(*r->cluster_summary)};
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (uint32_t i = 0; i < 5; ++i)
    if (overlap(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlap(summary, sizeof(*summary), inputs[i], sizes[i]))
      return ALIAS;
  const auto &pc = *r->promotion_certificate;
  const auto &ps = *r->promotion_summary;
  const auto &cc = *r->cluster_certificate;
  const auto &cs = *r->cluster_summary;
  if (!promotion_ok(pc, ps) || !cluster_ok(cc, cs) ||
      cid(&pc, sizeof(pc)) != r->expected_promotion_certificate_identity ||
      cid(&ps, sizeof(ps)) != r->expected_promotion_summary_identity ||
      cid(&cc, sizeof(cc)) != r->expected_cluster_certificate_identity ||
      cid(&cs, sizeof(cs)) != r->expected_cluster_summary_identity ||
      pc.stratum_count != cc.stratum_count ||
      pc.nonreuse_certificate_identity != cc.nonreuse_certificate_identity ||
      pc.nonreuse_audit_id != cc.nonreuse_audit_id)
    return INVALID;
  if (pc.complete && cc.complete) {
    uint32_t pe = 0, pb = 0, psim = 0, csuf = 0, cbad = 0, csim = 0;
    for (uint32_t i = 0; i < pc.stratum_count; ++i) {
      const auto &p = pc.results[i];
      const auto &d = cc.results[i];
      if (p.canonical_index != i || d.canonical_index != i ||
          p.novelty_mask != d.novelty_mask || p.reserved0 || p.reserved1 ||
          d.reserved0 || d.reserved1 ||
          (p.blocker_mask & ~WM_CLUSTER_PROMOTION_UPSTREAM_BLOCK_MASK) ||
          (d.failed_axis_mask & ~UINT32_C(127)) ||
          p.eligible != (p.blocker_mask ? 0u : 1u) ||
          d.cluster_sufficiency_attained != (d.failed_axis_mask ? 0u : 1u))
        return INVALID;
      if (p.eligible)
        ++pe;
      else {
        ++pb;
        if ((p.blocker_mask & (p.blocker_mask - 1)) != 0)
          ++psim;
      }
      if (d.cluster_sufficiency_attained)
        ++csuf;
      else {
        ++cbad;
        if ((d.failed_axis_mask & (d.failed_axis_mask - 1)) != 0)
          ++csim;
      }
    }
    if (pc.evaluated_stratum_count != pc.stratum_count ||
        pc.eligible_stratum_count != pe || pc.blocked_stratum_count != pb ||
        pc.simultaneously_blocked_stratum_count != psim ||
        pc.family_eligible != (pb ? 0u : 1u))
      return INVALID;
    if (cc.evaluated_stratum_count != cc.stratum_count ||
        cc.sufficient_stratum_count != csuf ||
        cc.insufficient_stratum_count != cbad ||
        cc.simultaneously_insufficient_stratum_count != csim ||
        cc.family_cluster_sufficient != (cbad ? 0u : 1u))
      return INVALID;
  }
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 177;
  c.accepted = 1;
  c.evaluation_revision = r->evaluation_revision;
  c.stratum_count = pc.stratum_count;
  c.evaluation_evidence_hash = r->evaluation_evidence_hash;
  c.evaluation_id = r->evaluation_id;
  c.evaluation_provenance_hash = r->evaluation_provenance_hash;
  c.promotion_certificate_identity = r->expected_promotion_certificate_identity;
  c.promotion_evaluation_id = pc.evaluation_id;
  c.cluster_certificate_identity = r->expected_cluster_certificate_identity;
  c.cluster_audit_id = cc.audit_id;
  c.shared_nonreuse_certificate_identity = pc.nonreuse_certificate_identity;
  c.shared_nonreuse_audit_id = pc.nonreuse_audit_id;
  c.sealing_identity = r->expected_cluster_certificate_identity;
  if (pc.stratum_count > r->certificate_stratum_capacity)
    c.abstention_reason = 2;
  else if (pc.abstained || cc.abstained)
    c.abstention_reason = 1;
  else {
    uint32_t failed = 0;
    for (uint32_t i = 0; i < pc.stratum_count; ++i) {
      auto &z = c.results[i];
      const auto &p = pc.results[i];
      const auto &d = cc.results[i];
      z.canonical_index = i;
      z.novelty_mask = p.novelty_mask;
      z.upstream_blocker_mask = p.blocker_mask;
      z.failed_cluster_axis_mask = d.failed_axis_mask;
      z.combined_blocker_mask =
          p.blocker_mask |
          (d.failed_axis_mask << WM_CLUSTER_PROMOTION_AXIS_SHIFT);
      z.upstream_eligible = p.eligible;
      z.cluster_sufficient = d.cluster_sufficiency_attained;
      z.eligible = p.eligible && d.cluster_sufficiency_attained;
      z.cluster_only_blocked = p.eligible && !d.cluster_sufficiency_attained;
      z.simultaneously_blocked =
          p.blocker_mask && !d.cluster_sufficiency_attained;
      if (z.eligible)
        ++c.eligible_stratum_count;
      else {
        c.failure_indices[failed++] = i;
        if (z.cluster_only_blocked)
          ++c.cluster_only_blocked_stratum_count;
        if (z.simultaneously_blocked)
          ++c.simultaneously_blocked_stratum_count;
      }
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
  wm_cluster_qualified_persistent_promotion_summary s{};
  fill(c, s);
  *out = c;
  *summary = s;
  return 0;
}
