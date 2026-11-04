#include "worldmodel_evidence_bound_physical_regime_descriptor.h"
#include <cmath>
#include <cstring>
#include <limits>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_evidence_bound_physical_regime_descriptor_certificate scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool valid_key(const wm_physical_regime_key &k) {
  return k.contact_mode >= 1 && k.contact_mode <= 4 && k.friction_unit == 1 &&
         k.payload_unit == 2 && k.disturbance_unit == 3 && !k.reserved0 &&
         !k.reserved1 && !k.reserved2 && !k.reserved3 &&
         std::isfinite(k.friction_lower) && std::isfinite(k.friction_upper) &&
         std::isfinite(k.payload_mass_lower) &&
         std::isfinite(k.payload_mass_upper) &&
         std::isfinite(k.disturbance_force_lower) &&
         std::isfinite(k.disturbance_force_upper) && k.friction_lower >= 0 &&
         k.payload_mass_lower >= 0 && k.disturbance_force_lower >= 0 &&
         k.friction_lower <= k.friction_upper &&
         k.payload_mass_lower <= k.payload_mass_upper &&
         k.disturbance_force_lower <= k.disturbance_force_upper;
}
bool valid_descriptor(const wm_declared_physical_regime_descriptor &d) {
  if (d.struct_size != sizeof(d) || d.abi_version != 135 ||
      d.proposal_only != 1 || !d.descriptor_revision || d.source_kind < 1 ||
      d.source_kind > 3 || d.outcome_blind_declared != 1 ||
      d.descriptor_truth_proven || d.reserved0 || !d.descriptor_evidence_hash ||
      !d.descriptor_id || !d.descriptor_provenance_hash ||
      !d.final_audit_identity || !d.regime_key_identity || !valid_key(d.key))
    return false;
  uint64_t ki = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&d.key), sizeof(d.key));
  return ki && ki == d.regime_key_identity;
}
bool valid_timing(const wm_exact_final_prediction_timing &t) {
  if (t.struct_size != sizeof(t) || t.abi_version != 133 ||
      t.proposal_only != 1 || !t.timing_revision || t.reserved0 ||
      t.reserved1 || t.reserved2 || t.reserved3 || !t.timing_evidence_hash ||
      !t.timing_id || !t.timing_provenance_hash ||
      !t.final_evaluation_partition_id || !t.prediction_identity ||
      !t.clock_domain_id || t.observation_tick <= t.anchor_tick ||
      !t.seconds_numerator || !t.ticks_denominator ||
      std::gcd(t.seconds_numerator, t.ticks_denominator) != 1 ||
      !t.elapsed_seconds_numerator || !t.elapsed_seconds_denominator)
    return false;
  uint64_t ticks = t.observation_tick - t.anchor_tick,
           g = std::gcd(ticks, t.ticks_denominator), a = ticks / g,
           b = t.ticks_denominator / g;
  if (a > std::numeric_limits<uint64_t>::max() / t.seconds_numerator)
    return false;
  uint64_t n = a * t.seconds_numerator, r = std::gcd(n, b);
  return n / r == t.elapsed_seconds_numerator &&
         b / r == t.elapsed_seconds_denominator;
}
bool valid_audit(
    const wm_final_partition_conformal_dynamics_audit_certificate &a) {
  return a.struct_size == sizeof(a) && a.abi_version == 133 &&
         a.accepted == 1 &&
         a.status == WM_FINAL_CONFORMAL_DYNAMICS_AUDIT_COMPLETE &&
         a.complete == 1 && a.schema_match == 1 && a.exact_timing_match == 1 &&
         a.final_partition_match == 1 && a.calibration_nonreuse_verified == 1 &&
         a.calibration_collection_match == 1 &&
         a.exchangeability_assumed == 1 && !a.exchangeability_observed &&
         !a.exchangeability_proven && !a.repeated_future_coverage_proven &&
         !a.simultaneous_coverage_proven && !a.causal_identification_proven &&
         !a.model_adequacy_proven && !a.reserved0 && a.audit_id &&
         a.observation_identity && a.embodiment_id && a.clock_domain_id &&
         a.observation_tick && a.final_evaluation_partition_id &&
         a.timing_identity;
}
bool valid_receipt(const wm_physical_regime_evidence_receipt &r,
                   uint32_t expected) {
  if (r.struct_size != sizeof(r) || r.abi_version != 136 ||
      r.proposal_only != 1 || !r.receipt_revision ||
      r.quantity_kind != expected || r.source_kind < 1 || r.source_kind > 4 ||
      r.calibrated > 1 || r.outcome_independent_declared != 1 || r.reserved0 ||
      r.reserved1 || !r.receipt_evidence_hash || !r.receipt_id ||
      !r.receipt_provenance_hash || !r.final_audit_identity ||
      !r.final_observation_identity || !r.embodiment_id || !r.clock_domain_id ||
      !r.observation_tick || !r.final_evaluation_partition_id ||
      !std::isfinite(r.lower_bound) || !std::isfinite(r.upper_bound) ||
      r.lower_bound > r.upper_bound)
    return false;
  if (r.calibrated) {
    if (!r.calibration_id || !r.uncertainty_provenance_hash)
      return false;
  } else if (r.calibration_id || r.uncertainty_provenance_hash)
    return false;
  if (r.source_kind == WM_REGIME_EVIDENCE_SOURCE_CALIBRATED_ESTIMATOR &&
      !r.calibrated)
    return false;
  if (expected == WM_REGIME_EVIDENCE_CONTACT_MODE)
    return r.unit == 0 && r.discrete_value >= 1 && r.discrete_value <= 4 &&
           r.lower_bound == 0 && r.upper_bound == 0;
  uint32_t unit = expected == 2 ? 1 : (expected == 3 ? 2 : 3);
  return r.unit == unit && !r.discrete_value && r.lower_bound >= 0;
}
} // namespace

extern "C" uint32_t wm_bind_physical_regime_evidence(
    const wm_evidence_bound_physical_regime_descriptor_request *q,
    wm_evidence_bound_physical_regime_descriptor_certificate *out,
    wm_evidence_bound_physical_regime_descriptor_summary *summary) {
  if (!q || !out || !summary || !q->final_audit || !q->timing ||
      !q->descriptor || !q->receipts)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->final_audit, sizeof(*q->final_audit)) ||
      overlaps(summary, sizeof(*summary), q->final_audit,
               sizeof(*q->final_audit)) ||
      overlaps(out, sizeof(*out), q->timing, sizeof(*q->timing)) ||
      overlaps(summary, sizeof(*summary), q->timing, sizeof(*q->timing)) ||
      overlaps(out, sizeof(*out), q->descriptor, sizeof(*q->descriptor)) ||
      overlaps(summary, sizeof(*summary), q->descriptor,
               sizeof(*q->descriptor)) ||
      overlaps(out, sizeof(*out), q->receipts, 4 * sizeof(*q->receipts)) ||
      overlaps(summary, sizeof(*summary), q->receipts,
               4 * sizeof(*q->receipts)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 136 ||
      q->proposal_only != 1 || !q->binding_revision || q->reserved0 ||
      q->reserved1 || q->reserved2 || q->reserved3 ||
      !q->binding_evidence_hash || !q->binding_id ||
      !q->binding_provenance_hash || !q->expected_final_audit_identity ||
      !q->expected_timing_identity || !q->expected_descriptor_identity ||
      !valid_audit(*q->final_audit) || !valid_timing(*q->timing) ||
      !valid_descriptor(*q->descriptor))
    return INVALID;
  const auto &a = *q->final_audit;
  const auto &t = *q->timing;
  const auto &d = *q->descriptor;
  uint64_t ai = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&a), sizeof(a)),
           ti = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&t), sizeof(t)),
           di = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&d), sizeof(d));
  if (!ai || !ti || !di || ai != q->expected_final_audit_identity ||
      ti != q->expected_timing_identity ||
      di != q->expected_descriptor_identity || d.final_audit_identity != ai ||
      a.timing_identity != ti || a.timing_id != t.timing_id ||
      a.final_evaluation_partition_id != t.final_evaluation_partition_id ||
      a.prediction_identity != t.prediction_identity ||
      a.clock_domain_id != t.clock_domain_id ||
      a.anchor_tick != t.anchor_tick ||
      a.observation_tick != t.observation_tick ||
      a.horizon_seconds_numerator != t.elapsed_seconds_numerator ||
      a.horizon_seconds_denominator != t.elapsed_seconds_denominator)
    return INVALID;
  wm_physical_regime_key evidence_key{};
  evidence_key.friction_unit = 1;
  evidence_key.payload_unit = 2;
  evidence_key.disturbance_unit = 3;
  uint32_t calibrated = 0;
  uint64_t identities[4]{};
  for (uint32_t i = 0; i < 4; ++i) {
    const auto &r = q->receipts[i];
    if (!valid_receipt(r, i + 1))
      return INVALID;
    uint64_t ri = wm_certificate_content_id(
        reinterpret_cast<const unsigned char *>(&r), sizeof(r));
    if (!ri || ri != q->expected_receipt_identities[i] ||
        r.final_audit_identity != ai ||
        r.final_observation_identity != a.observation_identity ||
        r.embodiment_id != a.embodiment_id ||
        r.clock_domain_id != a.clock_domain_id ||
        r.observation_tick != a.observation_tick ||
        r.final_evaluation_partition_id != a.final_evaluation_partition_id)
      return INVALID;
    for (uint32_t j = 0; j < i; ++j)
      if (ri == identities[j] || r.receipt_id == q->receipts[j].receipt_id)
        return INVALID;
    identities[i] = ri;
    calibrated += r.calibrated;
    if (i == 0)
      evidence_key.contact_mode = r.discrete_value;
    else if (i == 1) {
      evidence_key.friction_lower = r.lower_bound;
      evidence_key.friction_upper = r.upper_bound;
    } else if (i == 2) {
      evidence_key.payload_mass_lower = r.lower_bound;
      evidence_key.payload_mass_upper = r.upper_bound;
    } else {
      evidence_key.disturbance_force_lower = r.lower_bound;
      evidence_key.disturbance_force_upper = r.upper_bound;
    }
  }
  if (evidence_key.contact_mode != d.key.contact_mode ||
      d.key.friction_lower > evidence_key.friction_lower ||
      d.key.friction_upper < evidence_key.friction_upper ||
      d.key.payload_mass_lower > evidence_key.payload_mass_lower ||
      d.key.payload_mass_upper < evidence_key.payload_mass_upper ||
      d.key.disturbance_force_lower > evidence_key.disturbance_force_lower ||
      d.key.disturbance_force_upper < evidence_key.disturbance_force_upper)
    return INVALID;
  uint64_t eki = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&evidence_key),
      sizeof(evidence_key));
  if (!eki)
    return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 136;
  c.accepted = 1;
  c.status = WM_EVIDENCE_BOUND_PHYSICAL_REGIME_COMPLETE;
  c.complete = 1;
  c.binding_revision = q->binding_revision;
  c.receipt_count = 4;
  c.contact_mode_match = c.interval_containment = c.unit_consistency =
      c.observation_match = c.exact_timing_match = c.evidence_present = 1;
  c.calibration_declared = calibrated ? 1 : 0;
  c.binding_evidence_hash = q->binding_evidence_hash;
  c.binding_id = q->binding_id;
  c.binding_provenance_hash = q->binding_provenance_hash;
  c.final_audit_identity = ai;
  c.final_audit_id = a.audit_id;
  c.timing_identity = ti;
  c.timing_id = t.timing_id;
  c.descriptor_identity = di;
  c.descriptor_id = d.descriptor_id;
  c.declared_regime_key_identity = d.regime_key_identity;
  c.evidence_bound_regime_key_identity = eki;
  c.final_observation_identity = a.observation_identity;
  c.embodiment_id = a.embodiment_id;
  c.clock_domain_id = a.clock_domain_id;
  c.observation_tick = a.observation_tick;
  c.final_evaluation_partition_id = a.final_evaluation_partition_id;
  c.key = evidence_key;
  for (uint32_t i = 0; i < 4; ++i) {
    c.receipt_identities[i] = identities[i];
    c.receipt_ids[i] = q->receipts[i].receipt_id;
    c.calibration_ids[i] = q->receipts[i].calibration_id;
    c.uncertainty_provenance_hashes[i] =
        q->receipts[i].uncertainty_provenance_hash;
  }
  wm_evidence_bound_physical_regime_descriptor_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 136;
  s.status = c.status;
  s.accepted = 1;
  s.complete = 1;
  s.proposal_only = 1;
  s.receipt_count = 4;
  s.evidence_present = 1;
  s.calibration_declared = c.calibration_declared;
  s.binding_id = c.binding_id;
  s.descriptor_id = c.descriptor_id;
  s.evidence_bound_regime_key_identity = c.evidence_bound_regime_key_identity;
  s.final_observation_identity = c.final_observation_identity;
  s.final_evaluation_partition_id = c.final_evaluation_partition_id;
  *out = c;
  *summary = s;
  return 0;
}
