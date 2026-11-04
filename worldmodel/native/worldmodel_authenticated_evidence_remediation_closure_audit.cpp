#include "worldmodel_authenticated_evidence_remediation_closure_audit.h"
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_authenticated_evidence_remediation_closure_certificate scratch;
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool remediation_ok(
    const wm_authenticated_novelty_evidence_remediation_certificate &c,
    const wm_authenticated_novelty_evidence_remediation_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 171 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.complete + c.abstained != 1 ||
      !c.evaluation_id || !c.stratum_count || c.stratum_count > 7 ||
      !c.promotion_certificate_identity || !c.diversity_plan_identity ||
      !c.diversity_plan_id || !c.sealing_identity ||
      c.data_acquisition_authorized || c.training_authorized ||
      c.training_success_proven ||
      c.arbitrary_environment_generalization_proven ||
      c.general_robotics_competence_proven || c.safety_proven ||
      c.controller_authorized || c.runtime_active || c.hardware_approved ||
      c.execution_authorized || c.policy_authorized || c.safety_authorized ||
      c.reserved0 || c.reserved1)
    return false;
  if (s.struct_size != sizeof(s) || s.abi_version != 171 ||
      s.status != c.status || s.accepted != c.accepted ||
      s.complete != c.complete || s.abstained != c.abstained ||
      s.proposal_only != 1 || s.abstention_reason != c.abstention_reason ||
      s.stratum_count != c.stratum_count ||
      s.evaluation_id != c.evaluation_id ||
      s.promotion_evaluation_id != c.promotion_evaluation_id ||
      s.diversity_plan_id != c.diversity_plan_id ||
      s.data_acquisition_authorized || s.training_authorized ||
      s.training_success_proven ||
      s.arbitrary_environment_generalization_proven ||
      s.general_robotics_competence_proven || s.safety_proven ||
      s.execution_authorized)
    return false;
  if (c.abstained)
    return c.status == 2 && c.abstention_reason;
  return c.status == 1 && !c.abstention_reason &&
         c.evaluated_stratum_count == c.stratum_count &&
         c.every_blocker_explained && c.cross_layer_identity_consistent &&
         c.endpoint_accounting_consistent && c.remediation_manifest_complete &&
         c.remediation_manifest_identity &&
         s.remediation_manifest_identity == c.remediation_manifest_identity;
}
bool promotion_ok(
    const wm_authenticated_novelty_evidence_promotion_certificate &c,
    const wm_authenticated_novelty_evidence_promotion_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 170 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.complete + c.abstained != 1 ||
      !c.evaluation_id || !c.stratum_count || c.stratum_count > 7 ||
      !c.policy_identity || !c.policy_id || !c.sealing_identity ||
      c.arbitrary_environment_generalization_proven ||
      c.general_robotics_competence_proven ||
      c.objective_physical_truth_proven || c.safety_proven ||
      c.controller_authorized || c.runtime_active || c.hardware_approved ||
      c.execution_authorized || c.policy_authorized || c.safety_authorized ||
      c.reserved0 || c.reserved1)
    return false;
  return s.struct_size == sizeof(s) && s.abi_version == 170 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.stratum_count == c.stratum_count &&
         s.evaluation_id == c.evaluation_id &&
         !s.arbitrary_environment_generalization_proven &&
         !s.general_robotics_competence_proven &&
         !s.objective_physical_truth_proven && !s.safety_proven &&
         !s.execution_authorized;
}
wm_remediation_dimension_closure dim(uint32_t b, uint32_t f) {
  wm_remediation_dimension_closure x{};
  x.baseline_deficit = b;
  x.followup_deficit = f;
  x.closed_count = b > f ? b - f : 0;
  x.regressed_count = f > b ? f - b : 0;
  return x;
}
void fill(const wm_authenticated_evidence_remediation_closure_certificate &c,
          wm_authenticated_evidence_remediation_closure_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 172;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.stratum_count = c.stratum_count;
  s.evaluated_stratum_count = c.evaluated_stratum_count;
  s.fully_closed_stratum_count = c.fully_closed_stratum_count;
  s.partially_closed_stratum_count = c.partially_closed_stratum_count;
  s.regressed_stratum_count = c.regressed_stratum_count;
  s.unchanged_stratum_count = c.unchanged_stratum_count;
  s.policy_identity_unchanged = c.policy_identity_unchanged;
  s.diversity_plan_identity_unchanged = c.diversity_plan_identity_unchanged;
  s.novelty_semantics_unchanged = c.novelty_semantics_unchanged;
  s.closure_arithmetic_complete = c.closure_arithmetic_complete;
  s.family_closed = c.family_closed;
  s.valid_positive_closure = c.valid_positive_closure;
  s.valid_negative_closure = c.valid_negative_closure;
  s.training_causality_proven = c.training_causality_proven;
  s.future_persistence_proven = c.future_persistence_proven;
  s.arbitrary_environment_generalization_proven =
      c.arbitrary_environment_generalization_proven;
  s.general_robotics_competence_proven = c.general_robotics_competence_proven;
  s.safety_proven = c.safety_proven;
  s.execution_authorized = c.execution_authorized;
  s.evaluation_id = c.evaluation_id;
  s.baseline_evaluation_id = c.baseline_evaluation_id;
  s.followup_evaluation_id = c.followup_evaluation_id;
  s.baseline_promotion_evaluation_id = c.baseline_promotion_evaluation_id;
  s.followup_promotion_evaluation_id = c.followup_promotion_evaluation_id;
  s.promotion_policy_identity = c.promotion_policy_identity;
  s.diversity_plan_identity = c.diversity_plan_identity;
}
} // namespace
extern "C" uint32_t wm_audit_authenticated_evidence_remediation_closure(
    const wm_authenticated_evidence_remediation_closure_request *r,
    wm_authenticated_evidence_remediation_closure_certificate *out,
    wm_authenticated_evidence_remediation_closure_summary *summary) {
  if (!r || !out || !summary || !r->baseline_remediation ||
      !r->baseline_remediation_summary || !r->followup_remediation ||
      !r->followup_remediation_summary || !r->baseline_promotion ||
      !r->baseline_promotion_summary || !r->followup_promotion ||
      !r->followup_promotion_summary)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 172 ||
      r->proposal_only != 1 || !r->evaluation_revision ||
      !r->certificate_stratum_capacity || r->certificate_stratum_capacity > 7 ||
      r->reserved0 || r->reserved1 || r->reserved2 ||
      !r->evaluation_evidence_hash || !r->evaluation_id ||
      !r->evaluation_provenance_hash ||
      !r->expected_baseline_remediation_identity ||
      !r->expected_baseline_remediation_summary_identity ||
      !r->expected_followup_remediation_identity ||
      !r->expected_followup_remediation_summary_identity ||
      !r->expected_baseline_promotion_identity ||
      !r->expected_baseline_promotion_summary_identity ||
      !r->expected_followup_promotion_identity ||
      !r->expected_followup_promotion_summary_identity)
    return INVALID;
  const void *in[] = {r,
                      r->baseline_remediation,
                      r->baseline_remediation_summary,
                      r->followup_remediation,
                      r->followup_remediation_summary,
                      r->baseline_promotion,
                      r->baseline_promotion_summary,
                      r->followup_promotion,
                      r->followup_promotion_summary};
  const size_t sz[] = {sizeof(*r),
                       sizeof(*r->baseline_remediation),
                       sizeof(*r->baseline_remediation_summary),
                       sizeof(*r->followup_remediation),
                       sizeof(*r->followup_remediation_summary),
                       sizeof(*r->baseline_promotion),
                       sizeof(*r->baseline_promotion_summary),
                       sizeof(*r->followup_promotion),
                       sizeof(*r->followup_promotion_summary)};
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (uint32_t i = 0; i < 9; ++i)
    if (overlap(out, sizeof(*out), in[i], sz[i]) ||
        overlap(summary, sizeof(*summary), in[i], sz[i]))
      return ALIAS;
  const auto &br = *r->baseline_remediation;
  const auto &brs = *r->baseline_remediation_summary;
  const auto &fr = *r->followup_remediation;
  const auto &frs = *r->followup_remediation_summary;
  const auto &bp = *r->baseline_promotion;
  const auto &bps = *r->baseline_promotion_summary;
  const auto &fp = *r->followup_promotion;
  const auto &fps = *r->followup_promotion_summary;
  if (!remediation_ok(br, brs) || !remediation_ok(fr, frs) ||
      !promotion_ok(bp, bps) || !promotion_ok(fp, fps))
    return INVALID;
  const uint64_t bri = cid(&br, sizeof(br)), brsi = cid(&brs, sizeof(brs)),
                 fri = cid(&fr, sizeof(fr)), frsi = cid(&frs, sizeof(frs)),
                 bpi = cid(&bp, sizeof(bp)), bpsi = cid(&bps, sizeof(bps)),
                 fpi = cid(&fp, sizeof(fp)), fpsi = cid(&fps, sizeof(fps));
  if (!bri || !brsi || !fri || !frsi || !bpi || !bpsi || !fpi || !fpsi ||
      bri != r->expected_baseline_remediation_identity ||
      brsi != r->expected_baseline_remediation_summary_identity ||
      fri != r->expected_followup_remediation_identity ||
      frsi != r->expected_followup_remediation_summary_identity ||
      bpi != r->expected_baseline_promotion_identity ||
      bpsi != r->expected_baseline_promotion_summary_identity ||
      fpi != r->expected_followup_promotion_identity ||
      fpsi != r->expected_followup_promotion_summary_identity ||
      br.promotion_certificate_identity != bpi ||
      fr.promotion_certificate_identity != fpi ||
      br.stratum_count != fr.stratum_count ||
      br.stratum_count != bp.stratum_count ||
      br.stratum_count != fp.stratum_count ||
      br.diversity_plan_identity != fr.diversity_plan_identity ||
      bp.policy_identity != fp.policy_identity)
    return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 172;
  c.accepted = 1;
  c.evaluation_revision = r->evaluation_revision;
  c.stratum_count = br.stratum_count;
  c.evaluation_evidence_hash = r->evaluation_evidence_hash;
  c.evaluation_id = r->evaluation_id;
  c.evaluation_provenance_hash = r->evaluation_provenance_hash;
  c.baseline_remediation_identity = bri;
  c.baseline_evaluation_id = br.evaluation_id;
  c.followup_remediation_identity = fri;
  c.followup_evaluation_id = fr.evaluation_id;
  c.baseline_promotion_identity = bpi;
  c.baseline_promotion_evaluation_id = bp.evaluation_id;
  c.followup_promotion_identity = fpi;
  c.followup_promotion_evaluation_id = fp.evaluation_id;
  c.promotion_policy_identity = bp.policy_identity;
  c.diversity_plan_identity = br.diversity_plan_identity;
  c.sealing_identity = br.sealing_identity;
  if (br.stratum_count > r->certificate_stratum_capacity)
    c.abstention_reason = 2;
  else if (br.abstained || fr.abstained || bp.abstained || fp.abstained)
    c.abstention_reason = 1;
  else {
    uint32_t nonclosed = 0;
    for (uint32_t i = 0; i < br.stratum_count; ++i) {
      const auto &b = br.rows[i];
      const auto &f = fr.rows[i];
      const auto &bpr = bp.results[i];
      const auto &fpr = fp.results[i];
      if (b.novelty_mask != f.novelty_mask ||
          b.novelty_mask != bpr.novelty_mask ||
          b.novelty_mask != fpr.novelty_mask ||
          b.promotion_blocker_mask != bpr.blocker_mask ||
          f.promotion_blocker_mask != fpr.blocker_mask ||
          b.promotable != bpr.promotable || f.promotable != fpr.promotable)
        return INVALID;
      auto &q = c.rows[i];
      q.canonical_index = i;
      q.novelty_mask = b.novelty_mask;
      q.baseline_blocker_mask = b.promotion_blocker_mask;
      q.followup_blocker_mask = f.promotion_blocker_mask;
      q.statistical_successes =
          dim(b.statistical_success_deficit, f.statistical_success_deficit);
      q.source_domains =
          dim(b.domain_diversity_deficit, f.domain_diversity_deficit);
      q.source_sessions =
          dim(b.session_diversity_deficit, f.session_diversity_deficit);
      q.authenticated_receipts =
          dim(b.authentication_deficit, f.authentication_deficit);
      q.baseline_policy_unresolved = b.dependence_policy_unresolved;
      q.followup_policy_unresolved = f.dependence_policy_unresolved;
      q.policy_resolved =
          b.dependence_policy_unresolved && !f.dependence_policy_unresolved;
      q.policy_regressed =
          !b.dependence_policy_unresolved && f.dependence_policy_unresolved;
      const bool improved =
          q.statistical_successes.closed_count ||
          q.source_domains.closed_count || q.source_sessions.closed_count ||
          q.authenticated_receipts.closed_count || q.policy_resolved;
      const bool regressed = q.statistical_successes.regressed_count ||
                             q.source_domains.regressed_count ||
                             q.source_sessions.regressed_count ||
                             q.authenticated_receipts.regressed_count ||
                             q.policy_regressed;
      q.fully_closed = !f.any_deficit && f.promotable;
      q.partially_closed = improved && !q.fully_closed;
      q.regressed = regressed;
      q.unchanged = !improved && !regressed;
      if (q.fully_closed)
        ++c.fully_closed_stratum_count;
      if (q.partially_closed)
        ++c.partially_closed_stratum_count;
      if (q.regressed)
        ++c.regressed_stratum_count;
      if (q.unchanged)
        ++c.unchanged_stratum_count;
      if (!q.fully_closed)
        c.nonclosed_indices[nonclosed++] = i;
      ++c.evaluated_stratum_count;
    }
    c.policy_identity_unchanged = 1;
    c.diversity_plan_identity_unchanged = 1;
    c.novelty_semantics_unchanged = 1;
    c.closure_arithmetic_complete = 1;
    c.family_closed = c.fully_closed_stratum_count == c.stratum_count;
    c.valid_positive_closure = c.family_closed;
    c.valid_negative_closure = !c.family_closed;
  }
  if (c.abstention_reason) {
    c.status = 2;
    c.abstained = 1;
  } else {
    c.status = 1;
    c.complete = 1;
  }
  wm_authenticated_evidence_remediation_closure_summary local{};
  fill(c, local);
  *out = c;
  *summary = local;
  return 0;
}
