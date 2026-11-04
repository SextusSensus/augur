#include "worldmodel_cross_cycle_dependence_cluster_audit.h"
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7, N = WM_MAX_NOVELTY_STRATA,
                   U = WM_MAX_CROSS_CYCLE_EVIDENCE_UNITS,
                   A = WM_DEPENDENCE_CLUSTER_AXIS_COUNT;
thread_local wm_cross_cycle_dependence_cluster_certificate scratch;
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
uint64_t axis_id(const wm_presealed_dependence_cluster_row &r, uint32_t a) {
  const uint64_t ids[] = {r.collection_batch_id,     r.operator_controller_id,
                          r.environment_instance_id, r.platform_instance_id,
                          r.parent_dataset_id,       r.generator_process_id,
                          r.temporal_campaign_id};
  return ids[a];
}
bool nonreuse_ok(const wm_cross_cycle_evidence_nonreuse_certificate &c,
                 const wm_cross_cycle_evidence_nonreuse_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 174 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.complete + c.abstained == 1 && c.stratum_count &&
         c.stratum_count <= N && c.unit_count && c.unit_count <= U &&
         c.audit_id && c.acquisition_manifest_identity &&
         c.nonreuse_policy_identity && !c.statistical_independence_proven &&
         !c.unbiased_sampling_proven && !c.training_causality_proven &&
         !c.future_persistence_proven &&
         !c.arbitrary_environment_generalization_proven &&
         !c.general_robotics_competence_proven && !c.safety_proven &&
         !c.execution_authorized && !c.reserved0 && !c.reserved1 &&
         s.struct_size == sizeof(s) && s.abi_version == 174 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.unit_count == c.unit_count && s.stratum_count == c.stratum_count &&
         s.audit_id == c.audit_id && !s.statistical_independence_proven &&
         !s.unbiased_sampling_proven && !s.training_causality_proven &&
         !s.future_persistence_proven &&
         !s.arbitrary_environment_generalization_proven &&
         !s.general_robotics_competence_proven && !s.safety_proven &&
         !s.execution_authorized;
}
void fill(const wm_cross_cycle_dependence_cluster_certificate &c,
          wm_cross_cycle_dependence_cluster_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 176;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.unit_count = c.unit_count;
  s.evaluated_unit_count = c.evaluated_unit_count;
  s.cycle_count = c.cycle_count;
  s.stratum_count = c.stratum_count;
  s.evaluated_stratum_count = c.evaluated_stratum_count;
  s.sufficient_stratum_count = c.sufficient_stratum_count;
  s.insufficient_stratum_count = c.insufficient_stratum_count;
  s.simultaneously_insufficient_stratum_count =
      c.simultaneously_insufficient_stratum_count;
  s.canonical_cluster_order = c.canonical_cluster_order;
  s.one_to_one_unit_binding = c.one_to_one_unit_binding;
  s.exact_cluster_arithmetic = c.exact_cluster_arithmetic;
  s.family_cluster_sufficient = c.family_cluster_sufficient;
  s.valid_positive_cluster_audit = c.valid_positive_cluster_audit;
  s.valid_negative_cluster_audit = c.valid_negative_cluster_audit;
  s.audit_id = c.audit_id;
  s.nonreuse_audit_id = c.nonreuse_audit_id;
  s.acquisition_manifest_id = c.acquisition_manifest_id;
  s.nonreuse_policy_id = c.nonreuse_policy_id;
  s.cluster_manifest_id = c.cluster_manifest_id;
  s.cluster_policy_id = c.cluster_policy_id;
}
} // namespace
extern "C" uint32_t wm_audit_cross_cycle_dependence_clusters(
    const wm_cross_cycle_dependence_cluster_request *r,
    wm_cross_cycle_dependence_cluster_certificate *out,
    wm_cross_cycle_dependence_cluster_summary *summary) {
  if (!r || !out || !summary || !r->nonreuse_certificate ||
      !r->nonreuse_summary || !r->acquisition_manifest || !r->nonreuse_policy ||
      !r->cluster_manifest || !r->cluster_policy)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 176 ||
      r->proposal_only != 1 || !r->audit_revision ||
      !r->certificate_unit_capacity || r->certificate_unit_capacity > U ||
      !r->certificate_stratum_capacity || r->certificate_stratum_capacity > N ||
      !r->expected_unit_count || r->expected_unit_count > U || r->reserved0 ||
      !r->audit_evidence_hash || !r->audit_id || !r->audit_provenance_hash ||
      !r->expected_nonreuse_certificate_identity ||
      !r->expected_nonreuse_summary_identity ||
      !r->expected_acquisition_manifest_identity ||
      !r->expected_nonreuse_policy_identity ||
      !r->expected_nonreuse_policy_semantics_identity ||
      !r->expected_cluster_manifest_identity ||
      !r->expected_cluster_policy_identity ||
      !r->expected_cluster_policy_semantics_identity)
    return INVALID;
  const void *inputs[] = {r,
                          r->nonreuse_certificate,
                          r->nonreuse_summary,
                          r->acquisition_manifest,
                          r->nonreuse_policy,
                          r->cluster_manifest,
                          r->cluster_policy};
  const size_t sizes[] = {sizeof(*r),
                          sizeof(*r->nonreuse_certificate),
                          sizeof(*r->nonreuse_summary),
                          sizeof(*r->acquisition_manifest),
                          sizeof(*r->nonreuse_policy),
                          sizeof(*r->cluster_manifest),
                          sizeof(*r->cluster_policy)};
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (uint32_t i = 0; i < 7; ++i)
    if (overlap(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlap(summary, sizeof(*summary), inputs[i], sizes[i]))
      return ALIAS;
  const auto &nc = *r->nonreuse_certificate;
  const auto &ns = *r->nonreuse_summary;
  const auto &am = *r->acquisition_manifest;
  const auto &np = *r->nonreuse_policy;
  const auto &cm = *r->cluster_manifest;
  const auto &cp = *r->cluster_policy;
  if (!nonreuse_ok(nc, ns) ||
      cid(&nc, sizeof(nc)) != r->expected_nonreuse_certificate_identity ||
      cid(&ns, sizeof(ns)) != r->expected_nonreuse_summary_identity)
    return INVALID;
  if (am.struct_size != sizeof(am) || am.abi_version != 174 ||
      am.proposal_only != 1 || am.unit_count != r->expected_unit_count ||
      am.unit_count != nc.unit_count || am.cycle_count != nc.cycle_count ||
      am.stratum_count != nc.stratum_count || am.reserved0 ||
      cid(&am, sizeof(am)) != r->expected_acquisition_manifest_identity ||
      nc.acquisition_manifest_identity !=
          r->expected_acquisition_manifest_identity)
    return INVALID;
  if (np.struct_size != sizeof(np) || np.abi_version != 174 ||
      np.proposal_only != 1 || np.stratum_count != nc.stratum_count ||
      np.reserved0 || np.reserved1 || np.reserved2 ||
      cid(&np, sizeof(np)) != r->expected_nonreuse_policy_identity ||
      cid(np.strata, sizeof(np.strata)) !=
          r->expected_nonreuse_policy_semantics_identity ||
      nc.nonreuse_policy_identity != r->expected_nonreuse_policy_identity)
    return INVALID;
  if (cm.struct_size != sizeof(cm) || cm.abi_version != 176 ||
      cm.proposal_only != 1 || !cm.manifest_revision ||
      cm.unit_count != am.unit_count || cm.cycle_count != am.cycle_count ||
      cm.stratum_count != am.stratum_count || cm.reserved0 ||
      !cm.manifest_evidence_hash || !cm.manifest_id ||
      !cm.manifest_provenance_hash || !cm.sealing_identity ||
      cid(&cm, sizeof(cm)) != r->expected_cluster_manifest_identity)
    return INVALID;
  if (cp.struct_size != sizeof(cp) || cp.abi_version != 176 ||
      cp.proposal_only != 1 || !cp.policy_revision ||
      cp.stratum_count != am.stratum_count || cp.reserved0 || cp.reserved1 ||
      cp.reserved2 || !cp.policy_evidence_hash || !cp.policy_id ||
      !cp.policy_provenance_hash || !cp.sealing_identity ||
      cid(&cp, sizeof(cp)) != r->expected_cluster_policy_identity ||
      cid(cp.strata, sizeof(cp.strata)) !=
          r->expected_cluster_policy_semantics_identity)
    return INVALID;
  bool unavailable = false;
  for (uint32_t k = 0; k < cm.unit_count; ++k) {
    const auto &x = cm.rows[k];
    const auto &u = am.units[k];
    if (x.canonical_index != k || x.cycle_index != u.cycle_index ||
        x.stratum_index != u.stratum_index ||
        x.novelty_mask != u.novelty_mask || x.lineage_available > 1 ||
        x.reserved0 || x.reserved1 || x.reserved2 ||
        x.unit_identity != u.unit_identity || !x.collection_batch_id ||
        !x.operator_controller_id || !x.environment_instance_id ||
        !x.platform_instance_id || !x.parent_dataset_id ||
        !x.generator_process_id || !x.temporal_campaign_id)
      return INVALID;
    unavailable = unavailable || !x.lineage_available;
  }
  for (uint32_t s = 0; s < cp.stratum_count; ++s) {
    const auto &p = cp.strata[s];
    if (p.canonical_index != s ||
        p.novelty_mask != nc.results[s].novelty_mask || p.reserved0 ||
        p.reserved1)
      return INVALID;
    for (uint32_t a = 0; a < A; ++a)
      if (!p.minimum_distinct_clusters[a] || !p.maximum_cluster_multiplicity[a])
        return INVALID;
  }
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 176;
  c.accepted = 1;
  c.audit_revision = r->audit_revision;
  c.unit_count = cm.unit_count;
  c.cycle_count = cm.cycle_count;
  c.stratum_count = cm.stratum_count;
  c.audit_evidence_hash = r->audit_evidence_hash;
  c.audit_id = r->audit_id;
  c.audit_provenance_hash = r->audit_provenance_hash;
  c.nonreuse_certificate_identity = r->expected_nonreuse_certificate_identity;
  c.nonreuse_audit_id = nc.audit_id;
  c.acquisition_manifest_identity = r->expected_acquisition_manifest_identity;
  c.acquisition_manifest_id = am.manifest_id;
  c.nonreuse_policy_identity = r->expected_nonreuse_policy_identity;
  c.nonreuse_policy_id = np.policy_id;
  c.cluster_manifest_identity = r->expected_cluster_manifest_identity;
  c.cluster_manifest_id = cm.manifest_id;
  c.cluster_policy_identity = r->expected_cluster_policy_identity;
  c.cluster_policy_id = cp.policy_id;
  c.sealing_identity = cm.sealing_identity;
  if (cm.unit_count > r->certificate_unit_capacity ||
      cm.stratum_count > r->certificate_stratum_capacity)
    c.abstention_reason = 2;
  else if (nc.abstained || unavailable)
    c.abstention_reason = 1;
  else {
    uint32_t failed = 0;
    for (uint32_t s = 0; s < cm.stratum_count; ++s) {
      auto &z = c.results[s];
      z.canonical_index = s;
      z.novelty_mask = nc.results[s].novelty_mask;
      z.nonreuse_policy_satisfied = nc.results[s].policy_satisfied;
      for (uint32_t k = 0; k < cm.unit_count; ++k)
        if (cm.rows[k].stratum_index == s)
          ++z.unit_count;
      for (uint32_t a = 0; a < A; ++a) {
        auto &q = z.axes[a];
        q.minimum_required = cp.strata[s].minimum_distinct_clusters[a];
        q.maximum_allowed = cp.strata[s].maximum_cluster_multiplicity[a];
        for (uint32_t k = 0; k < cm.unit_count; ++k) {
          const auto &x = cm.rows[k];
          if (x.stratum_index != s)
            continue;
          const uint64_t id = axis_id(x, a);
          bool first = true, prior_cycle = false;
          uint32_t multiplicity = 0;
          for (uint32_t j = 0; j < cm.unit_count; ++j) {
            const auto &y = cm.rows[j];
            if (y.stratum_index == s && axis_id(y, a) == id) {
              ++multiplicity;
              if (j < k)
                first = false;
              if (y.cycle_index < x.cycle_index)
                prior_cycle = true;
            }
          }
          if (first)
            ++q.distinct_cluster_count;
          if (prior_cycle)
            ++q.cross_cycle_reuse_count;
          if (multiplicity > q.maximum_multiplicity)
            q.maximum_multiplicity = multiplicity;
        }
        q.requirement_met = q.distinct_cluster_count >= q.minimum_required &&
                            q.maximum_multiplicity <= q.maximum_allowed;
        if (q.requirement_met)
          ++z.passed_axis_count;
        else {
          z.failed_axis_mask |= 1u << a;
          ++z.failed_axis_count;
        }
      }
      z.cluster_sufficiency_attained = !z.failed_axis_count;
      if (z.cluster_sufficiency_attained)
        ++c.sufficient_stratum_count;
      else {
        c.failure_indices[failed++] = s;
        if (z.failed_axis_count > 1)
          ++c.simultaneously_insufficient_stratum_count;
      }
      ++c.evaluated_stratum_count;
    }
    c.insufficient_stratum_count = failed;
    c.evaluated_unit_count = cm.unit_count;
    c.canonical_cluster_order = 1;
    c.one_to_one_unit_binding = 1;
    c.exact_cluster_arithmetic = 1;
    c.family_cluster_sufficient = !failed;
    c.valid_positive_cluster_audit = !failed;
    c.valid_negative_cluster_audit = failed ? 1u : 0u;
  }
  if (c.abstention_reason) {
    c.status = 2;
    c.abstained = 1;
  } else {
    c.status = 1;
    c.complete = 1;
  }
  wm_cross_cycle_dependence_cluster_summary s{};
  fill(c, s);
  *out = c;
  *summary = s;
  return 0;
}
