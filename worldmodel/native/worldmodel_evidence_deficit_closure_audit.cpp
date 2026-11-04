#include "worldmodel_evidence_deficit_closure_audit.h"
#include <cstring>
#include <limits>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_evidence_deficit_closure_audit_certificate scratch;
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
bool zero_result(const wm_source_diversity_stratum_result &r) {
  wm_source_diversity_stratum_result z{};
  return std::memcmp(&r, &z, sizeof(r)) == 0;
}
bool basic_gate(
    const wm_declared_source_diversity_sufficiency_gate_certificate &g) {
  if (g.struct_size != sizeof(g) || g.abi_version != 140 || g.accepted != 1 ||
      g.status != 1 || g.complete != 1 || !g.gate_revision ||
      !g.stratum_count || g.stratum_count > WM_MAX_PHYSICAL_REGIME_STRATA ||
      g.policy_exploratory || g.policy_outcome_derived ||
      g.qualified_stratum_count + g.abstained_stratum_count !=
          g.stratum_count ||
      g.collection_qualified !=
          static_cast<uint32_t>(g.qualified_stratum_count == g.stratum_count) ||
      g.inherited_audit_preserved != 1 || g.exact_rational_comparison != 1 ||
      !g.gate_id || !g.audit_id || !g.policy_identity || !g.policy_id)
    return false;
  uint32_t qc = 0, ac = 0;
  for (uint32_t i = 0; i < WM_MAX_PHYSICAL_REGIME_STRATA; ++i) {
    const auto &r = g.strata[i];
    if (i >= g.stratum_count) {
      if (!zero_result(r))
        return false;
      continue;
    }
    if (!r.regime_key_identity ||
        r.regime_key_identity != r.inherited.coverage.regime_key_identity ||
        r.qualified > 1 || r.abstained > 1 || r.qualified == r.abstained)
      return false;
    qc += r.qualified;
    ac += r.abstained;
  }
  return qc == g.qualified_stratum_count && ac == g.abstained_stratum_count;
}
bool validate_through_manifest(
    const wm_declared_source_diversity_sufficiency_gate_certificate &g) {
  if (!basic_gate(g))
    return false;
  wm_evidence_acquisition_deficit_manifest_request q{};
  q.struct_size = sizeof(q);
  q.abi_version = 141;
  q.proposal_only = 1;
  q.manifest_revision = 1;
  q.manifest_evidence_hash = 1;
  q.manifest_id = 1;
  q.manifest_provenance_hash = 1;
  q.expected_gate_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&g), sizeof(g));
  q.gate = &g;
  wm_evidence_acquisition_deficit_manifest_certificate c{};
  wm_evidence_acquisition_deficit_manifest_summary s{};
  return q.expected_gate_identity &&
         wm_create_evidence_acquisition_deficit_manifest(&q, &c, &s) == 0;
}
} // namespace

extern "C" uint32_t wm_audit_evidence_deficit_closure(
    const wm_evidence_deficit_closure_audit_request *q,
    wm_evidence_deficit_closure_audit_certificate *out,
    wm_evidence_deficit_closure_audit_summary *summary) {
  if (!q || !out || !summary || !q->prior_manifest || !q->prior_gate ||
      !q->later_gate)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->prior_manifest,
               sizeof(*q->prior_manifest)) ||
      overlaps(summary, sizeof(*summary), q->prior_manifest,
               sizeof(*q->prior_manifest)) ||
      overlaps(out, sizeof(*out), q->prior_gate, sizeof(*q->prior_gate)) ||
      overlaps(summary, sizeof(*summary), q->prior_gate,
               sizeof(*q->prior_gate)) ||
      overlaps(out, sizeof(*out), q->later_gate, sizeof(*q->later_gate)) ||
      overlaps(summary, sizeof(*summary), q->later_gate,
               sizeof(*q->later_gate)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 142 ||
      q->proposal_only != 1 || !q->audit_revision || q->reserved0 ||
      q->reserved1 || q->reserved2 || q->reserved3 || !q->audit_evidence_hash ||
      !q->audit_id || !q->audit_provenance_hash ||
      !q->expected_prior_manifest_identity ||
      !q->expected_prior_gate_identity || !q->expected_later_gate_identity)
    return INVALID;
  const auto &m = *q->prior_manifest;
  const auto &p = *q->prior_gate;
  const auto &l = *q->later_gate;
  uint64_t mi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&m), sizeof(m)),
           pi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&p), sizeof(p)),
           li = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&l), sizeof(l));
  if (!mi || !pi || !li || mi != q->expected_prior_manifest_identity ||
      pi != q->expected_prior_gate_identity ||
      li != q->expected_later_gate_identity || !validate_through_manifest(p) ||
      !validate_through_manifest(l) || m.gate_identity != pi ||
      m.gate_id != p.gate_id)
    return INVALID;
  wm_evidence_acquisition_deficit_manifest_request replay{};
  replay.struct_size = sizeof(replay);
  replay.abi_version = 141;
  replay.proposal_only = 1;
  replay.manifest_revision = m.manifest_revision;
  replay.manifest_evidence_hash = m.manifest_evidence_hash;
  replay.manifest_id = m.manifest_id;
  replay.manifest_provenance_hash = m.manifest_provenance_hash;
  replay.expected_gate_identity = pi;
  replay.gate = &p;
  wm_evidence_acquisition_deficit_manifest_certificate rebuilt{};
  wm_evidence_acquisition_deficit_manifest_summary rms{};
  if (wm_create_evidence_acquisition_deficit_manifest(&replay, &rebuilt,
                                                      &rms) != 0 ||
      std::memcmp(&rebuilt, &m, sizeof(m)) != 0 ||
      p.stratum_count != l.stratum_count ||
      p.policy_identity != l.policy_identity || p.policy_id != l.policy_id ||
      std::memcmp(&p.policy, &l.policy, sizeof(p.policy)) != 0)
    return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 142;
  c.accepted = 1;
  c.status = 1;
  c.complete = 1;
  c.audit_revision = q->audit_revision;
  c.stratum_count = p.stratum_count;
  c.prior_manifest_replay_match = c.later_gate_valid = c.policy_match =
      c.regime_key_set_match = 1;
  c.audit_evidence_hash = q->audit_evidence_hash;
  c.audit_id = q->audit_id;
  c.audit_provenance_hash = q->audit_provenance_hash;
  c.prior_manifest_identity = mi;
  c.prior_manifest_id = m.manifest_id;
  c.prior_gate_identity = pi;
  c.prior_gate_id = p.gate_id;
  c.later_gate_identity = li;
  c.later_gate_id = l.gate_id;
  c.policy_identity = p.policy_identity;
  c.policy_id = p.policy_id;
  for (uint32_t i = 0; i < p.stratum_count; ++i) {
    const auto &pr = p.strata[i];
    const wm_source_diversity_stratum_result *lr = nullptr;
    for (uint32_t j = 0; j < l.stratum_count; ++j)
      if (l.strata[j].regime_key_identity == pr.regime_key_identity) {
        if (lr)
          return INVALID;
        lr = &l.strata[j];
      }
    if (!lr)
      return INVALID;
    auto &r = c.results[i];
    r.regime_key_identity = pr.regime_key_identity;
    r.prior_qualified = pr.qualified;
    r.later_qualified = lr->qualified;
    r.prior_source_deficit_sum = sum_deficits(pr);
    r.later_source_deficit_sum = sum_deficits(*lr);
    r.prior_coverage_failure_count = coverage_failures(pr);
    r.later_coverage_failure_count = coverage_failures(*lr);
    r.prior = pr;
    r.later = *lr;
    if (!pr.qualified && lr->qualified)
      r.classification = WM_DEFICIT_CLOSED;
    else if (pr.qualified && !lr->qualified)
      r.classification = WM_DEFICIT_REGRESSED;
    else {
      bool source_up = r.later_source_deficit_sum > r.prior_source_deficit_sum,
           coverage_up =
               r.later_coverage_failure_count > r.prior_coverage_failure_count,
           source_down =
               r.later_source_deficit_sum < r.prior_source_deficit_sum,
           coverage_down =
               r.later_coverage_failure_count < r.prior_coverage_failure_count;
      if (source_up || coverage_up)
        r.classification = WM_DEFICIT_REGRESSED;
      else if (!lr->qualified && (source_down || coverage_down))
        r.classification = WM_DEFICIT_IMPROVED_BUT_OPEN;
      else
        r.classification = WM_DEFICIT_UNCHANGED;
    }
    if (r.classification == 1)
      ++c.closed_count;
    else if (r.classification == 2)
      ++c.improved_but_open_count;
    else if (r.classification == 3)
      ++c.unchanged_count;
    else
      ++c.regressed_count;
  }
  wm_evidence_deficit_closure_audit_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 142;
  s.status = 1;
  s.accepted = 1;
  s.complete = 1;
  s.proposal_only = 1;
  s.stratum_count = c.stratum_count;
  s.closed_count = c.closed_count;
  s.improved_but_open_count = c.improved_but_open_count;
  s.unchanged_count = c.unchanged_count;
  s.regressed_count = c.regressed_count;
  s.audit_id = c.audit_id;
  s.prior_manifest_id = c.prior_manifest_id;
  s.prior_gate_id = c.prior_gate_id;
  s.later_gate_id = c.later_gate_id;
  s.policy_id = c.policy_id;
  *out = c;
  *summary = s;
  return 0;
}
