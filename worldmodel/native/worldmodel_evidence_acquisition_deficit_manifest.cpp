#include "worldmodel_evidence_acquisition_deficit_manifest.h"
#include <cstring>
#include <limits>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_evidence_acquisition_deficit_manifest_certificate scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool zero_result(const wm_source_diversity_stratum_result &r) {
  wm_source_diversity_stratum_result z{};
  return std::memcmp(&r, &z, sizeof(r)) == 0;
}
uint64_t deficit(uint64_t have, uint64_t need) {
  return have >= need ? 0 : need - have;
}
bool fraction_at_least(uint64_t n, uint64_t d, uint64_t rn, uint64_t rd) {
  if (!d || !rd)
    return false;
  if (n && rd > std::numeric_limits<uint64_t>::max() / n)
    return static_cast<long double>(n) / d >= static_cast<long double>(rn) / rd;
  if (rn && d > std::numeric_limits<uint64_t>::max() / rn)
    return static_cast<long double>(n) / d >= static_cast<long double>(rn) / rd;
  return n * rd >= rn * d;
}
bool valid_gate(
    const wm_declared_source_diversity_sufficiency_gate_certificate &g) {
  if (g.struct_size != sizeof(g) || g.abi_version != 140 || g.accepted != 1 ||
      g.status != 1 || g.complete != 1 || !g.gate_revision ||
      !g.stratum_count || g.stratum_count > WM_MAX_PHYSICAL_REGIME_STRATA ||
      g.qualified_stratum_count + g.abstained_stratum_count !=
          g.stratum_count ||
      g.collection_qualified !=
          static_cast<uint32_t>(g.qualified_stratum_count == g.stratum_count) ||
      g.policy_exploratory || g.policy_outcome_derived ||
      g.inherited_audit_preserved != 1 || g.exact_rational_comparison != 1 ||
      g.independence_proven || g.representative_domains_proven ||
      g.threshold_scientific_sufficiency_proven || g.confidence_bound_proven ||
      g.future_coverage_proven || g.causal_identification_proven ||
      g.reserved0 || !g.gate_id || !g.audit_identity || !g.audit_id ||
      !g.policy_identity || !g.policy_id ||
      !g.coverage_worst_regime_key_identity ||
      !g.most_source_concentrated_regime_key_identity)
    return false;
  const auto &p = g.policy;
  uint32_t q = 0, a = 0;
  for (uint32_t i = 0; i < WM_MAX_PHYSICAL_REGIME_STRATA; ++i) {
    const auto &r = g.strata[i];
    if (i >= g.stratum_count) {
      if (!zero_result(r))
        return false;
      continue;
    }
    const auto &x = r.inherited;
    uint64_t od = deficit(x.coverage.observation_count, p.minimum_observations),
             ed = deficit(x.unique_environment_count, p.minimum_environments),
             sd = deficit(x.unique_session_count, p.minimum_sessions),
             pd = deficit(x.unique_platform_count, p.minimum_platforms),
             ad = deficit(x.unique_acquisition_domain_count,
                          p.minimum_acquisition_domains),
             dd = deficit(x.unique_device_or_source_count,
                          p.minimum_devices_or_sources);
    uint32_t mp = fraction_at_least(
                 x.coverage.marginal_numerator, x.coverage.marginal_denominator,
                 p.minimum_marginal_numerator, p.minimum_marginal_denominator),
             sp = fraction_at_least(x.coverage.simultaneous_numerator,
                                    x.coverage.simultaneous_denominator,
                                    p.minimum_simultaneous_numerator,
                                    p.minimum_simultaneous_denominator),
             source = !od && !ed && !sd && !pd && !ad && !dd,
             coverage = mp && sp, qualified = source && coverage;
    if (!r.regime_key_identity ||
        r.regime_key_identity != x.coverage.regime_key_identity ||
        r.observation_deficit != od || r.environment_deficit != ed ||
        r.session_deficit != sd || r.platform_deficit != pd ||
        r.acquisition_domain_deficit != ad ||
        r.device_or_source_deficit != dd ||
        r.observations_pass != static_cast<uint32_t>(!od) ||
        r.environments_pass != static_cast<uint32_t>(!ed) ||
        r.sessions_pass != static_cast<uint32_t>(!sd) ||
        r.platforms_pass != static_cast<uint32_t>(!pd) ||
        r.acquisition_domains_pass != static_cast<uint32_t>(!ad) ||
        r.devices_or_sources_pass != static_cast<uint32_t>(!dd) ||
        r.marginal_coverage_pass != mp || r.simultaneous_coverage_pass != sp ||
        r.source_diversity_pass != source || r.coverage_pass != coverage ||
        r.qualified != qualified || r.abstained == r.qualified || r.reserved0 ||
        r.reserved1 || r.reserved2 || r.reserved3)
      return false;
    q += r.qualified;
    a += r.abstained;
  }
  return q == g.qualified_stratum_count && a == g.abstained_stratum_count;
}
} // namespace

extern "C" uint32_t wm_create_evidence_acquisition_deficit_manifest(
    const wm_evidence_acquisition_deficit_manifest_request *q,
    wm_evidence_acquisition_deficit_manifest_certificate *out,
    wm_evidence_acquisition_deficit_manifest_summary *summary) {
  if (!q || !out || !summary || !q->gate)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->gate, sizeof(*q->gate)) ||
      overlaps(summary, sizeof(*summary), q->gate, sizeof(*q->gate)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 141 ||
      q->proposal_only != 1 || !q->manifest_revision || q->reserved0 ||
      q->reserved1 || q->reserved2 || q->reserved3 ||
      !q->manifest_evidence_hash || !q->manifest_id ||
      !q->manifest_provenance_hash || !q->expected_gate_identity ||
      !valid_gate(*q->gate))
    return INVALID;
  const auto &g = *q->gate;
  uint64_t gi = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&g), sizeof(g));
  if (!gi || gi != q->expected_gate_identity)
    return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 141;
  c.accepted = 1;
  c.status = 1;
  c.complete = 1;
  c.manifest_revision = q->manifest_revision;
  c.stratum_count = g.stratum_count;
  c.abstained_stratum_count = g.abstained_stratum_count;
  c.exact_deficits_preserved = c.coverage_failures_separate = 1;
  c.manifest_evidence_hash = q->manifest_evidence_hash;
  c.manifest_id = q->manifest_id;
  c.manifest_provenance_hash = q->manifest_provenance_hash;
  c.gate_identity = gi;
  c.gate_id = g.gate_id;
  c.audit_id = g.audit_id;
  c.policy_id = g.policy_id;
  c.coverage_worst_regime_key_identity = g.coverage_worst_regime_key_identity;
  c.most_source_concentrated_regime_key_identity =
      g.most_source_concentrated_regime_key_identity;
  for (uint32_t i = 0; i < g.stratum_count; ++i) {
    const auto &r = g.strata[i];
    if (r.qualified)
      continue;
    auto &e = c.entries[c.manifest_entry_count++];
    e.regime_key_identity = r.regime_key_identity;
    e.source_diversity_deficit = !r.source_diversity_pass;
    e.marginal_coverage_failure = !r.marginal_coverage_pass;
    e.simultaneous_coverage_failure = !r.simultaneous_coverage_pass;
    bool coverage =
        e.marginal_coverage_failure || e.simultaneous_coverage_failure;
    e.deficit_class = e.source_diversity_deficit
                          ? (coverage ? WM_DEFICIT_COMBINED
                                      : WM_DEFICIT_COLLECT_DISTINCT_EVIDENCE)
                          : WM_DEFICIT_IMPROVE_OR_RECALIBRATE_MODEL;
    e.observation_deficit = r.observation_deficit;
    e.environment_deficit = r.environment_deficit;
    e.session_deficit = r.session_deficit;
    e.platform_deficit = r.platform_deficit;
    e.acquisition_domain_deficit = r.acquisition_domain_deficit;
    e.device_or_source_deficit = r.device_or_source_deficit;
    e.inherited = r;
  }
  if (c.manifest_entry_count != g.abstained_stratum_count)
    return INVALID;
  wm_evidence_acquisition_deficit_manifest_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 141;
  s.status = 1;
  s.accepted = 1;
  s.complete = 1;
  s.proposal_only = 1;
  s.manifest_entry_count = c.manifest_entry_count;
  s.manifest_id = c.manifest_id;
  s.gate_id = c.gate_id;
  s.audit_id = c.audit_id;
  s.policy_id = c.policy_id;
  *out = c;
  *summary = s;
  return 0;
}
