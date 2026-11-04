#include "worldmodel_persistent_evidence_physical_context_reconstruction.h"
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_persistent_evidence_physical_context_reconstruction_certificate
    scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool valid_sensitivity_summary(
    const wm_persistence_threshold_sensitivity_audit_certificate &c,
    const wm_persistence_threshold_sensitivity_audit_summary &s) {
  return s.struct_size == sizeof(s) && s.abi_version == 145 && s.status == 1 &&
         s.accepted == 1 && s.complete == 1 && s.proposal_only == 1 &&
         s.cycle_count == c.cycle_count && s.stratum_count == c.stratum_count &&
         s.evaluated_threshold_count == c.evaluated_threshold_count &&
         s.minimum_threshold == c.minimum_threshold &&
         s.maximum_threshold == c.maximum_threshold &&
         s.always_qualified_count == c.always_qualified_count &&
         s.threshold_sensitive_count == c.threshold_sensitive_count &&
         s.never_qualified_count == c.never_qualified_count &&
         s.collection_passing_threshold_count ==
             c.collection_passing_threshold_count &&
         s.collection_strictest_passing_threshold ==
             c.collection_strictest_passing_threshold &&
         s.collection_qualification_change_count ==
             c.collection_qualification_change_count &&
         s.monotonicity_verified == c.monotonicity_verified &&
         !s.threshold_optimality_proven && !s.convergence_proven &&
         !s.permanent_future_closure_proven && !s.causal_improvement_proven &&
         !s.independence_proven && !s.representative_domains_proven &&
         !s.future_stability_proven && !s.model_adequacy_proven &&
         !s.collection_authorized && !s.scheduling_authorized &&
         !s.data_write_authorized && !s.controller_authorized &&
         !s.runtime_active && !s.hardware_approved && !s.execution_authorized &&
         !s.policy_authorized && !s.safety_authorized &&
         s.audit_id == c.audit_id &&
         s.trajectory_audit_id == c.trajectory_audit_id &&
         s.sensitivity_policy_id == c.sensitivity_policy_id;
}
} // namespace

extern "C" uint32_t wm_reconstruct_persistent_evidence_physical_context(
    const wm_persistent_evidence_physical_context_reconstruction_request *q,
    wm_persistent_evidence_physical_context_reconstruction_certificate *out,
    wm_persistent_evidence_physical_context_reconstruction_summary *summary) {
  if (!q || !out || !summary || !q->sensitivity || !q->sensitivity_summary ||
      !q->trajectory || !q->trajectory_summary || !q->latest_gate ||
      !q->source_audit)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->sensitivity, sizeof(*q->sensitivity)) ||
      overlaps(summary, sizeof(*summary), q->sensitivity,
               sizeof(*q->sensitivity)) ||
      overlaps(out, sizeof(*out), q->sensitivity_summary,
               sizeof(*q->sensitivity_summary)) ||
      overlaps(summary, sizeof(*summary), q->sensitivity_summary,
               sizeof(*q->sensitivity_summary)) ||
      overlaps(out, sizeof(*out), q->trajectory, sizeof(*q->trajectory)) ||
      overlaps(summary, sizeof(*summary), q->trajectory,
               sizeof(*q->trajectory)) ||
      overlaps(out, sizeof(*out), q->trajectory_summary,
               sizeof(*q->trajectory_summary)) ||
      overlaps(summary, sizeof(*summary), q->trajectory_summary,
               sizeof(*q->trajectory_summary)) ||
      overlaps(out, sizeof(*out), q->latest_gate, sizeof(*q->latest_gate)) ||
      overlaps(summary, sizeof(*summary), q->latest_gate,
               sizeof(*q->latest_gate)) ||
      overlaps(out, sizeof(*out), q->source_audit, sizeof(*q->source_audit)) ||
      overlaps(summary, sizeof(*summary), q->source_audit,
               sizeof(*q->source_audit)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 146 ||
      q->proposal_only != 1 || !q->reconstruction_revision || q->reserved0 ||
      q->reserved1 || q->reserved2 || q->reserved3 ||
      !q->reconstruction_evidence_hash || !q->reconstruction_id ||
      !q->reconstruction_provenance_hash || !q->expected_sensitivity_identity ||
      !q->expected_trajectory_identity || !q->expected_latest_gate_identity ||
      !q->expected_source_audit_identity)
    return INVALID;
  const auto &sen = *q->sensitivity;
  const auto &tr = *q->trajectory;
  const auto &g = *q->latest_gate;
  const auto &a = *q->source_audit;
  uint64_t si = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&sen), sizeof(sen)),
           ti = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&tr), sizeof(tr)),
           gi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&g), sizeof(g)),
           ai = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&a), sizeof(a));
  if (!si || !ti || !gi || !ai || si != q->expected_sensitivity_identity ||
      ti != q->expected_trajectory_identity ||
      gi != q->expected_latest_gate_identity ||
      ai != q->expected_source_audit_identity ||
      !valid_sensitivity_summary(sen, *q->sensitivity_summary))
    return INVALID;
  wm_persistence_threshold_sensitivity_audit_request sr{};
  sr.struct_size = sizeof(sr);
  sr.abi_version = 145;
  sr.proposal_only = 1;
  sr.audit_revision = sen.audit_revision;
  sr.audit_evidence_hash = sen.audit_evidence_hash;
  sr.audit_id = sen.audit_id;
  sr.audit_provenance_hash = sen.audit_provenance_hash;
  sr.expected_trajectory_identity = ti;
  sr.expected_policy_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&sen.policy), sizeof(sen.policy));
  sr.trajectory = &tr;
  sr.trajectory_summary = q->trajectory_summary;
  sr.policy = &sen.policy;
  wm_persistence_threshold_sensitivity_audit_certificate rebuilt_s{};
  wm_persistence_threshold_sensitivity_audit_summary rebuilt_ss{};
  if (!sr.expected_policy_identity ||
      wm_audit_persistence_threshold_sensitivity(&sr, &rebuilt_s,
                                                 &rebuilt_ss) != 0 ||
      std::memcmp(&rebuilt_s, &sen, sizeof(sen)) != 0 ||
      std::memcmp(&rebuilt_ss, q->sensitivity_summary, sizeof(rebuilt_ss)) !=
          0 ||
      sen.trajectory_identity != ti)
    return INVALID;
  if (!tr.cycle_count || tr.gate_identities[tr.cycle_count - 1] != gi)
    return INVALID;
  uint64_t gate_policy_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&g.policy), sizeof(g.policy));
  wm_declared_source_diversity_sufficiency_gate_request gr{};
  gr.struct_size = sizeof(gr);
  gr.abi_version = 140;
  gr.proposal_only = 1;
  gr.gate_revision = g.gate_revision;
  gr.gate_evidence_hash = g.gate_evidence_hash;
  gr.gate_id = g.gate_id;
  gr.gate_provenance_hash = g.gate_provenance_hash;
  gr.expected_audit_identity = ai;
  gr.expected_policy_identity = gate_policy_identity;
  gr.audit = &a;
  gr.policy = &g.policy;
  wm_declared_source_diversity_sufficiency_gate_certificate rebuilt_g{};
  wm_declared_source_diversity_sufficiency_gate_summary rebuilt_gs{};
  if (!gate_policy_identity ||
      wm_apply_declared_source_diversity_gate(&gr, &rebuilt_g, &rebuilt_gs) !=
          0 ||
      std::memcmp(&rebuilt_g, &g, sizeof(g)) != 0 || g.audit_identity != ai ||
      g.audit_id != a.audit_id || g.stratum_count != a.stratum_count)
    return INVALID;
  for (uint32_t i = 0; i < g.stratum_count; ++i) {
    const wm_source_dependent_coverage_stratum *x = nullptr;
    for (uint32_t j = 0; j < a.stratum_count; ++j)
      if (a.strata[j].coverage.regime_key_identity ==
          g.strata[i].regime_key_identity) {
        if (x)
          return INVALID;
        x = &a.strata[j];
      }
    if (!x || std::memcmp(x, &g.strata[i].inherited, sizeof(*x)) != 0)
      return INVALID;
  }
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 146;
  c.accepted = 1;
  c.status = 1;
  c.complete = 1;
  c.reconstruction_revision = q->reconstruction_revision;
  c.cycle_count = tr.cycle_count;
  c.stratum_count = sen.stratum_count;
  c.evaluated_threshold_count = sen.evaluated_threshold_count;
  c.minimum_threshold = sen.minimum_threshold;
  c.maximum_threshold = sen.maximum_threshold;
  c.sensitivity_replayed = c.sensitivity_summary_match =
      c.trajectory_identity_match = c.latest_gate_replayed =
          c.latest_gate_is_final = c.source_audit_identity_match =
              c.inherited_strata_match = c.physical_context_recovered = 1;
  c.persistent_collection_at_any_threshold =
      sen.collection_passing_threshold_count > 0;
  c.reconstruction_evidence_hash = q->reconstruction_evidence_hash;
  c.reconstruction_id = q->reconstruction_id;
  c.reconstruction_provenance_hash = q->reconstruction_provenance_hash;
  c.sensitivity_identity = si;
  c.sensitivity_audit_id = sen.audit_id;
  c.trajectory_identity = ti;
  c.trajectory_audit_id = tr.audit_id;
  c.latest_gate_identity = gi;
  c.latest_gate_id = g.gate_id;
  c.source_audit_identity = ai;
  c.source_audit_id = a.audit_id;
  c.embodiment_id = a.embodiment_id;
  c.action_space_id = a.action_space_id;
  c.clock_domain_id = a.clock_domain_id;
  c.calibration_identity = a.calibration_identity;
  c.final_evaluation_partition_id = a.final_evaluation_partition_id;
  c.source_diversity_policy_identity = g.policy_identity;
  c.source_diversity_policy_id = g.policy_id;
  std::memcpy(c.evaluated_thresholds, sen.evaluated_thresholds,
              sizeof(c.evaluated_thresholds));
  std::memcpy(c.collection_qualified_by_threshold,
              sen.collection_qualified_by_threshold,
              sizeof(c.collection_qualified_by_threshold));
  std::memcpy(c.results, sen.results, sizeof(c.results));
  if (!c.embodiment_id || !c.action_space_id || !c.clock_domain_id ||
      !c.calibration_identity || !c.final_evaluation_partition_id)
    return INVALID;
  wm_persistent_evidence_physical_context_reconstruction_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 146;
  s.status = 1;
  s.accepted = 1;
  s.complete = 1;
  s.proposal_only = 1;
  s.cycle_count = c.cycle_count;
  s.stratum_count = c.stratum_count;
  s.evaluated_threshold_count = c.evaluated_threshold_count;
  s.minimum_threshold = c.minimum_threshold;
  s.maximum_threshold = c.maximum_threshold;
  s.physical_context_recovered = 1;
  s.persistent_collection_at_any_threshold =
      c.persistent_collection_at_any_threshold;
  s.reconstruction_id = c.reconstruction_id;
  s.sensitivity_audit_id = c.sensitivity_audit_id;
  s.trajectory_audit_id = c.trajectory_audit_id;
  s.latest_gate_id = c.latest_gate_id;
  s.source_audit_id = c.source_audit_id;
  s.embodiment_id = c.embodiment_id;
  s.action_space_id = c.action_space_id;
  s.clock_domain_id = c.clock_domain_id;
  s.calibration_identity = c.calibration_identity;
  s.final_evaluation_partition_id = c.final_evaluation_partition_id;
  *out = c;
  *summary = s;
  return 0;
}
