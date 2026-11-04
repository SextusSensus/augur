#include "worldmodel_authenticated_novelty_evidence_remediation_manifest.h"
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_authenticated_novelty_evidence_remediation_certificate scratch;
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
uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool plan_ok(const wm_presealed_novelty_source_diversity_plan &p) {
  if (p.struct_size != sizeof(p) || p.abi_version != 168 ||
      p.proposal_only != 1 || !p.plan_revision || p.role != 1 ||
      !p.stratum_count || p.stratum_count > 7 || p.reserved0 || p.reserved1 ||
      !p.plan_evidence_hash || !p.plan_id || !p.plan_provenance_hash ||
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
        !x.minimum_distinct_domains || !x.minimum_distinct_sessions ||
        x.allow_repeated_seeds > 1 || x.allow_repeated_parents > 1 ||
        x.allow_repeated_embodiment_instances > 1 || x.reserved0 ||
        (i && x.novelty_mask <= p.strata[i - 1].novelty_mask))
      return false;
  }
  return true;
}
bool stat_ok(
    const wm_presealed_novelty_stratified_replication_audit_certificate &c,
    const wm_presealed_novelty_stratified_replication_audit_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 167 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.complete + c.abstained == 1 && c.stratum_count &&
         c.stratum_count <= 7 && !c.bernoulli_sampling_proven &&
         !c.independence_proven && !c.identically_distributed_proven &&
         !c.novelty_population_representativeness_proven &&
         !c.arbitrary_environment_generalization_proven &&
         !c.general_robotics_competence_proven && !c.safety_proven &&
         !c.controller_authorized && !c.runtime_active &&
         !c.hardware_approved && !c.execution_authorized &&
         !c.policy_authorized && !c.safety_authorized && !c.reserved0 &&
         !c.reserved1 && s.struct_size == sizeof(s) && s.abi_version == 167 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.stratum_count == c.stratum_count && s.audit_id == c.audit_id;
}
bool diversity_ok(
    const wm_presealed_novelty_source_lineage_audit_certificate &c,
    const wm_presealed_novelty_source_lineage_audit_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 168 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.complete + c.abstained == 1 && c.stratum_count &&
         c.stratum_count <= 7 && !c.source_identity_authenticity_proven &&
         !c.stochastic_independence_proven &&
         !c.identically_distributed_proven &&
         !c.source_representativeness_proven &&
         !c.arbitrary_environment_generalization_proven &&
         !c.general_robotics_competence_proven && !c.safety_proven &&
         !c.controller_authorized && !c.runtime_active &&
         !c.hardware_approved && !c.execution_authorized &&
         !c.policy_authorized && !c.safety_authorized && !c.reserved0 &&
         !c.reserved1 && s.struct_size == sizeof(s) && s.abi_version == 168 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.stratum_count == c.stratum_count && s.audit_id == c.audit_id;
}
bool auth_ok(const wm_presealed_source_attestation_receipt_audit_certificate &c,
             const wm_presealed_source_attestation_receipt_audit_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 169 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.complete + c.abstained == 1 && c.stratum_count &&
         c.stratum_count <= 7 && !c.objective_physical_truth_proven &&
         !c.stochastic_independence_proven &&
         !c.source_representativeness_proven &&
         !c.arbitrary_environment_generalization_proven &&
         !c.general_robotics_competence_proven && !c.safety_proven &&
         !c.controller_authorized && !c.runtime_active &&
         !c.hardware_approved && !c.execution_authorized &&
         !c.policy_authorized && !c.safety_authorized && !c.reserved0 &&
         !c.reserved1 && s.struct_size == sizeof(s) && s.abi_version == 169 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.stratum_count == c.stratum_count && s.audit_id == c.audit_id;
}
bool promotion_ok(
    const wm_authenticated_novelty_evidence_promotion_certificate &c,
    const wm_authenticated_novelty_evidence_promotion_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 170 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.complete + c.abstained == 1 && c.stratum_count &&
         c.stratum_count <= 7 &&
         !c.arbitrary_environment_generalization_proven &&
         !c.general_robotics_competence_proven &&
         !c.objective_physical_truth_proven && !c.safety_proven &&
         !c.controller_authorized && !c.runtime_active &&
         !c.hardware_approved && !c.execution_authorized &&
         !c.policy_authorized && !c.safety_authorized && !c.reserved0 &&
         !c.reserved1 && s.struct_size == sizeof(s) && s.abi_version == 170 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.stratum_count == c.stratum_count &&
         s.evaluation_id == c.evaluation_id;
}
void fill(const wm_authenticated_novelty_evidence_remediation_certificate &c,
          wm_authenticated_novelty_evidence_remediation_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 171;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.stratum_count = c.stratum_count;
  s.evaluated_stratum_count = c.evaluated_stratum_count;
  s.zero_deficit_stratum_count = c.zero_deficit_stratum_count;
  s.deficit_stratum_count = c.deficit_stratum_count;
  s.every_blocker_explained = c.every_blocker_explained;
  s.cross_layer_identity_consistent = c.cross_layer_identity_consistent;
  s.endpoint_accounting_consistent = c.endpoint_accounting_consistent;
  s.remediation_manifest_complete = c.remediation_manifest_complete;
  s.data_acquisition_authorized = c.data_acquisition_authorized;
  s.training_authorized = c.training_authorized;
  s.training_success_proven = c.training_success_proven;
  s.arbitrary_environment_generalization_proven =
      c.arbitrary_environment_generalization_proven;
  s.general_robotics_competence_proven = c.general_robotics_competence_proven;
  s.safety_proven = c.safety_proven;
  s.execution_authorized = c.execution_authorized;
  s.evaluation_id = c.evaluation_id;
  s.statistical_audit_id = c.statistical_audit_id;
  s.diversity_audit_id = c.diversity_audit_id;
  s.authentication_audit_id = c.authentication_audit_id;
  s.promotion_evaluation_id = c.promotion_evaluation_id;
  s.diversity_plan_id = c.diversity_plan_id;
  s.remediation_manifest_identity = c.remediation_manifest_identity;
}
} // namespace
extern "C" uint32_t wm_derive_authenticated_novelty_evidence_remediation(
    const wm_authenticated_novelty_evidence_remediation_request *r,
    wm_authenticated_novelty_evidence_remediation_certificate *out,
    wm_authenticated_novelty_evidence_remediation_summary *summary) {
  if (!r || !out || !summary || !r->statistical_certificate ||
      !r->statistical_summary || !r->diversity_certificate ||
      !r->diversity_summary || !r->authentication_certificate ||
      !r->authentication_summary || !r->promotion_certificate ||
      !r->promotion_summary || !r->diversity_plan)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 171 ||
      r->proposal_only != 1 || !r->evaluation_revision ||
      !r->certificate_stratum_capacity || r->certificate_stratum_capacity > 7 ||
      r->reserved0 || r->reserved1 || r->reserved2 ||
      !r->evaluation_evidence_hash || !r->evaluation_id ||
      !r->evaluation_provenance_hash ||
      !r->expected_statistical_certificate_identity ||
      !r->expected_statistical_summary_identity ||
      !r->expected_diversity_certificate_identity ||
      !r->expected_diversity_summary_identity ||
      !r->expected_authentication_certificate_identity ||
      !r->expected_authentication_summary_identity ||
      !r->expected_promotion_certificate_identity ||
      !r->expected_promotion_summary_identity ||
      !r->expected_diversity_plan_identity)
    return INVALID;
  const void *in[] = {r,
                      r->statistical_certificate,
                      r->statistical_summary,
                      r->diversity_certificate,
                      r->diversity_summary,
                      r->authentication_certificate,
                      r->authentication_summary,
                      r->promotion_certificate,
                      r->promotion_summary,
                      r->diversity_plan};
  const size_t sz[] = {sizeof(*r),
                       sizeof(*r->statistical_certificate),
                       sizeof(*r->statistical_summary),
                       sizeof(*r->diversity_certificate),
                       sizeof(*r->diversity_summary),
                       sizeof(*r->authentication_certificate),
                       sizeof(*r->authentication_summary),
                       sizeof(*r->promotion_certificate),
                       sizeof(*r->promotion_summary),
                       sizeof(*r->diversity_plan)};
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (uint32_t i = 0; i < 10; ++i)
    if (overlap(out, sizeof(*out), in[i], sz[i]) ||
        overlap(summary, sizeof(*summary), in[i], sz[i]))
      return ALIAS;
  const auto &st = *r->statistical_certificate;
  const auto &sts = *r->statistical_summary;
  const auto &dv = *r->diversity_certificate;
  const auto &dvs = *r->diversity_summary;
  const auto &au = *r->authentication_certificate;
  const auto &aus = *r->authentication_summary;
  const auto &pr = *r->promotion_certificate;
  const auto &prs = *r->promotion_summary;
  const auto &dp = *r->diversity_plan;
  if (!stat_ok(st, sts) || !diversity_ok(dv, dvs) || !auth_ok(au, aus) ||
      !promotion_ok(pr, prs) || !plan_ok(dp))
    return INVALID;
  const uint64_t sti = cid(&st, sizeof(st)), stsi = cid(&sts, sizeof(sts)),
                 dvi = cid(&dv, sizeof(dv)), dvsi = cid(&dvs, sizeof(dvs)),
                 aui = cid(&au, sizeof(au)), ausi = cid(&aus, sizeof(aus)),
                 pri = cid(&pr, sizeof(pr)), prsi = cid(&prs, sizeof(prs)),
                 dpi = cid(&dp, sizeof(dp));
  if (!sti || !stsi || !dvi || !dvsi || !aui || !ausi || !pri || !prsi ||
      !dpi || sti != r->expected_statistical_certificate_identity ||
      stsi != r->expected_statistical_summary_identity ||
      dvi != r->expected_diversity_certificate_identity ||
      dvsi != r->expected_diversity_summary_identity ||
      aui != r->expected_authentication_certificate_identity ||
      ausi != r->expected_authentication_summary_identity ||
      pri != r->expected_promotion_certificate_identity ||
      prsi != r->expected_promotion_summary_identity ||
      dpi != r->expected_diversity_plan_identity ||
      dv.replication_certificate_identity != sti ||
      au.lineage_certificate_identity != dvi ||
      pr.statistical_certificate_identity != sti ||
      pr.diversity_certificate_identity != dvi ||
      pr.authentication_certificate_identity != aui ||
      dv.plan_identity != dpi || st.stratum_count != dv.stratum_count ||
      st.stratum_count != au.stratum_count ||
      st.stratum_count != pr.stratum_count ||
      st.stratum_count != dp.stratum_count)
    return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 171;
  c.accepted = 1;
  c.evaluation_revision = r->evaluation_revision;
  c.stratum_count = pr.stratum_count;
  c.evaluation_evidence_hash = r->evaluation_evidence_hash;
  c.evaluation_id = r->evaluation_id;
  c.evaluation_provenance_hash = r->evaluation_provenance_hash;
  c.statistical_certificate_identity = sti;
  c.statistical_audit_id = st.audit_id;
  c.diversity_certificate_identity = dvi;
  c.diversity_audit_id = dv.audit_id;
  c.authentication_certificate_identity = aui;
  c.authentication_audit_id = au.audit_id;
  c.promotion_certificate_identity = pri;
  c.promotion_evaluation_id = pr.evaluation_id;
  c.diversity_plan_identity = dpi;
  c.diversity_plan_id = dp.plan_id;
  c.sealing_identity = dp.sealing_identity;
  if (pr.stratum_count > r->certificate_stratum_capacity)
    c.abstention_reason = 2;
  else if (st.abstained || dv.abstained || au.abstained || pr.abstained)
    c.abstention_reason = 1;
  else {
    uint32_t sttotal = 0, dvtotal = 0, autotal = 0;
    for (uint32_t i = 0; i < pr.stratum_count; ++i) {
      const auto &sr = st.results[i];
      const auto &dr = dv.results[i];
      const auto &ar = au.stratum_results[i];
      const auto &rr = pr.results[i];
      const auto &pl = dp.strata[i];
      if (sr.novelty_mask != rr.novelty_mask ||
          dr.novelty_mask != rr.novelty_mask ||
          ar.novelty_mask != rr.novelty_mask ||
          pl.novelty_mask != rr.novelty_mask ||
          sr.observed_count != dr.endpoint_count ||
          sr.observed_count != ar.endpoint_count ||
          sr.observed_count != rr.endpoint_count)
        return INVALID;
      auto &q = c.rows[i];
      q.canonical_index = i;
      q.novelty_mask = rr.novelty_mask;
      q.promotion_blocker_mask = rr.blocker_mask;
      q.promotable = rr.promotable;
      q.observed_success_count = sr.positive_count;
      q.minimum_success_boundary = sr.minimum_positive_boundary;
      q.statistical_success_deficit =
          sr.positive_count >= sr.minimum_positive_boundary
              ? 0
              : sr.minimum_positive_boundary - sr.positive_count;
      q.observed_distinct_domain_count = dr.distinct_domain_count;
      q.required_distinct_domain_count = pl.minimum_distinct_domains;
      q.domain_diversity_deficit =
          dr.distinct_domain_count >= pl.minimum_distinct_domains
              ? 0
              : pl.minimum_distinct_domains - dr.distinct_domain_count;
      q.observed_distinct_session_count = dr.distinct_session_count;
      q.required_distinct_session_count = pl.minimum_distinct_sessions;
      q.session_diversity_deficit =
          dr.distinct_session_count >= pl.minimum_distinct_sessions
              ? 0
              : pl.minimum_distinct_sessions - dr.distinct_session_count;
      q.dependence_policy_unresolved = !dr.dependence_policy_met;
      q.endpoint_count = ar.endpoint_count;
      q.authenticated_endpoint_count = ar.authenticated_count;
      q.authentication_deficit = ar.endpoint_count - ar.authenticated_count;
      q.any_deficit =
          q.statistical_success_deficit || q.domain_diversity_deficit ||
          q.session_diversity_deficit || q.dependence_policy_unresolved ||
          q.authentication_deficit;
      const bool statblock = q.statistical_success_deficit != 0,
                 divblock = q.domain_diversity_deficit ||
                            q.session_diversity_deficit ||
                            q.dependence_policy_unresolved,
                 authblock = q.authentication_deficit != 0;
      const uint32_t derived =
          (statblock ? 1u : 0u) | (divblock ? 2u : 0u) | (authblock ? 4u : 0u);
      if (derived != q.promotion_blocker_mask ||
          (q.promotable != 0) != (q.any_deficit == 0))
        return INVALID;
      ++c.evaluated_stratum_count;
      if (q.any_deficit)
        c.deficit_indices[c.deficit_stratum_count++] = i;
      else
        ++c.zero_deficit_stratum_count;
      sttotal += sr.observed_count;
      dvtotal += dr.endpoint_count;
      autotal += ar.endpoint_count;
    }
    if (sttotal != dvtotal || sttotal != autotal ||
        autotal != au.endpoint_count)
      return INVALID;
    c.every_blocker_explained = 1;
    c.cross_layer_identity_consistent = 1;
    c.endpoint_accounting_consistent = 1;
    c.remediation_manifest_complete = 1;
    c.remediation_manifest_identity = cid(c.rows, sizeof(c.rows));
    if (!c.remediation_manifest_identity)
      return INVALID;
  }
  if (c.abstention_reason) {
    c.status = 2;
    c.abstained = 1;
  } else {
    c.status = 1;
    c.complete = 1;
  }
  wm_authenticated_novelty_evidence_remediation_summary local{};
  fill(c, local);
  *out = c;
  *summary = local;
  return 0;
}
