#include "worldmodel_declared_source_diversity_sufficiency_gate.h"
#include <cstring>
#include <limits>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_declared_source_diversity_sufficiency_gate_certificate scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool valid_audit(const wm_stratum_source_dependence_audit_certificate &a) {
  if (a.struct_size != sizeof(a) || a.abi_version != 139 || a.accepted != 1 ||
      a.status != 1 || a.complete != 1 || !a.audit_revision ||
      !a.final_audit_count || !a.stratum_count ||
      a.stratum_count > WM_MAX_PHYSICAL_REGIME_STRATA ||
      a.stratified_replay_match != 1 || a.observation_bijection != 1 ||
      a.coverage_statistics_preserved != 1 || a.source_metrics_exact != 1 ||
      a.source_truth_proven || a.independence_proven ||
      a.representative_domains_proven || a.confidence_bound_proven ||
      a.future_coverage_proven || a.distribution_shift_robustness_proven ||
      a.causal_identification_proven || a.reserved0 || !a.audit_id ||
      !a.stratified_identity || !a.stratified_id || !a.pooled_identity ||
      !a.pooled_id || !a.coverage_worst_regime_key_identity ||
      !a.most_source_concentrated_regime_key_identity)
    return false;
  for (uint32_t i = 0; i < a.stratum_count; ++i) {
    const auto &s = a.strata[i];
    if (!s.coverage.regime_key_identity || !s.coverage.observation_count ||
        !s.coverage.continuous_observation_count ||
        !s.coverage.marginal_denominator ||
        !s.coverage.simultaneous_denominator ||
        s.lineage_record_count != 4 * s.coverage.observation_count ||
        !s.unique_environment_count || !s.unique_session_count ||
        !s.unique_acquisition_domain_count ||
        !s.unique_device_or_source_count || s.reserved0 || s.reserved1 ||
        s.reserved2)
      return false;
  }
  return true;
}
bool valid_policy(const wm_declared_source_diversity_policy &p) {
  if (p.struct_size != sizeof(p) || p.abi_version != 140 ||
      p.proposal_only != 1 || !p.policy_revision || p.exploratory > 1 ||
      p.outcome_derived > 1 || p.reserved0 || p.reserved1 ||
      !p.policy_evidence_hash || !p.policy_id || !p.policy_provenance_hash ||
      !p.minimum_observations || !p.minimum_environments ||
      !p.minimum_sessions || !p.minimum_acquisition_domains ||
      !p.minimum_devices_or_sources || !p.minimum_marginal_denominator ||
      !p.minimum_simultaneous_denominator ||
      p.minimum_marginal_numerator > p.minimum_marginal_denominator ||
      p.minimum_simultaneous_numerator > p.minimum_simultaneous_denominator)
    return false;
  return !p.outcome_derived || p.exploratory;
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
} // namespace

extern "C" uint32_t wm_apply_declared_source_diversity_gate(
    const wm_declared_source_diversity_sufficiency_gate_request *q,
    wm_declared_source_diversity_sufficiency_gate_certificate *out,
    wm_declared_source_diversity_sufficiency_gate_summary *summary) {
  if (!q || !out || !summary || !q->audit || !q->policy)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->audit, sizeof(*q->audit)) ||
      overlaps(summary, sizeof(*summary), q->audit, sizeof(*q->audit)) ||
      overlaps(out, sizeof(*out), q->policy, sizeof(*q->policy)) ||
      overlaps(summary, sizeof(*summary), q->policy, sizeof(*q->policy)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 140 ||
      q->proposal_only != 1 || !q->gate_revision || q->reserved0 ||
      q->reserved1 || q->reserved2 || q->reserved3 || !q->gate_evidence_hash ||
      !q->gate_id || !q->gate_provenance_hash || !q->expected_audit_identity ||
      !q->expected_policy_identity || !valid_audit(*q->audit) ||
      !valid_policy(*q->policy))
    return INVALID;
  const auto &a = *q->audit;
  const auto &p = *q->policy;
  uint64_t ai = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&a), sizeof(a)),
           pi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&p), sizeof(p));
  if (!ai || !pi || ai != q->expected_audit_identity ||
      pi != q->expected_policy_identity)
    return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 140;
  c.accepted = 1;
  c.status = 1;
  c.complete = 1;
  c.gate_revision = q->gate_revision;
  c.stratum_count = a.stratum_count;
  c.policy_exploratory = p.exploratory;
  c.policy_outcome_derived = p.outcome_derived;
  c.inherited_audit_preserved = c.exact_rational_comparison = 1;
  c.gate_evidence_hash = q->gate_evidence_hash;
  c.gate_id = q->gate_id;
  c.gate_provenance_hash = q->gate_provenance_hash;
  c.audit_identity = ai;
  c.audit_id = a.audit_id;
  c.policy_identity = pi;
  c.policy_id = p.policy_id;
  c.coverage_worst_regime_key_identity = a.coverage_worst_regime_key_identity;
  c.most_source_concentrated_regime_key_identity =
      a.most_source_concentrated_regime_key_identity;
  c.policy = p;
  for (uint32_t i = 0; i < a.stratum_count; ++i) {
    const auto &x = a.strata[i];
    auto &r = c.strata[i];
    r.regime_key_identity = x.coverage.regime_key_identity;
    r.observation_deficit =
        deficit(x.coverage.observation_count, p.minimum_observations);
    r.environment_deficit =
        deficit(x.unique_environment_count, p.minimum_environments);
    r.session_deficit = deficit(x.unique_session_count, p.minimum_sessions);
    r.platform_deficit = deficit(x.unique_platform_count, p.minimum_platforms);
    r.acquisition_domain_deficit = deficit(x.unique_acquisition_domain_count,
                                           p.minimum_acquisition_domains);
    r.device_or_source_deficit =
        deficit(x.unique_device_or_source_count, p.minimum_devices_or_sources);
    r.observations_pass = !r.observation_deficit;
    r.environments_pass = !r.environment_deficit;
    r.sessions_pass = !r.session_deficit;
    r.platforms_pass = !r.platform_deficit;
    r.acquisition_domains_pass = !r.acquisition_domain_deficit;
    r.devices_or_sources_pass = !r.device_or_source_deficit;
    r.marginal_coverage_pass = fraction_at_least(
        x.coverage.marginal_numerator, x.coverage.marginal_denominator,
        p.minimum_marginal_numerator, p.minimum_marginal_denominator);
    r.simultaneous_coverage_pass = fraction_at_least(
        x.coverage.simultaneous_numerator, x.coverage.simultaneous_denominator,
        p.minimum_simultaneous_numerator, p.minimum_simultaneous_denominator);
    r.source_diversity_pass = r.observations_pass && r.environments_pass &&
                              r.sessions_pass && r.platforms_pass &&
                              r.acquisition_domains_pass &&
                              r.devices_or_sources_pass;
    r.coverage_pass = r.marginal_coverage_pass && r.simultaneous_coverage_pass;
    r.qualified = r.source_diversity_pass && r.coverage_pass && !p.exploratory;
    r.abstained = !r.qualified;
    r.inherited = x;
    c.qualified_stratum_count += r.qualified;
    c.abstained_stratum_count += r.abstained;
  }
  c.collection_qualified = c.qualified_stratum_count == c.stratum_count;
  wm_declared_source_diversity_sufficiency_gate_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 140;
  s.status = 1;
  s.accepted = 1;
  s.complete = 1;
  s.proposal_only = 1;
  s.stratum_count = c.stratum_count;
  s.qualified_stratum_count = c.qualified_stratum_count;
  s.abstained_stratum_count = c.abstained_stratum_count;
  s.collection_qualified = c.collection_qualified;
  s.policy_exploratory = c.policy_exploratory;
  s.gate_id = c.gate_id;
  s.audit_id = c.audit_id;
  s.policy_id = c.policy_id;
  *out = c;
  *summary = s;
  return 0;
}
