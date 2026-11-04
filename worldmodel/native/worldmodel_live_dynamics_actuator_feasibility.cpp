#include "worldmodel_live_dynamics_actuator_feasibility.h"

#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>

namespace {
constexpr uint32_t invalid = 1, alias = 7;
thread_local wm_live_dynamics_actuator_certificate scratch;
uint64_t cid(const void *p, size_t n) { return wm_certificate_content_id(
    static_cast<const unsigned char *>(p), n); }
bool fin(double x) { return std::isfinite(x) != 0; }
bool zero(const void *p, size_t n) { const auto *b = static_cast<const unsigned char *>(p);
  for (size_t i = 0; i < n; ++i) if (b[i]) return false;
  return true; }
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  if (!an || !bn) return false;
  return x < y ? y - x < an : x - y < bn; }

bool valid_effort(const wm_live_inverse_dynamics_effort_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 209 || c.accepted != 1 ||
      c.status != WM_LIVE_INVERSE_DYNAMICS_EFFORT_COMPUTED || c.evaluated != 1 ||
      !c.body_count || c.body_count > WM_MAX_DYNAMICS_BODIES ||
      !c.active_joint_count || c.active_joint_count > c.body_count ||
      c.torque_count + c.force_count != c.active_joint_count || c.lineage_valid != 1 ||
      c.assembly_valid != 1 || c.finite_outputs != 1 ||
      c.declared_inverse_dynamics_evaluated != 1 || c.required_effort_computed != 1 ||
      c.proposal_only != 1 || c.model_truth_proven || c.parameter_identification_proven ||
      c.actuator_feasible || c.calibration_valid || c.continuous_feedback_proven ||
      c.collision_free || c.runtime_active || c.controller_authorized ||
      c.policy_authorized || c.hardware_approved || c.safety_authorized ||
      c.deployment_authorized || c.execution_authorized || c.reserved0 ||
      !c.effort_id || !c.assembly_identity || !c.assembly_id || !c.model_identity ||
      !c.model_id || !c.witness_identity || !c.witness_id || !c.embodiment_id ||
      !c.action_space_id || !fin(c.maximum_absolute_effort)) return false;
  uint32_t active = 0, torque = 0, force = 0;
  for (uint32_t i = 0; i < WM_MAX_DYNAMICS_BODIES; ++i) {
    const auto &r = c.results[i];
    if (i >= c.body_count) { if (!zero(&r, sizeof(r))) return false; continue; }
    if (r.struct_size != sizeof(r) || r.abi_version != 209 || r.body_index != i ||
        !r.body_id || !r.joint_id || r.reserved0 || !fin(r.required_effort) ||
        !fin(r.joint_velocity)) return false;
    for (double w : r.transmitted_wrench_body) if (!fin(w)) return false;
    if (r.joint_type == WM_JOINT_REVOLUTE) {
      if (r.active_joint != 1 || r.dimension_kind != WM_LIVE_ACTION_DIMENSION_TORQUE ||
          r.effort_unit != WM_LIVE_ACTION_SI_UNIT_NEWTON_METER) return false;
      ++active; ++torque;
    } else if (r.joint_type == WM_JOINT_PRISMATIC) {
      if (r.active_joint != 1 || r.dimension_kind != WM_LIVE_ACTION_DIMENSION_FORCE ||
          r.effort_unit != WM_LIVE_ACTION_SI_UNIT_NEWTON) return false;
      ++active; ++force;
    } else if (r.joint_type == WM_JOINT_FIXED) {
      if (r.active_joint || r.dimension_kind || r.effort_unit || r.required_effort ||
          r.joint_velocity) return false;
    } else return false;
    for (uint32_t j = 0; j < i; ++j)
      if (c.results[j].body_id == r.body_id || c.results[j].joint_id == r.joint_id)
        return false;
  }
  return active == c.active_joint_count && torque == c.torque_count && force == c.force_count;
}

bool valid_model(const wm_live_dimensioned_actuator_model &e) {
  const auto &a = e.model; const bool torque = e.dimension_kind == WM_LIVE_ACTION_DIMENSION_TORQUE;
  if (e.struct_size != sizeof(e) || e.abi_version != 206 || e.reserved0 ||
      (!torque && e.dimension_kind != WM_LIVE_ACTION_DIMENSION_FORCE) ||
      a.struct_size != sizeof(a) || a.abi_version != 10 || !a.actuator_id || !a.joint_id ||
      a.joint_type != (torque ? 1u : 2u) || a.effort_unit != (torque ? 5u : 4u) ||
      a.speed_unit != (torque ? 2u : 1u) || a.quadrant_mask > 15 ||
      !fin(a.signed_motor_per_joint_ratio) || a.signed_motor_per_joint_ratio == 0 ||
      !fin(a.efficiency) || a.efficiency <= 0 || a.efficiency > 1 ||
      !fin(a.continuous_effort_limit) || a.continuous_effort_limit <= 0 ||
      !fin(a.peak_effort_limit) || a.peak_effort_limit < a.continuous_effort_limit ||
      !fin(a.maximum_peak_duration_s) || a.maximum_peak_duration_s < 0 ||
      !fin(a.no_load_speed) || a.no_load_speed <= 0 || !fin(a.max_sample_gap_s) ||
      a.max_sample_gap_s <= 0 || a.knot_count < 2 ||
      a.knot_count > WM_MAX_ACTUATOR_ENVELOPE_KNOTS) return false;
  double last = -1;
  for (uint32_t k = 0; k < WM_MAX_ACTUATOR_ENVELOPE_KNOTS; ++k) {
    if (k >= a.knot_count) {
      if (a.speed_knots[k] || a.positive_effort_limits[k] || a.negative_effort_limits[k])
        return false;
    } else {
      const double x = a.speed_knots[k], p = a.positive_effort_limits[k];
      const double n = a.negative_effort_limits[k];
      if (!fin(x) || !fin(p) || !fin(n) || x < 0 || x <= last || p < 0 || n < 0 ||
          (k && (p > a.positive_effort_limits[k - 1] ||
                 n > a.negative_effort_limits[k - 1]))) return false;
      last = x;
    }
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
    if (i >= r.model_count) { if (!zero(&r.models[i], sizeof(r.models[i]))) return false; }
    else { if (!valid_model(r.models[i])) return false;
      for (uint32_t j = 0; j < i; ++j)
        if (r.models[j].model.actuator_id == r.models[i].model.actuator_id ||
            r.models[j].model.joint_id == r.models[i].model.joint_id) return false; }
    if (i >= r.prior_exposure_count) {
      if (!zero(&r.prior_exposures[i], sizeof(r.prior_exposures[i]))) return false;
    } else { const auto &p = r.prior_exposures[i];
      if (p.struct_size != sizeof(p) || p.abi_version != 10 || p.initialized != 1 ||
          p.reserved0 || !p.actuator_id || !fin(p.last_timestamp_s) ||
          !fin(p.peak_exposure_s) || p.last_timestamp_s < 0 || p.peak_exposure_s < 0)
        return false;
      for (uint32_t j = 0; j < i; ++j)
        if (r.prior_exposures[j].actuator_id == p.actuator_id) return false; }
  }
  return true;
}

double envelope(const wm_actuator_model &a, double speed, bool positive) {
  const double *v = positive ? a.positive_effort_limits : a.negative_effort_limits;
  if (speed <= 0) return v[0];
  for (uint32_t k = 1; k < a.knot_count; ++k) if (speed <= a.speed_knots[k]) {
    const double t = (speed - a.speed_knots[k - 1]) /
                     (a.speed_knots[k] - a.speed_knots[k - 1]);
    return v[k - 1] + t * (v[k] - v[k - 1]);
  }
  return 0;
}
uint32_t quadrant(double speed, double effort) {
  if (speed == 0 || effort == 0) return 0;
  return speed > 0 ? (effort > 0 ? 0u : 1u) : (effort > 0 ? 2u : 3u);
}
void summarize(const wm_live_dynamics_actuator_certificate &c,
               wm_live_dynamics_actuator_summary &s) {
  std::memset(&s, 0, sizeof(s)); s.struct_size = sizeof(s); s.abi_version = 210;
  s.status = c.status; s.accepted = c.accepted; s.evaluated = c.evaluated;
  s.abstained = c.abstained; s.abstention_reason = c.abstention_reason;
  s.proposal_only = 1; s.demand_count = c.demand_count; s.evaluated_count = c.evaluated_count;
  s.declared_actuator_feasible = c.declared_actuator_feasible; s.torque_count = c.torque_count;
  s.force_count = c.force_count; s.inverse_dynamics_proven = c.inverse_dynamics_proven;
  s.required_effort_used = c.required_effort_used; s.exact_state_evaluated = c.exact_state_evaluated;
  s.collision_free = c.collision_free; s.runtime_active = c.runtime_active;
  s.hardware_approved = c.hardware_approved; s.safety_authorized = c.safety_authorized;
  s.execution_authorized = c.execution_authorized; s.limiting_constraint = c.limiting_constraint;
  s.evaluation_id = c.evaluation_id; s.effort_id = c.effort_id; s.registry_id = c.registry_id;
  s.limiting_actuator_id = c.limiting_actuator_id; s.limiting_joint_id = c.limiting_joint_id;
  s.maximum_constraint_ratio = c.maximum_constraint_ratio;
}
}

extern "C" uint32_t wm_evaluate_live_dynamics_actuator_feasibility(
    const wm_live_dynamics_actuator_request *q,
    wm_live_dynamics_actuator_certificate *out,
    wm_live_dynamics_actuator_summary *sum) {
  if (!q || !out || !sum || !q->effort || !q->registry) return invalid;
  const void *inputs[] = {q, q->effort, q->registry};
  const size_t sizes[] = {sizeof(*q), sizeof(*q->effort), sizeof(*q->registry)};
  if (overlap(out, sizeof(*out), sum, sizeof(*sum))) return alias;
  for (size_t i = 0; i < 3; ++i)
    if (overlap(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlap(sum, sizeof(*sum), inputs[i], sizes[i])) return alias;
  if (q->struct_size != sizeof(*q) || q->abi_version != 210 || q->proposal_only != 1 ||
      !q->revision || q->time_unit != WM_LIVE_DYNAMICS_ACTUATOR_TIME_UNIT_SECOND ||
      q->reserved0 || q->reserved1 || q->reserved2 || !q->evidence_hash ||
      !q->evaluation_id || !q->provenance_hash || !fin(q->timestamp_s) ||
      q->timestamp_s < 0 || !q->expected_effort_identity || !q->expected_registry_identity ||
      q->expected_effort_identity != cid(q->effort, sizeof(*q->effort)) ||
      q->expected_registry_identity != cid(q->registry, sizeof(*q->registry)) ||
      !valid_effort(*q->effort) || !valid_registry(*q->registry)) return invalid;
  const auto &effort = *q->effort; const auto &registry = *q->registry;
  auto &c = scratch; std::memset(&c, 0, sizeof(c)); c.struct_size = sizeof(c);
  c.abi_version = 210; c.accepted = 1; c.revision = q->revision;
  c.demand_count = effort.active_joint_count; c.proposal_only = 1;
  c.evidence_hash = q->evidence_hash; c.evaluation_id = q->evaluation_id;
  c.provenance_hash = q->provenance_hash; c.effort_identity = q->expected_effort_identity;
  c.effort_id = effort.effort_id; c.assembly_id = effort.assembly_id; c.model_id = effort.model_id;
  c.registry_identity = q->expected_registry_identity; c.registry_id = registry.registry_id;
  c.embodiment_id = effort.embodiment_id; c.action_space_id = effort.action_space_id;
  c.timestamp_s = q->timestamp_s;
  auto abstain = [&](uint32_t why) { c.status = WM_LIVE_DYNAMICS_ACTUATOR_ABSTAINED;
    c.abstained = 1; c.abstention_reason = why; summarize(c, *sum);
    std::memcpy(out, &c, sizeof(c)); return uint32_t(0); };
  bool all = true; double system_worst = -1;
  for (uint32_t bi = 0; bi < effort.body_count; ++bi) {
    const auto &d = effort.results[bi]; if (!d.active_joint) continue;
    int mi = -1;
    for (uint32_t k = 0; k < registry.model_count; ++k)
      if (registry.models[k].model.joint_id == d.joint_id) {
        if (mi >= 0) return invalid;
        mi = static_cast<int>(k); }
    if (mi < 0) return abstain(WM_LIVE_DYNAMICS_ACTUATOR_ABSTAIN_MODEL_MISSING);
    const auto &entry = registry.models[static_cast<uint32_t>(mi)]; const auto &a = entry.model;
    if (entry.dimension_kind != d.dimension_kind) return invalid;
    int pi = -1;
    for (uint32_t k = 0; k < registry.prior_exposure_count; ++k)
      if (registry.prior_exposures[k].actuator_id == a.actuator_id) {
        if (pi >= 0) return invalid;
        pi = static_cast<int>(k); }
    double prior = 0, elapsed = 0;
    if (pi >= 0) { const auto &p = registry.prior_exposures[static_cast<uint32_t>(pi)];
      if (q->timestamp_s < p.last_timestamp_s ||
          q->timestamp_s - p.last_timestamp_s > a.max_sample_gap_s) return invalid;
      prior = p.peak_exposure_s; elapsed = q->timestamp_s - p.last_timestamp_s; }
    auto &z = c.results[c.evaluated_count]; z.struct_size = sizeof(z); z.abi_version = 210;
    z.result_index = c.evaluated_count; z.body_index = bi; z.joint_type = d.joint_type;
    z.dimension_kind = d.dimension_kind; z.effort_unit = d.effort_unit;
    z.velocity_unit = d.dimension_kind == WM_LIVE_ACTION_DIMENSION_TORQUE
        ? WM_STATE_UNIT_RADIAN_PER_SECOND : WM_STATE_UNIT_METER_PER_SECOND;
    z.actuator_id = a.actuator_id; z.body_id = d.body_id; z.joint_id = d.joint_id;
    z.required_joint_effort = d.required_effort; z.joint_velocity = d.joint_velocity;
    z.motor_speed = a.signed_motor_per_joint_ratio * d.joint_velocity;
    const double power = d.required_effort * d.joint_velocity;
    z.motor_effort = power >= 0
        ? d.required_effort / (a.signed_motor_per_joint_ratio * a.efficiency)
        : a.efficiency * d.required_effort / a.signed_motor_per_joint_ratio;
    const double ae = std::fabs(z.motor_effort), as = std::fabs(z.motor_speed);
    z.continuous_ratio = ae / a.continuous_effort_limit;
    z.peak_ratio = ae / a.peak_effort_limit; z.speed_ratio = as / a.no_load_speed;
    z.envelope_limit = envelope(a, as, z.motor_effort >= 0);
    z.envelope_ratio = z.envelope_limit > 0 ? ae / z.envelope_limit
        : (ae == 0 ? 0 : std::numeric_limits<double>::infinity());
    z.continuous_feasible = z.continuous_ratio <= 1; z.peak_feasible = z.peak_ratio <= 1;
    z.speed_feasible = z.speed_ratio <= 1; z.envelope_feasible = z.envelope_ratio <= 1;
    const uint32_t quad = quadrant(z.motor_speed, z.motor_effort);
    z.quadrant_feasible = (a.quadrant_mask & (1u << quad)) != 0;
    z.next_peak_exposure_s = prior + (z.continuous_ratio > 1 ? elapsed : 0);
    z.peak_duration_ratio = a.maximum_peak_duration_s > 0
        ? z.next_peak_exposure_s / a.maximum_peak_duration_s
        : (z.next_peak_exposure_s == 0 ? 0 : std::numeric_limits<double>::infinity());
    z.peak_duration_feasible = z.next_peak_exposure_s <= a.maximum_peak_duration_s;
    double worst = z.continuous_ratio; z.limiting_constraint = WM_ACTUATOR_LIMIT_CONTINUOUS;
    auto consider = [&](double ratio, uint32_t constraint) {
      if (ratio > worst) { worst = ratio; z.limiting_constraint = constraint; } };
    consider(z.peak_ratio, WM_ACTUATOR_LIMIT_PEAK); consider(z.speed_ratio, WM_ACTUATOR_LIMIT_SPEED);
    consider(z.envelope_ratio, WM_ACTUATOR_LIMIT_ENVELOPE);
    if (!z.quadrant_feasible) consider(std::numeric_limits<double>::infinity(), WM_ACTUATOR_LIMIT_QUADRANT);
    consider(z.peak_duration_ratio, WM_ACTUATOR_LIMIT_PEAK_DURATION);
    z.declared_feasible = z.peak_feasible && z.speed_feasible && z.envelope_feasible &&
        z.quadrant_feasible && z.peak_duration_feasible;
    all = all && z.declared_feasible;
    auto &next = c.next_exposures[c.evaluated_count]; next.struct_size = sizeof(next);
    next.abi_version = 10; next.initialized = 1; next.actuator_id = a.actuator_id;
    next.last_timestamp_s = q->timestamp_s; next.peak_exposure_s = z.next_peak_exposure_s;
    if (d.dimension_kind == WM_LIVE_ACTION_DIMENSION_TORQUE) ++c.torque_count; else ++c.force_count;
    ++c.evaluated_count;
    if (worst > system_worst || (worst == system_worst &&
        (!c.limiting_actuator_id || a.actuator_id < c.limiting_actuator_id))) {
      system_worst = worst; c.maximum_constraint_ratio = worst;
      c.limiting_constraint = z.limiting_constraint; c.limiting_actuator_id = a.actuator_id;
      c.limiting_joint_id = d.joint_id; }
  }
  if (c.evaluated_count != c.demand_count) return invalid;
  c.declared_actuator_feasible = all; c.lineage_valid = 1; c.registry_valid = 1;
  c.inverse_dynamics_proven = 1; c.required_effort_used = 1; c.exact_state_evaluated = 1;
  c.exposure_updated_once = 1; c.evaluated = 1; c.status = WM_LIVE_DYNAMICS_ACTUATOR_EVALUATED;
  summarize(c, *sum); std::memcpy(out, &c, sizeof(c)); return 0;
}
