#include "worldmodel_live_robust_actuator_envelope_feasibility.h"

#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>

namespace {
constexpr uint32_t invalid = 1, alias = 7;
thread_local wm_live_robust_actuator_envelope_certificate scratch;

uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool fin(double x) { return std::isfinite(x) != 0; }
bool zero(const void *p, size_t n) {
  const auto *b = static_cast<const unsigned char *>(p);
  for (size_t i = 0; i < n; ++i) if (b[i]) return false;
  return true;
}
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  if (!an || !bn) return false;
  return x < y ? y - x < an : x - y < bn;
}

bool valid_demands(const wm_live_joint_effort_demand_binding_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 205 || c.accepted != 1 ||
      c.status != WM_LIVE_JOINT_EFFORT_DEMANDS_BOUND || c.bound != 1 || c.abstained ||
      c.abstention_reason || c.target_class != WM_ADAPTER_TARGET_ROBOT ||
      !c.effort_demand_count || c.effort_demand_count > WM_ADAPTER_MAX_CHANNELS ||
      c.torque_demand_count + c.force_demand_count != c.effort_demand_count ||
      c.lineage_valid != 1 || c.dimensional_semantics_valid != 1 ||
      c.same_joint_velocity_valid != 1 || c.finite_intervals != 1 ||
      c.proposal_only != 1 || c.inverse_dynamics_proven || c.actuator_feasible ||
      c.transmission_correctness_proven || c.calibration_correctness_proven ||
      c.collision_free || c.runtime_active || c.controller_authorized ||
      c.hardware_approved || c.safety_authorized || c.deployment_authorized ||
      c.execution_authorized || !c.demand_binding_id || !c.embodiment_id ||
      !c.action_space_id) return false;
  for (uint32_t i = 0; i < WM_ADAPTER_MAX_CHANNELS; ++i) {
    const auto &d = c.demands[i];
    if (i >= c.effort_demand_count) {
      if (!zero(&d, sizeof(d))) return false;
      continue;
    }
    const bool torque = d.dimension_kind == WM_LIVE_ACTION_DIMENSION_TORQUE;
    if (d.struct_size != sizeof(d) || d.abi_version != 205 || (!torque &&
        d.dimension_kind != WM_LIVE_ACTION_DIMENSION_FORCE) || !d.source_coordinate_id ||
        !d.target_channel_id || !d.joint_id || d.reserved0 ||
        d.canonical_effort_unit != (torque ? WM_LIVE_ACTION_SI_UNIT_NEWTON_METER
                                           : WM_LIVE_ACTION_SI_UNIT_NEWTON) ||
        d.canonical_velocity_unit != (torque ? WM_STATE_UNIT_RADIAN_PER_SECOND
                                             : WM_STATE_UNIT_METER_PER_SECOND) ||
        !fin(d.canonical_effort) || !fin(d.velocity_nominal) ||
        !fin(d.velocity_lower) || !fin(d.velocity_upper) ||
        d.velocity_lower > d.velocity_nominal || d.velocity_nominal > d.velocity_upper)
      return false;
    for (uint32_t j = 0; j < i; ++j)
      if (c.demands[j].joint_id == d.joint_id ||
          c.demands[j].target_channel_id == d.target_channel_id) return false;
  }
  return true;
}

bool valid_model(const wm_live_dimensioned_actuator_model &entry) {
  const auto &a = entry.model;
  const bool torque = entry.dimension_kind == WM_LIVE_ACTION_DIMENSION_TORQUE;
  if (entry.struct_size != sizeof(entry) || entry.abi_version != 206 || entry.reserved0 ||
      (!torque && entry.dimension_kind != WM_LIVE_ACTION_DIMENSION_FORCE) ||
      a.struct_size != sizeof(a) || a.abi_version != 10 || !a.actuator_id || !a.joint_id ||
      a.joint_type != (torque ? 1u : 2u) || a.effort_unit != (torque ? 5u : 4u) ||
      a.speed_unit != (torque ? 2u : 1u) || a.quadrant_mask > 15 ||
      !fin(a.signed_motor_per_joint_ratio) || a.signed_motor_per_joint_ratio == 0 ||
      !fin(a.efficiency) || a.efficiency <= 0 || a.efficiency > 1 ||
      !fin(a.continuous_effort_limit) || a.continuous_effort_limit <= 0 ||
      !fin(a.peak_effort_limit) || a.peak_effort_limit < a.continuous_effort_limit ||
      !fin(a.maximum_peak_duration_s) || a.maximum_peak_duration_s < 0 ||
      !fin(a.no_load_speed) || a.no_load_speed <= 0 ||
      !fin(a.max_sample_gap_s) || a.max_sample_gap_s <= 0 ||
      a.knot_count < 2 || a.knot_count > WM_MAX_ACTUATOR_ENVELOPE_KNOTS) return false;
  double last = -1;
  for (uint32_t k = 0; k < WM_MAX_ACTUATOR_ENVELOPE_KNOTS; ++k) {
    if (k >= a.knot_count) {
      if (a.speed_knots[k] || a.positive_effort_limits[k] || a.negative_effort_limits[k])
        return false;
      continue;
    }
    const double x = a.speed_knots[k], p = a.positive_effort_limits[k];
    const double n = a.negative_effort_limits[k];
    if (!fin(x) || !fin(p) || !fin(n) || x < 0 || x <= last || p < 0 || n < 0 ||
        (k && (p > a.positive_effort_limits[k - 1] ||
               n > a.negative_effort_limits[k - 1]))) return false;
    last = x;
  }
  return a.speed_knots[0] == 0 &&
         std::fabs(a.speed_knots[a.knot_count - 1] - a.no_load_speed) <= 1e-12;
}

bool valid_registry(const wm_live_actuator_model_registry &r) {
  if (r.struct_size != sizeof(r) || r.abi_version != 206 || r.proposal_only != 1 ||
      !r.revision || !r.model_count || r.model_count > WM_ADAPTER_MAX_CHANNELS ||
      r.prior_exposure_count > r.model_count || r.reserved0 || r.reserved1 ||
      !r.evidence_hash || !r.registry_id || !r.provenance_hash || !r.sealing_identity)
    return false;
  for (uint32_t i = 0; i < WM_ADAPTER_MAX_CHANNELS; ++i) {
    if (i >= r.model_count) {
      if (!zero(&r.models[i], sizeof(r.models[i]))) return false;
    } else {
      if (!valid_model(r.models[i])) return false;
      for (uint32_t j = 0; j < i; ++j)
        if (r.models[j].model.actuator_id == r.models[i].model.actuator_id ||
            r.models[j].model.joint_id == r.models[i].model.joint_id) return false;
    }
    if (i >= r.prior_exposure_count) {
      if (!zero(&r.prior_exposures[i], sizeof(r.prior_exposures[i]))) return false;
    } else {
      const auto &p = r.prior_exposures[i];
      if (p.struct_size != sizeof(p) || p.abi_version != 10 || p.initialized != 1 ||
          p.reserved0 || !p.actuator_id || !fin(p.last_timestamp_s) ||
          !fin(p.peak_exposure_s) || p.last_timestamp_s < 0 || p.peak_exposure_s < 0)
        return false;
      for (uint32_t j = 0; j < i; ++j)
        if (r.prior_exposures[j].actuator_id == p.actuator_id) return false;
    }
  }
  return true;
}

double envelope(const wm_actuator_model &a, double speed, bool positive) {
  const double *values = positive ? a.positive_effort_limits : a.negative_effort_limits;
  if (speed <= a.speed_knots[0]) return values[0];
  for (uint32_t k = 1; k < a.knot_count; ++k) {
    if (speed <= a.speed_knots[k]) {
      const double t = (speed - a.speed_knots[k - 1]) /
                       (a.speed_knots[k] - a.speed_knots[k - 1]);
      return values[k - 1] + t * (values[k] - values[k - 1]);
    }
  }
  return 0;
}
uint32_t quadrant(double speed, double effort) {
  if (speed == 0 || effort == 0) return 0;
  return speed > 0 ? (effort > 0 ? 0u : 1u) : (effort > 0 ? 2u : 3u);
}
void summarize(const wm_live_robust_actuator_envelope_certificate &c,
               wm_live_robust_actuator_envelope_summary &s) {
  std::memset(&s, 0, sizeof(s)); s.struct_size = sizeof(s); s.abi_version = 206;
  s.status = c.status; s.accepted = c.accepted; s.evaluated = c.evaluated;
  s.abstained = c.abstained; s.abstention_reason = c.abstention_reason;
  s.proposal_only = 1; s.demand_count = c.demand_count; s.evaluated_count = c.evaluated_count;
  s.robust_feasible = c.robust_feasible; s.torque_count = c.torque_count;
  s.force_count = c.force_count; s.exact_interval_extrema = c.exact_interval_extrema;
  s.model_truth_proven = c.model_truth_proven; s.inverse_dynamics_proven = c.inverse_dynamics_proven;
  s.collision_free = c.collision_free; s.runtime_active = c.runtime_active;
  s.controller_authorized = c.controller_authorized; s.hardware_approved = c.hardware_approved;
  s.safety_authorized = c.safety_authorized; s.execution_authorized = c.execution_authorized;
  s.limiting_constraint = c.limiting_constraint; s.evaluation_id = c.evaluation_id;
  s.demand_binding_id = c.demand_binding_id; s.registry_id = c.registry_id;
  s.limiting_actuator_id = c.limiting_actuator_id; s.limiting_joint_id = c.limiting_joint_id;
  s.maximum_constraint_ratio = c.maximum_constraint_ratio;
}
}

extern "C" uint32_t wm_evaluate_live_robust_actuator_envelope(
    const wm_live_robust_actuator_envelope_request *q,
    wm_live_robust_actuator_envelope_certificate *out,
    wm_live_robust_actuator_envelope_summary *sum) {
  if (!q || !out || !sum || !q->demand_binding || !q->registry) return invalid;
  const void *inputs[] = {q, q->demand_binding, q->registry};
  const size_t sizes[] = {sizeof(*q), sizeof(*q->demand_binding), sizeof(*q->registry)};
  if (overlap(out, sizeof(*out), sum, sizeof(*sum))) return alias;
  for (size_t k = 0; k < 3; ++k)
    if (overlap(out, sizeof(*out), inputs[k], sizes[k]) ||
        overlap(sum, sizeof(*sum), inputs[k], sizes[k])) return alias;
  if (q->struct_size != sizeof(*q) || q->abi_version != 206 || q->proposal_only != 1 ||
      !q->revision || q->time_unit != WM_LIVE_ROBUST_ACTUATOR_TIME_UNIT_SECOND || q->reserved0 || q->reserved1 ||
      q->reserved2 || !q->evidence_hash || !q->evaluation_id || !q->provenance_hash ||
      !fin(q->timestamp_s) || q->timestamp_s < 0 || !q->expected_demand_binding_identity ||
      !q->expected_registry_identity ||
      q->expected_demand_binding_identity != cid(q->demand_binding, sizeof(*q->demand_binding)) ||
      q->expected_registry_identity != cid(q->registry, sizeof(*q->registry)) ||
      !valid_demands(*q->demand_binding) || !valid_registry(*q->registry)) return invalid;
  const auto &binding = *q->demand_binding; const auto &registry = *q->registry;
  auto &c = scratch; std::memset(&c, 0, sizeof(c)); c.struct_size = sizeof(c);
  c.abi_version = 206; c.accepted = 1; c.revision = q->revision;
  c.target_class = binding.target_class; c.demand_count = binding.effort_demand_count;
  c.proposal_only = 1; c.evidence_hash = q->evidence_hash; c.evaluation_id = q->evaluation_id;
  c.provenance_hash = q->provenance_hash;
  c.demand_binding_identity = q->expected_demand_binding_identity;
  c.demand_binding_id = binding.demand_binding_id; c.registry_identity = q->expected_registry_identity;
  c.registry_id = registry.registry_id; c.embodiment_id = binding.embodiment_id;
  c.action_space_id = binding.action_space_id; c.timestamp_s = q->timestamp_s;
  auto abstain = [&](uint32_t why) { c.status = WM_LIVE_ROBUST_ACTUATOR_ABSTAINED;
    c.abstained = 1; c.abstention_reason = why; summarize(c, *sum);
    std::memcpy(out, &c, sizeof(c)); return uint32_t(0); };
  if (binding.target_class != WM_ADAPTER_TARGET_ROBOT)
    return abstain(WM_LIVE_ROBUST_ACTUATOR_ABSTAIN_UNSUPPORTED_TARGET);
  bool all = true; double system_worst = -1;
  for (uint32_t di = 0; di < binding.effort_demand_count; ++di) {
    const auto &d = binding.demands[di]; int mi = -1;
    for (uint32_t k = 0; k < registry.model_count; ++k)
      if (registry.models[k].model.joint_id == d.joint_id) {
        if (mi >= 0) return invalid;
        mi = static_cast<int>(k);
      }
    if (mi < 0) return abstain(WM_LIVE_ROBUST_ACTUATOR_ABSTAIN_MODEL_MISSING);
    const auto &entry = registry.models[mi]; const auto &a = entry.model;
    if (entry.dimension_kind != d.dimension_kind) return invalid;
    int pi = -1;
    for (uint32_t k = 0; k < registry.prior_exposure_count; ++k)
      if (registry.prior_exposures[k].actuator_id == a.actuator_id) pi = static_cast<int>(k);
    double prior_exposure = 0, elapsed = 0;
    if (pi >= 0) {
      const auto &p = registry.prior_exposures[pi];
      if (q->timestamp_s < p.last_timestamp_s ||
          q->timestamp_s - p.last_timestamp_s > a.max_sample_gap_s) return invalid;
      prior_exposure = p.peak_exposure_s; elapsed = q->timestamp_s - p.last_timestamp_s;
    }
    double points[3] = {d.velocity_lower, d.velocity_upper, 0}; uint32_t count = 1;
    if (d.velocity_upper != d.velocity_lower) count = 2;
    if (d.velocity_lower <= 0 && d.velocity_upper >= 0 &&
        d.velocity_lower != 0 && d.velocity_upper != 0) count = 3;
    auto &z = c.results[di]; z.struct_size = sizeof(z); z.abi_version = 206;
    z.demand_index = di; z.dimension_kind = d.dimension_kind; z.actuator_id = a.actuator_id;
    z.joint_id = d.joint_id; z.source_coordinate_id = d.source_coordinate_id;
    z.target_channel_id = d.target_channel_id; z.canonical_effort = d.canonical_effort;
    z.velocity_lower = d.velocity_lower; z.velocity_upper = d.velocity_upper;
    z.continuous_feasible = z.peak_feasible = z.speed_feasible = 1;
    z.envelope_feasible = z.quadrant_feasible = 1;
    bool above_continuous = false; double worst = -1; uint32_t limit = WM_ACTUATOR_LIMIT_NONE;
    auto consider = [&](double ratio, uint32_t constraint, double velocity) {
      if (ratio > worst) { worst = ratio; limit = constraint; z.limiting_velocity = velocity; }
    };
    for (uint32_t k = 0; k < count; ++k) {
      const double v = points[k], joint_power = d.canonical_effort * v;
      const double motor_speed = a.signed_motor_per_joint_ratio * v;
      const double motor_effort = joint_power >= 0
          ? d.canonical_effort / (a.signed_motor_per_joint_ratio * a.efficiency)
          : a.efficiency * d.canonical_effort / a.signed_motor_per_joint_ratio;
      const double ae = std::fabs(motor_effort), as = std::fabs(motor_speed);
      const double cr = ae / a.continuous_effort_limit, pr = ae / a.peak_effort_limit;
      const double sr = as / a.no_load_speed;
      const double el = envelope(a, as, motor_effort >= 0);
      const double er = el > 0 ? ae / el : (ae == 0 ? 0 : std::numeric_limits<double>::infinity());
      const uint32_t quad = quadrant(motor_speed, motor_effort);
      const bool qok = (a.quadrant_mask & (1u << quad)) != 0;
      if (cr > z.maximum_continuous_ratio) z.maximum_continuous_ratio = cr;
      if (pr > z.maximum_peak_ratio) z.maximum_peak_ratio = pr;
      if (sr > z.maximum_speed_ratio) z.maximum_speed_ratio = sr;
      if (er > z.maximum_envelope_ratio) { z.maximum_envelope_ratio = er;
        z.envelope_witness_velocity = v; }
      if (ae > z.maximum_motor_effort) z.maximum_motor_effort = ae;
      if (as > z.maximum_absolute_motor_speed) z.maximum_absolute_motor_speed = as;
      above_continuous = above_continuous || cr > 1;
      z.continuous_feasible = z.continuous_feasible && cr <= 1;
      z.peak_feasible = z.peak_feasible && pr <= 1;
      z.speed_feasible = z.speed_feasible && sr <= 1;
      z.envelope_feasible = z.envelope_feasible && er <= 1;
      if (!qok) z.quadrant_witness_velocity = v;
      z.quadrant_feasible = z.quadrant_feasible && qok;
      consider(cr, WM_ACTUATOR_LIMIT_CONTINUOUS, v); consider(pr, WM_ACTUATOR_LIMIT_PEAK, v);
      consider(sr, WM_ACTUATOR_LIMIT_SPEED, v); consider(er, WM_ACTUATOR_LIMIT_ENVELOPE, v);
      if (!qok) consider(std::numeric_limits<double>::infinity(), WM_ACTUATOR_LIMIT_QUADRANT, v);
    }
    z.next_peak_exposure_s = prior_exposure + (above_continuous ? elapsed : 0);
    z.peak_duration_ratio = a.maximum_peak_duration_s > 0
        ? z.next_peak_exposure_s / a.maximum_peak_duration_s
        : (z.next_peak_exposure_s == 0 ? 0 : std::numeric_limits<double>::infinity());
    z.peak_duration_feasible = z.next_peak_exposure_s <= a.maximum_peak_duration_s;
    consider(z.peak_duration_ratio, WM_ACTUATOR_LIMIT_PEAK_DURATION, d.velocity_nominal);
    z.robust_feasible = z.peak_feasible && z.speed_feasible && z.envelope_feasible &&
                        z.quadrant_feasible && z.peak_duration_feasible;
    z.limiting_constraint = limit; all = all && z.robust_feasible;
    auto &next = c.next_exposures[di]; next.struct_size = sizeof(next); next.abi_version = 10;
    next.initialized = 1; next.actuator_id = a.actuator_id;
    next.last_timestamp_s = q->timestamp_s; next.peak_exposure_s = z.next_peak_exposure_s;
    if (d.dimension_kind == WM_LIVE_ACTION_DIMENSION_TORQUE) ++c.torque_count;
    else ++c.force_count;
    ++c.evaluated_count;
    if (worst > system_worst || (worst == system_worst &&
        (!c.limiting_actuator_id || a.actuator_id < c.limiting_actuator_id))) {
      system_worst = worst; c.maximum_constraint_ratio = worst;
      c.limiting_constraint = limit; c.limiting_actuator_id = a.actuator_id;
      c.limiting_joint_id = a.joint_id;
    }
  }
  c.robust_feasible = all; c.lineage_valid = 1; c.registry_valid = 1;
  c.exact_interval_extrema = 1; c.exposure_updated_once = 1;
  c.evaluated = 1; c.status = WM_LIVE_ROBUST_ACTUATOR_EVALUATED;
  summarize(c, *sum); std::memcpy(out, &c, sizeof(c)); return 0;
}
