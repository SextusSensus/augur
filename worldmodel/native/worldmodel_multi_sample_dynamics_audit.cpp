#include "worldmodel_multi_sample_dynamics_audit.h"
#include <algorithm>
#include <cmath>
#include <cstring>
#include <limits>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_multi_sample_dynamics_audit_certificate scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool zero_channel(const wm_dynamics_prediction_audit_channel &x) {
  wm_dynamics_prediction_audit_channel z{};
  return std::memcmp(&x, &z, sizeof(x)) == 0;
}
bool zero_aggregate(const wm_dynamics_channel_aggregate &x) {
  wm_dynamics_channel_aggregate z{};
  return std::memcmp(&x, &z, sizeof(x)) == 0;
}
bool key_match(const wm_dynamics_prediction_audit_channel &a,
               const wm_dynamics_prediction_audit_channel &b) {
  return a.entity_id == b.entity_id && a.entity_kind == b.entity_kind &&
         a.quantity_kind == b.quantity_kind &&
         a.component_index == b.component_index && a.unit == b.unit &&
         a.dynamics_kind == b.dynamics_kind;
}
bool valid_timing(const wm_exact_prediction_evaluation_timing &t) {
  if (t.struct_size != sizeof(t) || t.abi_version != 130 ||
      t.proposal_only != 1 || !t.timing_revision || t.disjoint_declared != 1 ||
      t.reserved0 || t.reserved1 || t.reserved2 || !t.timing_evidence_hash ||
      !t.timing_id || !t.timing_provenance_hash || !t.dataset_id ||
      !t.training_partition_id || !t.evaluation_partition_id ||
      t.training_partition_id == t.evaluation_partition_id ||
      !t.training_transition_identity || !t.clock_domain_id ||
      t.observation_tick <= t.anchor_tick || !t.seconds_numerator ||
      !t.ticks_denominator ||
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
bool valid_audit(const wm_held_out_dynamics_prediction_audit_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 130 || c.accepted != 1 ||
      c.status != WM_DYNAMICS_AUDIT_COMPLETE || c.complete != 1 ||
      !c.audit_revision || !c.channel_count ||
      c.channel_count > WM_MAX_PHYSICAL_STATE_CHANNELS ||
      !c.continuous_channel_count ||
      c.continuous_channel_count + c.discrete_channel_count !=
          c.channel_count ||
      c.schema_match != 1 || c.timing_match != 1 ||
      c.disjoint_evaluation != 1 || c.iid_proven || c.future_coverage_proven ||
      c.calibrated || c.causal_identification_proven ||
      c.model_adequacy_proven || c.reserved0 || !c.audit_evidence_hash ||
      !c.audit_id || !c.audit_provenance_hash || !c.prediction_identity ||
      !c.prediction_id || !c.transition_identity || !c.transition_id ||
      !c.observation_identity || !c.observation_binding_id ||
      !c.timing_identity || !c.timing_id || !c.dataset_id ||
      !c.training_partition_id || !c.evaluation_partition_id ||
      c.training_partition_id == c.evaluation_partition_id || !c.candidate_id ||
      !c.embodiment_id || !c.action_space_id || !c.clock_domain_id ||
      c.observation_tick <= c.anchor_tick || !c.horizon_seconds_numerator ||
      !c.horizon_seconds_denominator ||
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
      if (x.relation == WM_PREDICTION_RELATION_CONTAINED)
        ++co;
      else if (x.relation == WM_PREDICTION_RELATION_PARTIAL_OVERLAP)
        ++pa;
      else if (x.relation == WM_PREDICTION_RELATION_DISJOINT)
        ++di;
      else
        return false;
    } else if (x.dynamics_kind == 2) {
      ++discrete;
      if (x.signed_nominal_error || x.absolute_nominal_error)
        return false;
      if (x.relation == WM_PREDICTION_RELATION_DISCRETE_MATCH) {
        if (x.observed_nominal != x.predicted_nominal)
          return false;
        ++dm;
      } else if (x.relation == WM_PREDICTION_RELATION_DISCRETE_MISMATCH) {
        if (x.observed_nominal == x.predicted_nominal)
          return false;
        ++dx;
      } else
        return false;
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

extern "C" uint32_t wm_aggregate_multi_sample_dynamics_audits(
    const wm_multi_sample_dynamics_audit_request *q,
    wm_multi_sample_dynamics_audit_certificate *out,
    wm_multi_sample_dynamics_audit_summary *summary) {
  if (!q || !out || !summary || !q->audits || !q->timings)
    return INVALID;
  size_t an = static_cast<size_t>(q->audit_count) * sizeof(*q->audits),
         tn = static_cast<size_t>(q->audit_count) * sizeof(*q->timings);
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->audits, an) ||
      overlaps(summary, sizeof(*summary), q->audits, an) ||
      overlaps(out, sizeof(*out), q->timings, tn) ||
      overlaps(summary, sizeof(*summary), q->timings, tn))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 131 ||
      q->proposal_only != 1 || !q->aggregation_revision || !q->audit_count ||
      q->audit_count > WM_MAX_DYNAMICS_AUDIT_SAMPLES || q->reserved0 ||
      q->reserved1 || q->reserved2 || !q->aggregation_evidence_hash ||
      !q->aggregation_id || !q->aggregation_provenance_hash)
    return INVALID;
  for (uint32_t i = 0; i < WM_MAX_DYNAMICS_AUDIT_SAMPLES; ++i)
    if ((i < q->audit_count) !=
            static_cast<bool>(q->expected_audit_identities[i]) ||
        (i < q->audit_count) !=
            static_cast<bool>(q->expected_timing_identities[i]))
      return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 131;
  c.accepted = 1;
  c.status = WM_MULTI_SAMPLE_DYNAMICS_AUDIT_COMPLETE;
  c.complete = 1;
  c.aggregation_revision = q->aggregation_revision;
  c.audit_count = q->audit_count;
  c.schema_match = c.exact_timing_match = c.disjoint_evaluation =
      c.duplicate_free = c.canonical_input_order = c.micro_macro_distinguished =
          c.finite_arithmetic = 1;
  c.aggregation_evidence_hash = q->aggregation_evidence_hash;
  c.aggregation_id = q->aggregation_id;
  c.aggregation_provenance_hash = q->aggregation_provenance_hash;
  uint64_t prior_audit = 0;
  double macro_error_sum = 0, macro_coverage_sum = 0;
  for (uint32_t k = 0; k < q->audit_count; ++k) {
    const auto &a = q->audits[k];
    const auto &t = q->timings[k];
    if (!valid_audit(a) || !valid_timing(t))
      return INVALID;
    uint64_t ai = wm_certificate_content_id(
                 reinterpret_cast<const unsigned char *>(&a), sizeof(a)),
             ti = wm_certificate_content_id(
                 reinterpret_cast<const unsigned char *>(&t), sizeof(t));
    if (!ai || !ti || ai != q->expected_audit_identities[k] ||
        ti != q->expected_timing_identities[k] || ai <= prior_audit ||
        a.timing_identity != ti || a.timing_id != t.timing_id ||
        a.dataset_id != t.dataset_id ||
        a.training_partition_id != t.training_partition_id ||
        a.evaluation_partition_id != t.evaluation_partition_id ||
        a.transition_identity != t.training_transition_identity ||
        a.observation_identity == a.transition_identity ||
        a.clock_domain_id != t.clock_domain_id ||
        a.anchor_tick != t.anchor_tick ||
        a.observation_tick != t.observation_tick ||
        a.horizon_seconds_numerator != t.elapsed_seconds_numerator ||
        a.horizon_seconds_denominator != t.elapsed_seconds_denominator)
      return INVALID;
    for (uint32_t j = 0; j < k; ++j)
      if (a.observation_identity == q->audits[j].observation_identity ||
          a.observation_identity == q->audits[j].transition_identity ||
          a.transition_identity == q->audits[j].observation_identity)
        return INVALID;
    prior_audit = ai;
    if (k == 0) {
      c.channel_count = a.channel_count;
      c.continuous_channel_count = a.continuous_channel_count;
      c.discrete_channel_count = a.discrete_channel_count;
      c.dataset_id = a.dataset_id;
      c.evaluation_partition_id = a.evaluation_partition_id;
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
               a.dataset_id != c.dataset_id ||
               a.evaluation_partition_id != c.evaluation_partition_id ||
               a.embodiment_id != c.embodiment_id ||
               a.action_space_id != c.action_space_id ||
               a.clock_domain_id != c.clock_domain_id ||
               t.seconds_numerator != c.seconds_numerator ||
               t.ticks_denominator != c.ticks_denominator ||
               a.horizon_seconds_numerator != c.horizon_seconds_numerator ||
               a.horizon_seconds_denominator != c.horizon_seconds_denominator)
      return INVALID;
    double audit_error = 0;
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
      } else if (!key_match(x, q->audits[0].channels[i]))
        return INVALID;
      ++z.observation_count;
      if (x.dynamics_kind == 1) {
        audit_error += x.absolute_nominal_error;
        z.absolute_error_sum += x.absolute_nominal_error;
        if (!std::isfinite(audit_error) || !std::isfinite(z.absolute_error_sum))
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
    macro_error_sum += audit_error / a.continuous_channel_count;
    macro_coverage_sum +=
        static_cast<double>(a.contained_count) / a.continuous_channel_count;
    if (!std::isfinite(macro_error_sum) || !std::isfinite(macro_coverage_sum))
      return INVALID;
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
      static_cast<uint64_t>(c.audit_count) * c.continuous_channel_count;
  c.discrete_observation_count =
      static_cast<uint64_t>(c.audit_count) * c.discrete_channel_count;
  uint64_t g = std::gcd(c.contained_count, c.continuous_observation_count);
  c.containment_numerator = c.contained_count / g;
  c.containment_denominator = c.continuous_observation_count / g;
  c.micro_mean_absolute_error =
      c.absolute_error_sum / c.continuous_observation_count;
  c.macro_mean_absolute_error = macro_error_sum / c.audit_count;
  c.micro_empirical_containment =
      static_cast<double>(c.contained_count) / c.continuous_observation_count;
  c.macro_empirical_containment = macro_coverage_sum / c.audit_count;
  if (!std::isfinite(c.micro_mean_absolute_error) ||
      !std::isfinite(c.macro_mean_absolute_error) ||
      !std::isfinite(c.micro_empirical_containment) ||
      !std::isfinite(c.macro_empirical_containment))
    return INVALID;
  wm_multi_sample_dynamics_audit_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 131;
  s.status = c.status;
  s.accepted = 1;
  s.complete = 1;
  s.proposal_only = 1;
  s.audit_count = c.audit_count;
  s.channel_count = c.channel_count;
  s.continuous_channel_count = c.continuous_channel_count;
  s.discrete_channel_count = c.discrete_channel_count;
  s.aggregation_id = c.aggregation_id;
  s.dataset_id = c.dataset_id;
  s.evaluation_partition_id = c.evaluation_partition_id;
  s.continuous_observation_count = c.continuous_observation_count;
  s.containment_numerator = c.containment_numerator;
  s.containment_denominator = c.containment_denominator;
  s.micro_mean_absolute_error = c.micro_mean_absolute_error;
  s.macro_mean_absolute_error = c.macro_mean_absolute_error;
  *out = c;
  *summary = s;
  return 0;
}
