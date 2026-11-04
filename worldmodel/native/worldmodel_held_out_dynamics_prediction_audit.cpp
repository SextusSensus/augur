#include "worldmodel_held_out_dynamics_prediction_audit.h"

#include <cmath>
#include <cstddef>
#include <cstring>
#include <limits>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_held_out_dynamics_prediction_audit_certificate cert_scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}
bool zero_model_channel(const wm_interval_dynamics_channel &x) {
  wm_interval_dynamics_channel z{};
  return std::memcmp(&x, &z, sizeof(x)) == 0;
}
bool zero_state(const wm_physical_state_channel &x) {
  wm_physical_state_channel z{};
  return std::memcmp(&x, &z, sizeof(x)) == 0;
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
      !c.elapsed_seconds_numerator || !c.elapsed_seconds_denominator ||
      std::gcd(c.elapsed_seconds_numerator, c.elapsed_seconds_denominator) !=
          1 ||
      !c.horizon_seconds_numerator || !c.horizon_seconds_denominator ||
      std::gcd(c.horizon_seconds_numerator, c.horizon_seconds_denominator) != 1)
    return false;
  uint32_t continuous = 0, discrete = 0;
  for (uint32_t i = 0; i < WM_MAX_PHYSICAL_STATE_CHANNELS; ++i) {
    const auto &x = c.channels[i];
    if (i < c.state_channel_count) {
      if (!x.entity_id || x.reserved0 || x.reserved1 ||
          !std::isfinite(x.anchor_nominal) || !std::isfinite(x.anchor_lower) ||
          !std::isfinite(x.anchor_upper) || !std::isfinite(x.rate_nominal) ||
          !std::isfinite(x.rate_lower) || !std::isfinite(x.rate_upper) ||
          !std::isfinite(x.predicted_nominal) ||
          !std::isfinite(x.predicted_lower) ||
          !std::isfinite(x.predicted_upper) ||
          x.anchor_lower > x.anchor_nominal ||
          x.anchor_nominal > x.anchor_upper || x.rate_lower > x.rate_nominal ||
          x.rate_nominal > x.rate_upper ||
          x.predicted_lower > x.predicted_nominal ||
          x.predicted_nominal > x.predicted_upper)
        return false;
      if (x.dynamics_kind == WM_DYNAMICS_CHANNEL_CONTINUOUS) {
        if (!x.rate_unit)
          return false;
        ++continuous;
      } else if (x.dynamics_kind == WM_DYNAMICS_CHANNEL_DISCRETE) {
        if (x.quantity_kind != WM_STATE_QUANTITY_CONTACT_ACTIVE ||
            x.rate_unit || x.rate_nominal || x.rate_lower || x.rate_upper ||
            x.predicted_nominal != x.anchor_nominal ||
            x.predicted_lower != x.anchor_lower ||
            x.predicted_upper != x.anchor_upper)
          return false;
        ++discrete;
      } else
        return false;
    } else if (!zero_model_channel(x))
      return false;
  }
  return continuous == c.continuous_channel_count &&
         discrete == c.discrete_channel_count;
}
bool valid_transition(const wm_physical_transition_sample_certificate &c) {
  return c.struct_size == sizeof(c) && c.abi_version == 128 &&
         c.accepted == 1 && c.status == WM_PHYSICAL_TRANSITION_VALID &&
         c.valid == 1 && !c.unavailable && c.sample_revision &&
         c.state_channel_count &&
         c.state_channel_count <= WM_MAX_PHYSICAL_STATE_CHANNELS &&
         c.action_channel_count &&
         c.action_channel_count <= WM_MAX_ROBUST_ACTION_CHANNELS &&
         c.schema_match == 1 && c.timing_match == 1 && c.action_match == 1 &&
         c.interval_math_verified == 1 && !c.action_authenticity_proven &&
         !c.causal_attribution_proven && !c.dynamics_model_validated &&
         !c.representative_sample_proven && !c.reserved0 &&
         c.sample_evidence_hash && c.sample_id && c.sample_provenance_hash &&
         c.after_tick > c.before_tick &&
         c.elapsed_ticks == c.after_tick - c.before_tick && c.clock_domain_id &&
         c.candidate_id && c.embodiment_id && c.action_space_id;
}
bool valid_observation(
    const wm_physical_state_snapshot_binding_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 127 || c.accepted != 1 ||
      c.status != WM_PHYSICAL_STATE_BOUND || c.bound != 1 || c.current != 1 ||
      c.expired || c.abstained || !c.binding_revision || !c.control_mode ||
      !c.action_channel_count ||
      c.action_channel_count > WM_MAX_ROBUST_ACTION_CHANNELS ||
      !c.state_channel_count ||
      c.state_channel_count > WM_MAX_PHYSICAL_STATE_CHANNELS ||
      c.canonical_order != 1 || c.interval_consistent != 1 ||
      c.dimensional_consistency != 1 || c.sensor_calibration_proven ||
      c.estimator_correctness_proven || c.environment_complete ||
      c.causality_proven || c.reserved0 || !c.binding_evidence_hash ||
      !c.binding_id || !c.binding_provenance_hash || !c.snapshot_identity ||
      !c.snapshot_id || !c.candidate_id || !c.live_state_identity ||
      !c.embodiment_id || !c.action_space_id || !c.clock_domain_id)
    return false;
  for (uint32_t i = 0; i < WM_MAX_PHYSICAL_STATE_CHANNELS; ++i) {
    const auto &x = c.state_channels[i];
    if (i < c.state_channel_count) {
      if (!x.entity_id || x.reserved0 || x.reserved1 ||
          !std::isfinite(x.nominal_value) || !std::isfinite(x.lower_bound) ||
          !std::isfinite(x.upper_bound) || x.lower_bound > x.nominal_value ||
          x.nominal_value > x.upper_bound)
        return false;
    } else if (!zero_state(x))
      return false;
  }
  return true;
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
  const uint64_t elapsed = t.observation_tick - t.anchor_tick,
                 cancel = std::gcd(elapsed, t.ticks_denominator),
                 ticks = elapsed / cancel, den = t.ticks_denominator / cancel;
  if (ticks > std::numeric_limits<uint64_t>::max() / t.seconds_numerator)
    return false;
  const uint64_t num = ticks * t.seconds_numerator, g = std::gcd(num, den);
  return num / g == t.elapsed_seconds_numerator &&
         den / g == t.elapsed_seconds_denominator;
}
bool key_match(const wm_interval_dynamics_channel &p,
               const wm_physical_state_channel &o) {
  return p.entity_id == o.entity_id && p.entity_kind == o.entity_kind &&
         p.quantity_kind == o.quantity_kind &&
         p.component_index == o.component_index && p.state_unit == o.unit;
}
} // namespace

extern "C" uint32_t wm_audit_held_out_dynamics_prediction(
    const wm_held_out_dynamics_prediction_audit_request *q,
    wm_held_out_dynamics_prediction_audit_certificate *out,
    wm_held_out_dynamics_prediction_audit_summary *summary) {
  if (!q || !out || !summary || !q->prediction || !q->training_transition ||
      !q->observation || !q->timing)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->prediction, sizeof(*q->prediction)) ||
      overlaps(summary, sizeof(*summary), q->prediction,
               sizeof(*q->prediction)) ||
      overlaps(out, sizeof(*out), q->training_transition,
               sizeof(*q->training_transition)) ||
      overlaps(summary, sizeof(*summary), q->training_transition,
               sizeof(*q->training_transition)) ||
      overlaps(out, sizeof(*out), q->observation, sizeof(*q->observation)) ||
      overlaps(summary, sizeof(*summary), q->observation,
               sizeof(*q->observation)) ||
      overlaps(out, sizeof(*out), q->timing, sizeof(*q->timing)) ||
      overlaps(summary, sizeof(*summary), q->timing, sizeof(*q->timing)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 130 ||
      q->proposal_only != 1 || !q->audit_revision || q->reserved0 ||
      q->reserved1 || q->reserved2 || q->reserved3 || !q->audit_evidence_hash ||
      !q->audit_id || !q->audit_provenance_hash ||
      !q->expected_prediction_identity || !q->expected_transition_identity ||
      !q->expected_observation_identity || !q->expected_timing_identity ||
      !valid_prediction(*q->prediction) ||
      !valid_transition(*q->training_transition) ||
      !valid_observation(*q->observation) || !valid_timing(*q->timing))
    return INVALID;
  const auto &p = *q->prediction;
  const auto &t = *q->training_transition;
  const auto &o = *q->observation;
  const auto &e = *q->timing;
  const uint64_t pi = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&p), sizeof(p)),
                 ti = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&t), sizeof(t)),
                 oi = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&o), sizeof(o)),
                 ei = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&e), sizeof(e));
  if (!pi || !ti || !oi || !ei || pi != q->expected_prediction_identity ||
      ti != q->expected_transition_identity ||
      oi != q->expected_observation_identity ||
      ei != q->expected_timing_identity || p.transition_identity != ti ||
      p.transition_id != t.sample_id || e.training_transition_identity != ti ||
      p.state_channel_count != o.state_channel_count ||
      p.embodiment_id != o.embodiment_id ||
      p.action_space_id != o.action_space_id ||
      p.clock_domain_id != o.clock_domain_id ||
      e.clock_domain_id != p.clock_domain_id || e.anchor_tick != t.after_tick ||
      e.observation_tick != o.observation_tick ||
      e.elapsed_seconds_numerator != p.horizon_seconds_numerator ||
      e.elapsed_seconds_denominator != p.horizon_seconds_denominator)
    return INVALID;
  for (uint32_t i = 0; i < p.state_channel_count; ++i)
    if (!key_match(p.channels[i], o.state_channels[i]))
      return INVALID;
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 130;
  c.accepted = 1;
  c.status = WM_DYNAMICS_AUDIT_COMPLETE;
  c.complete = 1;
  c.audit_revision = q->audit_revision;
  c.channel_count = p.state_channel_count;
  c.continuous_channel_count = p.continuous_channel_count;
  c.discrete_channel_count = p.discrete_channel_count;
  c.schema_match = c.timing_match = c.disjoint_evaluation = 1;
  c.audit_evidence_hash = q->audit_evidence_hash;
  c.audit_id = q->audit_id;
  c.audit_provenance_hash = q->audit_provenance_hash;
  c.prediction_identity = pi;
  c.prediction_id = p.model_id;
  c.transition_identity = ti;
  c.transition_id = t.sample_id;
  c.observation_identity = oi;
  c.observation_binding_id = o.binding_id;
  c.timing_identity = ei;
  c.timing_id = e.timing_id;
  c.dataset_id = e.dataset_id;
  c.training_partition_id = e.training_partition_id;
  c.evaluation_partition_id = e.evaluation_partition_id;
  c.candidate_id = p.candidate_id;
  c.embodiment_id = p.embodiment_id;
  c.action_space_id = p.action_space_id;
  c.clock_domain_id = p.clock_domain_id;
  c.anchor_tick = e.anchor_tick;
  c.observation_tick = e.observation_tick;
  c.horizon_seconds_numerator = p.horizon_seconds_numerator;
  c.horizon_seconds_denominator = p.horizon_seconds_denominator;
  for (uint32_t i = 0; i < c.channel_count; ++i) {
    const auto &x = p.channels[i];
    const auto &y = o.state_channels[i];
    auto &z = c.channels[i];
    z.entity_id = x.entity_id;
    z.entity_kind = x.entity_kind;
    z.quantity_kind = x.quantity_kind;
    z.component_index = x.component_index;
    z.unit = x.state_unit;
    z.dynamics_kind = x.dynamics_kind;
    z.predicted_nominal = x.predicted_nominal;
    z.predicted_lower = x.predicted_lower;
    z.predicted_upper = x.predicted_upper;
    z.observed_nominal = y.nominal_value;
    z.observed_lower = y.lower_bound;
    z.observed_upper = y.upper_bound;
    if (x.dynamics_kind == WM_DYNAMICS_CHANNEL_DISCRETE) {
      z.relation = y.nominal_value == x.predicted_nominal
                       ? WM_PREDICTION_RELATION_DISCRETE_MATCH
                       : WM_PREDICTION_RELATION_DISCRETE_MISMATCH;
      if (z.relation == WM_PREDICTION_RELATION_DISCRETE_MATCH)
        ++c.discrete_match_count;
      else
        ++c.discrete_mismatch_count;
    } else {
      z.signed_nominal_error = y.nominal_value - x.predicted_nominal;
      z.absolute_nominal_error = std::fabs(z.signed_nominal_error);
      if (!std::isfinite(z.signed_nominal_error) ||
          !std::isfinite(z.absolute_nominal_error))
        return INVALID;
      if (y.lower_bound >= x.predicted_lower &&
          y.upper_bound <= x.predicted_upper) {
        z.relation = WM_PREDICTION_RELATION_CONTAINED;
        ++c.contained_count;
      } else if (y.upper_bound >= x.predicted_lower &&
                 y.lower_bound <= x.predicted_upper) {
        z.relation = WM_PREDICTION_RELATION_PARTIAL_OVERLAP;
        ++c.partial_overlap_count;
      } else {
        z.relation = WM_PREDICTION_RELATION_DISJOINT;
        ++c.disjoint_count;
      }
    }
  }
  const uint64_t g =
      std::gcd(static_cast<uint64_t>(c.contained_count),
               static_cast<uint64_t>(c.continuous_channel_count));
  c.containment_numerator = c.contained_count / g;
  c.containment_denominator = c.continuous_channel_count / g;
  wm_held_out_dynamics_prediction_audit_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 130;
  s.status = c.status;
  s.accepted = 1;
  s.complete = 1;
  s.proposal_only = 1;
  s.channel_count = c.channel_count;
  s.continuous_channel_count = c.continuous_channel_count;
  s.discrete_channel_count = c.discrete_channel_count;
  s.contained_count = c.contained_count;
  s.partial_overlap_count = c.partial_overlap_count;
  s.disjoint_count = c.disjoint_count;
  s.discrete_match_count = c.discrete_match_count;
  s.discrete_mismatch_count = c.discrete_mismatch_count;
  s.audit_id = c.audit_id;
  s.candidate_id = c.candidate_id;
  s.dataset_id = c.dataset_id;
  s.evaluation_partition_id = c.evaluation_partition_id;
  s.containment_numerator = c.containment_numerator;
  s.containment_denominator = c.containment_denominator;
  *out = c;
  *summary = s;
  return 0;
}
