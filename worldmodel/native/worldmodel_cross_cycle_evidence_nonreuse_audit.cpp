#include "worldmodel_cross_cycle_evidence_nonreuse_audit.h"
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7, N = WM_MAX_NOVELTY_STRATA,
                   U = WM_MAX_CROSS_CYCLE_EVIDENCE_UNITS;
thread_local wm_cross_cycle_evidence_nonreuse_certificate scratch;
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool trajectory_ok(
    const wm_authenticated_remediation_persistence_certificate &c,
    const wm_authenticated_remediation_persistence_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 173 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.complete + c.abstained != 1 ||
      !c.evaluation_id || !c.manifest_identity || !c.manifest_id ||
      !c.cycle_count || !c.stratum_count || c.stratum_count > N)
    return false;
  return s.struct_size == sizeof(s) && s.abi_version == 173 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.cycle_count == c.cycle_count && s.stratum_count == c.stratum_count &&
         s.evaluation_id == c.evaluation_id && s.manifest_id == c.manifest_id &&
         !c.training_causality_proven && !c.future_persistence_proven &&
         !c.arbitrary_environment_generalization_proven &&
         !c.general_robotics_competence_proven && !c.safety_proven &&
         !c.execution_authorized && !s.training_causality_proven &&
         !s.future_persistence_proven &&
         !s.arbitrary_environment_generalization_proven &&
         !s.general_robotics_competence_proven && !s.safety_proven &&
         !s.execution_authorized;
}
void fill(const wm_cross_cycle_evidence_nonreuse_certificate &c,
          wm_cross_cycle_evidence_nonreuse_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 174;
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
  s.policy_satisfied_stratum_count = c.policy_satisfied_stratum_count;
  s.policy_failed_stratum_count = c.policy_failed_stratum_count;
  s.replayed_unit_count = c.replayed_unit_count;
  s.qualified_persistent_stratum_count = c.qualified_persistent_stratum_count;
  s.canonical_lineage_order = c.canonical_lineage_order;
  s.cycle_binding_complete = c.cycle_binding_complete;
  s.exact_nonreuse_arithmetic = c.exact_nonreuse_arithmetic;
  s.family_nonreuse_policy_satisfied = c.family_nonreuse_policy_satisfied;
  s.valid_positive_nonreuse = c.valid_positive_nonreuse;
  s.valid_negative_nonreuse = c.valid_negative_nonreuse;
  s.audit_id = c.audit_id;
  s.trajectory_evaluation_id = c.trajectory_evaluation_id;
  s.trajectory_manifest_id = c.trajectory_manifest_id;
  s.acquisition_manifest_id = c.acquisition_manifest_id;
  s.nonreuse_policy_id = c.nonreuse_policy_id;
}
} // namespace
extern "C" uint32_t wm_audit_cross_cycle_evidence_nonreuse(
    const wm_cross_cycle_evidence_nonreuse_request *r,
    wm_cross_cycle_evidence_nonreuse_certificate *out,
    wm_cross_cycle_evidence_nonreuse_summary *summary) {
  if (!r || !out || !summary || !r->trajectory_certificate ||
      !r->trajectory_summary || !r->trajectory_manifest ||
      !r->acquisition_manifest || !r->policy)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 174 ||
      r->proposal_only != 1 || !r->audit_revision ||
      !r->certificate_unit_capacity || r->certificate_unit_capacity > U ||
      !r->certificate_stratum_capacity || r->certificate_stratum_capacity > N ||
      !r->expected_unit_count || r->expected_unit_count > U || r->reserved0 ||
      !r->audit_evidence_hash || !r->audit_id || !r->audit_provenance_hash ||
      !r->expected_trajectory_certificate_identity ||
      !r->expected_trajectory_summary_identity ||
      !r->expected_trajectory_manifest_identity ||
      !r->expected_acquisition_manifest_identity ||
      !r->expected_policy_identity || !r->expected_policy_semantics_identity)
    return INVALID;
  const void *inputs[] = {r,
                          r->trajectory_certificate,
                          r->trajectory_summary,
                          r->trajectory_manifest,
                          r->acquisition_manifest,
                          r->policy};
  const size_t sizes[] = {sizeof(*r),
                          sizeof(*r->trajectory_certificate),
                          sizeof(*r->trajectory_summary),
                          sizeof(*r->trajectory_manifest),
                          sizeof(*r->acquisition_manifest),
                          sizeof(*r->policy)};
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (uint32_t i = 0; i < 6; ++i)
    if (overlap(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlap(summary, sizeof(*summary), inputs[i], sizes[i]))
      return ALIAS;
  const auto &t = *r->trajectory_certificate;
  const auto &ts = *r->trajectory_summary;
  const auto &tm = *r->trajectory_manifest;
  const auto &am = *r->acquisition_manifest;
  const auto &p = *r->policy;
  if (!trajectory_ok(t, ts) ||
      cid(&t, sizeof(t)) != r->expected_trajectory_certificate_identity ||
      cid(&ts, sizeof(ts)) != r->expected_trajectory_summary_identity ||
      cid(&tm, sizeof(tm)) != r->expected_trajectory_manifest_identity ||
      t.manifest_identity != r->expected_trajectory_manifest_identity)
    return INVALID;
  if (tm.struct_size != sizeof(tm) || tm.abi_version != 173 ||
      tm.proposal_only != 1 || !tm.manifest_revision ||
      tm.cycle_count != t.cycle_count || tm.stratum_count != t.stratum_count ||
      tm.minimum_persistence_cycles != t.minimum_persistence_cycles ||
      tm.reserved0 || tm.manifest_id != t.manifest_id || !tm.sealing_identity)
    return INVALID;
  if (am.struct_size != sizeof(am) || am.abi_version != 174 ||
      am.proposal_only != 1 || !am.manifest_revision || !am.unit_count ||
      am.unit_count != r->expected_unit_count || am.unit_count > U ||
      am.cycle_count != t.cycle_count || am.stratum_count != t.stratum_count ||
      am.reserved0 || !am.manifest_evidence_hash || !am.manifest_id ||
      !am.manifest_provenance_hash || !am.sealing_identity ||
      cid(&am, sizeof(am)) != r->expected_acquisition_manifest_identity)
    return INVALID;
  if (p.struct_size != sizeof(p) || p.abi_version != 174 ||
      p.proposal_only != 1 || !p.policy_revision ||
      p.stratum_count != t.stratum_count || p.reserved0 || p.reserved1 ||
      p.reserved2 || !p.policy_evidence_hash || !p.policy_id ||
      !p.policy_provenance_hash || !p.sealing_identity ||
      cid(&p, sizeof(p)) != r->expected_policy_identity ||
      cid(p.strata, sizeof(p.strata)) != r->expected_policy_semantics_identity)
    return INVALID;
  for (uint32_t i = 0; i < p.stratum_count; ++i) {
    const auto &q = p.strata[i];
    if (q.canonical_index != i || q.novelty_mask != t.rows[i].novelty_mask ||
        !q.required_layer_mask ||
        (q.required_layer_mask & ~WM_EVIDENCE_LAYER_ALL) ||
        !q.minimum_new_units_per_cycle || q.require_new_unit > 1 ||
        q.require_new_session > 1 || q.require_new_endpoint > 1 ||
        q.require_new_receipt > 1 || q.allow_stable_source_domain > 1 ||
        q.allow_stable_embodiment > 1 || q.reserved0 || q.reserved1)
      return INVALID;
  }
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 174;
  c.accepted = 1;
  c.audit_revision = r->audit_revision;
  c.unit_count = am.unit_count;
  c.cycle_count = am.cycle_count;
  c.stratum_count = am.stratum_count;
  c.audit_evidence_hash = r->audit_evidence_hash;
  c.audit_id = r->audit_id;
  c.audit_provenance_hash = r->audit_provenance_hash;
  c.trajectory_certificate_identity =
      r->expected_trajectory_certificate_identity;
  c.trajectory_evaluation_id = t.evaluation_id;
  c.trajectory_manifest_identity = r->expected_trajectory_manifest_identity;
  c.trajectory_manifest_id = tm.manifest_id;
  c.acquisition_manifest_identity = r->expected_acquisition_manifest_identity;
  c.acquisition_manifest_id = am.manifest_id;
  c.nonreuse_policy_identity = r->expected_policy_identity;
  c.nonreuse_policy_id = p.policy_id;
  c.sealing_identity = am.sealing_identity;
  if (am.unit_count > r->certificate_unit_capacity ||
      am.stratum_count > r->certificate_stratum_capacity)
    c.abstention_reason = 2;
  bool unavailable = false;
  uint32_t previous_cycle = 0, previous_stratum = 0;
  for (uint32_t k = 0; k < am.unit_count; ++k) {
    const auto &u = am.units[k];
    if (u.canonical_index != k || u.cycle_index >= am.cycle_count ||
        u.stratum_index >= am.stratum_count ||
        u.novelty_mask != t.rows[u.stratum_index].novelty_mask ||
        !u.evidence_layer_mask ||
        (u.evidence_layer_mask & ~WM_EVIDENCE_LAYER_ALL) ||
        u.lineage_available > 1 || u.reserved0 || u.reserved1 ||
        u.cycle_id != tm.cycles[u.cycle_index].cycle_id ||
        !u.acquisition_time ||
        u.acquisition_time > tm.cycles[u.cycle_index].evaluation_time ||
        !u.unit_identity || !u.source_domain_id || !u.acquisition_session_id ||
        !u.endpoint_id || !u.receipt_id || !u.embodiment_instance_id)
      return INVALID;
    if (k && (u.cycle_index < previous_cycle ||
              (u.cycle_index == previous_cycle &&
               u.stratum_index < previous_stratum)))
      return INVALID;
    for (uint32_t j = 0; j < k; ++j)
      if (am.units[j].cycle_index == u.cycle_index &&
          am.units[j].stratum_index == u.stratum_index &&
          am.units[j].unit_identity == u.unit_identity)
        return INVALID;
    previous_cycle = u.cycle_index;
    previous_stratum = u.stratum_index;
    unavailable = unavailable || !u.lineage_available;
  }
  if (!c.abstention_reason && unavailable)
    c.abstention_reason = 1;
  if (!c.abstention_reason) {
    uint32_t failed = 0;
    for (uint32_t s = 0; s < am.stratum_count; ++s) {
      auto &z = c.results[s];
      const auto &policy = p.strata[s];
      z.canonical_index = s;
      z.novelty_mask = t.rows[s].novelty_mask;
      bool ok = true;
      for (uint32_t cycle = 0; cycle < am.cycle_count; ++cycle) {
        uint32_t new_in_cycle = 0, layers = 0, rows = 0;
        for (uint32_t k = 0; k < am.unit_count; ++k) {
          const auto &u = am.units[k];
          if (u.stratum_index != s || u.cycle_index != cycle)
            continue;
          ++rows;
          ++z.total_unit_count;
          layers |= u.evidence_layer_mask;
          bool unit_reused = false, session_reused = false,
               endpoint_reused = false, receipt_reused = false,
               source_reused = false, embodiment_reused = false;
          for (uint32_t j = 0; j < k; ++j) {
            const auto &v = am.units[j];
            if (v.stratum_index != s || v.cycle_index >= cycle)
              continue;
            unit_reused = unit_reused || v.unit_identity == u.unit_identity;
            session_reused = session_reused || v.acquisition_session_id ==
                                                   u.acquisition_session_id;
            endpoint_reused = endpoint_reused || v.endpoint_id == u.endpoint_id;
            receipt_reused = receipt_reused || v.receipt_id == u.receipt_id;
            source_reused =
                source_reused || v.source_domain_id == u.source_domain_id;
            embodiment_reused =
                embodiment_reused ||
                v.embodiment_instance_id == u.embodiment_instance_id;
          }
          if (unit_reused) {
            ++z.reused_unit_count;
            ++c.replayed_unit_count;
          } else {
            ++z.unique_unit_count;
            ++z.newly_acquired_unit_count;
            ++new_in_cycle;
          }
          if (session_reused)
            ++z.reused_session_count;
          if (endpoint_reused)
            ++z.reused_endpoint_count;
          if (receipt_reused)
            ++z.reused_receipt_count;
          if (source_reused)
            ++z.stable_source_recurrence_count;
          if (embodiment_reused)
            ++z.stable_embodiment_recurrence_count;
          if ((policy.require_new_unit && unit_reused) ||
              (policy.require_new_session && session_reused) ||
              (policy.require_new_endpoint && endpoint_reused) ||
              (policy.require_new_receipt && receipt_reused) ||
              (!policy.allow_stable_source_domain && source_reused) ||
              (!policy.allow_stable_embodiment && embodiment_reused))
            ok = false;
        }
        if (!rows ||
            (layers & policy.required_layer_mask) !=
                policy.required_layer_mask ||
            new_in_cycle < policy.minimum_new_units_per_cycle)
          ok = false;
      }
      z.every_cycle_covered = 1;
      z.policy_satisfied = ok;
      z.trajectory_persistent = t.rows[s].persistently_closed;
      z.nonreuse_qualified_persistence = ok && z.trajectory_persistent;
      if (ok)
        ++c.policy_satisfied_stratum_count;
      else
        c.failure_indices[failed++] = s;
      if (z.nonreuse_qualified_persistence)
        ++c.qualified_persistent_stratum_count;
      ++c.evaluated_stratum_count;
    }
    c.policy_failed_stratum_count = failed;
    c.evaluated_unit_count = am.unit_count;
    c.canonical_lineage_order = 1;
    c.cycle_binding_complete = 1;
    c.exact_nonreuse_arithmetic = 1;
    c.family_nonreuse_policy_satisfied = !failed;
    c.valid_positive_nonreuse = !failed;
    c.valid_negative_nonreuse = failed ? 1u : 0u;
  }
  if (!c.abstention_reason) {
    for (uint32_t stratum = 0; stratum < am.stratum_count; ++stratum) {
      bool covered = true;
      for (uint32_t cycle = 0; cycle < am.cycle_count; ++cycle) {
        uint32_t rows = 0, layers = 0;
        for (uint32_t k = 0; k < am.unit_count; ++k) {
          const auto &u = am.units[k];
          if (u.stratum_index == stratum && u.cycle_index == cycle) {
            ++rows;
            layers |= u.evidence_layer_mask;
          }
        }
        const auto &policy = p.strata[stratum];
        if (!rows ||
            (layers & policy.required_layer_mask) != policy.required_layer_mask)
          covered = false;
      }
      c.results[stratum].every_cycle_covered = covered;
    }
  }
  if (c.abstention_reason) {
    c.status = 2;
    c.abstained = 1;
  } else {
    c.status = 1;
    c.complete = 1;
  }
  wm_cross_cycle_evidence_nonreuse_summary s{};
  fill(c, s);
  *out = c;
  *summary = s;
  return 0;
}
