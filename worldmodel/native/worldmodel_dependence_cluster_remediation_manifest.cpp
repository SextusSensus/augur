#include "worldmodel_dependence_cluster_remediation_manifest.h"
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7, N = WM_MAX_NOVELTY_STRATA,
                   U = WM_MAX_CROSS_CYCLE_EVIDENCE_UNITS,
                   A = WM_DEPENDENCE_CLUSTER_AXIS_COUNT;
thread_local wm_dependence_cluster_remediation_certificate scratch;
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
bool upstream_ok(const wm_cross_cycle_dependence_cluster_certificate &c,
                 const wm_cross_cycle_dependence_cluster_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 176 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.complete + c.abstained == 1 && c.stratum_count &&
         c.stratum_count <= N && c.unit_count && c.unit_count <= U &&
         c.audit_id && c.cluster_manifest_identity &&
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
         s.unit_count == c.unit_count && s.stratum_count == c.stratum_count &&
         s.audit_id == c.audit_id &&
         s.cluster_manifest_id == c.cluster_manifest_id &&
         s.cluster_policy_id == c.cluster_policy_id &&
         !s.statistical_independence_proven && !s.unbiased_sampling_proven &&
         !s.causal_sufficiency_proven && !s.training_causality_proven &&
         !s.future_persistence_proven &&
         !s.arbitrary_environment_generalization_proven &&
         !s.general_robotics_competence_proven && !s.safety_proven &&
         !s.execution_authorized;
}
void fill(const wm_dependence_cluster_remediation_certificate &c,
          wm_dependence_cluster_remediation_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 178;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.stratum_count = c.stratum_count;
  s.evaluated_stratum_count = c.evaluated_stratum_count;
  s.source_unit_count = c.source_unit_count;
  s.exclusion_record_count = c.exclusion_record_count;
  s.remediation_stratum_count = c.remediation_stratum_count;
  s.collection_required_stratum_count = c.collection_required_stratum_count;
  s.replacement_required_stratum_count = c.replacement_required_stratum_count;
  s.overlapping_exclusion_record_count = c.overlapping_exclusion_record_count;
  s.exact_cluster_reconstruction = c.exact_cluster_reconstruction;
  s.exact_deficit_arithmetic = c.exact_deficit_arithmetic;
  s.canonical_exclusions = c.canonical_exclusions;
  s.add_only_limit_exposed = c.add_only_limit_exposed;
  s.derivation_id = c.derivation_id;
  s.cluster_audit_id = c.cluster_audit_id;
  s.cluster_manifest_id = c.cluster_manifest_id;
  s.cluster_policy_id = c.cluster_policy_id;
}
} // namespace
extern "C" uint32_t wm_derive_dependence_cluster_remediation_manifest(
    const wm_dependence_cluster_remediation_request *r,
    wm_dependence_cluster_remediation_certificate *out,
    wm_dependence_cluster_remediation_summary *summary) {
  if (!r || !out || !summary || !r->cluster_certificate ||
      !r->cluster_summary || !r->cluster_manifest || !r->cluster_policy)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 178 ||
      r->proposal_only != 1 || !r->derivation_revision ||
      !r->certificate_stratum_capacity || r->certificate_stratum_capacity > N ||
      !r->certificate_exclusion_capacity ||
      r->certificate_exclusion_capacity > U || r->reserved0 || r->reserved1 ||
      !r->derivation_evidence_hash || !r->derivation_id ||
      !r->derivation_provenance_hash ||
      !r->expected_cluster_certificate_identity ||
      !r->expected_cluster_summary_identity ||
      !r->expected_cluster_manifest_identity ||
      !r->expected_cluster_policy_identity ||
      !r->expected_cluster_policy_semantics_identity)
    return INVALID;
  const void *inputs[] = {r, r->cluster_certificate, r->cluster_summary,
                          r->cluster_manifest, r->cluster_policy};
  const size_t sizes[] = {
      sizeof(*r), sizeof(*r->cluster_certificate), sizeof(*r->cluster_summary),
      sizeof(*r->cluster_manifest), sizeof(*r->cluster_policy)};
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (uint32_t i = 0; i < 5; ++i)
    if (overlap(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlap(summary, sizeof(*summary), inputs[i], sizes[i]))
      return ALIAS;
  const auto &cc = *r->cluster_certificate;
  const auto &cs = *r->cluster_summary;
  const auto &cm = *r->cluster_manifest;
  const auto &cp = *r->cluster_policy;
  if (!upstream_ok(cc, cs) ||
      cid(&cc, sizeof(cc)) != r->expected_cluster_certificate_identity ||
      cid(&cs, sizeof(cs)) != r->expected_cluster_summary_identity ||
      cm.struct_size != sizeof(cm) || cm.abi_version != 176 ||
      cm.proposal_only != 1 || cm.unit_count != cc.unit_count ||
      cm.stratum_count != cc.stratum_count || cm.reserved0 ||
      cid(&cm, sizeof(cm)) != r->expected_cluster_manifest_identity ||
      cc.cluster_manifest_identity != r->expected_cluster_manifest_identity ||
      cp.struct_size != sizeof(cp) || cp.abi_version != 176 ||
      cp.proposal_only != 1 || cp.stratum_count != cc.stratum_count ||
      cp.reserved0 || cp.reserved1 || cp.reserved2 ||
      cid(&cp, sizeof(cp)) != r->expected_cluster_policy_identity ||
      cid(cp.strata, sizeof(cp.strata)) !=
          r->expected_cluster_policy_semantics_identity ||
      cc.cluster_policy_identity != r->expected_cluster_policy_identity)
    return INVALID;
  for (uint32_t k = 0; k < cm.unit_count; ++k) {
    const auto &x = cm.rows[k];
    if (x.canonical_index != k || x.stratum_index >= cm.stratum_count ||
        x.lineage_available > 1 || x.reserved0 || x.reserved1 || x.reserved2 ||
        !x.unit_identity)
      return INVALID;
    for (uint32_t a = 0; a < A; ++a)
      if (!axis_id(x, a))
        return INVALID;
  }
  for (uint32_t s = 0; s < cp.stratum_count; ++s) {
    const auto &p = cp.strata[s];
    if (p.canonical_index != s || p.reserved0 || p.reserved1)
      return INVALID;
    for (uint32_t a = 0; a < A; ++a)
      if (!p.minimum_distinct_clusters[a] || !p.maximum_cluster_multiplicity[a])
        return INVALID;
  }
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 178;
  c.accepted = 1;
  c.derivation_revision = r->derivation_revision;
  c.stratum_count = cc.stratum_count;
  c.source_unit_count = cc.unit_count;
  c.derivation_evidence_hash = r->derivation_evidence_hash;
  c.derivation_id = r->derivation_id;
  c.derivation_provenance_hash = r->derivation_provenance_hash;
  c.cluster_certificate_identity = r->expected_cluster_certificate_identity;
  c.cluster_audit_id = cc.audit_id;
  c.cluster_manifest_identity = r->expected_cluster_manifest_identity;
  c.cluster_manifest_id = cm.manifest_id;
  c.cluster_policy_identity = r->expected_cluster_policy_identity;
  c.cluster_policy_id = cp.policy_id;
  c.sealing_identity = r->expected_cluster_certificate_identity;
  if (cc.stratum_count > r->certificate_stratum_capacity)
    c.abstention_reason = 2;
  else if (cc.abstained)
    c.abstention_reason = 1;
  else {
    uint32_t exclusion_masks[U]{};
    for (uint32_t s = 0; s < cc.stratum_count; ++s) {
      auto &z = c.strata[s];
      z.canonical_index = s;
      z.novelty_mask = cc.results[s].novelty_mask;
      z.failed_axis_mask = cc.results[s].failed_axis_mask;
      if (cp.strata[s].novelty_mask != z.novelty_mask)
        return INVALID;
      for (uint32_t a = 0; a < A; ++a) {
        auto &q = z.axes[a];
        const auto &observed = cc.results[s].axes[a];
        q.observed_distinct = observed.distinct_cluster_count;
        q.minimum_distinct = cp.strata[s].minimum_distinct_clusters[a];
        q.distinct_cluster_deficit =
            q.minimum_distinct > q.observed_distinct
                ? q.minimum_distinct - q.observed_distinct
                : 0;
        q.observed_maximum_multiplicity = observed.maximum_multiplicity;
        q.maximum_allowed_multiplicity =
            cp.strata[s].maximum_cluster_multiplicity[a];
        uint32_t distinct = 0, maxm = 0, excess = 0;
        for (uint32_t k = 0; k < cm.unit_count; ++k) {
          const auto &x = cm.rows[k];
          if (x.stratum_index != s)
            continue;
          uint32_t prior = 0, total = 0;
          for (uint32_t j = 0; j < cm.unit_count; ++j) {
            const auto &y = cm.rows[j];
            if (y.stratum_index == s && axis_id(y, a) == axis_id(x, a)) {
              ++total;
              if (j < k)
                ++prior;
            }
          }
          if (!prior)
            ++distinct;
          if (total > maxm)
            maxm = total;
          if (prior >= q.maximum_allowed_multiplicity)
            exclusion_masks[k] |= 1u << a;
        }
        for (uint32_t k = 0; k < cm.unit_count; ++k)
          if (cm.rows[k].stratum_index == s && (exclusion_masks[k] & (1u << a)))
            ++excess;
        q.excess_membership_count = excess;
        q.exclusion_count = excess;
        q.add_only_repair_possible = !excess;
        if (distinct != q.observed_distinct ||
            maxm != q.observed_maximum_multiplicity ||
            observed.minimum_required != q.minimum_distinct ||
            observed.maximum_allowed != q.maximum_allowed_multiplicity ||
            observed.requirement_met !=
                ((q.distinct_cluster_deficit || excess) ? 0u : 1u))
          return INVALID;
        if (q.distinct_cluster_deficit > z.new_cluster_lower_bound)
          z.new_cluster_lower_bound = q.distinct_cluster_deficit;
        if (q.distinct_cluster_deficit)
          z.requires_collection = 1;
        if (excess)
          z.requires_exclusion_or_replacement = 1;
      }
      z.remediation_required =
          z.requires_collection || z.requires_exclusion_or_replacement;
      if (z.remediation_required)
        ++c.remediation_stratum_count;
      if (z.requires_collection)
        ++c.collection_required_stratum_count;
      if (z.requires_exclusion_or_replacement)
        ++c.replacement_required_stratum_count;
      ++c.evaluated_stratum_count;
    }
    for (uint32_t k = 0; k < cm.unit_count; ++k)
      if (exclusion_masks[k]) {
        if (c.exclusion_record_count >= r->certificate_exclusion_capacity) {
          c.abstention_reason = 2;
          break;
        }
        auto &e = c.exclusions[c.exclusion_record_count];
        e.canonical_index = c.exclusion_record_count;
        e.source_unit_index = k;
        e.stratum_index = cm.rows[k].stratum_index;
        e.novelty_mask = cm.rows[k].novelty_mask;
        e.exclusion_axis_mask = exclusion_masks[k];
        e.unit_identity = cm.rows[k].unit_identity;
        if ((exclusion_masks[k] & (exclusion_masks[k] - 1)) != 0)
          ++c.overlapping_exclusion_record_count;
        ++c.strata[e.stratum_index].unique_exclusion_unit_count;
        ++c.exclusion_record_count;
      }
    if (!c.abstention_reason) {
      c.exact_cluster_reconstruction = 1;
      c.exact_deficit_arithmetic = 1;
      c.canonical_exclusions = 1;
      c.add_only_limit_exposed = 1;
    }
  }
  if (c.abstention_reason) {
    c.status = 2;
    c.abstained = 1;
    c.complete = 0;
  } else {
    c.status = 1;
    c.complete = 1;
  }
  wm_dependence_cluster_remediation_summary s{};
  fill(c, s);
  *out = c;
  *summary = s;
  return 0;
}
