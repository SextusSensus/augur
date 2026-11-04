#include "worldmodel_physical_evidence_source_domain_lineage.h"
#include <cmath>
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_physical_evidence_source_domain_lineage_certificate scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool valid_receipt(const wm_physical_regime_evidence_receipt &r,
                   uint32_t kind) {
  if (r.struct_size != sizeof(r) || r.abi_version != 136 ||
      r.proposal_only != 1 || !r.receipt_revision || r.quantity_kind != kind ||
      r.source_kind < 1 || r.source_kind > 4 || r.calibrated > 1 ||
      r.outcome_independent_declared != 1 || r.reserved0 || r.reserved1 ||
      !r.receipt_evidence_hash || !r.receipt_id || !r.receipt_provenance_hash ||
      !r.final_audit_identity || !r.final_observation_identity ||
      !r.embodiment_id || !r.clock_domain_id || !r.observation_tick ||
      !r.final_evaluation_partition_id || !std::isfinite(r.lower_bound) ||
      !std::isfinite(r.upper_bound) || r.lower_bound > r.upper_bound)
    return false;
  if (r.calibrated ? (!r.calibration_id || !r.uncertainty_provenance_hash)
                   : (r.calibration_id || r.uncertainty_provenance_hash))
    return false;
  if (r.source_kind == 2 && !r.calibrated)
    return false;
  if (kind == 1)
    return r.unit == 0 && r.discrete_value >= 1 && r.discrete_value <= 4 &&
           r.lower_bound == 0 && r.upper_bound == 0;
  uint32_t unit = kind == 2 ? 1 : (kind == 3 ? 2 : 3);
  return r.unit == unit && !r.discrete_value && r.lower_bound >= 0;
}
bool valid_descriptor(
    const wm_evidence_bound_physical_regime_descriptor_certificate &e) {
  return e.struct_size == sizeof(e) && e.abi_version == 136 &&
         e.accepted == 1 && e.status == 1 && e.complete == 1 &&
         e.receipt_count == 4 && e.contact_mode_match == 1 &&
         e.interval_containment == 1 && e.unit_consistency == 1 &&
         e.observation_match == 1 && e.exact_timing_match == 1 &&
         e.evidence_present == 1 && !e.sensor_truth_proven &&
         !e.estimator_correctness_proven && !e.environment_complete_proven &&
         !e.causal_identification_proven && !e.representative_regime_proven &&
         !e.reserved0 && e.binding_id && e.evidence_bound_regime_key_identity &&
         e.final_observation_identity && e.embodiment_id && e.clock_domain_id &&
         e.observation_tick && e.final_evaluation_partition_id &&
         wm_certificate_content_id(
             reinterpret_cast<const unsigned char *>(&e.key), sizeof(e.key)) ==
             e.evidence_bound_regime_key_identity;
}
bool compatible(uint32_t source, uint32_t domain) {
  if (domain == 1)
    return source == 1 || source == 2;
  if (domain == 2)
    return source == 3;
  if (domain == 3)
    return source == 1 || source == 2 || source == 3;
  if (domain == 4)
    return source == 3;
  if (domain == 5)
    return source == 4;
  return false;
}
bool valid_lineage(const wm_physical_evidence_source_domain_record &x,
                   uint32_t kind, uint32_t source) {
  if (x.struct_size != sizeof(x) || x.abi_version != 138 ||
      x.proposal_only != 1 || !x.lineage_revision || x.quantity_kind != kind ||
      x.receipt_source_kind != source || x.acquisition_domain < 1 ||
      x.acquisition_domain > 5 || x.reserved0 || !x.lineage_evidence_hash ||
      !x.lineage_id || !x.lineage_provenance_hash || !x.receipt_identity ||
      !x.receipt_id || !x.final_observation_identity || !x.embodiment_id ||
      !x.environment_id || !x.session_id || !x.device_or_source_id ||
      !compatible(source, x.acquisition_domain))
    return false;
  switch (x.acquisition_domain) {
  case 1:
    return x.platform_id && !x.simulator_or_generator_build_id &&
           !x.configuration_id && !x.seed_or_replay_id;
  case 2:
    return !x.platform_id && x.simulator_or_generator_build_id &&
           x.configuration_id && x.seed_or_replay_id;
  case 3:
    return x.seed_or_replay_id && !x.simulator_or_generator_build_id;
  case 4:
    return !x.platform_id && x.simulator_or_generator_build_id &&
           x.configuration_id && x.seed_or_replay_id;
  case 5:
    return !x.platform_id && !x.simulator_or_generator_build_id &&
           !x.configuration_id && !x.seed_or_replay_id;
  default:
    return false;
  }
}
uint32_t unique_nonzero(const uint64_t *x) {
  uint32_t n = 0;
  for (uint32_t i = 0; i < 4; ++i)
    if (x[i]) {
      bool first = true;
      for (uint32_t j = 0; j < i; ++j)
        if (x[j] == x[i])
          first = false;
      if (first)
        ++n;
    }
  return n;
}
uint32_t unique_u32(const uint32_t *x) {
  uint32_t n = 0;
  for (uint32_t i = 0; i < 4; ++i) {
    bool first = true;
    for (uint32_t j = 0; j < i; ++j)
      if (x[j] == x[i])
        first = false;
    if (first)
      ++n;
  }
  return n;
}
} // namespace

extern "C" uint32_t wm_bind_physical_evidence_source_domains(
    const wm_physical_evidence_source_domain_lineage_request *q,
    wm_physical_evidence_source_domain_lineage_certificate *out,
    wm_physical_evidence_source_domain_lineage_summary *summary) {
  if (!q || !out || !summary || !q->descriptor || !q->receipts ||
      !q->lineage_records)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->descriptor, sizeof(*q->descriptor)) ||
      overlaps(summary, sizeof(*summary), q->descriptor,
               sizeof(*q->descriptor)) ||
      overlaps(out, sizeof(*out), q->receipts, 4 * sizeof(*q->receipts)) ||
      overlaps(summary, sizeof(*summary), q->receipts,
               4 * sizeof(*q->receipts)) ||
      overlaps(out, sizeof(*out), q->lineage_records,
               4 * sizeof(*q->lineage_records)) ||
      overlaps(summary, sizeof(*summary), q->lineage_records,
               4 * sizeof(*q->lineage_records)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 138 ||
      q->proposal_only != 1 || !q->analysis_revision || q->reserved0 ||
      q->reserved1 || q->reserved2 || q->reserved3 ||
      !q->analysis_evidence_hash || !q->analysis_id ||
      !q->analysis_provenance_hash || !q->expected_descriptor_identity ||
      !valid_descriptor(*q->descriptor))
    return INVALID;
  const auto &d = *q->descriptor;
  uint64_t di = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&d), sizeof(d));
  if (!di || di != q->expected_descriptor_identity)
    return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 138;
  c.accepted = 1;
  c.status = 1;
  c.complete = 1;
  c.analysis_revision = q->analysis_revision;
  c.receipt_count = 4;
  c.exact_receipt_pairing = c.observation_match = c.source_kind_match =
      c.conditional_identity_complete = 1;
  c.analysis_evidence_hash = q->analysis_evidence_hash;
  c.analysis_id = q->analysis_id;
  c.analysis_provenance_hash = q->analysis_provenance_hash;
  c.descriptor_identity = di;
  c.descriptor_id = d.descriptor_id;
  c.evidence_bound_regime_key_identity = d.evidence_bound_regime_key_identity;
  c.final_observation_identity = d.final_observation_identity;
  c.embodiment_id = d.embodiment_id;
  c.clock_domain_id = d.clock_domain_id;
  c.observation_tick = d.observation_tick;
  c.final_evaluation_partition_id = d.final_evaluation_partition_id;
  c.key = d.key;
  for (uint32_t i = 0; i < 4; ++i) {
    const auto &r = q->receipts[i];
    const auto &x = q->lineage_records[i];
    if (!valid_receipt(r, i + 1) || !valid_lineage(x, i + 1, r.source_kind))
      return INVALID;
    uint64_t ri = wm_certificate_content_id(
                 reinterpret_cast<const unsigned char *>(&r), sizeof(r)),
             xi = wm_certificate_content_id(
                 reinterpret_cast<const unsigned char *>(&x), sizeof(x));
    if (!ri || !xi || ri != q->expected_receipt_identities[i] ||
        xi != q->expected_lineage_identities[i] ||
        ri != d.receipt_identities[i] || r.receipt_id != d.receipt_ids[i] ||
        x.receipt_identity != ri || x.receipt_id != r.receipt_id ||
        r.final_observation_identity != d.final_observation_identity ||
        r.embodiment_id != d.embodiment_id ||
        r.clock_domain_id != d.clock_domain_id ||
        r.observation_tick != d.observation_tick ||
        r.final_evaluation_partition_id != d.final_evaluation_partition_id ||
        x.final_observation_identity != d.final_observation_identity ||
        x.embodiment_id != d.embodiment_id)
      return INVALID;
    for (uint32_t j = 0; j < i; ++j)
      if (xi == c.lineage_identities[j] || x.lineage_id == c.lineage_ids[j])
        return INVALID;
    c.receipt_identities[i] = ri;
    c.receipt_ids[i] = r.receipt_id;
    c.lineage_identities[i] = xi;
    c.lineage_ids[i] = x.lineage_id;
    c.receipt_source_kinds[i] = r.source_kind;
    c.acquisition_domains[i] = x.acquisition_domain;
    c.environment_ids[i] = x.environment_id;
    c.session_ids[i] = x.session_id;
    c.platform_ids[i] = x.platform_id;
    c.device_or_source_ids[i] = x.device_or_source_id;
    c.build_ids[i] = x.simulator_or_generator_build_id;
    c.configuration_ids[i] = x.configuration_id;
    c.seed_or_replay_ids[i] = x.seed_or_replay_id;
  }
  c.unique_acquisition_domain_count = unique_u32(c.acquisition_domains);
  c.unique_environment_count = unique_nonzero(c.environment_ids);
  c.unique_session_count = unique_nonzero(c.session_ids);
  c.unique_platform_count = unique_nonzero(c.platform_ids);
  c.repeated_environment = c.unique_environment_count < 4;
  c.repeated_session = c.unique_session_count < 4;
  uint32_t platform_records = 0;
  for (uint32_t i = 0; i < 4; ++i)
    platform_records += c.platform_ids[i] ? 1U : 0U;
  c.repeated_platform = platform_records > c.unique_platform_count;
  wm_physical_evidence_source_domain_lineage_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 138;
  s.status = 1;
  s.accepted = 1;
  s.complete = 1;
  s.proposal_only = 1;
  s.receipt_count = 4;
  s.unique_acquisition_domain_count = c.unique_acquisition_domain_count;
  s.unique_environment_count = c.unique_environment_count;
  s.unique_session_count = c.unique_session_count;
  s.unique_platform_count = c.unique_platform_count;
  s.repeated_environment = c.repeated_environment;
  s.repeated_session = c.repeated_session;
  s.repeated_platform = c.repeated_platform;
  s.analysis_id = c.analysis_id;
  s.descriptor_id = c.descriptor_id;
  s.evidence_bound_regime_key_identity = c.evidence_bound_regime_key_identity;
  s.final_observation_identity = c.final_observation_identity;
  s.final_evaluation_partition_id = c.final_evaluation_partition_id;
  *out = c;
  *summary = s;
  return 0;
}
