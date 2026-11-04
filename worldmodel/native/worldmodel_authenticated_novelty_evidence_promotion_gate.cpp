#include "worldmodel_authenticated_novelty_evidence_promotion_gate.h"
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_authenticated_novelty_evidence_promotion_certificate scratch;
bool zero(const void *p, size_t n) {
  auto *b = static_cast<const unsigned char *>(p);
  for (size_t i = 0; i < n; ++i)
    if (b[i])
      return false;
  return true;
}
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
uint64_t content(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool challenge_ok(
    const wm_presealed_out_of_design_generalization_challenge_certificate &c,
    const wm_presealed_out_of_design_generalization_challenge_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 166 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.complete + c.abstained != 1 ||
      !c.audit_id || !c.challenge_id || !c.endpoint_count ||
      c.endpoint_count > 16 || c.distribution_generalization_proven ||
      c.representative_challenges_proven ||
      c.environmental_sufficiency_proven ||
      c.general_robotics_competence_proven || c.safety_proven ||
      c.controller_authorized || c.runtime_active || c.hardware_approved ||
      c.execution_authorized || c.policy_authorized || c.safety_authorized ||
      c.reserved0 || c.reserved1)
    return false;
  return s.struct_size == sizeof(s) && s.abi_version == 166 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.endpoint_count == c.endpoint_count && s.audit_id == c.audit_id &&
         s.challenge_id == c.challenge_id &&
         !s.distribution_generalization_proven &&
         !s.representative_challenges_proven &&
         !s.environmental_sufficiency_proven &&
         !s.general_robotics_competence_proven && !s.safety_proven &&
         !s.execution_authorized;
}
bool stat_ok(
    const wm_presealed_novelty_stratified_replication_audit_certificate &c,
    const wm_presealed_novelty_stratified_replication_audit_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 167 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.complete + c.abstained != 1 ||
      !c.audit_id || !c.challenge_certificate_identity || !c.challenge_id ||
      !c.stratum_count || c.stratum_count > 7 || c.bernoulli_sampling_proven ||
      c.independence_proven || c.identically_distributed_proven ||
      c.novelty_population_representativeness_proven ||
      c.arbitrary_environment_generalization_proven ||
      c.general_robotics_competence_proven || c.safety_proven ||
      c.controller_authorized || c.runtime_active || c.hardware_approved ||
      c.execution_authorized || c.policy_authorized || c.safety_authorized ||
      c.reserved0 || c.reserved1)
    return false;
  return s.struct_size == sizeof(s) && s.abi_version == 167 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.stratum_count == c.stratum_count && s.audit_id == c.audit_id &&
         s.challenge_id == c.challenge_id && !s.bernoulli_sampling_proven &&
         !s.independence_proven && !s.identically_distributed_proven &&
         !s.novelty_population_representativeness_proven &&
         !s.arbitrary_environment_generalization_proven &&
         !s.general_robotics_competence_proven && !s.safety_proven &&
         !s.execution_authorized;
}
bool diversity_ok(
    const wm_presealed_novelty_source_lineage_audit_certificate &c,
    const wm_presealed_novelty_source_lineage_audit_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 168 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.complete + c.abstained != 1 ||
      !c.audit_id || !c.challenge_certificate_identity || !c.challenge_id ||
      !c.replication_certificate_identity || !c.stratum_count ||
      c.stratum_count > 7 || c.source_identity_authenticity_proven ||
      c.stochastic_independence_proven || c.identically_distributed_proven ||
      c.source_representativeness_proven ||
      c.arbitrary_environment_generalization_proven ||
      c.general_robotics_competence_proven || c.safety_proven ||
      c.controller_authorized || c.runtime_active || c.hardware_approved ||
      c.execution_authorized || c.policy_authorized || c.safety_authorized ||
      c.reserved0 || c.reserved1)
    return false;
  return s.struct_size == sizeof(s) && s.abi_version == 168 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.stratum_count == c.stratum_count && s.audit_id == c.audit_id &&
         s.challenge_id == c.challenge_id &&
         !s.source_identity_authenticity_proven &&
         !s.stochastic_independence_proven &&
         !s.identically_distributed_proven &&
         !s.source_representativeness_proven &&
         !s.arbitrary_environment_generalization_proven &&
         !s.general_robotics_competence_proven && !s.safety_proven &&
         !s.execution_authorized;
}
bool auth_ok(const wm_presealed_source_attestation_receipt_audit_certificate &c,
             const wm_presealed_source_attestation_receipt_audit_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 169 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.complete + c.abstained != 1 ||
      !c.audit_id || !c.lineage_certificate_identity || !c.lineage_audit_id ||
      !c.endpoint_count || c.endpoint_count > 16 || !c.stratum_count ||
      c.stratum_count > 7 || c.objective_physical_truth_proven ||
      c.stochastic_independence_proven || c.source_representativeness_proven ||
      c.arbitrary_environment_generalization_proven ||
      c.general_robotics_competence_proven || c.safety_proven ||
      c.controller_authorized || c.runtime_active || c.hardware_approved ||
      c.execution_authorized || c.policy_authorized || c.safety_authorized ||
      c.reserved0 || c.reserved1)
    return false;
  return s.struct_size == sizeof(s) && s.abi_version == 169 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.endpoint_count == c.endpoint_count &&
         s.stratum_count == c.stratum_count && s.audit_id == c.audit_id &&
         s.lineage_audit_id == c.lineage_audit_id &&
         !s.objective_physical_truth_proven &&
         !s.stochastic_independence_proven &&
         !s.source_representativeness_proven &&
         !s.arbitrary_environment_generalization_proven &&
         !s.general_robotics_competence_proven && !s.safety_proven &&
         !s.execution_authorized;
}
bool policy_ok(const wm_presealed_novelty_evidence_promotion_policy &p) {
  if (p.struct_size != sizeof(p) || p.abi_version != 170 ||
      p.proposal_only != 1 || !p.policy_revision || !p.stratum_count ||
      p.stratum_count > 7 || p.reserved0 || p.reserved1 || p.reserved2 ||
      !p.policy_evidence_hash || !p.policy_id || !p.policy_provenance_hash ||
      !p.sealing_identity)
    return false;
  for (uint32_t i = 0; i < 7; ++i) {
    const auto &x = p.strata[i];
    if (i >= p.stratum_count) {
      if (!zero(&x, sizeof(x)))
        return false;
      continue;
    }
    if (x.canonical_index != i || !x.novelty_mask || x.novelty_mask > 7 ||
        x.required_layer_mask != 7 || x.reserved0 ||
        (i && x.novelty_mask <= p.strata[i - 1].novelty_mask))
      return false;
  }
  return true;
}
void fill(const wm_authenticated_novelty_evidence_promotion_certificate &c,
          wm_authenticated_novelty_evidence_promotion_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 170;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.stratum_count = c.stratum_count;
  s.evaluated_stratum_count = c.evaluated_stratum_count;
  s.promoted_stratum_count = c.promoted_stratum_count;
  s.blocked_stratum_count = c.blocked_stratum_count;
  s.every_required_layer_enforced = c.every_required_layer_enforced;
  s.cross_layer_identity_consistent = c.cross_layer_identity_consistent;
  s.endpoint_accounting_consistent = c.endpoint_accounting_consistent;
  s.family_promotable = c.family_promotable;
  s.valid_positive_promotion = c.valid_positive_promotion;
  s.valid_negative_promotion = c.valid_negative_promotion;
  s.arbitrary_environment_generalization_proven =
      c.arbitrary_environment_generalization_proven;
  s.general_robotics_competence_proven = c.general_robotics_competence_proven;
  s.objective_physical_truth_proven = c.objective_physical_truth_proven;
  s.safety_proven = c.safety_proven;
  s.execution_authorized = c.execution_authorized;
  s.evaluation_id = c.evaluation_id;
  s.challenge_id = c.challenge_id;
  s.statistical_audit_id = c.statistical_audit_id;
  s.diversity_audit_id = c.diversity_audit_id;
  s.authentication_audit_id = c.authentication_audit_id;
  s.policy_id = c.policy_id;
}
} // namespace
extern "C" uint32_t wm_evaluate_authenticated_novelty_evidence_promotion(
    const wm_authenticated_novelty_evidence_promotion_request *r,
    wm_authenticated_novelty_evidence_promotion_certificate *out,
    wm_authenticated_novelty_evidence_promotion_summary *summary) {
  if (!r || !out || !summary || !r->challenge_certificate ||
      !r->challenge_summary || !r->statistical_certificate ||
      !r->statistical_summary || !r->diversity_certificate ||
      !r->diversity_summary || !r->authentication_certificate ||
      !r->authentication_summary || !r->policy)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 170 ||
      r->proposal_only != 1 || !r->evaluation_revision ||
      !r->certificate_stratum_capacity || r->certificate_stratum_capacity > 7 ||
      r->reserved0 || r->reserved1 || r->reserved2 ||
      !r->evaluation_evidence_hash || !r->evaluation_id ||
      !r->evaluation_provenance_hash ||
      !r->expected_challenge_certificate_identity ||
      !r->expected_challenge_summary_identity ||
      !r->expected_statistical_certificate_identity ||
      !r->expected_statistical_summary_identity ||
      !r->expected_diversity_certificate_identity ||
      !r->expected_diversity_summary_identity ||
      !r->expected_authentication_certificate_identity ||
      !r->expected_authentication_summary_identity ||
      !r->expected_policy_identity)
    return INVALID;
  const void *in[] = {r,
                      r->challenge_certificate,
                      r->challenge_summary,
                      r->statistical_certificate,
                      r->statistical_summary,
                      r->diversity_certificate,
                      r->diversity_summary,
                      r->authentication_certificate,
                      r->authentication_summary,
                      r->policy};
  const size_t sz[] = {sizeof(*r),
                       sizeof(*r->challenge_certificate),
                       sizeof(*r->challenge_summary),
                       sizeof(*r->statistical_certificate),
                       sizeof(*r->statistical_summary),
                       sizeof(*r->diversity_certificate),
                       sizeof(*r->diversity_summary),
                       sizeof(*r->authentication_certificate),
                       sizeof(*r->authentication_summary),
                       sizeof(*r->policy)};
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (uint32_t i = 0; i < 10; ++i)
    if (overlap(out, sizeof(*out), in[i], sz[i]) ||
        overlap(summary, sizeof(*summary), in[i], sz[i]))
      return ALIAS;
  const auto &ch = *r->challenge_certificate;
  const auto &chs = *r->challenge_summary;
  const auto &st = *r->statistical_certificate;
  const auto &sts = *r->statistical_summary;
  const auto &dv = *r->diversity_certificate;
  const auto &dvs = *r->diversity_summary;
  const auto &au = *r->authentication_certificate;
  const auto &aus = *r->authentication_summary;
  const auto &p = *r->policy;
  if (!challenge_ok(ch, chs) || !stat_ok(st, sts) || !diversity_ok(dv, dvs) ||
      !auth_ok(au, aus) || !policy_ok(p))
    return INVALID;
  const uint64_t chi = content(&ch, sizeof(ch)),
                 chsi = content(&chs, sizeof(chs)),
                 sti = content(&st, sizeof(st)),
                 stsi = content(&sts, sizeof(sts)),
                 dvi = content(&dv, sizeof(dv)),
                 dvsi = content(&dvs, sizeof(dvs)),
                 aui = content(&au, sizeof(au)),
                 ausi = content(&aus, sizeof(aus)), pi = content(&p, sizeof(p));
  if (!chi || !chsi || !sti || !stsi || !dvi || !dvsi || !aui || !ausi || !pi ||
      chi != r->expected_challenge_certificate_identity ||
      chsi != r->expected_challenge_summary_identity ||
      sti != r->expected_statistical_certificate_identity ||
      stsi != r->expected_statistical_summary_identity ||
      dvi != r->expected_diversity_certificate_identity ||
      dvsi != r->expected_diversity_summary_identity ||
      aui != r->expected_authentication_certificate_identity ||
      ausi != r->expected_authentication_summary_identity ||
      pi != r->expected_policy_identity ||
      st.challenge_certificate_identity != chi ||
      dv.challenge_certificate_identity != chi ||
      dv.replication_certificate_identity != sti ||
      au.lineage_certificate_identity != dvi ||
      st.challenge_id != ch.challenge_id ||
      dv.challenge_id != ch.challenge_id ||
      st.stratum_count != p.stratum_count ||
      dv.stratum_count != p.stratum_count ||
      au.stratum_count != p.stratum_count)
    return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 170;
  c.accepted = 1;
  c.evaluation_revision = r->evaluation_revision;
  c.stratum_count = p.stratum_count;
  c.evaluation_evidence_hash = r->evaluation_evidence_hash;
  c.evaluation_id = r->evaluation_id;
  c.evaluation_provenance_hash = r->evaluation_provenance_hash;
  c.challenge_certificate_identity = chi;
  c.challenge_id = ch.challenge_id;
  c.statistical_certificate_identity = sti;
  c.statistical_audit_id = st.audit_id;
  c.diversity_certificate_identity = dvi;
  c.diversity_audit_id = dv.audit_id;
  c.authentication_certificate_identity = aui;
  c.authentication_audit_id = au.audit_id;
  c.policy_identity = pi;
  c.policy_id = p.policy_id;
  c.sealing_identity = p.sealing_identity;
  if (p.stratum_count > r->certificate_stratum_capacity)
    c.abstention_reason = 2;
  else if (ch.abstained || st.abstained || dv.abstained || au.abstained)
    c.abstention_reason = 1;
  else {
    uint32_t sttotal = 0, dvtotal = 0, autotal = 0;
    for (uint32_t i = 0; i < p.stratum_count; ++i) {
      const auto &pr = p.strata[i];
      const auto &sr = st.results[i];
      const auto &dr = dv.results[i];
      const auto &ar = au.stratum_results[i];
      if (pr.novelty_mask != sr.novelty_mask ||
          pr.novelty_mask != dr.novelty_mask ||
          pr.novelty_mask != ar.novelty_mask ||
          sr.observed_count != dr.endpoint_count ||
          sr.observed_count != ar.endpoint_count)
        return INVALID;
      auto &q = c.results[i];
      q.canonical_index = i;
      q.novelty_mask = pr.novelty_mask;
      q.required_layer_mask = pr.required_layer_mask;
      q.statistical_boundary_attained = sr.attained;
      q.source_diversity_attained = dr.diversity_attained;
      q.every_endpoint_authenticated = ar.all_authenticated;
      q.endpoint_count = ar.endpoint_count;
      q.authenticated_endpoint_count = ar.authenticated_count;
      if (!q.statistical_boundary_attained)
        q.blocker_mask |= 1;
      if (!q.source_diversity_attained)
        q.blocker_mask |= 2;
      if (!q.every_endpoint_authenticated)
        q.blocker_mask |= 4;
      q.promotable = q.blocker_mask == 0;
      ++c.evaluated_stratum_count;
      if (q.promotable)
        ++c.promoted_stratum_count;
      else
        c.failure_indices[c.blocked_stratum_count++] = i;
      sttotal += sr.observed_count;
      dvtotal += dr.endpoint_count;
      autotal += ar.endpoint_count;
    }
    if (sttotal != ch.endpoint_count || dvtotal != ch.endpoint_count ||
        autotal != ch.endpoint_count || au.endpoint_count != ch.endpoint_count)
      return INVALID;
    c.every_required_layer_enforced = 1;
    c.cross_layer_identity_consistent = 1;
    c.endpoint_accounting_consistent = 1;
    c.family_promotable = c.blocked_stratum_count == 0;
    c.valid_positive_promotion = c.family_promotable;
    c.valid_negative_promotion = !c.family_promotable;
  }
  if (c.abstention_reason) {
    c.status = 2;
    c.abstained = 1;
  } else {
    c.status = 1;
    c.complete = 1;
  }
  wm_authenticated_novelty_evidence_promotion_summary local{};
  fill(c, local);
  *out = c;
  *summary = local;
  return 0;
}
