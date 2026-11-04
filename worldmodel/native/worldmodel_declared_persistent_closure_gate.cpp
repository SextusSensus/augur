#include "worldmodel_declared_persistent_closure_gate.h"
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_declared_persistent_closure_gate_certificate scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
template <class T> bool zero(const T &x) {
  T z{};
  return std::memcmp(&x, &z, sizeof(x)) == 0;
}
bool valid_summary(const wm_multicycle_deficit_trajectory_audit_certificate &c,
                   const wm_multicycle_deficit_trajectory_audit_summary &s) {
  return s.struct_size == sizeof(s) && s.abi_version == 143 && s.status == 1 &&
         s.accepted == 1 && s.complete == 1 && s.proposal_only == 1 &&
         s.cycle_count == c.cycle_count && s.stratum_count == c.stratum_count &&
         s.monotonic_closed_count == c.monotonic_closed_count &&
         s.improved_but_open_count == c.improved_but_open_count &&
         s.stalled_count == c.stalled_count &&
         s.reopened_count == c.reopened_count &&
         s.oscillating_count == c.oscillating_count &&
         s.regressed_count == c.regressed_count &&
         !s.permanent_future_closure_proven &&
         !s.intervention_causality_proven && !s.independence_proven &&
         !s.representative_domains_proven && !s.future_stability_proven &&
         !s.model_adequacy_proven && !s.collection_authorized &&
         !s.scheduling_authorized && !s.data_write_authorized &&
         !s.controller_authorized && !s.runtime_active &&
         !s.hardware_approved && !s.execution_authorized &&
         !s.policy_authorized && !s.safety_authorized &&
         s.audit_id == c.audit_id && s.policy_id == c.policy_id;
}
bool valid_trajectory(
    const wm_multicycle_deficit_trajectory_audit_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 143 || c.accepted != 1 ||
      c.status != 1 || c.complete != 1 || !c.audit_revision ||
      c.cycle_count < 3 || c.cycle_count > WM_MAX_DEFICIT_AUDIT_CYCLES ||
      !c.stratum_count || c.stratum_count > WM_MAX_PHYSICAL_REGIME_STRATA ||
      c.adjacent_pair_count != c.cycle_count - 1 || c.all_pairs_replayed != 1 ||
      c.policy_match != 1 || c.regime_key_set_match != 1 ||
      c.permanent_future_closure_proven || c.intervention_causality_proven ||
      c.independence_proven || c.representative_domains_proven ||
      c.future_stability_proven || c.model_adequacy_proven || c.reserved0 ||
      !c.audit_evidence_hash || !c.audit_id || !c.audit_provenance_hash ||
      !c.policy_identity || !c.policy_id)
    return false;
  for (uint32_t i = 0; i < WM_MAX_DEFICIT_AUDIT_CYCLES; ++i) {
    bool active = i < c.cycle_count;
    if (active) {
      if (!c.gate_identities[i] || !c.gate_ids[i])
        return false;
    } else if (c.gate_identities[i] || c.gate_ids[i])
      return false;
  }
  for (uint32_t i = 0; i < WM_MAX_DEFICIT_AUDIT_CYCLES - 1; ++i) {
    bool active = i < c.adjacent_pair_count;
    if (active) {
      if (!c.closure_identities[i] || !c.closure_ids[i])
        return false;
    } else if (c.closure_identities[i] || c.closure_ids[i])
      return false;
  }
  uint32_t counts[7] = {};
  for (uint32_t i = 0; i < WM_MAX_PHYSICAL_REGIME_STRATA; ++i) {
    const auto &t = c.trajectories[i];
    if (i >= c.stratum_count) {
      if (!zero(t))
        return false;
      continue;
    }
    if (!t.regime_key_identity || t.reserved0)
      return false;
    for (uint32_t j = 0; j < i; ++j)
      if (c.trajectories[j].regime_key_identity == t.regime_key_identity)
        return false;
    uint32_t first = 0, latest = 0, longest = 0, run = 0, transitions = 0,
             reopens = 0, regressions = 0, improvements = 0;
    for (uint32_t k = 0; k < WM_MAX_DEFICIT_AUDIT_CYCLES; ++k) {
      if (k < c.cycle_count) {
        if (t.qualification_by_cycle[k] > 1 ||
            t.coverage_failure_count_by_cycle[k] > 2)
          return false;
        uint32_t q = t.qualification_by_cycle[k];
        if (q && !first)
          first = k + 1;
        if (q) {
          ++run;
          if (run > longest)
            longest = run;
        } else
          run = 0;
        if (k && q != t.qualification_by_cycle[k - 1])
          ++transitions;
        latest = q;
      } else if (t.qualification_by_cycle[k] ||
                 t.source_deficit_sum_by_cycle[k] ||
                 t.coverage_failure_count_by_cycle[k])
        return false;
    }
    for (uint32_t k = 0; k < WM_MAX_DEFICIT_AUDIT_CYCLES - 1; ++k) {
      if (k < c.adjacent_pair_count) {
        uint32_t x = t.adjacent_classification[k];
        if (x < 1 || x > 4)
          return false;
        regressions += x == WM_DEFICIT_REGRESSED;
        improvements += x == WM_DEFICIT_IMPROVED_BUT_OPEN;
        reopens +=
            t.qualification_by_cycle[k] && !t.qualification_by_cycle[k + 1];
      } else if (t.adjacent_classification[k])
        return false;
    }
    uint32_t cls = transitions >= 2 ? WM_TRAJECTORY_OSCILLATING
                   : reopens        ? WM_TRAJECTORY_REOPENED
                   : latest && first > 1 && !regressions
                       ? WM_TRAJECTORY_MONOTONICALLY_CLOSED
                   : !first && regressions  ? WM_TRAJECTORY_REGRESSED
                   : !first && improvements ? WM_TRAJECTORY_IMPROVED_BUT_OPEN
                                            : WM_TRAJECTORY_STALLED;
    if (t.first_qualification_cycle != first || t.latest_qualified != latest ||
        t.regression_count != regressions || t.reopening_count != reopens ||
        t.qualification_transition_count != transitions ||
        t.longest_consecutive_qualified_run != longest ||
        t.trajectory_class != cls)
      return false;
    ++counts[cls];
  }
  return counts[1] == c.monotonic_closed_count &&
         counts[2] == c.improved_but_open_count &&
         counts[3] == c.stalled_count && counts[4] == c.reopened_count &&
         counts[5] == c.oscillating_count && counts[6] == c.regressed_count;
}
} // namespace

extern "C" uint32_t wm_apply_declared_persistent_closure_gate(
    const wm_declared_persistent_closure_gate_request *q,
    wm_declared_persistent_closure_gate_certificate *out,
    wm_declared_persistent_closure_gate_summary *summary) {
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
  if (q->struct_size != sizeof(*q) || q->abi_version != 144 ||
      q->proposal_only != 1 || !q->gate_revision || q->reserved0 ||
      q->reserved1 || q->reserved2 || q->reserved3 || !q->gate_evidence_hash ||
      !q->gate_id || !q->gate_provenance_hash ||
      !q->expected_trajectory_identity || !q->expected_policy_identity)
    return INVALID;
  const auto &t = *q->trajectory;
  const auto &p = *q->policy;
  if (!valid_trajectory(t) || !valid_summary(t, *q->trajectory_summary) ||
      p.struct_size != sizeof(p) || p.abi_version != 144 ||
      p.proposal_only != 1 || !p.policy_revision ||
      p.minimum_qualified_suffix_cycles < 2 ||
      p.minimum_qualified_suffix_cycles > WM_MAX_DEFICIT_AUDIT_CYCLES ||
      p.minimum_qualified_suffix_cycles > t.cycle_count ||
      p.require_no_reopening != 1 || p.reserved0 || p.reserved1 ||
      !p.policy_evidence_hash || !p.policy_id || !p.policy_provenance_hash)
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
  c.abi_version = 144;
  c.accepted = 1;
  c.status = 1;
  c.complete = 1;
  c.gate_revision = q->gate_revision;
  c.cycle_count = t.cycle_count;
  c.stratum_count = t.stratum_count;
  c.source_trajectory_valid = c.source_summary_match =
      c.exact_suffix_recomputed = 1;
  c.gate_evidence_hash = q->gate_evidence_hash;
  c.gate_id = q->gate_id;
  c.gate_provenance_hash = q->gate_provenance_hash;
  c.trajectory_identity = ti;
  c.trajectory_audit_id = t.audit_id;
  c.persistence_policy_identity = pi;
  c.persistence_policy_id = p.policy_id;
  c.source_diversity_policy_identity = t.policy_identity;
  c.source_diversity_policy_id = t.policy_id;
  c.policy = p;
  for (uint32_t i = 0; i < t.stratum_count; ++i) {
    const auto &x = t.trajectories[i];
    auto &r = c.results[i];
    r.regime_key_identity = x.regime_key_identity;
    r.required_qualified_suffix_cycles = p.minimum_qualified_suffix_cycles;
    r.latest_qualified = x.latest_qualified;
    r.first_qualification_cycle = x.first_qualification_cycle;
    r.reopening_count = x.reopening_count;
    r.regression_count = x.regression_count;
    r.source_trajectory_class = x.trajectory_class;
    for (uint32_t k = t.cycle_count; k > 0 && x.qualification_by_cycle[k - 1];
         --k)
      ++r.observed_qualified_suffix_cycles;
    r.qualified = x.latest_qualified &&
                  r.observed_qualified_suffix_cycles >=
                      p.minimum_qualified_suffix_cycles &&
                  !x.reopening_count;
    r.abstained = !r.qualified;
    if (r.qualified) {
      r.disposition = WM_PERSISTENCE_QUALIFIED;
      ++c.qualified_stratum_count;
    } else {
      ++c.abstained_stratum_count;
      if (x.trajectory_class == WM_TRAJECTORY_OSCILLATING) {
        r.disposition = WM_PERSISTENCE_OSCILLATING;
        ++c.oscillating_count;
      } else if (x.reopening_count) {
        r.disposition = WM_PERSISTENCE_REOPENED;
        ++c.reopened_count;
      } else if (x.trajectory_class == WM_TRAJECTORY_REGRESSED ||
                 x.regression_count) {
        r.disposition = WM_PERSISTENCE_REGRESSED;
        ++c.regressed_count;
      } else if (!x.first_qualification_cycle) {
        r.disposition = WM_PERSISTENCE_NEVER_QUALIFIED;
        ++c.never_qualified_count;
      } else {
        r.disposition = WM_PERSISTENCE_QUALIFIED_TOO_RECENTLY;
        ++c.qualified_too_recently_count;
      }
    }
  }
  c.collection_qualified = c.qualified_stratum_count == c.stratum_count;
  wm_declared_persistent_closure_gate_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 144;
  s.status = 1;
  s.accepted = 1;
  s.complete = 1;
  s.proposal_only = 1;
  s.cycle_count = c.cycle_count;
  s.stratum_count = c.stratum_count;
  s.qualified_stratum_count = c.qualified_stratum_count;
  s.abstained_stratum_count = c.abstained_stratum_count;
  s.collection_qualified = c.collection_qualified;
  s.never_qualified_count = c.never_qualified_count;
  s.qualified_too_recently_count = c.qualified_too_recently_count;
  s.reopened_count = c.reopened_count;
  s.regressed_count = c.regressed_count;
  s.oscillating_count = c.oscillating_count;
  s.gate_id = c.gate_id;
  s.trajectory_audit_id = c.trajectory_audit_id;
  s.persistence_policy_id = c.persistence_policy_id;
  *out = c;
  *summary = s;
  return 0;
}
