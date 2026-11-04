#include "worldmodel_dependence_cluster_remediation_closure_audit.h"
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7, N = WM_MAX_NOVELTY_STRATA,
                   U = WM_MAX_CROSS_CYCLE_EVIDENCE_UNITS,
                   A = WM_DEPENDENCE_CLUSTER_AXIS_COUNT;
thread_local wm_dependence_cluster_remediation_closure_certificate scratch;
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
bool remediation_ok(const wm_dependence_cluster_remediation_certificate &c,
                    const wm_dependence_cluster_remediation_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 178 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.complete + c.abstained == 1 && c.stratum_count &&
         c.stratum_count <= N && c.source_unit_count &&
         c.source_unit_count <= U && c.derivation_id &&
         c.cluster_manifest_identity && c.cluster_policy_identity &&
         !c.joint_plan_optimality_proven &&
         !c.statistical_independence_proven && !c.causal_sufficiency_proven &&
         !c.training_causality_proven && !c.future_persistence_proven &&
         !c.arbitrary_environment_generalization_proven &&
         !c.general_robotics_competence_proven && !c.safety_proven &&
         !c.controller_authorized && !c.runtime_active &&
         !c.hardware_approved && !c.execution_authorized &&
         !c.policy_authorized && !c.safety_authorized && !c.reserved0 &&
         !c.reserved1 && s.struct_size == sizeof(s) && s.abi_version == 178 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.stratum_count == c.stratum_count &&
         s.source_unit_count == c.source_unit_count &&
         s.exclusion_record_count == c.exclusion_record_count &&
         s.derivation_id == c.derivation_id &&
         s.cluster_manifest_id == c.cluster_manifest_id &&
         s.cluster_policy_id == c.cluster_policy_id &&
         !s.joint_plan_optimality_proven &&
         !s.statistical_independence_proven && !s.causal_sufficiency_proven &&
         !s.training_causality_proven && !s.future_persistence_proven &&
         !s.arbitrary_environment_generalization_proven &&
         !s.general_robotics_competence_proven && !s.safety_proven &&
         !s.execution_authorized;
}
bool post_ok(const wm_cross_cycle_dependence_cluster_certificate &c,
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
void fill(const wm_dependence_cluster_remediation_closure_certificate &c,
          wm_dependence_cluster_remediation_closure_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 179;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.stratum_count = c.stratum_count;
  s.evaluated_stratum_count = c.evaluated_stratum_count;
  s.baseline_unit_count = c.baseline_unit_count;
  s.post_unit_count = c.post_unit_count;
  s.prescribed_exclusion_count = c.prescribed_exclusion_count;
  s.removed_or_replaced_count = c.removed_or_replaced_count;
  s.retained_required_count = c.retained_required_count;
  s.retained_verified_count = c.retained_verified_count;
  s.new_or_replacement_unit_count = c.new_or_replacement_unit_count;
  s.lineage_bound_unit_count = c.lineage_bound_unit_count;
  s.closed_stratum_count = c.closed_stratum_count;
  s.partially_closed_stratum_count = c.partially_closed_stratum_count;
  s.unclosed_stratum_count = c.unclosed_stratum_count;
  s.all_prescribed_dispositions_satisfied =
      c.all_prescribed_dispositions_satisfied;
  s.all_retained_units_bound = c.all_retained_units_bound;
  s.every_post_unit_lineage_bound = c.every_post_unit_lineage_bound;
  s.fresh_required_clusters_verified = c.fresh_required_clusters_verified;
  s.family_cluster_closure_attained = c.family_cluster_closure_attained;
  s.valid_positive_closure = c.valid_positive_closure;
  s.valid_negative_closure = c.valid_negative_closure;
  s.audit_id = c.audit_id;
  s.remediation_derivation_id = c.remediation_derivation_id;
  s.baseline_manifest_id = c.baseline_manifest_id;
  s.execution_manifest_id = c.execution_manifest_id;
  s.post_audit_id = c.post_audit_id;
  s.post_manifest_id = c.post_manifest_id;
}
} // namespace
extern "C" uint32_t wm_audit_dependence_cluster_remediation_closure(
    const wm_dependence_cluster_remediation_closure_request *r,
    wm_dependence_cluster_remediation_closure_certificate *out,
    wm_dependence_cluster_remediation_closure_summary *summary) {
  if (!r || !out || !summary || !r->remediation_certificate ||
      !r->remediation_summary || !r->baseline_manifest ||
      !r->execution_manifest || !r->post_certificate || !r->post_summary ||
      !r->post_manifest)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 179 ||
      r->proposal_only != 1 || !r->audit_revision ||
      !r->certificate_stratum_capacity || r->certificate_stratum_capacity > N ||
      r->reserved0 || r->reserved1 || r->reserved2 || !r->audit_evidence_hash ||
      !r->audit_id || !r->audit_provenance_hash ||
      !r->expected_remediation_certificate_identity ||
      !r->expected_remediation_summary_identity ||
      !r->expected_baseline_manifest_identity ||
      !r->expected_execution_manifest_identity ||
      !r->expected_post_certificate_identity ||
      !r->expected_post_summary_identity || !r->expected_post_manifest_identity)
    return INVALID;
  const void *inputs[] = {r,
                          r->remediation_certificate,
                          r->remediation_summary,
                          r->baseline_manifest,
                          r->execution_manifest,
                          r->post_certificate,
                          r->post_summary,
                          r->post_manifest};
  const size_t sizes[] = {sizeof(*r),
                          sizeof(*r->remediation_certificate),
                          sizeof(*r->remediation_summary),
                          sizeof(*r->baseline_manifest),
                          sizeof(*r->execution_manifest),
                          sizeof(*r->post_certificate),
                          sizeof(*r->post_summary),
                          sizeof(*r->post_manifest)};
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (uint32_t i = 0; i < 8; ++i)
    if (overlap(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlap(summary, sizeof(*summary), inputs[i], sizes[i]))
      return ALIAS;
  const auto &rc = *r->remediation_certificate;
  const auto &rs = *r->remediation_summary;
  const auto &bm = *r->baseline_manifest;
  const auto &em = *r->execution_manifest;
  const auto &pc = *r->post_certificate;
  const auto &ps = *r->post_summary;
  const auto &pm = *r->post_manifest;
  if (!remediation_ok(rc, rs) || !post_ok(pc, ps) ||
      cid(&rc, sizeof(rc)) != r->expected_remediation_certificate_identity ||
      cid(&rs, sizeof(rs)) != r->expected_remediation_summary_identity ||
      cid(&bm, sizeof(bm)) != r->expected_baseline_manifest_identity ||
      rc.cluster_manifest_identity != r->expected_baseline_manifest_identity ||
      cid(&pc, sizeof(pc)) != r->expected_post_certificate_identity ||
      cid(&ps, sizeof(ps)) != r->expected_post_summary_identity ||
      cid(&pm, sizeof(pm)) != r->expected_post_manifest_identity ||
      pc.cluster_manifest_identity != r->expected_post_manifest_identity ||
      rc.stratum_count != pc.stratum_count ||
      rc.cluster_policy_identity != pc.cluster_policy_identity)
    return INVALID;
  if (bm.struct_size != sizeof(bm) || bm.abi_version != 176 ||
      bm.proposal_only != 1 || bm.unit_count != rc.source_unit_count ||
      bm.stratum_count != rc.stratum_count || bm.reserved0 ||
      pm.struct_size != sizeof(pm) || pm.abi_version != 176 ||
      pm.proposal_only != 1 || pm.unit_count != pc.unit_count ||
      pm.stratum_count != pc.stratum_count || pm.reserved0)
    return INVALID;
  if (em.struct_size != sizeof(em) || em.abi_version != 179 ||
      em.proposal_only != 1 || !em.manifest_revision ||
      em.baseline_unit_count != bm.unit_count ||
      em.post_unit_count != pm.unit_count || em.reserved0 || em.reserved1 ||
      !em.manifest_evidence_hash || !em.manifest_id ||
      !em.manifest_provenance_hash || !em.sealing_identity ||
      cid(&em, sizeof(em)) != r->expected_execution_manifest_identity)
    return INVALID;
  for (uint32_t i = 0; i < bm.unit_count; ++i) {
    const auto &d = em.baseline[i];
    if (d.canonical_index != i || d.disposition < 1 || d.disposition > 3 ||
        d.reserved0 || d.reserved1 ||
        d.baseline_unit_identity != bm.rows[i].unit_identity)
      return INVALID;
    if (d.disposition == WM_CLUSTER_DISPOSITION_RETAIN &&
        d.post_unit_identity != d.baseline_unit_identity)
      return INVALID;
    if (d.disposition == WM_CLUSTER_DISPOSITION_REPLACE &&
        (!d.post_unit_identity ||
         d.post_unit_identity == d.baseline_unit_identity ||
         !d.acquisition_session_id || !d.replacement_receipt_id))
      return INVALID;
    if (d.disposition == WM_CLUSTER_DISPOSITION_EXCLUDE &&
        (d.post_unit_identity || d.acquisition_session_id ||
         d.replacement_receipt_id))
      return INVALID;
  }
  bool origins[U]{};
  for (uint32_t k = 0; k < pm.unit_count; ++k) {
    const auto &l = em.post[k];
    if (l.canonical_index != k || l.reserved0 || l.reserved1 ||
        l.post_unit_identity != pm.rows[k].unit_identity ||
        !l.acquisition_session_id || !l.receipt_id)
      return INVALID;
    for (uint32_t j = 0; j < k; ++j)
      if (em.post[j].post_unit_identity == l.post_unit_identity)
        return INVALID;
    if (l.origin_baseline_index == WM_CLUSTER_NEW_ACQUISITION_ORIGIN) {
      for (uint32_t i = 0; i < bm.unit_count; ++i)
        if (bm.rows[i].unit_identity == l.post_unit_identity)
          return INVALID;
    } else {
      if (l.origin_baseline_index >= bm.unit_count ||
          origins[l.origin_baseline_index] ||
          em.baseline[l.origin_baseline_index].post_unit_identity !=
              l.post_unit_identity)
        return INVALID;
      origins[l.origin_baseline_index] = true;
    }
  }
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 179;
  c.accepted = 1;
  c.audit_revision = r->audit_revision;
  c.stratum_count = rc.stratum_count;
  c.baseline_unit_count = bm.unit_count;
  c.post_unit_count = pm.unit_count;
  c.prescribed_exclusion_count = rc.exclusion_record_count;
  c.audit_evidence_hash = r->audit_evidence_hash;
  c.audit_id = r->audit_id;
  c.audit_provenance_hash = r->audit_provenance_hash;
  c.remediation_certificate_identity =
      r->expected_remediation_certificate_identity;
  c.remediation_derivation_id = rc.derivation_id;
  c.baseline_manifest_identity = r->expected_baseline_manifest_identity;
  c.baseline_manifest_id = bm.manifest_id;
  c.execution_manifest_identity = r->expected_execution_manifest_identity;
  c.execution_manifest_id = em.manifest_id;
  c.post_certificate_identity = r->expected_post_certificate_identity;
  c.post_audit_id = pc.audit_id;
  c.post_manifest_identity = r->expected_post_manifest_identity;
  c.post_manifest_id = pm.manifest_id;
  c.sealing_identity = em.sealing_identity;
  if (rc.stratum_count > r->certificate_stratum_capacity)
    c.abstention_reason = 2;
  else if (rc.abstained || pc.abstained)
    c.abstention_reason = 1;
  else {
    bool prescribed[U]{};
    for (uint32_t e = 0; e < rc.exclusion_record_count; ++e) {
      const auto &x = rc.exclusions[e];
      if (x.canonical_index != e || x.source_unit_index >= bm.unit_count ||
          x.unit_identity != bm.rows[x.source_unit_index].unit_identity ||
          x.reserved0 || x.reserved1 || x.reserved2)
        return INVALID;
      prescribed[x.source_unit_index] = true;
    }
    bool all_dispositions = true, all_retained = true;
    for (uint32_t i = 0; i < bm.unit_count; ++i) {
      const auto &d = em.baseline[i];
      bool old_present = false, new_present = false;
      for (uint32_t k = 0; k < pm.unit_count; ++k) {
        old_present =
            old_present || pm.rows[k].unit_identity == d.baseline_unit_identity;
        new_present =
            new_present || (d.post_unit_identity &&
                            pm.rows[k].unit_identity == d.post_unit_identity);
      }
      if (prescribed[i]) {
        bool satisfied =
            (d.disposition == WM_CLUSTER_DISPOSITION_EXCLUDE && !old_present) ||
            (d.disposition == WM_CLUSTER_DISPOSITION_REPLACE && !old_present &&
             new_present);
        if (satisfied)
          ++c.removed_or_replaced_count;
        else
          all_dispositions = false;
      } else {
        ++c.retained_required_count;
        bool satisfied = d.disposition == WM_CLUSTER_DISPOSITION_RETAIN &&
                         old_present && origins[i];
        if (satisfied)
          ++c.retained_verified_count;
        else
          all_retained = false;
      }
      if (d.disposition == WM_CLUSTER_DISPOSITION_REPLACE)
        ++c.new_or_replacement_unit_count;
    }
    for (uint32_t k = 0; k < pm.unit_count; ++k) {
      if (em.post[k].origin_baseline_index == WM_CLUSTER_NEW_ACQUISITION_ORIGIN)
        ++c.new_or_replacement_unit_count;
      ++c.lineage_bound_unit_count;
    }
    c.all_prescribed_dispositions_satisfied = all_dispositions;
    c.all_retained_units_bound = all_retained;
    c.every_post_unit_lineage_bound =
        c.lineage_bound_unit_count == pm.unit_count;
    uint32_t failures = 0;
    bool all_fresh = true;
    for (uint32_t s = 0; s < rc.stratum_count; ++s) {
      auto &z = c.results[s];
      z.canonical_index = s;
      z.novelty_mask = rc.strata[s].novelty_mask;
      z.required_axis_mask = rc.strata[s].failed_axis_mask;
      z.closed_axis_mask =
          z.required_axis_mask & ~pc.results[s].failed_axis_mask;
      z.unresolved_axis_mask =
          z.required_axis_mask & pc.results[s].failed_axis_mask;
      for (uint32_t e = 0; e < rc.exclusion_record_count; ++e)
        if (rc.exclusions[e].stratum_index == s) {
          ++z.prescribed_exclusion_count;
          const auto &d = em.baseline[rc.exclusions[e].source_unit_index];
          bool old_present = false, new_present = false;
          for (uint32_t k = 0; k < pm.unit_count; ++k) {
            old_present = old_present ||
                          pm.rows[k].unit_identity == d.baseline_unit_identity;
            new_present = new_present ||
                          (d.post_unit_identity &&
                           pm.rows[k].unit_identity == d.post_unit_identity);
          }
          if ((d.disposition == 3 && !old_present) ||
              (d.disposition == 2 && !old_present && new_present))
            ++z.removed_or_replaced_count;
        }
      for (uint32_t k = 0; k < pm.unit_count; ++k) {
        const auto &l = em.post[k];
        bool newish =
            l.origin_baseline_index == WM_CLUSTER_NEW_ACQUISITION_ORIGIN ||
            (l.origin_baseline_index < bm.unit_count &&
             em.baseline[l.origin_baseline_index].disposition ==
                 WM_CLUSTER_DISPOSITION_REPLACE);
        if (!newish || pm.rows[k].stratum_index != s)
          continue;
        for (uint32_t a = 0; a < A; ++a)
          if (z.required_axis_mask & (1u << a)) {
            bool fresh = true;
            for (uint32_t j = 0; j < bm.unit_count; ++j)
              if (bm.rows[j].stratum_index == s &&
                  axis_id(bm.rows[j], a) == axis_id(pm.rows[k], a))
                fresh = false;
            if (fresh)
              ++z.fresh_required_axis_cluster_count;
            else
              all_fresh = false;
          }
      }
      uint32_t required_fresh = 0;
      for (uint32_t a = 0; a < A; ++a)
        if (z.required_axis_mask & (1u << a))
          required_fresh += rc.strata[s].axes[a].distinct_cluster_deficit;
      z.closure_attained =
          !z.unresolved_axis_mask &&
          z.removed_or_replaced_count == z.prescribed_exclusion_count &&
          z.fresh_required_axis_cluster_count >= required_fresh && all_retained;
      if (z.closure_attained)
        ++c.closed_stratum_count;
      else if (z.closed_axis_mask) {
        ++c.partially_closed_stratum_count;
        c.failure_indices[failures++] = s;
      } else if (z.required_axis_mask) {
        ++c.unclosed_stratum_count;
        c.failure_indices[failures++] = s;
      }
      ++c.evaluated_stratum_count;
    }
    c.fresh_required_clusters_verified = all_fresh;
    c.family_cluster_closure_attained =
        all_dispositions && all_retained && all_fresh && !failures;
    c.valid_positive_closure = c.family_cluster_closure_attained;
    c.valid_negative_closure = !c.family_cluster_closure_attained;
  }
  if (c.abstention_reason) {
    c.status = 2;
    c.abstained = 1;
  } else {
    c.status = 1;
    c.complete = 1;
  }
  wm_dependence_cluster_remediation_closure_summary s{};
  fill(c, s);
  *out = c;
  *summary = s;
  return 0;
}
