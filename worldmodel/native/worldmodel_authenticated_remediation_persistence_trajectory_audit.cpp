#include "worldmodel_authenticated_remediation_persistence_trajectory_audit.h"
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7, N = WM_MAX_NOVELTY_STRATA;
thread_local wm_authenticated_remediation_persistence_certificate scratch;
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool rem_ok(const wm_authenticated_novelty_evidence_remediation_certificate &c,
            const wm_authenticated_novelty_evidence_remediation_summary &s) {
  const bool common =
      c.struct_size == sizeof(c) && c.abi_version == 171 && c.accepted == 1 &&
      (c.status == 1 || c.status == 2) && c.complete + c.abstained == 1 &&
      c.stratum_count && c.stratum_count <= N && c.evaluation_id &&
      !c.data_acquisition_authorized && !c.training_authorized &&
      !c.training_success_proven &&
      !c.arbitrary_environment_generalization_proven &&
      !c.general_robotics_competence_proven && !c.safety_proven &&
      !c.execution_authorized && !c.reserved0 && !c.reserved1 &&
      s.struct_size == sizeof(s) && s.abi_version == 171 &&
      s.status == c.status && s.accepted == c.accepted &&
      s.complete == c.complete && s.abstained == c.abstained &&
      s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
      s.stratum_count == c.stratum_count &&
      s.evaluation_id == c.evaluation_id && !s.training_authorized &&
      !s.training_success_proven &&
      !s.arbitrary_environment_generalization_proven &&
      !s.general_robotics_competence_proven && !s.safety_proven &&
      !s.execution_authorized;
  if (!common)
    return false;
  if (c.abstained)
    return c.status == 2 && c.abstention_reason;
  return c.status == 1 && !c.abstention_reason &&
         c.promotion_certificate_identity && c.diversity_plan_identity &&
         c.sealing_identity &&
         s.promotion_evaluation_id == c.promotion_evaluation_id &&
         s.diversity_plan_id == c.diversity_plan_id &&
         c.evaluated_stratum_count == c.stratum_count &&
         c.every_blocker_explained && c.cross_layer_identity_consistent &&
         c.endpoint_accounting_consistent && c.remediation_manifest_complete;
}
bool promo_ok(const wm_authenticated_novelty_evidence_promotion_certificate &c,
              const wm_authenticated_novelty_evidence_promotion_summary &s) {
  const bool common =
      c.struct_size == sizeof(c) && c.abi_version == 170 && c.accepted == 1 &&
      (c.status == 1 || c.status == 2) && c.complete + c.abstained == 1 &&
      c.stratum_count && c.stratum_count <= N && c.evaluation_id &&
      !c.arbitrary_environment_generalization_proven &&
      !c.general_robotics_competence_proven &&
      !c.objective_physical_truth_proven && !c.safety_proven &&
      !c.execution_authorized && !c.reserved0 && !c.reserved1 &&
      s.struct_size == sizeof(s) && s.abi_version == 170 &&
      s.status == c.status && s.accepted == c.accepted &&
      s.complete == c.complete && s.abstained == c.abstained &&
      s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
      s.stratum_count == c.stratum_count &&
      s.evaluation_id == c.evaluation_id &&
      !s.arbitrary_environment_generalization_proven &&
      !s.general_robotics_competence_proven &&
      !s.objective_physical_truth_proven && !s.safety_proven &&
      !s.execution_authorized;
  if (!common)
    return false;
  if (c.abstained)
    return c.status == 2 && c.abstention_reason;
  return c.status == 1 && !c.abstention_reason && c.policy_identity &&
         c.sealing_identity;
}
wm_remediation_persistence_metric metric(const uint32_t *v, uint32_t count) {
  wm_remediation_persistence_metric m{UINT32_MAX, 0, 0, 1};
  for (uint32_t t = 0; t < count; ++t) {
    if (v[t] == 0 && m.first_zero_cycle_index == UINT32_MAX)
      m.first_zero_cycle_index = t;
    if (t && v[t] > v[t - 1]) {
      m.total_regression += v[t] - v[t - 1];
      m.monotone_nonincreasing = 0;
    }
  }
  for (uint32_t t = count; t && v[t - 1] == 0; --t)
    ++m.terminal_zero_run;
  return m;
}
void fill(const wm_authenticated_remediation_persistence_certificate &c,
          wm_authenticated_remediation_persistence_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 173;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.cycle_count = c.cycle_count;
  s.evaluated_cycle_count = c.evaluated_cycle_count;
  s.minimum_persistence_cycles = c.minimum_persistence_cycles;
  s.stratum_count = c.stratum_count;
  s.evaluated_stratum_count = c.evaluated_stratum_count;
  s.persistently_closed_stratum_count = c.persistently_closed_stratum_count;
  s.nonpersistent_stratum_count = c.nonpersistent_stratum_count;
  s.regressed_stratum_count = c.regressed_stratum_count;
  s.policy_identity_unchanged = c.policy_identity_unchanged;
  s.diversity_plan_identity_unchanged = c.diversity_plan_identity_unchanged;
  s.novelty_semantics_unchanged = c.novelty_semantics_unchanged;
  s.trajectory_arithmetic_complete = c.trajectory_arithmetic_complete;
  s.family_persistently_closed = c.family_persistently_closed;
  s.valid_positive_persistence = c.valid_positive_persistence;
  s.valid_negative_persistence = c.valid_negative_persistence;
  s.evaluation_id = c.evaluation_id;
  s.manifest_id = c.manifest_id;
  s.promotion_policy_identity = c.promotion_policy_identity;
  s.diversity_plan_identity = c.diversity_plan_identity;
}
} // namespace
extern "C" uint32_t wm_audit_authenticated_remediation_persistence_trajectory(
    const wm_authenticated_remediation_persistence_request *r,
    wm_authenticated_remediation_persistence_certificate *out,
    wm_authenticated_remediation_persistence_summary *summary) {
  if (!r || !out || !summary || !r->manifest || !r->cycle_bindings)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 173 ||
      r->proposal_only != 1 || !r->evaluation_revision ||
      !r->cycle_binding_count || r->cycle_binding_count > 8 ||
      !r->certificate_cycle_capacity || r->certificate_cycle_capacity > 8 ||
      !r->certificate_stratum_capacity || r->certificate_stratum_capacity > N ||
      !r->expected_minimum_persistence_cycles || !r->evaluation_evidence_hash ||
      !r->evaluation_id || !r->evaluation_provenance_hash ||
      !r->expected_manifest_identity)
    return INVALID;
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlap(out, sizeof(*out), r, sizeof(*r)) ||
      overlap(summary, sizeof(*summary), r, sizeof(*r)) ||
      overlap(out, sizeof(*out), r->manifest, sizeof(*r->manifest)) ||
      overlap(summary, sizeof(*summary), r->manifest, sizeof(*r->manifest)))
    return ALIAS;
  const auto &m = *r->manifest;
  if (m.struct_size != sizeof(m) || m.abi_version != 173 ||
      m.proposal_only != 1 || !m.manifest_revision || !m.cycle_count ||
      m.cycle_count > 8 || m.cycle_count != r->cycle_binding_count ||
      !m.minimum_persistence_cycles ||
      m.minimum_persistence_cycles != r->expected_minimum_persistence_cycles ||
      m.minimum_persistence_cycles > m.cycle_count || !m.stratum_count ||
      m.stratum_count > N || m.reserved0 || !m.manifest_evidence_hash ||
      !m.manifest_id || !m.manifest_provenance_hash || !m.sealing_identity ||
      cid(&m, sizeof(m)) != r->expected_manifest_identity)
    return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 173;
  c.accepted = 1;
  c.evaluation_revision = r->evaluation_revision;
  c.cycle_count = m.cycle_count;
  c.minimum_persistence_cycles = m.minimum_persistence_cycles;
  c.stratum_count = m.stratum_count;
  c.evaluation_evidence_hash = r->evaluation_evidence_hash;
  c.evaluation_id = r->evaluation_id;
  c.evaluation_provenance_hash = r->evaluation_provenance_hash;
  c.manifest_identity = r->expected_manifest_identity;
  c.manifest_id = m.manifest_id;
  c.sealing_identity = m.sealing_identity;
  if (m.cycle_count > r->certificate_cycle_capacity ||
      m.stratum_count > r->certificate_stratum_capacity)
    c.abstention_reason = 2;
  uint64_t policy = 0, plan = 0;
  uint32_t masks[N] = {0};
  bool unavailable = false;
  for (uint32_t t = 0; t < m.cycle_count; ++t) {
    const auto &e = m.cycles[t];
    const auto &b = r->cycle_bindings[t];
    if (e.canonical_index != t || e.reserved0 || !e.cycle_id ||
        !e.evaluation_time || !e.remediation_certificate_identity ||
        !e.remediation_summary_identity || !e.promotion_certificate_identity ||
        !e.promotion_summary_identity || !b.remediation_certificate ||
        !b.remediation_summary || !b.promotion_certificate ||
        !b.promotion_summary ||
        (t && (e.cycle_id <= m.cycles[t - 1].cycle_id ||
               e.evaluation_time <= m.cycles[t - 1].evaluation_time)))
      return INVALID;
    const auto &rc = *b.remediation_certificate;
    const auto &rs = *b.remediation_summary;
    const auto &pc = *b.promotion_certificate;
    const auto &ps = *b.promotion_summary;
    if (!rem_ok(rc, rs) || !promo_ok(pc, ps) ||
        cid(&rc, sizeof(rc)) != e.remediation_certificate_identity ||
        cid(&rs, sizeof(rs)) != e.remediation_summary_identity ||
        cid(&pc, sizeof(pc)) != e.promotion_certificate_identity ||
        cid(&ps, sizeof(ps)) != e.promotion_summary_identity ||
        rc.stratum_count != m.stratum_count ||
        pc.stratum_count != m.stratum_count)
      return INVALID;
    if (rc.abstained || pc.abstained) {
      unavailable = true;
      continue;
    }
    if (rc.promotion_certificate_identity != e.promotion_certificate_identity)
      return INVALID;
    if (!policy) {
      policy = pc.policy_identity;
      plan = rc.diversity_plan_identity;
      for (uint32_t i = 0; i < m.stratum_count; ++i)
        masks[i] = rc.rows[i].novelty_mask;
    } else if (pc.policy_identity != policy ||
               rc.diversity_plan_identity != plan)
      return INVALID;
    for (uint32_t i = 0; i < m.stratum_count; ++i)
      if (rc.rows[i].canonical_index != i ||
          pc.results[i].canonical_index != i ||
          rc.rows[i].novelty_mask != masks[i] ||
          pc.results[i].novelty_mask != masks[i] ||
          rc.rows[i].promotion_blocker_mask != pc.results[i].blocker_mask ||
          rc.rows[i].promotable != pc.results[i].promotable)
        return INVALID;
  }
  c.promotion_policy_identity = policy;
  c.diversity_plan_identity = plan;
  if (!c.abstention_reason && unavailable)
    c.abstention_reason = 1;
  if (!c.abstention_reason) {
    for (uint32_t i = 0; i < m.stratum_count; ++i) {
      uint32_t sv[8], dv[8], xv[8], av[8], uv[8], pv[8];
      for (uint32_t t = 0; t < m.cycle_count; ++t) {
        const auto &rr = r->cycle_bindings[t].remediation_certificate->rows[i];
        const auto &pr = r->cycle_bindings[t].promotion_certificate->results[i];
        sv[t] = rr.statistical_success_deficit;
        dv[t] = rr.domain_diversity_deficit;
        xv[t] = rr.session_diversity_deficit;
        av[t] = rr.authentication_deficit;
        uv[t] = rr.dependence_policy_unresolved;
        pv[t] = pr.promotable ? 0u : 1u;
      }
      auto &q = c.rows[i];
      q.canonical_index = i;
      q.novelty_mask = masks[i];
      q.statistical_successes = metric(sv, m.cycle_count);
      q.source_domains = metric(dv, m.cycle_count);
      q.source_sessions = metric(xv, m.cycle_count);
      q.authenticated_receipts = metric(av, m.cycle_count);
      q.policy_resolution = metric(uv, m.cycle_count);
      q.promotion = metric(pv, m.cycle_count);
      const wm_remediation_persistence_metric *ms[] = {
          &q.statistical_successes,  &q.source_domains,    &q.source_sessions,
          &q.authenticated_receipts, &q.policy_resolution, &q.promotion};
      q.persistently_closed = 1;
      for (const auto *z : ms) {
        if (z->terminal_zero_run < m.minimum_persistence_cycles)
          q.persistently_closed = 0;
        if (z->total_regression)
          q.late_regression = 1;
      }
      if (q.persistently_closed)
        ++c.persistently_closed_stratum_count;
      else
        c.nonpersistent_indices[c.nonpersistent_stratum_count++] = i;
      if (q.late_regression)
        ++c.regressed_stratum_count;
      ++c.evaluated_stratum_count;
    }
    c.evaluated_cycle_count = m.cycle_count;
    c.policy_identity_unchanged = 1;
    c.diversity_plan_identity_unchanged = 1;
    c.novelty_semantics_unchanged = 1;
    c.trajectory_arithmetic_complete = 1;
    c.family_persistently_closed =
        c.persistently_closed_stratum_count == m.stratum_count;
    c.valid_positive_persistence = c.family_persistently_closed;
    c.valid_negative_persistence = !c.family_persistently_closed;
  }
  if (c.abstention_reason) {
    c.status = 2;
    c.abstained = 1;
  } else {
    c.status = 1;
    c.complete = 1;
  }
  wm_authenticated_remediation_persistence_summary s{};
  fill(c, s);
  *out = c;
  *summary = s;
  return 0;
}
