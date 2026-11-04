#include "worldmodel_declared_physical_regime_stratified_coverage.h"
#include <algorithm>
#include <cmath>
#include <cstring>
#include <limits>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_declared_physical_regime_stratified_coverage_certificate
    scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool zero_channel(const wm_final_conformal_dynamics_audit_channel &x) {
  wm_final_conformal_dynamics_audit_channel z{};
  return std::memcmp(&x, &z, sizeof(x)) == 0;
}
bool key_equal(const wm_physical_regime_key &a,
               const wm_physical_regime_key &b) {
  return std::memcmp(&a, &b, sizeof(a)) == 0;
}
bool valid_key(const wm_physical_regime_key &k) {
  return k.contact_mode >= WM_REGIME_CONTACT_FREE &&
         k.contact_mode <= WM_REGIME_CONTACT_INTERMITTENT &&
         k.friction_unit == WM_REGIME_UNIT_DIMENSIONLESS &&
         k.payload_unit == WM_REGIME_UNIT_KILOGRAM &&
         k.disturbance_unit == WM_REGIME_UNIT_NEWTON && !k.reserved0 &&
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
      !t.elapsed_seconds_numerator || !t.elapsed_seconds_denominator ||
      std::gcd(t.elapsed_seconds_numerator, t.elapsed_seconds_denominator) != 1)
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
    const wm_final_partition_conformal_dynamics_audit_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 133 || c.accepted != 1 ||
      c.status != WM_FINAL_CONFORMAL_DYNAMICS_AUDIT_COMPLETE ||
      c.complete != 1 || !c.audit_revision || !c.channel_count ||
      c.channel_count > WM_MAX_PHYSICAL_STATE_CHANNELS ||
      !c.continuous_channel_count ||
      c.continuous_channel_count + c.discrete_channel_count !=
          c.channel_count ||
      c.schema_match != 1 || c.exact_timing_match != 1 ||
      c.final_partition_match != 1 || c.calibration_nonreuse_verified != 1 ||
      c.calibration_collection_match != 1 || c.exchangeability_assumed != 1 ||
      c.exchangeability_observed || c.exchangeability_proven ||
      c.repeated_future_coverage_proven || c.simultaneous_coverage_proven ||
      c.causal_identification_proven || c.model_adequacy_proven ||
      c.reserved0 || !c.audit_id || !c.calibration_identity ||
      !c.calibration_id || !c.calibration_audit_collection_identity ||
      !c.fitting_partition_id || !c.calibration_partition_id ||
      !c.final_evaluation_partition_id || !c.observation_identity ||
      !c.timing_identity || !c.embodiment_id || !c.action_space_id ||
      !c.clock_domain_id || !c.horizon_seconds_numerator ||
      !c.horizon_seconds_denominator)
    return false;
  uint32_t co = 0, pa = 0, di = 0, dm = 0, dx = 0, continuous = 0, discrete = 0;
  for (uint32_t i = 0; i < WM_MAX_PHYSICAL_STATE_CHANNELS; ++i) {
    const auto &x = c.channels[i];
    if (i >= c.channel_count) {
      if (!zero_channel(x))
        return false;
      continue;
    }
    if (!x.entity_id || x.reserved0 || x.reserved1 ||
        !std::isfinite(x.predicted_nominal) ||
        !std::isfinite(x.predicted_lower) ||
        !std::isfinite(x.predicted_upper) ||
        !std::isfinite(x.observed_nominal) ||
        !std::isfinite(x.observed_lower) || !std::isfinite(x.observed_upper) ||
        x.predicted_lower > x.predicted_nominal ||
        x.predicted_nominal > x.predicted_upper ||
        x.observed_lower > x.observed_nominal ||
        x.observed_nominal > x.observed_upper)
      return false;
    if (x.dynamics_kind == 1) {
      ++continuous;
      double e = x.observed_nominal - x.predicted_nominal;
      if (!std::isfinite(e) || x.signed_nominal_error != e ||
          x.absolute_nominal_error != std::fabs(e))
        return false;
      uint32_t relation = x.observed_lower >= x.predicted_lower &&
                                  x.observed_upper <= x.predicted_upper
                              ? 1
                              : (x.observed_upper >= x.predicted_lower &&
                                         x.observed_lower <= x.predicted_upper
                                     ? 2
                                     : 3);
      if (x.relation != relation)
        return false;
      if (relation == 1)
        ++co;
      else if (relation == 2)
        ++pa;
      else
        ++di;
    } else if (x.dynamics_kind == 2) {
      ++discrete;
      if (x.signed_nominal_error || x.absolute_nominal_error)
        return false;
      uint32_t relation = x.observed_nominal == x.predicted_nominal ? 4 : 5;
      if (x.relation != relation)
        return false;
      if (relation == 4)
        ++dm;
      else
        ++dx;
    } else
      return false;
  }
  if (co != c.contained_count || pa != c.partial_overlap_count ||
      di != c.disjoint_count || dm != c.discrete_match_count ||
      dx != c.discrete_mismatch_count ||
      continuous != c.continuous_channel_count ||
      discrete != c.discrete_channel_count)
    return false;
  uint64_t g =
      std::gcd(static_cast<uint64_t>(co), static_cast<uint64_t>(continuous));
  return c.containment_numerator == co / g &&
         c.containment_denominator == continuous / g;
}
bool worse(const wm_physical_regime_coverage_stratum &a,
           const wm_physical_regime_coverage_stratum &b) {
  uint64_t as = a.simultaneous_containment_count * b.observation_count,
           bs = b.simultaneous_containment_count * a.observation_count;
  if (as != bs)
    return as < bs;
  uint64_t am = a.contained_count * b.continuous_observation_count,
           bm = b.contained_count * a.continuous_observation_count;
  if (am != bm)
    return am < bm;
  if (a.mean_absolute_error != b.mean_absolute_error)
    return a.mean_absolute_error > b.mean_absolute_error;
  return a.regime_key_identity < b.regime_key_identity;
}
} // namespace

extern "C" uint32_t wm_analyze_declared_physical_regime_stratified_coverage(
    const wm_declared_physical_regime_stratified_coverage_request *q,
    wm_declared_physical_regime_stratified_coverage_certificate *out,
    wm_declared_physical_regime_stratified_coverage_summary *summary) {
  if (!q || !out || !summary || !q->pooled || !q->final_audits ||
      !q->final_timings || !q->descriptors)
    return INVALID;
  size_t an = static_cast<size_t>(q->final_audit_count) *
              sizeof(*q->final_audits),
         tn = static_cast<size_t>(q->final_audit_count) *
              sizeof(*q->final_timings),
         dn = static_cast<size_t>(q->final_audit_count) *
              sizeof(*q->descriptors);
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->pooled, sizeof(*q->pooled)) ||
      overlaps(summary, sizeof(*summary), q->pooled, sizeof(*q->pooled)) ||
      overlaps(out, sizeof(*out), q->final_audits, an) ||
      overlaps(summary, sizeof(*summary), q->final_audits, an) ||
      overlaps(out, sizeof(*out), q->final_timings, tn) ||
      overlaps(summary, sizeof(*summary), q->final_timings, tn) ||
      overlaps(out, sizeof(*out), q->descriptors, dn) ||
      overlaps(summary, sizeof(*summary), q->descriptors, dn))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 135 ||
      q->proposal_only != 1 || !q->analysis_revision || !q->final_audit_count ||
      q->final_audit_count > WM_MAX_DYNAMICS_AUDIT_SAMPLES || q->reserved0 ||
      q->reserved1 || q->reserved2 || !q->analysis_evidence_hash ||
      !q->analysis_id || !q->analysis_provenance_hash ||
      !q->expected_pooled_identity)
    return INVALID;
  for (uint32_t i = 0; i < WM_MAX_DYNAMICS_AUDIT_SAMPLES; ++i)
    if ((i < q->final_audit_count) !=
            static_cast<bool>(q->expected_final_audit_identities[i]) ||
        (i < q->final_audit_count) !=
            static_cast<bool>(q->expected_final_timing_identities[i]) ||
        (i < q->final_audit_count) !=
            static_cast<bool>(q->expected_descriptor_identities[i]))
      return INVALID;
  const auto &p = *q->pooled;
  uint64_t pi = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&p), sizeof(p));
  if (!pi || pi != q->expected_pooled_identity || p.struct_size != sizeof(p) ||
      p.abi_version != 134 || p.accepted != 1 ||
      p.status != WM_MULTI_OBSERVATION_FINAL_COVERAGE_COMPLETE ||
      p.complete != 1 || p.final_audit_count != q->final_audit_count ||
      p.schema_match != 1 || p.exact_timing_match != 1 ||
      p.shared_calibration_lineage != 1 || p.final_observations_unique != 1 ||
      p.calibration_nonreuse_verified != 1 || p.canonical_input_order != 1 ||
      p.marginal_simultaneous_distinguished != 1 || p.finite_arithmetic != 1 ||
      p.exchangeability_observed || p.exchangeability_proven ||
      p.confidence_bound_proven || p.repeated_future_coverage_proven ||
      p.distribution_shift_robustness_proven ||
      p.causal_identification_proven || p.model_adequacy_proven || p.reserved0)
    return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 135;
  c.accepted = 1;
  c.status = WM_PHYSICAL_REGIME_STRATIFIED_COVERAGE_COMPLETE;
  c.complete = 1;
  c.analysis_revision = q->analysis_revision;
  c.final_audit_count = q->final_audit_count;
  c.continuous_channel_count = p.continuous_channel_count;
  c.discrete_channel_count = p.discrete_channel_count;
  c.pooled_match = c.shared_lineage = c.descriptors_dimensioned =
      c.outcome_blind_assignment = 1;
  c.analysis_evidence_hash = q->analysis_evidence_hash;
  c.analysis_id = q->analysis_id;
  c.analysis_provenance_hash = q->analysis_provenance_hash;
  c.pooled_identity = pi;
  c.pooled_id = p.aggregation_id;
  c.calibration_identity = p.calibration_identity;
  c.calibration_audit_collection_identity =
      p.calibration_audit_collection_identity;
  c.fitting_partition_id = p.fitting_partition_id;
  c.calibration_partition_id = p.calibration_partition_id;
  c.final_evaluation_partition_id = p.final_evaluation_partition_id;
  c.embodiment_id = p.embodiment_id;
  c.action_space_id = p.action_space_id;
  c.clock_domain_id = p.clock_domain_id;
  c.seconds_numerator = p.seconds_numerator;
  c.ticks_denominator = p.ticks_denominator;
  c.horizon_seconds_numerator = p.horizon_seconds_numerator;
  c.horizon_seconds_denominator = p.horizon_seconds_denominator;
  uint64_t prior = 0, total_contained = 0, total_partial = 0,
           total_disjoint = 0, total_dm = 0, total_dx = 0, total_sim = 0;
  double total_error = 0;
  for (uint32_t k = 0; k < q->final_audit_count; ++k) {
    const auto &a = q->final_audits[k];
    const auto &t = q->final_timings[k];
    const auto &d = q->descriptors[k];
    if (!valid_audit(a) || !valid_timing(t) || !valid_descriptor(d))
      return INVALID;
    uint64_t ai = wm_certificate_content_id(
                 reinterpret_cast<const unsigned char *>(&a), sizeof(a)),
             ti = wm_certificate_content_id(
                 reinterpret_cast<const unsigned char *>(&t), sizeof(t)),
             di = wm_certificate_content_id(
                 reinterpret_cast<const unsigned char *>(&d), sizeof(d));
    if (!ai || !ti || !di || ai != q->expected_final_audit_identities[k] ||
        ti != q->expected_final_timing_identities[k] ||
        di != q->expected_descriptor_identities[k] || ai <= prior ||
        d.final_audit_identity != ai || a.timing_identity != ti ||
        a.timing_id != t.timing_id ||
        a.final_evaluation_partition_id != t.final_evaluation_partition_id ||
        a.prediction_identity != t.prediction_identity ||
        a.clock_domain_id != t.clock_domain_id ||
        a.anchor_tick != t.anchor_tick ||
        a.observation_tick != t.observation_tick ||
        a.horizon_seconds_numerator != t.elapsed_seconds_numerator ||
        a.horizon_seconds_denominator != t.elapsed_seconds_denominator ||
        a.calibration_identity != p.calibration_identity ||
        a.calibration_audit_collection_identity !=
            p.calibration_audit_collection_identity ||
        a.fitting_partition_id != p.fitting_partition_id ||
        a.calibration_partition_id != p.calibration_partition_id ||
        a.final_evaluation_partition_id != p.final_evaluation_partition_id ||
        a.embodiment_id != p.embodiment_id ||
        a.action_space_id != p.action_space_id ||
        a.clock_domain_id != p.clock_domain_id ||
        t.seconds_numerator != p.seconds_numerator ||
        t.ticks_denominator != p.ticks_denominator ||
        a.horizon_seconds_numerator != p.horizon_seconds_numerator ||
        a.horizon_seconds_denominator != p.horizon_seconds_denominator)
      return INVALID;
    prior = ai;
    uint32_t si = 0;
    for (; si < c.stratum_count; ++si)
      if (c.strata[si].regime_key_identity == d.regime_key_identity)
        break;
    if (si == c.stratum_count) {
      if (c.stratum_count >= WM_MAX_PHYSICAL_REGIME_STRATA)
        return INVALID;
      c.strata[si].regime_key_identity = d.regime_key_identity;
      c.strata[si].key = d.key;
      ++c.stratum_count;
    } else if (!key_equal(c.strata[si].key, d.key))
      return INVALID;
    auto &s = c.strata[si];
    ++s.observation_count;
    s.continuous_observation_count += a.continuous_channel_count;
    s.discrete_observation_count += a.discrete_channel_count;
    s.contained_count += a.contained_count;
    s.partial_overlap_count += a.partial_overlap_count;
    s.disjoint_count += a.disjoint_count;
    s.discrete_match_count += a.discrete_match_count;
    s.discrete_mismatch_count += a.discrete_mismatch_count;
    if (a.contained_count == a.continuous_channel_count)
      ++s.simultaneous_containment_count;
    for (uint32_t i = 0; i < a.channel_count; ++i)
      if (a.channels[i].dynamics_kind == 1) {
        s.absolute_error_sum += a.channels[i].absolute_nominal_error;
        if (!std::isfinite(s.absolute_error_sum))
          return INVALID;
      }
    total_contained += a.contained_count;
    total_partial += a.partial_overlap_count;
    total_disjoint += a.disjoint_count;
    total_dm += a.discrete_match_count;
    total_dx += a.discrete_mismatch_count;
    if (a.contained_count == a.continuous_channel_count)
      ++total_sim;
  }
  if (total_contained != p.contained_count ||
      total_partial != p.partial_overlap_count ||
      total_disjoint != p.disjoint_count ||
      total_dm != p.discrete_match_count ||
      total_dx != p.discrete_mismatch_count ||
      total_sim != p.simultaneous_containment_count)
    return INVALID;
  for (uint32_t i = 0; i < c.stratum_count; ++i) {
    auto &s = c.strata[i];
    uint64_t mg = std::gcd(s.contained_count, s.continuous_observation_count),
             sg = std::gcd(s.simultaneous_containment_count,
                           s.observation_count);
    s.marginal_numerator = s.contained_count / mg;
    s.marginal_denominator = s.continuous_observation_count / mg;
    s.simultaneous_numerator = s.simultaneous_containment_count / sg;
    s.simultaneous_denominator = s.observation_count / sg;
    s.mean_absolute_error =
        s.absolute_error_sum / s.continuous_observation_count;
    s.marginal_empirical_containment =
        static_cast<double>(s.contained_count) / s.continuous_observation_count;
    s.simultaneous_empirical_containment =
        static_cast<double>(s.simultaneous_containment_count) /
        s.observation_count;
    if (!std::isfinite(s.mean_absolute_error) ||
        !std::isfinite(s.marginal_empirical_containment) ||
        !std::isfinite(s.simultaneous_empirical_containment))
      return INVALID;
    total_error += s.absolute_error_sum;
  }
  if (!std::isfinite(total_error) || total_error != p.absolute_error_sum)
    return INVALID;
  std::sort(c.strata, c.strata + c.stratum_count,
            [](const auto &a, const auto &b) {
              return a.regime_key_identity < b.regime_key_identity;
            });
  uint32_t worst = 0;
  for (uint32_t i = 1; i < c.stratum_count; ++i)
    if (worse(c.strata[i], c.strata[worst]))
      worst = i;
  c.worst_stratum_index = worst;
  c.worst_regime_key_identity = c.strata[worst].regime_key_identity;
  wm_declared_physical_regime_stratified_coverage_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 135;
  s.status = c.status;
  s.accepted = 1;
  s.complete = 1;
  s.proposal_only = 1;
  s.final_audit_count = c.final_audit_count;
  s.stratum_count = c.stratum_count;
  s.analysis_id = c.analysis_id;
  s.pooled_id = c.pooled_id;
  s.calibration_identity = c.calibration_identity;
  s.worst_stratum_index = c.worst_stratum_index;
  s.worst_regime_key_identity = c.worst_regime_key_identity;
  *out = c;
  *summary = s;
  return 0;
}
