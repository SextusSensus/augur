#include "worldmodel_multicycle_deficit_trajectory_audit.h"
#include <cstring>
#include <limits>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_multicycle_deficit_trajectory_audit_certificate scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
uint64_t sum_deficits(const wm_source_diversity_stratum_result &r) {
  uint64_t v[6] = {r.observation_deficit,
                   r.environment_deficit,
                   r.session_deficit,
                   r.platform_deficit,
                   r.acquisition_domain_deficit,
                   r.device_or_source_deficit},
           s = 0;
  for (uint64_t x : v) {
    if (x > std::numeric_limits<uint64_t>::max() - s)
      return std::numeric_limits<uint64_t>::max();
    s += x;
  }
  return s;
}
uint32_t coverage_failures(const wm_source_diversity_stratum_result &r) {
  return static_cast<uint32_t>(!r.marginal_coverage_pass) +
         static_cast<uint32_t>(!r.simultaneous_coverage_pass);
}
const wm_source_diversity_stratum_result *
find(const wm_declared_source_diversity_sufficiency_gate_certificate &g,
     uint64_t key) {
  const wm_source_diversity_stratum_result *r = nullptr;
  for (uint32_t i = 0; i < g.stratum_count; ++i)
    if (g.strata[i].regime_key_identity == key) {
      if (r)
        return nullptr;
      r = &g.strata[i];
    }
  return r;
}
} // namespace

extern "C" uint32_t wm_audit_multicycle_deficit_trajectory(
    const wm_multicycle_deficit_trajectory_audit_request *q,
    wm_multicycle_deficit_trajectory_audit_certificate *out,
    wm_multicycle_deficit_trajectory_audit_summary *summary) {
  if (!q || !out || !summary || !q->gates || !q->prior_manifests ||
      !q->adjacent_closures)
    return INVALID;
  if (q->struct_size != sizeof(*q) || q->abi_version != 143 ||
      q->proposal_only != 1 || !q->audit_revision || q->cycle_count < 3 ||
      q->cycle_count > WM_MAX_DEFICIT_AUDIT_CYCLES || q->reserved0 ||
      q->reserved1 || q->reserved2 || !q->audit_evidence_hash || !q->audit_id ||
      !q->audit_provenance_hash)
    return INVALID;
  uint32_t cycles = q->cycle_count, pairs = cycles - 1;
  size_t gn = static_cast<size_t>(cycles) * sizeof(*q->gates),
         pn = static_cast<size_t>(pairs) * sizeof(*q->prior_manifests),
         cn = static_cast<size_t>(pairs) * sizeof(*q->adjacent_closures);
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->gates, gn) ||
      overlaps(summary, sizeof(*summary), q->gates, gn) ||
      overlaps(out, sizeof(*out), q->prior_manifests, pn) ||
      overlaps(summary, sizeof(*summary), q->prior_manifests, pn) ||
      overlaps(out, sizeof(*out), q->adjacent_closures, cn) ||
      overlaps(summary, sizeof(*summary), q->adjacent_closures, cn))
    return ALIAS;
  for (uint32_t i = 0; i < WM_MAX_DEFICIT_AUDIT_CYCLES; ++i)
    if ((i < cycles) != static_cast<bool>(q->expected_gate_identities[i]))
      return INVALID;
  for (uint32_t i = 0; i < WM_MAX_DEFICIT_AUDIT_CYCLES - 1; ++i)
    if ((i < pairs) != static_cast<bool>(q->expected_manifest_identities[i]) ||
        (i < pairs) != static_cast<bool>(q->expected_closure_identities[i]))
      return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 143;
  c.accepted = 1;
  c.status = 1;
  c.complete = 1;
  c.audit_revision = q->audit_revision;
  c.cycle_count = cycles;
  c.adjacent_pair_count = pairs;
  c.audit_evidence_hash = q->audit_evidence_hash;
  c.audit_id = q->audit_id;
  c.audit_provenance_hash = q->audit_provenance_hash;
  for (uint32_t i = 0; i < cycles; ++i) {
    const auto &g = q->gates[i];
    uint64_t gi = wm_certificate_content_id(
        reinterpret_cast<const unsigned char *>(&g), sizeof(g));
    if (!gi || gi != q->expected_gate_identities[i])
      return INVALID;
    c.gate_identities[i] = gi;
    c.gate_ids[i] = g.gate_id;
    if (i == 0) {
      c.stratum_count = g.stratum_count;
      c.policy_identity = g.policy_identity;
      c.policy_id = g.policy_id;
    } else if (g.stratum_count != c.stratum_count ||
               g.policy_identity != c.policy_identity ||
               g.policy_id != c.policy_id ||
               std::memcmp(&g.policy, &q->gates[0].policy, sizeof(g.policy)) !=
                   0)
      return INVALID;
  }
  for (uint32_t i = 0; i < pairs; ++i) {
    const auto &m = q->prior_manifests[i];
    const auto &x = q->adjacent_closures[i];
    uint64_t mi = wm_certificate_content_id(
                 reinterpret_cast<const unsigned char *>(&m), sizeof(m)),
             xi = wm_certificate_content_id(
                 reinterpret_cast<const unsigned char *>(&x), sizeof(x));
    if (!mi || !xi || mi != q->expected_manifest_identities[i] ||
        xi != q->expected_closure_identities[i])
      return INVALID;
    wm_evidence_deficit_closure_audit_request r{};
    r.struct_size = sizeof(r);
    r.abi_version = 142;
    r.proposal_only = 1;
    r.audit_revision = x.audit_revision;
    r.audit_evidence_hash = x.audit_evidence_hash;
    r.audit_id = x.audit_id;
    r.audit_provenance_hash = x.audit_provenance_hash;
    r.expected_prior_manifest_identity = mi;
    r.expected_prior_gate_identity = c.gate_identities[i];
    r.expected_later_gate_identity = c.gate_identities[i + 1];
    r.prior_manifest = &m;
    r.prior_gate = &q->gates[i];
    r.later_gate = &q->gates[i + 1];
    wm_evidence_deficit_closure_audit_certificate rebuilt{};
    wm_evidence_deficit_closure_audit_summary s{};
    if (wm_audit_evidence_deficit_closure(&r, &rebuilt, &s) != 0 ||
        std::memcmp(&rebuilt, &x, sizeof(x)) != 0)
      return INVALID;
    c.closure_identities[i] = xi;
    c.closure_ids[i] = x.audit_id;
  }
  c.all_pairs_replayed = c.policy_match = c.regime_key_set_match = 1;
  for (uint32_t st = 0; st < c.stratum_count; ++st) {
    uint64_t key = q->gates[0].strata[st].regime_key_identity;
    auto &t = c.trajectories[st];
    t.regime_key_identity = key;
    uint32_t current = 0, transitions = 0, improvements = 0;
    for (uint32_t k = 0; k < cycles; ++k) {
      const auto *r = find(q->gates[k], key);
      if (!r)
        return INVALID;
      t.qualification_by_cycle[k] = r->qualified;
      t.source_deficit_sum_by_cycle[k] = sum_deficits(*r);
      t.coverage_failure_count_by_cycle[k] = coverage_failures(*r);
      if (r->qualified && !t.first_qualification_cycle)
        t.first_qualification_cycle = k + 1;
      if (r->qualified) {
        ++current;
        if (current > t.longest_consecutive_qualified_run)
          t.longest_consecutive_qualified_run = current;
      } else
        current = 0;
      if (k && t.qualification_by_cycle[k] != t.qualification_by_cycle[k - 1])
        ++transitions;
    }
    for (uint32_t k = 0; k < pairs; ++k) {
      const auto &x = q->adjacent_closures[k];
      const wm_evidence_deficit_closure_result *r = nullptr;
      for (uint32_t j = 0; j < x.stratum_count; ++j)
        if (x.results[j].regime_key_identity == key) {
          if (r)
            return INVALID;
          r = &x.results[j];
        }
      if (!r)
        return INVALID;
      t.adjacent_classification[k] = r->classification;
      t.regression_count += r->classification == WM_DEFICIT_REGRESSED;
      improvements += r->classification == WM_DEFICIT_IMPROVED_BUT_OPEN;
      if (r->prior_qualified && !r->later_qualified)
        ++t.reopening_count;
    }
    t.latest_qualified = t.qualification_by_cycle[cycles - 1];
    t.qualification_transition_count = transitions;
    if (transitions >= 2)
      t.trajectory_class = WM_TRAJECTORY_OSCILLATING;
    else if (t.reopening_count)
      t.trajectory_class = WM_TRAJECTORY_REOPENED;
    else if (t.latest_qualified && t.first_qualification_cycle > 1 &&
             !t.regression_count)
      t.trajectory_class = WM_TRAJECTORY_MONOTONICALLY_CLOSED;
    else if (!t.first_qualification_cycle && t.regression_count)
      t.trajectory_class = WM_TRAJECTORY_REGRESSED;
    else if (!t.first_qualification_cycle && improvements)
      t.trajectory_class = WM_TRAJECTORY_IMPROVED_BUT_OPEN;
    else
      t.trajectory_class = WM_TRAJECTORY_STALLED;
    if (t.trajectory_class == 1)
      ++c.monotonic_closed_count;
    else if (t.trajectory_class == 2)
      ++c.improved_but_open_count;
    else if (t.trajectory_class == 3)
      ++c.stalled_count;
    else if (t.trajectory_class == 4)
      ++c.reopened_count;
    else if (t.trajectory_class == 5)
      ++c.oscillating_count;
    else
      ++c.regressed_count;
  }
  wm_multicycle_deficit_trajectory_audit_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 143;
  s.status = 1;
  s.accepted = 1;
  s.complete = 1;
  s.proposal_only = 1;
  s.cycle_count = c.cycle_count;
  s.stratum_count = c.stratum_count;
  s.monotonic_closed_count = c.monotonic_closed_count;
  s.improved_but_open_count = c.improved_but_open_count;
  s.stalled_count = c.stalled_count;
  s.reopened_count = c.reopened_count;
  s.oscillating_count = c.oscillating_count;
  s.regressed_count = c.regressed_count;
  s.audit_id = c.audit_id;
  s.policy_id = c.policy_id;
  *out = c;
  *summary = s;
  return 0;
}
