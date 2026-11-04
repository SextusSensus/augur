#include "worldmodel_interval_dynamics_baseline.h"

#include <cmath>
#include <cstddef>
#include <cstring>
#include <limits>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_interval_dynamics_baseline_certificate cert_scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}
bool zero_transition(const wm_physical_transition_channel &x) {
  wm_physical_transition_channel z{};
  return std::memcmp(&x, &z, sizeof(x)) == 0;
}
bool compatible(const wm_physical_transition_channel &c) {
  if (!c.entity_id || c.entity_kind < 1 || c.entity_kind > 3 || c.reserved0 ||
      c.reserved1)
    return false;
  if (c.entity_kind == WM_STATE_ENTITY_ROBOT_JOINT)
    return c.component_index == 0 &&
           ((c.quantity_kind == WM_STATE_QUANTITY_JOINT_POSITION &&
             (c.unit == WM_STATE_UNIT_RADIAN ||
              c.unit == WM_STATE_UNIT_METER)) ||
            (c.quantity_kind == WM_STATE_QUANTITY_JOINT_VELOCITY &&
             (c.unit == WM_STATE_UNIT_RADIAN_PER_SECOND ||
              c.unit == WM_STATE_UNIT_METER_PER_SECOND)));
  if (c.entity_kind == WM_STATE_ENTITY_OBJECT) {
    if (c.quantity_kind == WM_STATE_QUANTITY_OBJECT_POSITION)
      return c.component_index < 3 && c.unit == WM_STATE_UNIT_METER;
    if (c.quantity_kind == WM_STATE_QUANTITY_OBJECT_ORIENTATION)
      return c.component_index < 4 && c.unit == WM_STATE_UNIT_DIMENSIONLESS;
    if (c.quantity_kind == WM_STATE_QUANTITY_OBJECT_LINEAR_VELOCITY)
      return c.component_index < 3 && c.unit == WM_STATE_UNIT_METER_PER_SECOND;
    if (c.quantity_kind == WM_STATE_QUANTITY_OBJECT_ANGULAR_VELOCITY)
      return c.component_index < 3 && c.unit == WM_STATE_UNIT_RADIAN_PER_SECOND;
    return false;
  }
  if (c.component_index)
    return false;
  if (c.quantity_kind == WM_STATE_QUANTITY_CONTACT_GAP)
    return c.unit == WM_STATE_UNIT_METER;
  if (c.quantity_kind == WM_STATE_QUANTITY_CONTACT_NORMAL_FORCE)
    return c.unit == WM_STATE_UNIT_NEWTON;
  return c.quantity_kind == WM_STATE_QUANTITY_CONTACT_ACTIVE &&
         c.unit == WM_STATE_UNIT_BINARY;
}
uint32_t rate_unit(const wm_physical_transition_channel &c) {
  if (c.quantity_kind == WM_STATE_QUANTITY_CONTACT_ACTIVE)
    return WM_RATE_UNIT_NONE;
  switch (c.unit) {
  case WM_STATE_UNIT_RADIAN:
    return WM_RATE_UNIT_RADIAN_PER_SECOND;
  case WM_STATE_UNIT_METER:
    return WM_RATE_UNIT_METER_PER_SECOND;
  case WM_STATE_UNIT_RADIAN_PER_SECOND:
    return WM_RATE_UNIT_RADIAN_PER_SECOND_SQUARED;
  case WM_STATE_UNIT_METER_PER_SECOND:
    return WM_RATE_UNIT_METER_PER_SECOND_SQUARED;
  case WM_STATE_UNIT_DIMENSIONLESS:
    return WM_RATE_UNIT_PER_SECOND;
  case WM_STATE_UNIT_NEWTON:
    return WM_RATE_UNIT_NEWTON_PER_SECOND;
  default:
    return UINT32_MAX;
  }
}
bool valid_transition(const wm_physical_transition_sample_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 128 || c.accepted != 1 ||
      c.status != WM_PHYSICAL_TRANSITION_VALID || c.valid != 1 ||
      c.unavailable || !c.sample_revision || c.action_source_kind < 1 ||
      c.action_source_kind > 4 || !c.state_channel_count ||
      c.state_channel_count > WM_MAX_PHYSICAL_STATE_CHANNELS ||
      !c.action_channel_count ||
      c.action_channel_count > WM_MAX_ROBUST_ACTION_CHANNELS ||
      c.schema_match != 1 || c.timing_match != 1 || c.action_match != 1 ||
      c.interval_math_verified != 1 || c.action_authenticity_proven ||
      c.causal_attribution_proven || c.dynamics_model_validated ||
      c.representative_sample_proven || c.reserved0 ||
      !c.sample_evidence_hash || !c.sample_id || !c.sample_provenance_hash ||
      !c.before_identity || !c.before_binding_id || !c.after_identity ||
      !c.after_binding_id || !c.action_identity || !c.action_id ||
      !c.timing_identity || !c.timing_id || !c.before_live_state_identity ||
      !c.after_live_state_identity || !c.candidate_id || !c.embodiment_id ||
      !c.action_space_id || !c.clock_domain_id ||
      c.after_tick <= c.before_tick ||
      c.elapsed_ticks != c.after_tick - c.before_tick || !c.seconds_numerator ||
      !c.ticks_denominator ||
      std::gcd(c.seconds_numerator, c.ticks_denominator) != 1 ||
      !c.elapsed_seconds_numerator || !c.elapsed_seconds_denominator ||
      std::gcd(c.elapsed_seconds_numerator, c.elapsed_seconds_denominator) != 1)
    return false;
  const uint64_t cancel = std::gcd(c.elapsed_ticks, c.ticks_denominator),
                 ticks = c.elapsed_ticks / cancel,
                 den = c.ticks_denominator / cancel;
  if (ticks > std::numeric_limits<uint64_t>::max() / c.seconds_numerator)
    return false;
  const uint64_t num = ticks * c.seconds_numerator, g = std::gcd(num, den);
  if (num / g != c.elapsed_seconds_numerator ||
      den / g != c.elapsed_seconds_denominator)
    return false;
  for (uint32_t i = 0; i < WM_MAX_PHYSICAL_STATE_CHANNELS; ++i) {
    const auto &x = c.state_channels[i];
    if (i < c.state_channel_count) {
      if (!compatible(x) || !std::isfinite(x.before_nominal) ||
          !std::isfinite(x.before_lower) || !std::isfinite(x.before_upper) ||
          !std::isfinite(x.after_nominal) || !std::isfinite(x.after_lower) ||
          !std::isfinite(x.after_upper) || !std::isfinite(x.delta_nominal) ||
          !std::isfinite(x.delta_lower) || !std::isfinite(x.delta_upper) ||
          x.before_lower > x.before_nominal ||
          x.before_nominal > x.before_upper ||
          x.after_lower > x.after_nominal || x.after_nominal > x.after_upper ||
          x.delta_lower > x.delta_nominal || x.delta_nominal > x.delta_upper ||
          x.delta_nominal != x.after_nominal - x.before_nominal ||
          x.delta_lower != x.after_lower - x.before_upper ||
          x.delta_upper != x.after_upper - x.before_lower)
        return false;
    } else if (!zero_transition(x))
      return false;
  }
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (i < c.action_channel_count) {
      if (!c.action_axis_ids[i] || !c.action_axis_units[i] ||
          (i && c.action_axis_ids[i - 1] >= c.action_axis_ids[i]) ||
          !std::isfinite(c.action_values[i]) ||
          !std::isfinite(c.action_lower_bounds[i]) ||
          !std::isfinite(c.action_upper_bounds[i]) ||
          c.action_lower_bounds[i] > c.action_values[i] ||
          c.action_values[i] > c.action_upper_bounds[i])
        return false;
    } else if (c.action_axis_ids[i] || c.action_axis_units[i] ||
               c.action_values[i] != 0 || c.action_lower_bounds[i] != 0 ||
               c.action_upper_bounds[i] != 0)
      return false;
  return true;
}
bool valid_horizon(const wm_exact_prediction_horizon &h) {
  return h.struct_size == sizeof(h) && h.abi_version == 129 &&
         h.proposal_only == 1 && h.horizon_revision && !h.reserved0 &&
         !h.reserved1 && h.horizon_evidence_hash && h.horizon_id &&
         h.horizon_provenance_hash && h.seconds_numerator &&
         h.seconds_denominator &&
         std::gcd(h.seconds_numerator, h.seconds_denominator) == 1;
}
double down(double x) {
  return std::nextafter(x, -std::numeric_limits<double>::infinity());
}
double up(double x) {
  return std::nextafter(x, std::numeric_limits<double>::infinity());
}
} // namespace

extern "C" uint32_t wm_predict_interval_dynamics_baseline(
    const wm_interval_dynamics_baseline_request *q,
    wm_interval_dynamics_baseline_certificate *out,
    wm_interval_dynamics_baseline_summary *summary) {
  if (!q || !out || !summary || !q->transition || !q->horizon)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->transition, sizeof(*q->transition)) ||
      overlaps(summary, sizeof(*summary), q->transition,
               sizeof(*q->transition)) ||
      overlaps(out, sizeof(*out), q->horizon, sizeof(*q->horizon)) ||
      overlaps(summary, sizeof(*summary), q->horizon, sizeof(*q->horizon)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 129 ||
      q->proposal_only != 1 || !q->model_revision || q->reserved0 ||
      q->reserved1 || q->reserved2 || q->reserved3 || !q->model_evidence_hash ||
      !q->model_id || !q->model_provenance_hash ||
      !q->expected_transition_identity || !q->expected_horizon_identity ||
      !valid_transition(*q->transition) || !valid_horizon(*q->horizon))
    return INVALID;
  const auto &t = *q->transition;
  const auto &h = *q->horizon;
  const uint64_t ti = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&t), sizeof(t)),
                 hi = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&h), sizeof(h));
  if (!ti || !hi || ti != q->expected_transition_identity ||
      hi != q->expected_horizon_identity)
    return INVALID;
  const double dt = static_cast<double>(t.elapsed_seconds_numerator) /
                    static_cast<double>(t.elapsed_seconds_denominator),
               hz = static_cast<double>(h.seconds_numerator) /
                    static_cast<double>(h.seconds_denominator);
  if (!std::isfinite(dt) || dt <= 0 || !std::isfinite(hz) || hz <= 0)
    return INVALID;
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 129;
  c.accepted = 1;
  c.status = WM_INTERVAL_DYNAMICS_PREDICTED;
  c.predicted = 1;
  c.model_revision = q->model_revision;
  c.state_channel_count = t.state_channel_count;
  c.action_source_kind = t.action_source_kind;
  c.action_channel_count = t.action_channel_count;
  c.finite_difference_verified = c.interval_euler_verified =
      c.dimensional_mapping_verified = 1;
  c.model_evidence_hash = q->model_evidence_hash;
  c.model_id = q->model_id;
  c.model_provenance_hash = q->model_provenance_hash;
  c.transition_identity = ti;
  c.transition_id = t.sample_id;
  c.horizon_identity = hi;
  c.horizon_id = h.horizon_id;
  c.candidate_id = t.candidate_id;
  c.embodiment_id = t.embodiment_id;
  c.action_space_id = t.action_space_id;
  c.clock_domain_id = t.clock_domain_id;
  c.elapsed_seconds_numerator = t.elapsed_seconds_numerator;
  c.elapsed_seconds_denominator = t.elapsed_seconds_denominator;
  c.horizon_seconds_numerator = h.seconds_numerator;
  c.horizon_seconds_denominator = h.seconds_denominator;
  for (uint32_t i = 0; i < c.state_channel_count; ++i) {
    const auto &x = t.state_channels[i];
    auto &z = c.channels[i];
    z.entity_id = x.entity_id;
    z.entity_kind = x.entity_kind;
    z.quantity_kind = x.quantity_kind;
    z.component_index = x.component_index;
    z.state_unit = x.unit;
    z.anchor_nominal = x.after_nominal;
    z.anchor_lower = x.after_lower;
    z.anchor_upper = x.after_upper;
    if (x.quantity_kind == WM_STATE_QUANTITY_CONTACT_ACTIVE) {
      z.dynamics_kind = WM_DYNAMICS_CHANNEL_DISCRETE;
      z.predicted_nominal = x.after_nominal;
      z.predicted_lower = x.after_lower;
      z.predicted_upper = x.after_upper;
      ++c.discrete_channel_count;
    } else {
      z.dynamics_kind = WM_DYNAMICS_CHANNEL_CONTINUOUS;
      z.rate_unit = rate_unit(x);
      if (z.rate_unit == UINT32_MAX)
        return INVALID;
      z.rate_nominal = x.delta_nominal / dt;
      z.rate_lower = down(x.delta_lower / dt);
      z.rate_upper = up(x.delta_upper / dt);
      z.predicted_nominal = x.after_nominal + hz * z.rate_nominal;
      z.predicted_lower = down(x.after_lower + down(hz * z.rate_lower));
      z.predicted_upper = up(x.after_upper + up(hz * z.rate_upper));
      if (!std::isfinite(z.rate_nominal) || !std::isfinite(z.rate_lower) ||
          !std::isfinite(z.rate_upper) || !std::isfinite(z.predicted_nominal) ||
          !std::isfinite(z.predicted_lower) ||
          !std::isfinite(z.predicted_upper) || z.rate_lower > z.rate_nominal ||
          z.rate_nominal > z.rate_upper ||
          z.predicted_lower > z.predicted_nominal ||
          z.predicted_nominal > z.predicted_upper)
        return INVALID;
      ++c.continuous_channel_count;
    }
  }
  std::memcpy(c.action_axis_ids, t.action_axis_ids, sizeof(c.action_axis_ids));
  std::memcpy(c.action_axis_units, t.action_axis_units,
              sizeof(c.action_axis_units));
  std::memcpy(c.action_values, t.action_values, sizeof(c.action_values));
  std::memcpy(c.action_lower_bounds, t.action_lower_bounds,
              sizeof(c.action_lower_bounds));
  std::memcpy(c.action_upper_bounds, t.action_upper_bounds,
              sizeof(c.action_upper_bounds));
  wm_interval_dynamics_baseline_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 129;
  s.status = c.status;
  s.accepted = 1;
  s.predicted = 1;
  s.proposal_only = 1;
  s.state_channel_count = c.state_channel_count;
  s.continuous_channel_count = c.continuous_channel_count;
  s.discrete_channel_count = c.discrete_channel_count;
  s.action_source_kind = c.action_source_kind;
  s.action_channel_count = c.action_channel_count;
  s.model_id = c.model_id;
  s.candidate_id = c.candidate_id;
  s.embodiment_id = c.embodiment_id;
  s.action_space_id = c.action_space_id;
  s.clock_domain_id = c.clock_domain_id;
  s.horizon_seconds_numerator = c.horizon_seconds_numerator;
  s.horizon_seconds_denominator = c.horizon_seconds_denominator;
  *out = c;
  *summary = s;
  return 0;
}
