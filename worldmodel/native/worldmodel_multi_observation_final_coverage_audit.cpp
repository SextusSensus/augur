#include "worldmodel_multi_observation_final_coverage_audit.h"
#include <cmath>
#include <cstring>
#include <limits>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_multi_observation_final_coverage_certificate scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool zero_channel(const wm_final_conformal_dynamics_audit_channel &x) {
  wm_final_conformal_dynamics_audit_channel z{};
  return std::memcmp(&x, &z, sizeof(x)) == 0;
}
bool zero_aggregate(const wm_final_coverage_channel_aggregate &x) {
  wm_final_coverage_channel_aggregate z{};
  return std::memcmp(&x, &z, sizeof(x)) == 0;
}
bool key_match(const wm_final_conformal_dynamics_audit_channel &a,
               const wm_final_conformal_dynamics_audit_channel &b) {
  return a.entity_id == b.entity_id && a.entity_kind == b.entity_kind &&
         a.quantity_kind == b.quantity_kind &&
         a.component_index == b.component_index && a.unit == b.unit &&
         a.dynamics_kind == b.dynamics_kind;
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
      !c.calibration_id || !c.prediction_identity || !c.prediction_id ||
      !c.transition_identity || !c.observation_identity || !c.timing_identity ||
      !c.nonreuse_witness_identity ||
      !c.calibration_audit_collection_identity || !c.fitting_partition_id ||
      !c.calibration_partition_id || !c.final_evaluation_partition_id ||
      c.fitting_partition_id == c.calibration_partition_id ||
      c.fitting_partition_id == c.final_evaluation_partition_id ||
      c.calibration_partition_id == c.final_evaluation_partition_id ||
      !c.candidate_id || !c.embodiment_id || !c.action_space_id ||
      !c.clock_domain_id || c.observation_tick <= c.anchor_tick ||
      !c.horizon_seconds_numerator || !c.horizon_seconds_denominator ||
      std::gcd(c.horizon_seconds_numerator, c.horizon_seconds_denominator) != 1)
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
      discrete != c.discrete_channel_count || co + pa + di != continuous ||
      dm + dx != discrete)
    return false;
  uint64_t g =
      std::gcd(static_cast<uint64_t>(co), static_cast<uint64_t>(continuous));
  return c.containment_numerator == co / g &&
         c.containment_denominator == continuous / g;
}
} // namespace

extern "C" uint32_t wm_aggregate_multi_observation_final_coverage(
    const wm_multi_observation_final_coverage_request *q,
    wm_multi_observation_final_coverage_certificate *out,
    wm_multi_observation_final_coverage_summary *summary) {
  if (!q || !out || !summary || !q->final_audits || !q->final_timings)
    return INVALID;
  size_t an = static_cast<size_t>(q->final_audit_count) *
              sizeof(*q->final_audits),
         tn = static_cast<size_t>(q->final_audit_count) *
              sizeof(*q->final_timings);
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->final_audits, an) ||
      overlaps(summary, sizeof(*summary), q->final_audits, an) ||
      overlaps(out, sizeof(*out), q->final_timings, tn) ||
      overlaps(summary, sizeof(*summary), q->final_timings, tn))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 134 ||
      q->proposal_only != 1 || !q->aggregation_revision ||
      !q->final_audit_count ||
      q->final_audit_count > WM_MAX_DYNAMICS_AUDIT_SAMPLES || q->reserved0 ||
      q->reserved1 || q->reserved2 || !q->aggregation_evidence_hash ||
      !q->aggregation_id || !q->aggregation_provenance_hash)
    return INVALID;
  for (uint32_t i = 0; i < WM_MAX_DYNAMICS_AUDIT_SAMPLES; ++i)
    if ((i < q->final_audit_count) !=
            static_cast<bool>(q->expected_final_audit_identities[i]) ||
        (i < q->final_audit_count) !=
            static_cast<bool>(q->expected_final_timing_identities[i]))
      return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 134;
  c.accepted = 1;
  c.status = WM_MULTI_OBSERVATION_FINAL_COVERAGE_COMPLETE;
  c.complete = 1;
  c.aggregation_revision = q->aggregation_revision;
  c.final_audit_count = q->final_audit_count;
  c.schema_match = c.exact_timing_match = c.shared_calibration_lineage =
      c.final_observations_unique = c.calibration_nonreuse_verified =
          c.canonical_input_order = c.marginal_simultaneous_distinguished =
              c.finite_arithmetic = 1;
  c.exchangeability_assumed = 1;
  c.aggregation_evidence_hash = q->aggregation_evidence_hash;
  c.aggregation_id = q->aggregation_id;
  c.aggregation_provenance_hash = q->aggregation_provenance_hash;
  uint64_t prior = 0;
  for (uint32_t k = 0; k < q->final_audit_count; ++k) {
    const auto &a = q->final_audits[k];
    const auto &t = q->final_timings[k];
    if (!valid_audit(a) || !valid_timing(t))
      return INVALID;
    uint64_t ai = wm_certificate_content_id(
                 reinterpret_cast<const unsigned char *>(&a), sizeof(a)),
             ti = wm_certificate_content_id(
                 reinterpret_cast<const unsigned char *>(&t), sizeof(t));
    if (!ai || !ti || ai != q->expected_final_audit_identities[k] ||
        ti != q->expected_final_timing_identities[k] || ai <= prior ||
        a.timing_identity != ti || a.timing_id != t.timing_id ||
        a.prediction_identity != t.prediction_identity ||
        a.final_evaluation_partition_id != t.final_evaluation_partition_id ||
        a.clock_domain_id != t.clock_domain_id ||
        a.anchor_tick != t.anchor_tick ||
        a.observation_tick != t.observation_tick ||
        a.horizon_seconds_numerator != t.elapsed_seconds_numerator ||
        a.horizon_seconds_denominator != t.elapsed_seconds_denominator)
      return INVALID;
    for (uint32_t j = 0; j < k; ++j)
      if (a.observation_identity == q->final_audits[j].observation_identity)
        return INVALID;
    prior = ai;
    if (k == 0) {
      c.channel_count = a.channel_count;
      c.continuous_channel_count = a.continuous_channel_count;
      c.discrete_channel_count = a.discrete_channel_count;
      c.calibration_identity = a.calibration_identity;
      c.calibration_id = a.calibration_id;
      c.calibration_audit_collection_identity =
          a.calibration_audit_collection_identity;
      c.fitting_partition_id = a.fitting_partition_id;
      c.calibration_partition_id = a.calibration_partition_id;
      c.final_evaluation_partition_id = a.final_evaluation_partition_id;
      c.embodiment_id = a.embodiment_id;
      c.action_space_id = a.action_space_id;
      c.clock_domain_id = a.clock_domain_id;
      c.seconds_numerator = t.seconds_numerator;
      c.ticks_denominator = t.ticks_denominator;
      c.horizon_seconds_numerator = a.horizon_seconds_numerator;
      c.horizon_seconds_denominator = a.horizon_seconds_denominator;
    } else if (a.channel_count != c.channel_count ||
               a.continuous_channel_count != c.continuous_channel_count ||
               a.discrete_channel_count != c.discrete_channel_count ||
               a.calibration_identity != c.calibration_identity ||
               a.calibration_id != c.calibration_id ||
               a.calibration_audit_collection_identity !=
                   c.calibration_audit_collection_identity ||
               a.fitting_partition_id != c.fitting_partition_id ||
               a.calibration_partition_id != c.calibration_partition_id ||
               a.final_evaluation_partition_id !=
                   c.final_evaluation_partition_id ||
               a.embodiment_id != c.embodiment_id ||
               a.action_space_id != c.action_space_id ||
               a.clock_domain_id != c.clock_domain_id ||
               t.seconds_numerator != c.seconds_numerator ||
               t.ticks_denominator != c.ticks_denominator ||
               a.horizon_seconds_numerator != c.horizon_seconds_numerator ||
               a.horizon_seconds_denominator != c.horizon_seconds_denominator)
      return INVALID;
    if (a.contained_count == a.continuous_channel_count)
      ++c.simultaneous_containment_count;
    for (uint32_t i = 0; i < c.channel_count; ++i) {
      const auto &x = a.channels[i];
      auto &z = c.channels[i];
      if (k == 0) {
        z.entity_id = x.entity_id;
        z.entity_kind = x.entity_kind;
        z.quantity_kind = x.quantity_kind;
        z.component_index = x.component_index;
        z.unit = x.unit;
        z.dynamics_kind = x.dynamics_kind;
      } else if (!key_match(x, q->final_audits[0].channels[i]))
        return INVALID;
      ++z.observation_count;
      if (x.dynamics_kind == 1) {
        z.absolute_error_sum += x.absolute_nominal_error;
        if (!std::isfinite(z.absolute_error_sum))
          return INVALID;
        if (x.relation == 1)
          ++z.contained_count;
        else if (x.relation == 2)
          ++z.partial_overlap_count;
        else
          ++z.disjoint_count;
      } else if (x.relation == 4)
        ++z.discrete_match_count;
      else
        ++z.discrete_mismatch_count;
    }
  }
  for (uint32_t i = 0; i < c.channel_count; ++i) {
    auto &z = c.channels[i];
    if (z.dynamics_kind == 1) {
      z.mean_absolute_error = z.absolute_error_sum / z.observation_count;
      z.empirical_containment =
          static_cast<double>(z.contained_count) / z.observation_count;
      c.absolute_error_sum += z.absolute_error_sum;
      c.contained_count += z.contained_count;
      c.partial_overlap_count += z.partial_overlap_count;
      c.disjoint_count += z.disjoint_count;
    } else {
      c.discrete_match_count += z.discrete_match_count;
      c.discrete_mismatch_count += z.discrete_mismatch_count;
    }
    if (!std::isfinite(z.mean_absolute_error) ||
        !std::isfinite(z.empirical_containment) ||
        !std::isfinite(c.absolute_error_sum))
      return INVALID;
  }
  for (uint32_t i = c.channel_count; i < WM_MAX_PHYSICAL_STATE_CHANNELS; ++i)
    if (!zero_aggregate(c.channels[i]))
      return INVALID;
  c.continuous_observation_count =
      static_cast<uint64_t>(c.final_audit_count) * c.continuous_channel_count;
  c.discrete_observation_count =
      static_cast<uint64_t>(c.final_audit_count) * c.discrete_channel_count;
  c.simultaneous_observation_count = c.final_audit_count;
  uint64_t mg = std::gcd(c.contained_count, c.continuous_observation_count),
           sg = std::gcd(c.simultaneous_containment_count,
                         c.simultaneous_observation_count);
  c.marginal_containment_numerator = c.contained_count / mg;
  c.marginal_containment_denominator = c.continuous_observation_count / mg;
  c.simultaneous_containment_numerator = c.simultaneous_containment_count / sg;
  c.simultaneous_containment_denominator =
      c.simultaneous_observation_count / sg;
  c.mean_absolute_error = c.absolute_error_sum / c.continuous_observation_count;
  c.marginal_empirical_containment =
      static_cast<double>(c.contained_count) / c.continuous_observation_count;
  c.simultaneous_empirical_containment =
      static_cast<double>(c.simultaneous_containment_count) /
      c.simultaneous_observation_count;
  if (!std::isfinite(c.mean_absolute_error) ||
      !std::isfinite(c.marginal_empirical_containment) ||
      !std::isfinite(c.simultaneous_empirical_containment))
    return INVALID;
  wm_multi_observation_final_coverage_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 134;
  s.status = c.status;
  s.accepted = 1;
  s.complete = 1;
  s.proposal_only = 1;
  s.final_audit_count = c.final_audit_count;
  s.channel_count = c.channel_count;
  s.continuous_channel_count = c.continuous_channel_count;
  s.discrete_channel_count = c.discrete_channel_count;
  s.exchangeability_assumed = 1;
  s.aggregation_id = c.aggregation_id;
  s.calibration_id = c.calibration_id;
  s.final_evaluation_partition_id = c.final_evaluation_partition_id;
  s.marginal_containment_numerator = c.marginal_containment_numerator;
  s.marginal_containment_denominator = c.marginal_containment_denominator;
  s.simultaneous_containment_numerator = c.simultaneous_containment_numerator;
  s.simultaneous_containment_denominator =
      c.simultaneous_containment_denominator;
  *out = c;
  *summary = s;
  return 0;
}
