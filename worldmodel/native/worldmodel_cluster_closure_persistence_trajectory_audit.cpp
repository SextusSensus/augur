#include "worldmodel_cluster_closure_persistence_trajectory_audit.h"
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7, N = WM_MAX_NOVELTY_STRATA,
                   C = WM_MAX_CLUSTER_CLOSURE_TRAJECTORY_CYCLES,
                   A = WM_DEPENDENCE_CLUSTER_AXIS_COUNT;
thread_local wm_cluster_closure_persistence_trajectory_certificate scratch;
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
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
bool post_ok(const wm_cross_cycle_dependence_cluster_certificate &c,
             const wm_cross_cycle_dependence_cluster_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 176 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.complete + c.abstained == 1 && c.stratum_count &&
         c.stratum_count <= N && c.audit_id &&
         c.nonreuse_certificate_identity &&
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
         s.stratum_count == c.stratum_count && s.audit_id == c.audit_id &&
         !s.statistical_independence_proven && !s.unbiased_sampling_proven &&
         !s.causal_sufficiency_proven && !s.training_causality_proven &&
         !s.future_persistence_proven &&
         !s.arbitrary_environment_generalization_proven &&
         !s.general_robotics_competence_proven && !s.safety_proven &&
         !s.execution_authorized;
}
void fill(const wm_cluster_closure_persistence_trajectory_certificate &c,
          wm_cluster_closure_persistence_trajectory_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 181;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.cycle_count = c.cycle_count;
  s.evaluated_cycle_count = c.evaluated_cycle_count;
  s.stratum_count = c.stratum_count;
  s.evaluated_stratum_count = c.evaluated_stratum_count;
  s.minimum_consecutive_cycles = c.minimum_consecutive_cycles;
  s.persistent_stratum_count = c.persistent_stratum_count;
  s.nonpersistent_stratum_count = c.nonpersistent_stratum_count;
  s.late_regression_stratum_count = c.late_regression_stratum_count;
  s.recovered_stratum_count = c.recovered_stratum_count;
  s.chronological_order = c.chronological_order;
  s.distinct_closure_certificates = c.distinct_closure_certificates;
  s.distinct_post_cluster_certificates = c.distinct_post_cluster_certificates;
  s.distinct_nonreuse_certificates = c.distinct_nonreuse_certificates;
  s.family_persistent_closure = c.family_persistent_closure;
  s.valid_positive_trajectory = c.valid_positive_trajectory;
  s.valid_negative_trajectory = c.valid_negative_trajectory;
  s.audit_id = c.audit_id;
  s.manifest_id = c.manifest_id;
}
} // namespace
extern "C" uint32_t wm_audit_cluster_closure_persistence_trajectory(
    const wm_cluster_closure_persistence_trajectory_request *r,
    wm_cluster_closure_persistence_trajectory_certificate *out,
    wm_cluster_closure_persistence_trajectory_summary *summary) {
  if (!r || !out || !summary || !r->manifest)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 181 ||
      r->proposal_only != 1 || !r->audit_revision ||
      !r->certificate_cycle_capacity || r->certificate_cycle_capacity > C ||
      !r->certificate_stratum_capacity || r->certificate_stratum_capacity > N ||
      r->reserved0 || r->reserved1 || !r->audit_evidence_hash || !r->audit_id ||
      !r->audit_provenance_hash || !r->expected_manifest_identity ||
      !r->expected_manifest_semantics_identity)
    return INVALID;
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlap(out, sizeof(*out), r, sizeof(*r)) ||
      overlap(summary, sizeof(*summary), r, sizeof(*r)) ||
      overlap(out, sizeof(*out), r->manifest, sizeof(*r->manifest)) ||
      overlap(summary, sizeof(*summary), r->manifest, sizeof(*r->manifest)))
    return ALIAS;
  const auto &m = *r->manifest;
  if (m.struct_size != sizeof(m) || m.abi_version != 181 ||
      m.proposal_only != 1 || !m.manifest_revision || !m.cycle_count ||
      m.cycle_count > C || !m.stratum_count || m.stratum_count > N ||
      !m.minimum_consecutive_cycles ||
      m.minimum_consecutive_cycles > m.cycle_count || m.reserved0 ||
      !m.manifest_evidence_hash || !m.manifest_id ||
      !m.manifest_provenance_hash || !m.sealing_identity ||
      cid(&m, sizeof(m)) != r->expected_manifest_identity ||
      cid(&m.minimum_consecutive_cycles,
          sizeof(m.minimum_consecutive_cycles)) !=
          r->expected_manifest_semantics_identity)
    return INVALID;
  bool unavailable = false;
  for (uint32_t k = 0; k < m.cycle_count; ++k) {
    if (!r->closure_certificates[k] || !r->closure_summaries[k] ||
        !r->post_cluster_certificates[k] || !r->post_cluster_summaries[k])
      return INVALID;
    const auto &x = m.cycles[k];
    const auto &cc = *r->closure_certificates[k];
    const auto &cs = *r->closure_summaries[k];
    const auto &pc = *r->post_cluster_certificates[k];
    const auto &ps = *r->post_cluster_summaries[k];
    if (x.canonical_index != k || x.reserved0 || x.reserved1 || x.reserved2 ||
        !x.cycle_id || !x.evaluation_time || !x.closure_certificate_identity ||
        !x.closure_summary_identity || !x.post_cluster_certificate_identity ||
        !x.post_cluster_summary_identity ||
        !x.post_nonreuse_certificate_identity || !closure_ok(cc, cs) ||
        !post_ok(pc, ps) ||
        cid(&cc, sizeof(cc)) != x.closure_certificate_identity ||
        cid(&cs, sizeof(cs)) != x.closure_summary_identity ||
        cid(&pc, sizeof(pc)) != x.post_cluster_certificate_identity ||
        cid(&ps, sizeof(ps)) != x.post_cluster_summary_identity ||
        cc.post_certificate_identity != x.post_cluster_certificate_identity ||
        cc.post_audit_id != pc.audit_id ||
        pc.nonreuse_certificate_identity !=
            x.post_nonreuse_certificate_identity ||
        cc.stratum_count != m.stratum_count ||
        pc.stratum_count != m.stratum_count)
      return INVALID;
    if (k && (x.cycle_id <= m.cycles[k - 1].cycle_id ||
              x.evaluation_time <= m.cycles[k - 1].evaluation_time))
      return INVALID;
    for (uint32_t j = 0; j < k; ++j)
      if (x.closure_certificate_identity ==
              m.cycles[j].closure_certificate_identity ||
          x.post_cluster_certificate_identity ==
              m.cycles[j].post_cluster_certificate_identity ||
          x.post_nonreuse_certificate_identity ==
              m.cycles[j].post_nonreuse_certificate_identity)
        return INVALID;
    const void *inputs[] = {r->closure_certificates[k], r->closure_summaries[k],
                            r->post_cluster_certificates[k],
                            r->post_cluster_summaries[k]};
    const size_t sizes[] = {sizeof(cc), sizeof(cs), sizeof(pc), sizeof(ps)};
    for (uint32_t j = 0; j < 4; ++j)
      if (overlap(out, sizeof(*out), inputs[j], sizes[j]) ||
          overlap(summary, sizeof(*summary), inputs[j], sizes[j]))
        return ALIAS;
    unavailable = unavailable || cc.abstained || pc.abstained;
  }
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 181;
  c.accepted = 1;
  c.audit_revision = r->audit_revision;
  c.cycle_count = m.cycle_count;
  c.stratum_count = m.stratum_count;
  c.minimum_consecutive_cycles = m.minimum_consecutive_cycles;
  c.audit_evidence_hash = r->audit_evidence_hash;
  c.audit_id = r->audit_id;
  c.audit_provenance_hash = r->audit_provenance_hash;
  c.manifest_identity = r->expected_manifest_identity;
  c.manifest_id = m.manifest_id;
  c.sealing_identity = m.sealing_identity;
  if (m.cycle_count > r->certificate_cycle_capacity ||
      m.stratum_count > r->certificate_stratum_capacity)
    c.abstention_reason = 2;
  else if (unavailable)
    c.abstention_reason = 1;
  else {
    uint32_t failed = 0;
    for (uint32_t s = 0; s < m.stratum_count; ++s) {
      auto &z = c.results[s];
      const auto &first = r->closure_certificates[0]->results[s];
      z.canonical_index = s;
      z.novelty_mask = first.novelty_mask;
      z.required_axis_mask = first.required_axis_mask;
      uint32_t current = 0, maximum = 0;
      bool seen = false, regressed = false;
      for (uint32_t k = 0; k < m.cycle_count; ++k) {
        const auto &q = r->closure_certificates[k]->results[s];
        if (q.canonical_index != s || q.novelty_mask != z.novelty_mask ||
            q.required_axis_mask != z.required_axis_mask)
          return INVALID;
        bool closed = q.closure_attained != 0;
        if (closed) {
          ++z.closure_cycle_count;
          ++current;
          if (current > maximum)
            maximum = current;
          if (regressed)
            z.recovered_after_regression = 1;
          seen = true;
        } else {
          if (seen) {
            z.late_regression = 1;
            regressed = true;
          }
          current = 0;
        }
        for (uint32_t a = 0; a < A; ++a)
          if (z.required_axis_mask & (1u << a)) {
            auto &ar = z.axes[a];
            bool ac = (q.closed_axis_mask & (1u << a)) != 0;
            if (ac) {
              ++ar.closure_count;
              ++ar.current_consecutive_count;
              if (ar.current_consecutive_count > ar.maximum_consecutive_count)
                ar.maximum_consecutive_count = ar.current_consecutive_count;
              if (ar.late_regression)
                ar.recovered_after_regression = 1;
              ar.current_closed = 1;
            } else {
              if (ar.closure_count)
                ar.late_regression = 1;
              ar.current_consecutive_count = 0;
              ar.current_closed = 0;
            }
          }
      }
      z.current_consecutive_closure_count = current;
      z.maximum_consecutive_closure_count = maximum;
      z.persistent_closure = current >= m.minimum_consecutive_cycles;
      if (z.persistent_closure)
        ++c.persistent_stratum_count;
      else {
        c.failure_indices[failed++] = s;
        ++c.nonpersistent_stratum_count;
      }
      if (z.late_regression)
        ++c.late_regression_stratum_count;
      if (z.recovered_after_regression)
        ++c.recovered_stratum_count;
      ++c.evaluated_stratum_count;
    }
    c.evaluated_cycle_count = m.cycle_count;
    c.chronological_order = 1;
    c.distinct_closure_certificates = 1;
    c.distinct_post_cluster_certificates = 1;
    c.distinct_nonreuse_certificates = 1;
    c.family_persistent_closure = !failed;
    c.valid_positive_trajectory = !failed;
    c.valid_negative_trajectory = failed ? 1u : 0u;
  }
  if (c.abstention_reason) {
    c.status = 2;
    c.abstained = 1;
  } else {
    c.status = 1;
    c.complete = 1;
  }
  wm_cluster_closure_persistence_trajectory_summary s{};
  fill(c, s);
  *out = c;
  *summary = s;
  return 0;
}
