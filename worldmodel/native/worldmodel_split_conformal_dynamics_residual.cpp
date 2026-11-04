#include "worldmodel_split_conformal_dynamics_residual.h"
#include <algorithm>
#include <cmath>
#include <cstring>
#include <limits>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_split_conformal_dynamics_residual_certificate scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool zero_prediction_channel(const wm_interval_dynamics_channel &x) {
  wm_interval_dynamics_channel z{};
  return std::memcmp(&x, &z, sizeof(x)) == 0;
}
bool zero_audit_channel(const wm_dynamics_prediction_audit_channel &x) {
  wm_dynamics_prediction_audit_channel z{};
  return std::memcmp(&x, &z, sizeof(x)) == 0;
}
bool key_match(const wm_interval_dynamics_channel &a,
               const wm_dynamics_prediction_audit_channel &b) {
  return a.entity_id == b.entity_id && a.entity_kind == b.entity_kind &&
         a.quantity_kind == b.quantity_kind &&
         a.component_index == b.component_index && a.state_unit == b.unit &&
         a.dynamics_kind == b.dynamics_kind;
}
bool audit_key_match(const wm_dynamics_prediction_audit_channel &a,
                     const wm_dynamics_prediction_audit_channel &b) {
  return a.entity_id == b.entity_id && a.entity_kind == b.entity_kind &&
         a.quantity_kind == b.quantity_kind &&
         a.component_index == b.component_index && a.unit == b.unit &&
         a.dynamics_kind == b.dynamics_kind;
}
bool valid_prediction(const wm_interval_dynamics_baseline_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 129 || c.accepted != 1 ||
      c.status != WM_INTERVAL_DYNAMICS_PREDICTED || c.predicted != 1 ||
      !c.model_revision || !c.state_channel_count ||
      c.state_channel_count > WM_MAX_PHYSICAL_STATE_CHANNELS ||
      !c.continuous_channel_count ||
      c.continuous_channel_count + c.discrete_channel_count !=
          c.state_channel_count ||
      !c.action_channel_count ||
      c.action_channel_count > WM_MAX_ROBUST_ACTION_CHANNELS ||
      c.action_source_kind < 1 || c.action_source_kind > 4 ||
      c.finite_difference_verified != 1 || c.interval_euler_verified != 1 ||
      c.dimensional_mapping_verified != 1 || c.stationarity_proven ||
      c.causal_identification_proven || c.physical_law_complete ||
      c.learned_model_validated || c.multistep_stability_proven ||
      c.reserved0 || !c.model_evidence_hash || !c.model_id ||
      !c.model_provenance_hash || !c.transition_identity || !c.transition_id ||
      !c.horizon_identity || !c.horizon_id || !c.candidate_id ||
      !c.embodiment_id || !c.action_space_id || !c.clock_domain_id ||
      !c.horizon_seconds_numerator || !c.horizon_seconds_denominator ||
      std::gcd(c.horizon_seconds_numerator, c.horizon_seconds_denominator) != 1)
    return false;
  uint32_t continuous = 0, discrete = 0;
  for (uint32_t i = 0; i < WM_MAX_PHYSICAL_STATE_CHANNELS; ++i) {
    const auto &x = c.channels[i];
    if (i >= c.state_channel_count) {
      if (!zero_prediction_channel(x))
        return false;
      continue;
    }
    if (!x.entity_id || x.reserved0 || x.reserved1 ||
        !std::isfinite(x.predicted_nominal) ||
        !std::isfinite(x.predicted_lower) ||
        !std::isfinite(x.predicted_upper) ||
        x.predicted_lower > x.predicted_nominal ||
        x.predicted_nominal > x.predicted_upper)
      return false;
    if (x.dynamics_kind == WM_DYNAMICS_CHANNEL_CONTINUOUS) {
      if (!x.rate_unit)
        return false;
      ++continuous;
    } else if (x.dynamics_kind == WM_DYNAMICS_CHANNEL_DISCRETE) {
      if (x.quantity_kind != WM_STATE_QUANTITY_CONTACT_ACTIVE || x.rate_unit ||
          x.rate_nominal || x.rate_lower || x.rate_upper)
        return false;
      ++discrete;
    } else
      return false;
  }
  return continuous == c.continuous_channel_count &&
         discrete == c.discrete_channel_count;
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
      !c.transition_identity || !c.observation_identity || !c.timing_identity ||
      !c.dataset_id || !c.training_partition_id || !c.evaluation_partition_id ||
      c.training_partition_id == c.evaluation_partition_id ||
      !c.embodiment_id || !c.action_space_id || !c.clock_domain_id ||
      !c.horizon_seconds_numerator || !c.horizon_seconds_denominator)
    return false;
  uint32_t co = 0, pa = 0, di = 0, dm = 0, dx = 0, continuous = 0, discrete = 0;
  for (uint32_t i = 0; i < WM_MAX_PHYSICAL_STATE_CHANNELS; ++i) {
    const auto &x = c.channels[i];
    if (i >= c.channel_count) {
      if (!zero_audit_channel(x))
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
      if (x.relation == 1)
        ++co;
      else if (x.relation == 2)
        ++pa;
      else if (x.relation == 3)
        ++di;
      else
        return false;
    } else if (x.dynamics_kind == 2) {
      ++discrete;
      if (x.signed_nominal_error || x.absolute_nominal_error)
        return false;
      if (x.relation == 4) {
        if (x.observed_nominal != x.predicted_nominal)
          return false;
        ++dm;
      } else if (x.relation == 5) {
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
      discrete != c.discrete_channel_count)
    return false;
  uint64_t g =
      std::gcd(static_cast<uint64_t>(co), static_cast<uint64_t>(continuous));
  return c.containment_numerator == co / g &&
         c.containment_denominator == continuous / g;
}
bool valid_policy(const wm_dynamics_conformal_partition_policy &p) {
  return p.struct_size == sizeof(p) && p.abi_version == 132 &&
         p.proposal_only == 1 && p.policy_revision &&
         p.exchangeability_assumed == 1 && !p.reserved0 && !p.reserved1 &&
         !p.reserved2 && p.policy_evidence_hash && p.policy_id &&
         p.policy_provenance_hash && p.fitting_partition_id &&
         p.calibration_partition_id && p.final_evaluation_partition_id &&
         p.fitting_partition_id != p.calibration_partition_id &&
         p.fitting_partition_id != p.final_evaluation_partition_id &&
         p.calibration_partition_id != p.final_evaluation_partition_id &&
         p.alpha_numerator && p.alpha_denominator &&
         p.alpha_numerator < p.alpha_denominator &&
         std::gcd(p.alpha_numerator, p.alpha_denominator) == 1;
}
} // namespace

extern "C" uint32_t wm_calibrate_split_conformal_dynamics_residual(
    const wm_split_conformal_dynamics_residual_request *q,
    wm_split_conformal_dynamics_residual_certificate *out,
    wm_split_conformal_dynamics_residual_summary *summary) {
  if (!q || !out || !summary || !q->prediction || !q->policy ||
      !q->calibration_audits || !q->calibration_timings)
    return INVALID;
  size_t an = static_cast<size_t>(q->calibration_audit_count) *
              sizeof(*q->calibration_audits),
         tn = static_cast<size_t>(q->calibration_audit_count) *
              sizeof(*q->calibration_timings);
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->prediction, sizeof(*q->prediction)) ||
      overlaps(summary, sizeof(*summary), q->prediction,
               sizeof(*q->prediction)) ||
      overlaps(out, sizeof(*out), q->policy, sizeof(*q->policy)) ||
      overlaps(summary, sizeof(*summary), q->policy, sizeof(*q->policy)) ||
      overlaps(out, sizeof(*out), q->calibration_audits, an) ||
      overlaps(summary, sizeof(*summary), q->calibration_audits, an) ||
      overlaps(out, sizeof(*out), q->calibration_timings, tn) ||
      overlaps(summary, sizeof(*summary), q->calibration_timings, tn))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 132 ||
      q->proposal_only != 1 || !q->calibration_revision ||
      !q->calibration_audit_count ||
      q->calibration_audit_count > WM_MAX_DYNAMICS_AUDIT_SAMPLES ||
      q->reserved0 || q->reserved1 || q->reserved2 ||
      !q->calibration_evidence_hash || !q->calibration_id ||
      !q->calibration_provenance_hash || !q->expected_prediction_identity ||
      !q->expected_policy_identity || !valid_prediction(*q->prediction) ||
      !valid_policy(*q->policy))
    return INVALID;
  for (uint32_t i = 0; i < WM_MAX_DYNAMICS_AUDIT_SAMPLES; ++i)
    if ((i < q->calibration_audit_count) !=
            static_cast<bool>(q->expected_audit_identities[i]) ||
        (i < q->calibration_audit_count) !=
            static_cast<bool>(q->expected_timing_identities[i]))
      return INVALID;
  const auto &p = *q->prediction;
  const auto &policy = *q->policy;
  uint64_t pi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&p), sizeof(p)),
           poi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&policy),
               sizeof(policy));
  if (!pi || !poi || pi != q->expected_prediction_identity ||
      poi != q->expected_policy_identity)
    return INVALID;
  uint64_t complement = policy.alpha_denominator - policy.alpha_numerator;
  if (complement > std::numeric_limits<uint64_t>::max() /
                       (q->calibration_audit_count + 1ULL))
    return INVALID;
  uint64_t product = (q->calibration_audit_count + 1ULL) * complement,
           rank = product / policy.alpha_denominator +
                  (product % policy.alpha_denominator != 0);
  if (!rank || rank > q->calibration_audit_count)
    return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 132;
  c.accepted = 1;
  c.status = WM_SPLIT_CONFORMAL_DYNAMICS_RESIDUAL_COMPLETE;
  c.complete = 1;
  c.calibration_revision = q->calibration_revision;
  c.calibration_audit_count = q->calibration_audit_count;
  c.channel_count = p.state_channel_count;
  c.continuous_channel_count = p.continuous_channel_count;
  c.discrete_channel_count = p.discrete_channel_count;
  c.schema_match = c.exact_timing_match = c.partition_isolation =
      c.duplicate_free = c.canonical_input_order = c.rank_math_verified =
          c.directed_rounding_verified = c.discrete_semantics_preserved = 1;
  c.exchangeability_assumed = 1;
  c.calibration_evidence_hash = q->calibration_evidence_hash;
  c.calibration_id = q->calibration_id;
  c.calibration_provenance_hash = q->calibration_provenance_hash;
  c.prediction_identity = pi;
  c.prediction_id = p.model_id;
  c.policy_identity = poi;
  c.policy_id = policy.policy_id;
  c.fitting_partition_id = policy.fitting_partition_id;
  c.calibration_partition_id = policy.calibration_partition_id;
  c.final_evaluation_partition_id = policy.final_evaluation_partition_id;
  c.embodiment_id = p.embodiment_id;
  c.action_space_id = p.action_space_id;
  c.clock_domain_id = p.clock_domain_id;
  c.horizon_seconds_numerator = p.horizon_seconds_numerator;
  c.horizon_seconds_denominator = p.horizon_seconds_denominator;
  c.alpha_numerator = policy.alpha_numerator;
  c.alpha_denominator = policy.alpha_denominator;
  c.order_statistic_rank = rank;
  uint64_t prior = 0;
  for (uint32_t k = 0; k < q->calibration_audit_count; ++k) {
    const auto &a = q->calibration_audits[k];
    const auto &t = q->calibration_timings[k];
    if (!valid_audit(a) || !valid_timing(t))
      return INVALID;
    uint64_t ai = wm_certificate_content_id(
                 reinterpret_cast<const unsigned char *>(&a), sizeof(a)),
             ti = wm_certificate_content_id(
                 reinterpret_cast<const unsigned char *>(&t), sizeof(t));
    if (!ai || !ti || ai != q->expected_audit_identities[k] ||
        ti != q->expected_timing_identities[k] || ai <= prior ||
        a.timing_identity != ti || a.timing_id != t.timing_id ||
        a.training_partition_id != policy.fitting_partition_id ||
        a.evaluation_partition_id != policy.calibration_partition_id ||
        t.training_partition_id != policy.fitting_partition_id ||
        t.evaluation_partition_id != policy.calibration_partition_id ||
        a.transition_identity != t.training_transition_identity ||
        a.observation_identity == a.transition_identity ||
        a.embodiment_id != p.embodiment_id ||
        a.action_space_id != p.action_space_id ||
        a.clock_domain_id != p.clock_domain_id ||
        a.horizon_seconds_numerator != p.horizon_seconds_numerator ||
        a.horizon_seconds_denominator != p.horizon_seconds_denominator ||
        a.channel_count != p.state_channel_count ||
        a.continuous_channel_count != p.continuous_channel_count ||
        a.discrete_channel_count != p.discrete_channel_count)
      return INVALID;
    if (k == 0) {
      c.seconds_numerator = t.seconds_numerator;
      c.ticks_denominator = t.ticks_denominator;
    } else if (t.seconds_numerator != c.seconds_numerator ||
               t.ticks_denominator != c.ticks_denominator)
      return INVALID;
    for (uint32_t j = 0; j < k; ++j)
      if (a.observation_identity ==
              q->calibration_audits[j].observation_identity ||
          a.observation_identity ==
              q->calibration_audits[j].transition_identity ||
          a.transition_identity ==
              q->calibration_audits[j].observation_identity)
        return INVALID;
    for (uint32_t i = 0; i < c.channel_count; ++i)
      if (!key_match(p.channels[i], a.channels[i]) ||
          (k && !audit_key_match(a.channels[i],
                                 q->calibration_audits[0].channels[i])))
        return INVALID;
    prior = ai;
  }
  c.audit_collection_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(q->calibration_audits), an);
  c.timing_collection_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(q->calibration_timings), tn);
  if (!c.audit_collection_identity || !c.timing_collection_identity)
    return INVALID;
  for (uint32_t i = 0; i < c.channel_count; ++i) {
    const auto &x = p.channels[i];
    auto &z = c.channels[i];
    z.entity_id = x.entity_id;
    z.entity_kind = x.entity_kind;
    z.quantity_kind = x.quantity_kind;
    z.component_index = x.component_index;
    z.unit = x.state_unit;
    z.dynamics_kind = x.dynamics_kind;
    z.original_nominal = z.inflated_nominal = x.predicted_nominal;
    z.original_lower = x.predicted_lower;
    z.original_upper = x.predicted_upper;
    if (x.dynamics_kind == WM_DYNAMICS_CHANNEL_DISCRETE) {
      z.inflated_lower = x.predicted_lower;
      z.inflated_upper = x.predicted_upper;
      continue;
    }
    z.radius_applicable = 1;
    z.calibration_sample_count = q->calibration_audit_count;
    z.order_statistic_rank = static_cast<uint32_t>(rank);
    double scores[WM_MAX_DYNAMICS_AUDIT_SAMPLES]{};
    for (uint32_t k = 0; k < q->calibration_audit_count; ++k) {
      const auto &a = q->calibration_audits[k].channels[i];
      double left = a.predicted_lower - a.observed_lower,
             right = a.observed_upper - a.predicted_upper;
      if (!std::isfinite(left) || !std::isfinite(right))
        return INVALID;
      scores[k] = std::max(0.0, std::max(left, right));
      if (!std::isfinite(scores[k]))
        return INVALID;
    }
    std::sort(scores, scores + q->calibration_audit_count);
    z.residual_radius = scores[rank - 1];
    for (uint32_t k = 0; k < q->calibration_audit_count; ++k)
      if (scores[k] <= z.residual_radius)
        ++z.calibration_contained_count;
    double lower = x.predicted_lower - z.residual_radius,
           upper = x.predicted_upper + z.residual_radius;
    if (!std::isfinite(lower) || !std::isfinite(upper))
      return INVALID;
    z.inflated_lower =
        std::nextafter(lower, -std::numeric_limits<double>::infinity());
    z.inflated_upper =
        std::nextafter(upper, std::numeric_limits<double>::infinity());
    if (!std::isfinite(z.inflated_lower) || !std::isfinite(z.inflated_upper))
      return INVALID;
  }
  wm_split_conformal_dynamics_residual_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 132;
  s.status = c.status;
  s.accepted = 1;
  s.complete = 1;
  s.proposal_only = 1;
  s.calibration_audit_count = c.calibration_audit_count;
  s.channel_count = c.channel_count;
  s.continuous_channel_count = c.continuous_channel_count;
  s.discrete_channel_count = c.discrete_channel_count;
  s.exchangeability_assumed = 1;
  s.calibration_id = c.calibration_id;
  s.prediction_id = c.prediction_id;
  s.fitting_partition_id = c.fitting_partition_id;
  s.calibration_partition_id = c.calibration_partition_id;
  s.final_evaluation_partition_id = c.final_evaluation_partition_id;
  s.alpha_numerator = c.alpha_numerator;
  s.alpha_denominator = c.alpha_denominator;
  s.order_statistic_rank = c.order_statistic_rank;
  *out = c;
  *summary = s;
  return 0;
}
