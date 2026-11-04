#include "worldmodel_final_partition_conformal_dynamics_audit.h"
#include <cmath>
#include <cstring>
#include <limits>
#include <numeric>

/* The snapshot ABI names this lineage member audit_partition_id. */
#define partition_id audit_partition_id

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_final_partition_conformal_dynamics_audit_certificate scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool zero_prediction(const wm_interval_dynamics_channel &x) {
  wm_interval_dynamics_channel z{};
  return std::memcmp(&x, &z, sizeof(x)) == 0;
}
bool zero_state(const wm_physical_state_channel &x) {
  wm_physical_state_channel z{};
  return std::memcmp(&x, &z, sizeof(x)) == 0;
}
bool zero_calibrated(const wm_conformal_dynamics_channel &x) {
  wm_conformal_dynamics_channel z{};
  return std::memcmp(&x, &z, sizeof(x)) == 0;
}
bool key_match(const wm_conformal_dynamics_channel &a,
               const wm_physical_state_channel &b) {
  return a.entity_id == b.entity_id && a.entity_kind == b.entity_kind &&
         a.quantity_kind == b.quantity_kind &&
         a.component_index == b.component_index && a.unit == b.unit;
}
bool prediction_key_match(const wm_interval_dynamics_channel &a,
                          const wm_conformal_dynamics_channel &b) {
  return a.entity_id == b.entity_id && a.entity_kind == b.entity_kind &&
         a.quantity_kind == b.quantity_kind &&
         a.component_index == b.component_index && a.state_unit == b.unit &&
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
      !c.transition_identity || !c.transition_id || !c.model_id ||
      !c.candidate_id || !c.embodiment_id || !c.action_space_id ||
      !c.clock_domain_id || !c.horizon_seconds_numerator ||
      !c.horizon_seconds_denominator ||
      std::gcd(c.horizon_seconds_numerator, c.horizon_seconds_denominator) !=
          1 ||
      c.reserved0)
    return false;
  for (uint32_t i = 0; i < WM_MAX_PHYSICAL_STATE_CHANNELS; ++i) {
    const auto &x = c.channels[i];
    if (i >= c.state_channel_count) {
      if (!zero_prediction(x))
        return false;
      continue;
    }
    if (!x.entity_id || x.reserved0 || x.reserved1 ||
        !std::isfinite(x.predicted_nominal) ||
        !std::isfinite(x.predicted_lower) ||
        !std::isfinite(x.predicted_upper) ||
        x.predicted_lower > x.predicted_nominal ||
        x.predicted_nominal > x.predicted_upper ||
        (x.dynamics_kind != 1 && x.dynamics_kind != 2))
      return false;
  }
  return true;
}
bool valid_transition(const wm_physical_transition_sample_certificate &c) {
  return c.struct_size == sizeof(c) && c.abi_version == 128 &&
         c.accepted == 1 && c.status == WM_PHYSICAL_TRANSITION_VALID &&
         c.valid == 1 && !c.unavailable && c.sample_revision &&
         c.state_channel_count &&
         c.state_channel_count <= WM_MAX_PHYSICAL_STATE_CHANNELS &&
         c.schema_match == 1 && c.timing_match == 1 && c.action_match == 1 &&
         c.interval_math_verified == 1 && !c.reserved0 && c.sample_id &&
         c.after_tick > c.before_tick &&
         c.elapsed_ticks == c.after_tick - c.before_tick && c.clock_domain_id &&
         c.candidate_id && c.embodiment_id && c.action_space_id;
}
bool valid_observation(
    const wm_physical_state_snapshot_binding_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 127 || c.accepted != 1 ||
      c.status != WM_PHYSICAL_STATE_BOUND || c.bound != 1 || c.current != 1 ||
      c.expired || c.abstained || !c.binding_revision ||
      !c.state_channel_count ||
      c.state_channel_count > WM_MAX_PHYSICAL_STATE_CHANNELS ||
      c.canonical_order != 1 || c.interval_consistent != 1 ||
      c.dimensional_consistency != 1 || c.sensor_calibration_proven ||
      c.estimator_correctness_proven || c.environment_complete ||
      c.causality_proven || c.reserved0 || !c.binding_id || !c.candidate_id ||
      !c.embodiment_id || !c.action_space_id || !c.clock_domain_id ||
      !c.partition_id)
    return false;
  for (uint32_t i = 0; i < WM_MAX_PHYSICAL_STATE_CHANNELS; ++i) {
    const auto &x = c.state_channels[i];
    if (i >= c.state_channel_count) {
      if (!zero_state(x))
        return false;
      continue;
    }
    if (!x.entity_id || x.reserved0 || x.reserved1 ||
        !std::isfinite(x.nominal_value) || !std::isfinite(x.lower_bound) ||
        !std::isfinite(x.upper_bound) || x.lower_bound > x.nominal_value ||
        x.nominal_value > x.upper_bound)
      return false;
  }
  return true;
}
bool valid_calibration(
    const wm_split_conformal_dynamics_residual_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 132 || c.accepted != 1 ||
      c.status != WM_SPLIT_CONFORMAL_DYNAMICS_RESIDUAL_COMPLETE ||
      c.complete != 1 || !c.calibration_revision ||
      !c.calibration_audit_count ||
      c.calibration_audit_count > WM_MAX_DYNAMICS_AUDIT_SAMPLES ||
      !c.channel_count || c.channel_count > WM_MAX_PHYSICAL_STATE_CHANNELS ||
      !c.continuous_channel_count ||
      c.continuous_channel_count + c.discrete_channel_count !=
          c.channel_count ||
      c.schema_match != 1 || c.exact_timing_match != 1 ||
      c.partition_isolation != 1 || c.duplicate_free != 1 ||
      c.canonical_input_order != 1 || c.rank_math_verified != 1 ||
      c.directed_rounding_verified != 1 ||
      c.discrete_semantics_preserved != 1 || c.exchangeability_assumed != 1 ||
      c.exchangeability_observed || c.exchangeability_proven ||
      c.marginal_future_coverage_proven || c.simultaneous_coverage_proven ||
      c.causal_identification_proven || c.model_adequacy_proven ||
      c.reserved0 || !c.calibration_id || !c.prediction_identity ||
      !c.prediction_id || !c.audit_collection_identity ||
      !c.timing_collection_identity || !c.fitting_partition_id ||
      !c.calibration_partition_id || !c.final_evaluation_partition_id ||
      c.fitting_partition_id == c.calibration_partition_id ||
      c.fitting_partition_id == c.final_evaluation_partition_id ||
      c.calibration_partition_id == c.final_evaluation_partition_id ||
      !c.embodiment_id || !c.action_space_id || !c.clock_domain_id ||
      !c.horizon_seconds_numerator || !c.horizon_seconds_denominator ||
      !c.order_statistic_rank ||
      c.order_statistic_rank > c.calibration_audit_count)
    return false;
  for (uint32_t i = 0; i < WM_MAX_PHYSICAL_STATE_CHANNELS; ++i) {
    const auto &x = c.channels[i];
    if (i >= c.channel_count) {
      if (!zero_calibrated(x))
        return false;
      continue;
    }
    if (!x.entity_id || x.reserved0 || x.reserved1 || x.reserved2 ||
        !std::isfinite(x.residual_radius) ||
        !std::isfinite(x.original_nominal) ||
        !std::isfinite(x.original_lower) || !std::isfinite(x.original_upper) ||
        !std::isfinite(x.inflated_nominal) ||
        !std::isfinite(x.inflated_lower) || !std::isfinite(x.inflated_upper) ||
        x.original_lower > x.original_nominal ||
        x.original_nominal > x.original_upper ||
        x.inflated_lower > x.inflated_nominal ||
        x.inflated_nominal > x.inflated_upper ||
        x.original_nominal != x.inflated_nominal)
      return false;
    if (x.dynamics_kind == 1) {
      if (x.radius_applicable != 1 ||
          x.calibration_sample_count != c.calibration_audit_count ||
          x.order_statistic_rank != c.order_statistic_rank ||
          x.calibration_contained_count < x.order_statistic_rank ||
          x.inflated_lower !=
              std::nextafter(x.original_lower - x.residual_radius,
                             -std::numeric_limits<double>::infinity()) ||
          x.inflated_upper !=
              std::nextafter(x.original_upper + x.residual_radius,
                             std::numeric_limits<double>::infinity()))
        return false;
    } else if (x.dynamics_kind == 2) {
      if (x.radius_applicable || x.calibration_sample_count ||
          x.order_statistic_rank || x.calibration_contained_count ||
          x.residual_radius || x.inflated_lower != x.original_lower ||
          x.inflated_upper != x.original_upper)
        return false;
    } else
      return false;
  }
  return true;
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
bool valid_witness(const wm_calibration_nonreuse_witness &w) {
  return w.struct_size == sizeof(w) && w.abi_version == 133 &&
         w.proposal_only == 1 && w.witness_revision && w.complete == 1 &&
         !w.reserved0 && !w.reserved1 && !w.reserved2 &&
         w.witness_evidence_hash && w.witness_id && w.witness_provenance_hash &&
         w.calibration_certificate_identity && w.audit_collection_identity &&
         w.final_observation_identity && w.checked_calibration_audit_count;
}
bool valid_calibration_audit(
    const wm_held_out_dynamics_prediction_audit_certificate &a) {
  return a.struct_size == sizeof(a) && a.abi_version == 130 &&
         a.accepted == 1 && a.status == WM_DYNAMICS_AUDIT_COMPLETE &&
         a.complete == 1 && a.schema_match == 1 && a.timing_match == 1 &&
         a.disjoint_evaluation == 1 && !a.reserved0 && a.observation_identity &&
         a.transition_identity && a.training_partition_id &&
         a.evaluation_partition_id &&
         a.training_partition_id != a.evaluation_partition_id;
}
} // namespace

extern "C" uint32_t wm_audit_final_partition_conformal_dynamics(
    const wm_final_partition_conformal_dynamics_audit_request *q,
    wm_final_partition_conformal_dynamics_audit_certificate *out,
    wm_final_partition_conformal_dynamics_audit_summary *summary) {
  if (!q || !out || !summary || !q->calibration || !q->prediction ||
      !q->transition || !q->observation || !q->timing || !q->nonreuse_witness ||
      !q->calibration_audits)
    return INVALID;
  size_t an = static_cast<size_t>(q->calibration_audit_count) *
              sizeof(*q->calibration_audits);
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->calibration, sizeof(*q->calibration)) ||
      overlaps(summary, sizeof(*summary), q->calibration,
               sizeof(*q->calibration)) ||
      overlaps(out, sizeof(*out), q->prediction, sizeof(*q->prediction)) ||
      overlaps(summary, sizeof(*summary), q->prediction,
               sizeof(*q->prediction)) ||
      overlaps(out, sizeof(*out), q->transition, sizeof(*q->transition)) ||
      overlaps(summary, sizeof(*summary), q->transition,
               sizeof(*q->transition)) ||
      overlaps(out, sizeof(*out), q->observation, sizeof(*q->observation)) ||
      overlaps(summary, sizeof(*summary), q->observation,
               sizeof(*q->observation)) ||
      overlaps(out, sizeof(*out), q->timing, sizeof(*q->timing)) ||
      overlaps(summary, sizeof(*summary), q->timing, sizeof(*q->timing)) ||
      overlaps(out, sizeof(*out), q->nonreuse_witness,
               sizeof(*q->nonreuse_witness)) ||
      overlaps(summary, sizeof(*summary), q->nonreuse_witness,
               sizeof(*q->nonreuse_witness)) ||
      overlaps(out, sizeof(*out), q->calibration_audits, an) ||
      overlaps(summary, sizeof(*summary), q->calibration_audits, an))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 133 ||
      q->proposal_only != 1 || !q->audit_revision ||
      !q->calibration_audit_count ||
      q->calibration_audit_count > WM_MAX_DYNAMICS_AUDIT_SAMPLES ||
      q->reserved0 || q->reserved1 || q->reserved2 || !q->audit_evidence_hash ||
      !q->audit_id || !q->audit_provenance_hash ||
      !q->expected_calibration_identity || !q->expected_prediction_identity ||
      !q->expected_transition_identity || !q->expected_observation_identity ||
      !q->expected_timing_identity || !q->expected_nonreuse_witness_identity ||
      !q->expected_calibration_audit_collection_identity ||
      !valid_calibration(*q->calibration) ||
      !valid_prediction(*q->prediction) || !valid_transition(*q->transition) ||
      !valid_observation(*q->observation) || !valid_timing(*q->timing) ||
      !valid_witness(*q->nonreuse_witness))
    return INVALID;
  const auto &cal = *q->calibration;
  const auto &p = *q->prediction;
  const auto &t = *q->transition;
  const auto &o = *q->observation;
  const auto &tim = *q->timing;
  const auto &w = *q->nonreuse_witness;
  uint64_t ci = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&cal), sizeof(cal)),
           pi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&p), sizeof(p)),
           tri = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&t), sizeof(t)),
           oi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&o), sizeof(o)),
           ti = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&tim), sizeof(tim)),
           wi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&w), sizeof(w)),
           aci = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(q->calibration_audits),
               an);
  if (!ci || !pi || !tri || !oi || !ti || !wi || !aci ||
      ci != q->expected_calibration_identity ||
      pi != q->expected_prediction_identity ||
      tri != q->expected_transition_identity ||
      oi != q->expected_observation_identity ||
      ti != q->expected_timing_identity ||
      wi != q->expected_nonreuse_witness_identity ||
      aci != q->expected_calibration_audit_collection_identity ||
      aci != cal.audit_collection_identity ||
      q->calibration_audit_count != cal.calibration_audit_count ||
      cal.prediction_identity != pi || p.transition_identity != tri ||
      p.transition_id != t.sample_id ||
      w.calibration_certificate_identity != ci ||
      w.audit_collection_identity != aci ||
      w.final_observation_identity != oi ||
      w.checked_calibration_audit_count != q->calibration_audit_count ||
      o.partition_id != cal.final_evaluation_partition_id ||
      tim.final_evaluation_partition_id != cal.final_evaluation_partition_id ||
      tim.prediction_identity != pi ||
      tim.clock_domain_id != p.clock_domain_id ||
      tim.anchor_tick != t.after_tick ||
      tim.observation_tick != o.observation_tick ||
      tim.elapsed_seconds_numerator != p.horizon_seconds_numerator ||
      tim.elapsed_seconds_denominator != p.horizon_seconds_denominator ||
      o.state_channel_count != cal.channel_count ||
      o.embodiment_id != cal.embodiment_id ||
      o.action_space_id != cal.action_space_id ||
      o.clock_domain_id != cal.clock_domain_id ||
      p.embodiment_id != cal.embodiment_id ||
      p.action_space_id != cal.action_space_id ||
      p.clock_domain_id != cal.clock_domain_id ||
      p.candidate_id != o.candidate_id || t.candidate_id != p.candidate_id)
    return INVALID;
  uint64_t prior = 0;
  for (uint32_t k = 0; k < q->calibration_audit_count; ++k) {
    const auto &a = q->calibration_audits[k];
    if (!valid_calibration_audit(a))
      return INVALID;
    uint64_t ai = wm_certificate_content_id(
        reinterpret_cast<const unsigned char *>(&a), sizeof(a));
    if (!ai || ai <= prior || a.observation_identity == oi ||
        a.transition_identity == oi ||
        a.training_partition_id != cal.fitting_partition_id ||
        a.evaluation_partition_id != cal.calibration_partition_id)
      return INVALID;
    prior = ai;
  }
  for (uint32_t i = 0; i < cal.channel_count; ++i)
    if (!key_match(cal.channels[i], o.state_channels[i]) ||
        !prediction_key_match(p.channels[i], cal.channels[i]))
      return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 133;
  c.accepted = 1;
  c.status = WM_FINAL_CONFORMAL_DYNAMICS_AUDIT_COMPLETE;
  c.complete = 1;
  c.audit_revision = q->audit_revision;
  c.channel_count = cal.channel_count;
  c.continuous_channel_count = cal.continuous_channel_count;
  c.discrete_channel_count = cal.discrete_channel_count;
  c.schema_match = c.exact_timing_match = c.final_partition_match =
      c.calibration_nonreuse_verified = c.calibration_collection_match = 1;
  c.exchangeability_assumed = 1;
  c.audit_evidence_hash = q->audit_evidence_hash;
  c.audit_id = q->audit_id;
  c.audit_provenance_hash = q->audit_provenance_hash;
  c.calibration_identity = ci;
  c.calibration_id = cal.calibration_id;
  c.prediction_identity = pi;
  c.prediction_id = p.model_id;
  c.transition_identity = tri;
  c.transition_id = t.sample_id;
  c.observation_identity = oi;
  c.observation_binding_id = o.binding_id;
  c.timing_identity = ti;
  c.timing_id = tim.timing_id;
  c.nonreuse_witness_identity = wi;
  c.nonreuse_witness_id = w.witness_id;
  c.calibration_audit_collection_identity = aci;
  c.fitting_partition_id = cal.fitting_partition_id;
  c.calibration_partition_id = cal.calibration_partition_id;
  c.final_evaluation_partition_id = cal.final_evaluation_partition_id;
  c.candidate_id = p.candidate_id;
  c.embodiment_id = p.embodiment_id;
  c.action_space_id = p.action_space_id;
  c.clock_domain_id = p.clock_domain_id;
  c.anchor_tick = tim.anchor_tick;
  c.observation_tick = tim.observation_tick;
  c.horizon_seconds_numerator = p.horizon_seconds_numerator;
  c.horizon_seconds_denominator = p.horizon_seconds_denominator;
  for (uint32_t i = 0; i < c.channel_count; ++i) {
    const auto &x = cal.channels[i];
    const auto &y = o.state_channels[i];
    auto &z = c.channels[i];
    z.entity_id = x.entity_id;
    z.entity_kind = x.entity_kind;
    z.quantity_kind = x.quantity_kind;
    z.component_index = x.component_index;
    z.unit = x.unit;
    z.dynamics_kind = x.dynamics_kind;
    z.predicted_nominal = x.inflated_nominal;
    z.predicted_lower = x.inflated_lower;
    z.predicted_upper = x.inflated_upper;
    z.observed_nominal = y.nominal_value;
    z.observed_lower = y.lower_bound;
    z.observed_upper = y.upper_bound;
    if (x.dynamics_kind == 2) {
      z.relation = y.nominal_value == x.inflated_nominal
                       ? WM_PREDICTION_RELATION_DISCRETE_MATCH
                       : WM_PREDICTION_RELATION_DISCRETE_MISMATCH;
      if (z.relation == 4)
        ++c.discrete_match_count;
      else
        ++c.discrete_mismatch_count;
    } else {
      z.signed_nominal_error = y.nominal_value - x.inflated_nominal;
      z.absolute_nominal_error = std::fabs(z.signed_nominal_error);
      if (!std::isfinite(z.signed_nominal_error) ||
          !std::isfinite(z.absolute_nominal_error))
        return INVALID;
      if (y.lower_bound >= x.inflated_lower &&
          y.upper_bound <= x.inflated_upper) {
        z.relation = 1;
        ++c.contained_count;
      } else if (y.upper_bound >= x.inflated_lower &&
                 y.lower_bound <= x.inflated_upper) {
        z.relation = 2;
        ++c.partial_overlap_count;
      } else {
        z.relation = 3;
        ++c.disjoint_count;
      }
    }
  }
  uint64_t g = std::gcd(static_cast<uint64_t>(c.contained_count),
                        static_cast<uint64_t>(c.continuous_channel_count));
  c.containment_numerator = c.contained_count / g;
  c.containment_denominator = c.continuous_channel_count / g;
  wm_final_partition_conformal_dynamics_audit_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 133;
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
  s.exchangeability_assumed = 1;
  s.audit_id = c.audit_id;
  s.calibration_id = c.calibration_id;
  s.final_evaluation_partition_id = c.final_evaluation_partition_id;
  s.containment_numerator = c.containment_numerator;
  s.containment_denominator = c.containment_denominator;
  *out = c;
  *summary = s;
  return 0;
}
