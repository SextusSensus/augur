#include "worldmodel_persistence_threshold_sensitivity_audit.h"
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_persistence_threshold_sensitivity_audit_certificate scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
} // namespace

extern "C" uint32_t wm_audit_persistence_threshold_sensitivity(
    const wm_persistence_threshold_sensitivity_audit_request *q,
    wm_persistence_threshold_sensitivity_audit_certificate *out,
    wm_persistence_threshold_sensitivity_audit_summary *summary) {
  if (!q || !out || !summary || !q->trajectory || !q->trajectory_summary ||
      !q->policy)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->trajectory, sizeof(*q->trajectory)) ||
      overlaps(summary, sizeof(*summary), q->trajectory,
               sizeof(*q->trajectory)) ||
      overlaps(out, sizeof(*out), q->trajectory_summary,
               sizeof(*q->trajectory_summary)) ||
      overlaps(summary, sizeof(*summary), q->trajectory_summary,
               sizeof(*q->trajectory_summary)) ||
      overlaps(out, sizeof(*out), q->policy, sizeof(*q->policy)) ||
      overlaps(summary, sizeof(*summary), q->policy, sizeof(*q->policy)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 145 ||
      q->proposal_only != 1 || !q->audit_revision || q->reserved0 ||
      q->reserved1 || q->reserved2 || q->reserved3 || !q->audit_evidence_hash ||
      !q->audit_id || !q->audit_provenance_hash ||
      !q->expected_trajectory_identity || !q->expected_policy_identity)
    return INVALID;
  const auto &t = *q->trajectory;
  const auto &p = *q->policy;
  if (p.struct_size != sizeof(p) || p.abi_version != 145 ||
      p.proposal_only != 1 || !p.policy_revision || p.minimum_threshold < 2 ||
      p.maximum_threshold < p.minimum_threshold ||
      p.maximum_threshold > WM_MAX_DEFICIT_AUDIT_CYCLES ||
      p.maximum_threshold > t.cycle_count || p.require_no_reopening != 1 ||
      p.reserved0 || !p.policy_evidence_hash || !p.policy_id ||
      !p.policy_provenance_hash)
    return INVALID;
  uint32_t n = p.maximum_threshold - p.minimum_threshold + 1;
  if (!n || n > WM_MAX_PERSISTENCE_THRESHOLDS)
    return INVALID;
  uint64_t ti = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&t), sizeof(t)),
           pi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&p), sizeof(p));
  if (!ti || !pi || ti != q->expected_trajectory_identity ||
      pi != q->expected_policy_identity)
    return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 145;
  c.accepted = 1;
  c.status = 1;
  c.complete = 1;
  c.audit_revision = q->audit_revision;
  c.cycle_count = t.cycle_count;
  c.stratum_count = t.stratum_count;
  c.evaluated_threshold_count = n;
  c.minimum_threshold = p.minimum_threshold;
  c.maximum_threshold = p.maximum_threshold;
  c.audit_evidence_hash = q->audit_evidence_hash;
  c.audit_id = q->audit_id;
  c.audit_provenance_hash = q->audit_provenance_hash;
  c.trajectory_identity = ti;
  c.trajectory_audit_id = t.audit_id;
  c.sensitivity_policy_identity = pi;
  c.sensitivity_policy_id = p.policy_id;
  c.source_diversity_policy_identity = t.policy_identity;
  c.source_diversity_policy_id = t.policy_id;
  c.policy = p;
  for (uint32_t i = 0; i < t.stratum_count; ++i) {
    c.results[i].regime_key_identity = t.trajectories[i].regime_key_identity;
    c.results[i].evaluated_threshold_count = n;
    c.results[i].source_trajectory_class = t.trajectories[i].trajectory_class;
  }
  for (uint32_t j = 0; j < n; ++j) {
    uint32_t threshold = p.minimum_threshold + j;
    c.evaluated_thresholds[j] = threshold;
    wm_declared_persistent_closure_policy pp{};
    pp.struct_size = sizeof(pp);
    pp.abi_version = 144;
    pp.proposal_only = 1;
    pp.policy_revision = p.policy_revision;
    pp.minimum_qualified_suffix_cycles = threshold;
    pp.require_no_reopening = 1;
    pp.policy_evidence_hash = p.policy_evidence_hash;
    pp.policy_id = p.policy_id;
    pp.policy_provenance_hash = p.policy_provenance_hash;
    uint64_t ppi = wm_certificate_content_id(
        reinterpret_cast<const unsigned char *>(&pp), sizeof(pp));
    if (!ppi)
      return INVALID;
    wm_declared_persistent_closure_gate_request r{};
    r.struct_size = sizeof(r);
    r.abi_version = 144;
    r.proposal_only = 1;
    r.gate_revision = q->audit_revision;
    r.gate_evidence_hash = q->audit_evidence_hash;
    r.gate_id = q->audit_id;
    r.gate_provenance_hash = q->audit_provenance_hash;
    r.expected_trajectory_identity = ti;
    r.expected_policy_identity = ppi;
    r.trajectory = &t;
    r.trajectory_summary = q->trajectory_summary;
    r.policy = &pp;
    wm_declared_persistent_closure_gate_certificate gate{};
    wm_declared_persistent_closure_gate_summary gs{};
    if (wm_apply_declared_persistent_closure_gate(&r, &gate, &gs) != 0)
      return INVALID;
    uint64_t gi = wm_certificate_content_id(
        reinterpret_cast<const unsigned char *>(&gate), sizeof(gate));
    if (!gi)
      return INVALID;
    c.persistence_gate_identities[j] = gi;
    c.collection_qualified_by_threshold[j] = gate.collection_qualified;
    if (gate.collection_qualified) {
      ++c.collection_passing_threshold_count;
      c.collection_strictest_passing_threshold = threshold;
    }
    if (j && c.collection_qualified_by_threshold[j] !=
                 c.collection_qualified_by_threshold[j - 1])
      ++c.collection_qualification_change_count;
    if (j && c.collection_qualified_by_threshold[j] >
                 c.collection_qualified_by_threshold[j - 1])
      return INVALID;
    for (uint32_t i = 0; i < t.stratum_count; ++i) {
      auto &x = c.results[i];
      const auto &g = gate.results[i];
      if (g.regime_key_identity != x.regime_key_identity)
        return INVALID;
      x.qualification_by_threshold[j] = g.qualified;
      x.disposition_by_threshold[j] = g.disposition;
      x.observed_qualified_suffix_cycles = g.observed_qualified_suffix_cycles;
      if (g.qualified) {
        ++x.passing_threshold_count;
        x.strictest_passing_threshold = threshold;
      }
      if (j && x.qualification_by_threshold[j] !=
                   x.qualification_by_threshold[j - 1])
        ++x.qualification_change_count;
      if (j &&
          x.qualification_by_threshold[j] > x.qualification_by_threshold[j - 1])
        return INVALID;
    }
  }
  for (uint32_t i = 0; i < t.stratum_count; ++i) {
    const auto &x = c.results[i];
    if (x.passing_threshold_count == n)
      ++c.always_qualified_count;
    else if (x.passing_threshold_count)
      ++c.threshold_sensitive_count;
    else
      ++c.never_qualified_count;
  }
  c.source_trajectory_valid = c.source_summary_match =
      c.every_threshold_replayed = c.monotonicity_verified = 1;
  wm_persistence_threshold_sensitivity_audit_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 145;
  s.status = 1;
  s.accepted = 1;
  s.complete = 1;
  s.proposal_only = 1;
  s.cycle_count = c.cycle_count;
  s.stratum_count = c.stratum_count;
  s.evaluated_threshold_count = n;
  s.minimum_threshold = c.minimum_threshold;
  s.maximum_threshold = c.maximum_threshold;
  s.always_qualified_count = c.always_qualified_count;
  s.threshold_sensitive_count = c.threshold_sensitive_count;
  s.never_qualified_count = c.never_qualified_count;
  s.collection_passing_threshold_count = c.collection_passing_threshold_count;
  s.collection_strictest_passing_threshold =
      c.collection_strictest_passing_threshold;
  s.collection_qualification_change_count =
      c.collection_qualification_change_count;
  s.monotonicity_verified = 1;
  s.audit_id = c.audit_id;
  s.trajectory_audit_id = c.trajectory_audit_id;
  s.sensitivity_policy_id = c.sensitivity_policy_id;
  *out = c;
  *summary = s;
  return 0;
}
