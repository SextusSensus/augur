#include "worldmodel_evidence_bound_regime_stratified_coverage.h"
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_evidence_bound_regime_stratified_coverage_certificate scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool valid_key(const wm_physical_regime_key &k) {
  uint64_t id = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&k), sizeof(k));
  return id && k.contact_mode >= 1 && k.contact_mode <= 4 &&
         k.friction_unit == 1 && k.payload_unit == 2 &&
         k.disturbance_unit == 3 && !k.reserved0 && !k.reserved1 &&
         !k.reserved2 && !k.reserved3;
}
bool valid_evidence(
    const wm_evidence_bound_physical_regime_descriptor_certificate &e) {
  if (e.struct_size != sizeof(e) || e.abi_version != 136 || e.accepted != 1 ||
      e.status != WM_EVIDENCE_BOUND_PHYSICAL_REGIME_COMPLETE ||
      e.complete != 1 || !e.binding_revision || e.receipt_count != 4 ||
      e.contact_mode_match != 1 || e.interval_containment != 1 ||
      e.unit_consistency != 1 || e.observation_match != 1 ||
      e.exact_timing_match != 1 || e.evidence_present != 1 ||
      e.calibration_declared > 1 || e.sensor_truth_proven ||
      e.estimator_correctness_proven || e.environment_complete_proven ||
      e.causal_identification_proven || e.representative_regime_proven ||
      e.reserved0 || !e.binding_evidence_hash || !e.binding_id ||
      !e.binding_provenance_hash || !e.final_audit_identity ||
      !e.final_audit_id || !e.timing_identity || !e.timing_id ||
      !e.descriptor_identity || !e.descriptor_id ||
      !e.declared_regime_key_identity ||
      !e.evidence_bound_regime_key_identity || !e.final_observation_identity ||
      !e.embodiment_id || !e.clock_domain_id || !e.observation_tick ||
      !e.final_evaluation_partition_id || !valid_key(e.key))
    return false;
  if (wm_certificate_content_id(reinterpret_cast<const unsigned char *>(&e.key),
                                sizeof(e.key)) !=
      e.evidence_bound_regime_key_identity)
    return false;
  uint32_t calibrated = 0;
  for (uint32_t i = 0; i < 4; ++i) {
    if (!e.receipt_identities[i] || !e.receipt_ids[i] ||
        (static_cast<bool>(e.calibration_ids[i]) !=
         static_cast<bool>(e.uncertainty_provenance_hashes[i])))
      return false;
    for (uint32_t j = 0; j < i; ++j)
      if (e.receipt_identities[i] == e.receipt_identities[j] ||
          e.receipt_ids[i] == e.receipt_ids[j])
        return false;
    calibrated += e.calibration_ids[i] ? 1U : 0U;
  }
  return e.calibration_declared == static_cast<uint32_t>(calibrated != 0);
}
} // namespace

extern "C" uint32_t wm_analyze_evidence_bound_regime_stratified_coverage(
    const wm_evidence_bound_regime_stratified_coverage_request *q,
    wm_evidence_bound_regime_stratified_coverage_certificate *out,
    wm_evidence_bound_regime_stratified_coverage_summary *summary) {
  if (!q || !out || !summary || !q->pooled || !q->final_audits ||
      !q->final_timings || !q->evidence_descriptors)
    return INVALID;
  size_t n = q->final_audit_count, an = n * sizeof(*q->final_audits),
         tn = n * sizeof(*q->final_timings),
         en = n * sizeof(*q->evidence_descriptors);
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->pooled, sizeof(*q->pooled)) ||
      overlaps(summary, sizeof(*summary), q->pooled, sizeof(*q->pooled)) ||
      overlaps(out, sizeof(*out), q->final_audits, an) ||
      overlaps(summary, sizeof(*summary), q->final_audits, an) ||
      overlaps(out, sizeof(*out), q->final_timings, tn) ||
      overlaps(summary, sizeof(*summary), q->final_timings, tn) ||
      overlaps(out, sizeof(*out), q->evidence_descriptors, en) ||
      overlaps(summary, sizeof(*summary), q->evidence_descriptors, en))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 137 ||
      q->proposal_only != 1 || !q->analysis_revision || !n ||
      n > WM_MAX_DYNAMICS_AUDIT_SAMPLES || q->reserved0 || q->reserved1 ||
      q->reserved2 || !q->analysis_evidence_hash || !q->analysis_id ||
      !q->analysis_provenance_hash || !q->expected_pooled_identity)
    return INVALID;
  wm_declared_physical_regime_descriptor
      generated[WM_MAX_DYNAMICS_AUDIT_SAMPLES]{};
  uint32_t agree = 0;
  uint64_t previous = 0;
  for (uint32_t i = 0; i < WM_MAX_DYNAMICS_AUDIT_SAMPLES; ++i) {
    bool active = i < n;
    if (active != static_cast<bool>(q->expected_final_audit_identities[i]) ||
        active != static_cast<bool>(q->expected_final_timing_identities[i]) ||
        active !=
            static_cast<bool>(q->expected_evidence_descriptor_identities[i]))
      return INVALID;
    if (!active)
      continue;
    const auto &e = q->evidence_descriptors[i];
    uint64_t ai = wm_certificate_content_id(
                 reinterpret_cast<const unsigned char *>(&q->final_audits[i]),
                 sizeof(q->final_audits[i])),
             ti = wm_certificate_content_id(
                 reinterpret_cast<const unsigned char *>(&q->final_timings[i]),
                 sizeof(q->final_timings[i])),
             ei = wm_certificate_content_id(
                 reinterpret_cast<const unsigned char *>(&e), sizeof(e));
    if (!valid_evidence(e) || !ai || !ti || !ei ||
        ai != q->expected_final_audit_identities[i] ||
        ti != q->expected_final_timing_identities[i] ||
        ei != q->expected_evidence_descriptor_identities[i] || ai <= previous ||
        e.final_audit_identity != ai || e.timing_identity != ti ||
        e.final_observation_identity !=
            q->final_audits[i].observation_identity ||
        e.embodiment_id != q->final_audits[i].embodiment_id ||
        e.clock_domain_id != q->final_audits[i].clock_domain_id ||
        e.observation_tick != q->final_audits[i].observation_tick ||
        e.final_evaluation_partition_id !=
            q->final_audits[i].final_evaluation_partition_id)
      return INVALID;
    previous = ai;
    agree +=
        e.declared_regime_key_identity == e.evidence_bound_regime_key_identity;
    auto &d = generated[i];
    d.struct_size = sizeof(d);
    d.abi_version = 135;
    d.proposal_only = 1;
    d.descriptor_revision = 1;
    d.source_kind = 1;
    d.outcome_blind_declared = 1;
    d.descriptor_evidence_hash = e.binding_evidence_hash;
    d.descriptor_id = e.binding_id;
    d.descriptor_provenance_hash = e.binding_provenance_hash;
    d.final_audit_identity = ai;
    d.regime_key_identity = e.evidence_bound_regime_key_identity;
    d.key = e.key;
  }
  wm_declared_physical_regime_stratified_coverage_request inner{};
  inner.struct_size = sizeof(inner);
  inner.abi_version = 135;
  inner.proposal_only = 1;
  inner.analysis_revision = q->analysis_revision;
  inner.final_audit_count = q->final_audit_count;
  inner.analysis_evidence_hash = q->analysis_evidence_hash;
  inner.analysis_id = q->analysis_id;
  inner.analysis_provenance_hash = q->analysis_provenance_hash;
  inner.expected_pooled_identity = q->expected_pooled_identity;
  inner.pooled = q->pooled;
  inner.final_audits = q->final_audits;
  inner.final_timings = q->final_timings;
  inner.descriptors = generated;
  for (uint32_t i = 0; i < n; ++i) {
    inner.expected_final_audit_identities[i] =
        q->expected_final_audit_identities[i];
    inner.expected_final_timing_identities[i] =
        q->expected_final_timing_identities[i];
    inner.expected_descriptor_identities[i] = wm_certificate_content_id(
        reinterpret_cast<const unsigned char *>(&generated[i]),
        sizeof(generated[i]));
  }
  wm_declared_physical_regime_stratified_coverage_certificate base{};
  wm_declared_physical_regime_stratified_coverage_summary bs{};
  if (wm_analyze_declared_physical_regime_stratified_coverage(&inner, &base,
                                                              &bs) != 0)
    return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 137;
  c.accepted = 1;
  c.status = WM_EVIDENCE_BOUND_REGIME_STRATIFIED_COVERAGE_COMPLETE;
  c.complete = 1;
  c.analysis_revision = q->analysis_revision;
  c.final_audit_count = base.final_audit_count;
  c.stratum_count = base.stratum_count;
  c.continuous_channel_count = base.continuous_channel_count;
  c.discrete_channel_count = base.discrete_channel_count;
  c.pooled_match = base.pooled_match;
  c.shared_lineage = base.shared_lineage;
  c.evidence_bijection = c.evidence_keys_used = 1;
  c.declared_agreement_count = agree;
  c.declared_disagreement_count = static_cast<uint32_t>(n) - agree;
  c.analysis_evidence_hash = q->analysis_evidence_hash;
  c.analysis_id = q->analysis_id;
  c.analysis_provenance_hash = q->analysis_provenance_hash;
  c.pooled_identity = base.pooled_identity;
  c.pooled_id = base.pooled_id;
  c.calibration_identity = base.calibration_identity;
  c.calibration_audit_collection_identity =
      base.calibration_audit_collection_identity;
  c.fitting_partition_id = base.fitting_partition_id;
  c.calibration_partition_id = base.calibration_partition_id;
  c.final_evaluation_partition_id = base.final_evaluation_partition_id;
  c.embodiment_id = base.embodiment_id;
  c.action_space_id = base.action_space_id;
  c.clock_domain_id = base.clock_domain_id;
  c.seconds_numerator = base.seconds_numerator;
  c.ticks_denominator = base.ticks_denominator;
  c.horizon_seconds_numerator = base.horizon_seconds_numerator;
  c.horizon_seconds_denominator = base.horizon_seconds_denominator;
  c.worst_stratum_index = base.worst_stratum_index;
  c.worst_regime_key_identity = base.worst_regime_key_identity;
  std::memcpy(c.strata, base.strata, sizeof(c.strata));
  wm_evidence_bound_regime_stratified_coverage_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 137;
  s.status = c.status;
  s.accepted = 1;
  s.complete = 1;
  s.proposal_only = 1;
  s.final_audit_count = c.final_audit_count;
  s.stratum_count = c.stratum_count;
  s.declared_agreement_count = c.declared_agreement_count;
  s.declared_disagreement_count = c.declared_disagreement_count;
  s.analysis_id = c.analysis_id;
  s.pooled_id = c.pooled_id;
  s.calibration_identity = c.calibration_identity;
  s.worst_stratum_index = c.worst_stratum_index;
  s.worst_regime_key_identity = c.worst_regime_key_identity;
  *out = c;
  *summary = s;
  return 0;
}
