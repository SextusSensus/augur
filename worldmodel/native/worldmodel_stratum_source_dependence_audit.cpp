#include "worldmodel_stratum_source_dependence_audit.h"
#include <cmath>
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_stratum_source_dependence_audit_certificate scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool zero_source_stratum(const wm_source_dependent_coverage_stratum &s) {
  wm_source_dependent_coverage_stratum z{};
  return std::memcmp(&s, &z, sizeof(s)) == 0;
}
bool valid_lineage(
    const wm_physical_evidence_source_domain_lineage_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 138 || c.accepted != 1 ||
      c.status != 1 || c.complete != 1 || c.receipt_count != 4 ||
      c.exact_receipt_pairing != 1 || c.observation_match != 1 ||
      c.source_kind_match != 1 || c.conditional_identity_complete != 1 ||
      c.statistical_independence_proven || c.source_truth_proven ||
      c.calibration_correctness_proven || c.environment_complete_proven ||
      c.representative_domains_proven || c.reserved0 || !c.analysis_id ||
      !c.descriptor_identity || !c.descriptor_id ||
      !c.evidence_bound_regime_key_identity || !c.final_observation_identity ||
      !c.embodiment_id || !c.clock_domain_id || !c.observation_tick ||
      !c.final_evaluation_partition_id)
    return false;
  for (uint32_t i = 0; i < 4; ++i)
    if (!c.receipt_identities[i] || !c.receipt_ids[i] ||
        !c.lineage_identities[i] || !c.lineage_ids[i] ||
        c.receipt_source_kinds[i] < 1 || c.receipt_source_kinds[i] > 4 ||
        c.acquisition_domains[i] < 1 || c.acquisition_domains[i] > 5 ||
        !c.environment_ids[i] || !c.session_ids[i] ||
        !c.device_or_source_ids[i])
      return false;
  return true;
}
uint64_t unique_count(const uint64_t *x, uint32_t n, bool nonzero) {
  uint64_t count = 0;
  for (uint32_t i = 0; i < n; ++i)
    if (!nonzero || x[i]) {
      bool first = true;
      for (uint32_t j = 0; j < i; ++j)
        if (x[j] == x[i])
          first = false;
      if (first)
        ++count;
    }
  return count;
}
bool more_concentrated(const wm_source_dependent_coverage_stratum &a,
                       const wm_source_dependent_coverage_stratum &b) {
  if (a.source_concentrated != b.source_concentrated)
    return a.source_concentrated > b.source_concentrated;
  if (a.unique_environment_count * b.lineage_record_count !=
      b.unique_environment_count * a.lineage_record_count)
    return a.unique_environment_count * b.lineage_record_count <
           b.unique_environment_count * a.lineage_record_count;
  if (a.unique_session_count * b.lineage_record_count !=
      b.unique_session_count * a.lineage_record_count)
    return a.unique_session_count * b.lineage_record_count <
           b.unique_session_count * a.lineage_record_count;
  if (a.unique_device_or_source_count * b.lineage_record_count !=
      b.unique_device_or_source_count * a.lineage_record_count)
    return a.unique_device_or_source_count * b.lineage_record_count <
           b.unique_device_or_source_count * a.lineage_record_count;
  return a.coverage.regime_key_identity < b.coverage.regime_key_identity;
}
} // namespace

extern "C" uint32_t wm_audit_stratum_source_dependence(
    const wm_stratum_source_dependence_audit_request *q,
    wm_stratum_source_dependence_audit_certificate *out,
    wm_stratum_source_dependence_audit_summary *summary) {
  if (!q || !out || !summary || !q->stratified || !q->pooled ||
      !q->final_audits || !q->final_timings || !q->evidence_descriptors ||
      !q->source_lineages)
    return INVALID;
  uint32_t n = q->final_audit_count;
  size_t an = static_cast<size_t>(n) * sizeof(*q->final_audits),
         tn = static_cast<size_t>(n) * sizeof(*q->final_timings),
         en = static_cast<size_t>(n) * sizeof(*q->evidence_descriptors),
         ln = static_cast<size_t>(n) * sizeof(*q->source_lineages);
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->stratified, sizeof(*q->stratified)) ||
      overlaps(summary, sizeof(*summary), q->stratified,
               sizeof(*q->stratified)) ||
      overlaps(out, sizeof(*out), q->pooled, sizeof(*q->pooled)) ||
      overlaps(summary, sizeof(*summary), q->pooled, sizeof(*q->pooled)) ||
      overlaps(out, sizeof(*out), q->final_audits, an) ||
      overlaps(summary, sizeof(*summary), q->final_audits, an) ||
      overlaps(out, sizeof(*out), q->final_timings, tn) ||
      overlaps(summary, sizeof(*summary), q->final_timings, tn) ||
      overlaps(out, sizeof(*out), q->evidence_descriptors, en) ||
      overlaps(summary, sizeof(*summary), q->evidence_descriptors, en) ||
      overlaps(out, sizeof(*out), q->source_lineages, ln) ||
      overlaps(summary, sizeof(*summary), q->source_lineages, ln))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 139 ||
      q->proposal_only != 1 || !q->audit_revision || !n ||
      n > WM_MAX_DYNAMICS_AUDIT_SAMPLES || q->reserved0 || q->reserved1 ||
      q->reserved2 || !q->audit_evidence_hash || !q->audit_id ||
      !q->audit_provenance_hash || !q->expected_stratified_identity ||
      !q->expected_pooled_identity)
    return INVALID;
  uint64_t si = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(q->stratified),
      sizeof(*q->stratified));
  if (!si || si != q->expected_stratified_identity)
    return INVALID;
  wm_evidence_bound_regime_stratified_coverage_request replay{};
  replay.struct_size = sizeof(replay);
  replay.abi_version = 137;
  replay.proposal_only = 1;
  replay.analysis_revision = q->stratified->analysis_revision;
  replay.final_audit_count = q->final_audit_count;
  replay.analysis_evidence_hash = q->stratified->analysis_evidence_hash;
  replay.analysis_id = q->stratified->analysis_id;
  replay.analysis_provenance_hash = q->stratified->analysis_provenance_hash;
  replay.expected_pooled_identity = q->expected_pooled_identity;
  replay.pooled = q->pooled;
  replay.final_audits = q->final_audits;
  replay.final_timings = q->final_timings;
  replay.evidence_descriptors = q->evidence_descriptors;
  for (uint32_t i = 0; i < WM_MAX_DYNAMICS_AUDIT_SAMPLES; ++i) {
    bool active = i < n;
    if (active != static_cast<bool>(q->expected_final_audit_identities[i]) ||
        active != static_cast<bool>(q->expected_final_timing_identities[i]) ||
        active !=
            static_cast<bool>(q->expected_evidence_descriptor_identities[i]) ||
        active != static_cast<bool>(q->expected_source_lineage_identities[i]))
      return INVALID;
    if (active) {
      replay.expected_final_audit_identities[i] =
          q->expected_final_audit_identities[i];
      replay.expected_final_timing_identities[i] =
          q->expected_final_timing_identities[i];
      replay.expected_evidence_descriptor_identities[i] =
          q->expected_evidence_descriptor_identities[i];
    }
  }
  wm_evidence_bound_regime_stratified_coverage_certificate rebuilt{};
  wm_evidence_bound_regime_stratified_coverage_summary rs{};
  if (wm_analyze_evidence_bound_regime_stratified_coverage(&replay, &rebuilt,
                                                           &rs) != 0 ||
      std::memcmp(&rebuilt, q->stratified, sizeof(rebuilt)) != 0)
    return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 139;
  c.accepted = 1;
  c.status = 1;
  c.complete = 1;
  c.audit_revision = q->audit_revision;
  c.final_audit_count = n;
  c.stratum_count = rebuilt.stratum_count;
  c.stratified_replay_match = c.observation_bijection =
      c.coverage_statistics_preserved = c.source_metrics_exact = 1;
  c.audit_evidence_hash = q->audit_evidence_hash;
  c.audit_id = q->audit_id;
  c.audit_provenance_hash = q->audit_provenance_hash;
  c.stratified_identity = si;
  c.stratified_id = rebuilt.analysis_id;
  c.pooled_identity = rebuilt.pooled_identity;
  c.pooled_id = rebuilt.pooled_id;
  c.calibration_identity = rebuilt.calibration_identity;
  c.final_evaluation_partition_id = rebuilt.final_evaluation_partition_id;
  c.embodiment_id = rebuilt.embodiment_id;
  c.action_space_id = rebuilt.action_space_id;
  c.clock_domain_id = rebuilt.clock_domain_id;
  c.coverage_worst_stratum_index = rebuilt.worst_stratum_index;
  c.coverage_worst_regime_key_identity = rebuilt.worst_regime_key_identity;
  for (uint32_t j = 0; j < c.stratum_count; ++j)
    c.strata[j].coverage = rebuilt.strata[j];
  for (uint32_t j = c.stratum_count; j < WM_MAX_PHYSICAL_REGIME_STRATA; ++j)
    if (!zero_source_stratum(c.strata[j]))
      return INVALID;
  uint64_t env[WM_MAX_PHYSICAL_REGIME_STRATA][128]{},
      ses[WM_MAX_PHYSICAL_REGIME_STRATA][128]{},
      plat[WM_MAX_PHYSICAL_REGIME_STRATA][128]{},
      dev[WM_MAX_PHYSICAL_REGIME_STRATA][128]{},
      cfg[WM_MAX_PHYSICAL_REGIME_STRATA][128]{},
      seed[WM_MAX_PHYSICAL_REGIME_STRATA][128]{};
  uint32_t used[WM_MAX_PHYSICAL_REGIME_STRATA]{};
  for (uint32_t i = 0; i < n; ++i) {
    const auto &e = q->evidence_descriptors[i];
    const auto &l = q->source_lineages[i];
    uint64_t ei = wm_certificate_content_id(
                 reinterpret_cast<const unsigned char *>(&e), sizeof(e)),
             li = wm_certificate_content_id(
                 reinterpret_cast<const unsigned char *>(&l), sizeof(l));
    if (!ei || !li || ei != q->expected_evidence_descriptor_identities[i] ||
        li != q->expected_source_lineage_identities[i] || !valid_lineage(l) ||
        l.descriptor_identity != ei || l.descriptor_id != e.descriptor_id ||
        l.evidence_bound_regime_key_identity !=
            e.evidence_bound_regime_key_identity ||
        l.final_observation_identity != e.final_observation_identity ||
        l.embodiment_id != e.embodiment_id ||
        l.clock_domain_id != e.clock_domain_id ||
        l.observation_tick != e.observation_tick ||
        l.final_evaluation_partition_id != e.final_evaluation_partition_id)
      return INVALID;
    for (uint32_t k = 0; k < i; ++k)
      if (l.final_observation_identity ==
              q->source_lineages[k].final_observation_identity ||
          li == q->expected_source_lineage_identities[k])
        return INVALID;
    uint32_t st = 0;
    for (; st < c.stratum_count; ++st)
      if (c.strata[st].coverage.regime_key_identity ==
          l.evidence_bound_regime_key_identity)
        break;
    if (st == c.stratum_count)
      return INVALID;
    for (uint32_t r = 0; r < 4; ++r) {
      uint32_t p = used[st]++;
      env[st][p] = l.environment_ids[r];
      ses[st][p] = l.session_ids[r];
      plat[st][p] = l.platform_ids[r];
      dev[st][p] = l.device_or_source_ids[r];
      cfg[st][p] = l.configuration_ids[r];
      seed[st][p] = l.seed_or_replay_ids[r];
      ++c.strata[st]
            .acquisition_domain_contribution_counts[l.acquisition_domains[r] -
                                                    1];
    }
  }
  for (uint32_t st = 0; st < c.stratum_count; ++st) {
    auto &s = c.strata[st];
    s.lineage_record_count = used[st];
    if (s.lineage_record_count != 4 * s.coverage.observation_count)
      return INVALID;
    s.unique_environment_count = unique_count(env[st], used[st], true);
    s.unique_session_count = unique_count(ses[st], used[st], true);
    s.unique_platform_count = unique_count(plat[st], used[st], true);
    uint64_t domains[128]{};
    for (uint32_t i = 0; i < used[st]; ++i) {
      for (uint32_t d = 0; d < 5; ++d)
        if (s.acquisition_domain_contribution_counts[d] && i == 0)
          domains[d] = d + 1;
    }
    s.unique_acquisition_domain_count = unique_count(domains, 5, true);
    s.unique_device_or_source_count = unique_count(dev[st], used[st], true);
    s.unique_configuration_count = unique_count(cfg[st], used[st], true);
    s.unique_seed_or_replay_count = unique_count(seed[st], used[st], true);
    s.repeated_environment =
        s.unique_environment_count < s.lineage_record_count;
    s.repeated_session = s.unique_session_count < s.lineage_record_count;
    uint64_t nonzero_platform = 0;
    for (uint32_t i = 0; i < used[st]; ++i)
      nonzero_platform += plat[st][i] ? 1U : 0U;
    s.repeated_platform = s.unique_platform_count < nonzero_platform;
    s.repeated_device_or_source =
        s.unique_device_or_source_count < s.lineage_record_count;
    s.source_concentrated = s.repeated_environment || s.repeated_session ||
                            s.repeated_platform || s.repeated_device_or_source;
  }
  uint32_t concentrated = 0;
  for (uint32_t i = 1; i < c.stratum_count; ++i)
    if (more_concentrated(c.strata[i], c.strata[concentrated]))
      concentrated = i;
  c.most_source_concentrated_stratum_index = concentrated;
  c.most_source_concentrated_regime_key_identity =
      c.strata[concentrated].coverage.regime_key_identity;
  wm_stratum_source_dependence_audit_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 139;
  s.status = 1;
  s.accepted = 1;
  s.complete = 1;
  s.proposal_only = 1;
  s.final_audit_count = n;
  s.stratum_count = c.stratum_count;
  s.audit_id = c.audit_id;
  s.stratified_id = c.stratified_id;
  s.pooled_id = c.pooled_id;
  s.coverage_worst_regime_key_identity = c.coverage_worst_regime_key_identity;
  s.most_source_concentrated_regime_key_identity =
      c.most_source_concentrated_regime_key_identity;
  *out = c;
  *summary = s;
  return 0;
}
