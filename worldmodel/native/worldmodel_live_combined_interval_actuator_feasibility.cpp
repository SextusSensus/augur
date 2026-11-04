#include "worldmodel_live_combined_interval_actuator_feasibility.h"
#include "worldmodel_live_interval_actuator_kernel_internal.h"

#include "worldmodel_live_dynamics_actuator_feasibility.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>

namespace {
constexpr uint32_t invalid = 1, alias = 7;
thread_local wm_live_combined_interval_actuator_certificate scratch;

struct Interval { double lower, upper; };

uint64_t content_id(const void* data, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char*>(data), size);
}
bool is_finite(double value) { return std::isfinite(value) != 0; }
bool overlaps(const void* first, size_t first_size, const void* second, size_t second_size) {
  const auto a = reinterpret_cast<uintptr_t>(first);
  const auto b = reinterpret_cast<uintptr_t>(second);
  if (!first_size || !second_size) return false;
  return a < b ? b - a < first_size : a - b < second_size;
}
double down(double value) {
  return std::nextafter(value, -std::numeric_limits<double>::infinity());
}
double up(double value) {
  return std::nextafter(value, std::numeric_limits<double>::infinity());
}
Interval point(double value) { return {value, value}; }
Interval add(Interval a, Interval b) {
  return {down(a.lower + b.lower), up(a.upper + b.upper)};
}
Interval subtract(Interval a, Interval b) {
  return {down(a.lower - b.upper), up(a.upper - b.lower)};
}
Interval multiply(Interval a, Interval b) {
  const double values[] = {a.lower * b.lower, a.lower * b.upper,
                           a.upper * b.lower, a.upper * b.upper};
  return {down(*std::min_element(values, values + 4)),
          up(*std::max_element(values, values + 4))};
}
Interval divide(Interval numerator, Interval denominator) {
  if (denominator.lower <= 0 && denominator.upper >= 0)
    return {-std::numeric_limits<double>::infinity(),
            std::numeric_limits<double>::infinity()};
  const double values[] = {numerator.lower / denominator.lower,
                           numerator.lower / denominator.upper,
                           numerator.upper / denominator.lower,
                           numerator.upper / denominator.upper};
  return {down(*std::min_element(values, values + 4)),
          up(*std::max_element(values, values + 4))};
}
double absolute_upper(Interval value) {
  return up(std::max(std::fabs(value.lower), std::fabs(value.upper)));
}
bool good(Interval value) {
  return !std::isnan(value.lower) && !std::isnan(value.upper) && value.lower <= value.upper;
}

int state_index(const wm_live_inverse_dynamics_state_intervals_certificate& state,
                uint64_t joint_id) {
  int found = -1;
  for (uint32_t i = 0; i < state.active_joint_count; ++i)
    if (state.results[i].joint_id == joint_id) {
      if (found >= 0) return -2;
      found = static_cast<int>(i);
    }
  return found;
}

bool replay_combined(const wm_live_combined_interval_actuator_request& request) {
  wm_live_state_parameter_interval_dynamics_request replay{};
  replay.struct_size = sizeof(replay);
  replay.abi_version = 214;
  replay.proposal_only = 1;
  replay.revision = request.revision;
  replay.evidence_hash = request.combined_dynamics->evidence_hash;
  replay.interval_effort_id = request.combined_dynamics->interval_effort_id;
  replay.provenance_hash = request.combined_dynamics->provenance_hash;
  replay.expected_state_intervals_identity = request.expected_state_intervals_identity;
  replay.expected_parameter_interval_identity = request.expected_parameter_interval_identity;
  replay.expected_assembly_identity = request.expected_assembly_identity;
  replay.expected_effort_identity = request.expected_effort_identity;
  replay.expected_uncertainty_identity = request.expected_uncertainty_identity;
  replay.state_intervals = request.state_intervals;
  replay.parameter_interval = request.parameter_interval;
  replay.assembly = request.assembly;
  replay.effort = request.effort;
  replay.uncertainty = request.uncertainty;
  wm_live_state_parameter_interval_dynamics_certificate actual{};
  wm_live_state_parameter_interval_dynamics_summary summary{};
  return wm_evaluate_live_state_parameter_interval_inverse_dynamics(
             &replay, &actual, &summary) == 0 &&
         std::memcmp(&actual, request.combined_dynamics, sizeof(actual)) == 0;
}

bool validate_registry_and_nominal(const wm_live_combined_interval_actuator_request& request) {
  wm_live_dynamics_actuator_request nominal{};
  nominal.struct_size = sizeof(nominal);
  nominal.abi_version = 210;
  nominal.proposal_only = 1;
  nominal.revision = request.revision;
  nominal.time_unit = 3;
  nominal.evidence_hash = request.evidence_hash;
  nominal.evaluation_id = request.evaluation_id;
  nominal.provenance_hash = request.provenance_hash;
  nominal.expected_effort_identity = request.expected_effort_identity;
  nominal.expected_registry_identity = request.expected_registry_identity;
  nominal.timestamp_s = request.timestamp_s;
  nominal.effort = request.effort;
  nominal.registry = request.registry;
  wm_live_dynamics_actuator_certificate certificate{};
  wm_live_dynamics_actuator_summary summary{};
  return wm_evaluate_live_dynamics_actuator_feasibility(
             &nominal, &certificate, &summary) == 0;
}

Interval envelope_at_speed(const wm_actuator_model& model, double speed,
                           bool positive_effort) {
  const double* limits = positive_effort ? model.positive_effort_limits
                                         : model.negative_effort_limits;
  if (speed <= 0) return point(limits[0]);
  if (speed > model.no_load_speed) return point(0);
  for (uint32_t i = 1; i < model.knot_count; ++i) {
    if (speed <= model.speed_knots[i]) {
      const Interval fraction = divide(
          subtract(point(speed), point(model.speed_knots[i - 1])),
          subtract(point(model.speed_knots[i]), point(model.speed_knots[i - 1])));
      return add(point(limits[i - 1]),
                 multiply(fraction, point(limits[i] - limits[i - 1])));
    }
  }
  return point(0);
}

uint32_t quadrant(double motor_speed, double motor_effort) {
  if (motor_speed == 0 || motor_effort == 0) return 0;
  return motor_speed > 0 ? (motor_effort > 0 ? 0u : 1u)
                         : (motor_effort > 0 ? 2u : 3u);
}

uint32_t candidates(double lower, double upper, double* values) {
  values[0] = lower;
  uint32_t count = 1;
  if (upper != lower) values[count++] = upper;
  if (lower < 0 && upper > 0) values[count++] = 0;
  return count;
}

void summarize(const wm_live_combined_interval_actuator_certificate& certificate,
               wm_live_combined_interval_actuator_summary& summary) {
  std::memset(&summary, 0, sizeof(summary));
  summary.struct_size = sizeof(summary);
  summary.abi_version = 215;
  summary.status = certificate.status;
  summary.accepted = certificate.accepted;
  summary.evaluated = certificate.evaluated;
  summary.abstained = certificate.abstained;
  summary.abstention_reason = certificate.abstention_reason;
  summary.proposal_only = 1;
  summary.demand_count = certificate.demand_count;
  summary.evaluated_count = certificate.evaluated_count;
  summary.robust_actuator_feasible = certificate.robust_actuator_feasible;
  summary.torque_count = certificate.torque_count;
  summary.force_count = certificate.force_count;
  summary.finite_candidate_extrema_complete = certificate.finite_candidate_extrema_complete;
  summary.outward_rounding_applied = certificate.outward_rounding_applied;
  summary.cartesian_superset_used = certificate.cartesian_superset_used;
  summary.effort_velocity_correlation_preserved =
      certificate.effort_velocity_correlation_preserved;
  summary.execution_authorized = certificate.execution_authorized;
  summary.limiting_constraint = certificate.limiting_constraint;
  summary.evaluation_id = certificate.evaluation_id;
  summary.combined_dynamics_id = certificate.combined_dynamics_id;
  summary.state_intervals_id = certificate.state_intervals_id;
  summary.registry_id = certificate.registry_id;
  summary.limiting_actuator_id = certificate.limiting_actuator_id;
  summary.limiting_joint_id = certificate.limiting_joint_id;
  summary.maximum_constraint_ratio = certificate.maximum_constraint_ratio;
}
}

bool wm_evaluate_live_interval_actuator_kernel_internal(
    const wm_live_interval_actuator_kernel_input_internal& input,
    wm_live_interval_actuator_kernel_output_internal& output) {
  if (!input.model || !is_finite(input.nominal_effort) ||
      !is_finite(input.effort_lower) || !is_finite(input.effort_upper) ||
      !is_finite(input.nominal_velocity) || !is_finite(input.velocity_lower) ||
      !is_finite(input.velocity_upper) ||
      !is_finite(input.prior_peak_exposure_s) || !is_finite(input.elapsed_s) ||
      input.effort_lower > input.effort_upper ||
      input.velocity_lower > input.velocity_upper ||
      input.prior_peak_exposure_s < 0 || input.elapsed_s < 0)
    return false;
  const auto& model = *input.model;
  std::memset(&output, 0, sizeof(output));
  double efforts[3]{}, velocities[3]{};
  const uint32_t effort_count = candidates(input.effort_lower, input.effort_upper,
                                           efforts);
  const uint32_t velocity_count = candidates(input.velocity_lower,
                                              input.velocity_upper, velocities);
  auto& result = output.result;
  result.struct_size = sizeof(result);
  result.abi_version = 215;
  result.result_index = input.result_index;
  result.body_index = input.body_index;
  result.joint_type = input.joint_type;
  result.dimension_kind = input.dimension_kind;
  result.effort_unit = input.effort_unit;
  result.velocity_unit = input.velocity_unit;
  result.effort_candidate_count = effort_count;
  result.velocity_candidate_count = velocity_count;
  result.candidate_count = effort_count * velocity_count;
  result.actuator_id = model.actuator_id;
  result.body_id = input.body_id;
  result.joint_id = input.joint_id;
  result.nominal_effort = input.nominal_effort;
  result.effort_lower = input.effort_lower;
  result.effort_upper = input.effort_upper;
  result.nominal_velocity = input.nominal_velocity;
  result.velocity_lower = input.velocity_lower;
  result.velocity_upper = input.velocity_upper;
  result.continuous_feasible = result.peak_feasible = result.speed_feasible = 1;
  result.envelope_feasible = result.quadrant_feasible = 1;
  double joint_worst = -1;
  uint32_t limiting_constraint = WM_ACTUATOR_LIMIT_NONE;
  bool above_continuous = false;
  auto consider = [&](double ratio, uint32_t constraint, double effort_value,
                      double velocity_value, double motor_effort,
                      double motor_speed) {
    if (ratio > joint_worst) {
      joint_worst = ratio;
      limiting_constraint = constraint;
      result.limiting_joint_effort = effort_value;
      result.limiting_joint_velocity = velocity_value;
      result.limiting_motor_effort = motor_effort;
      result.limiting_motor_speed = motor_speed;
    }
  };
  for (uint32_t i = 0; i < effort_count; ++i) {
    for (uint32_t j = 0; j < velocity_count; ++j) {
      const double tau = efforts[i], joint_velocity = velocities[j];
      const Interval motor_speed_interval = multiply(
          point(model.signed_motor_per_joint_ratio), point(joint_velocity));
      const double speed_bound = absolute_upper(motor_speed_interval);
      const bool motoring = tau == 0 || joint_velocity == 0 ||
                            ((tau > 0) == (joint_velocity > 0));
      const Interval motor_effort_interval = motoring
          ? divide(point(tau), multiply(point(model.signed_motor_per_joint_ratio),
                                        point(model.efficiency)))
          : divide(multiply(point(model.efficiency), point(tau)),
                   point(model.signed_motor_per_joint_ratio));
      if (!good(motor_speed_interval) || !good(motor_effort_interval)) return false;
      const double effort_bound = absolute_upper(motor_effort_interval);
      const double continuous_ratio = up(effort_bound / model.continuous_effort_limit);
      const double peak_ratio = up(effort_bound / model.peak_effort_limit);
      const double speed_ratio = up(speed_bound / model.no_load_speed);
      const bool positive_motor_effort = tau == 0 ||
          ((tau > 0) == (model.signed_motor_per_joint_ratio > 0));
      const Interval envelope = envelope_at_speed(model, speed_bound,
                                                  positive_motor_effort);
      const double envelope_ratio = envelope.lower > 0
          ? up(effort_bound / envelope.lower)
          : (effort_bound == 0 ? 0 : std::numeric_limits<double>::infinity());
      const double motor_speed_witness =
          model.signed_motor_per_joint_ratio * joint_velocity;
      const double motor_effort_witness = motoring
          ? tau / (model.signed_motor_per_joint_ratio * model.efficiency)
          : model.efficiency * tau / model.signed_motor_per_joint_ratio;
      const bool quadrant_ok = (model.quadrant_mask &
          (1u << quadrant(motor_speed_witness, motor_effort_witness))) != 0;
      result.maximum_absolute_motor_effort =
          std::max(result.maximum_absolute_motor_effort, effort_bound);
      result.maximum_absolute_motor_speed =
          std::max(result.maximum_absolute_motor_speed, speed_bound);
      result.maximum_continuous_ratio =
          std::max(result.maximum_continuous_ratio, continuous_ratio);
      result.maximum_peak_ratio = std::max(result.maximum_peak_ratio, peak_ratio);
      result.maximum_speed_ratio = std::max(result.maximum_speed_ratio, speed_ratio);
      if (envelope_ratio > result.maximum_envelope_ratio) {
        result.maximum_envelope_ratio = envelope_ratio;
        result.envelope_witness_joint_effort = tau;
        result.envelope_witness_joint_velocity = joint_velocity;
      }
      above_continuous = above_continuous || continuous_ratio > 1;
      result.continuous_feasible = result.continuous_feasible && continuous_ratio <= 1;
      result.peak_feasible = result.peak_feasible && peak_ratio <= 1;
      result.speed_feasible = result.speed_feasible && speed_ratio <= 1;
      result.envelope_feasible = result.envelope_feasible && envelope_ratio <= 1;
      if (!quadrant_ok) {
        result.quadrant_witness_joint_effort = tau;
        result.quadrant_witness_joint_velocity = joint_velocity;
      }
      result.quadrant_feasible = result.quadrant_feasible && quadrant_ok;
      consider(continuous_ratio, WM_ACTUATOR_LIMIT_CONTINUOUS, tau, joint_velocity,
               motor_effort_witness, motor_speed_witness);
      consider(peak_ratio, WM_ACTUATOR_LIMIT_PEAK, tau, joint_velocity,
               motor_effort_witness, motor_speed_witness);
      consider(speed_ratio, WM_ACTUATOR_LIMIT_SPEED, tau, joint_velocity,
               motor_effort_witness, motor_speed_witness);
      consider(envelope_ratio, WM_ACTUATOR_LIMIT_ENVELOPE, tau, joint_velocity,
               motor_effort_witness, motor_speed_witness);
      if (!quadrant_ok)
        consider(std::numeric_limits<double>::infinity(), WM_ACTUATOR_LIMIT_QUADRANT,
                 tau, joint_velocity, motor_effort_witness, motor_speed_witness);
    }
  }
  result.next_peak_exposure_s = above_continuous
      ? add(point(input.prior_peak_exposure_s), point(input.elapsed_s)).upper
      : input.prior_peak_exposure_s;
  result.peak_duration_ratio = model.maximum_peak_duration_s > 0
      ? up(result.next_peak_exposure_s / model.maximum_peak_duration_s)
      : (result.next_peak_exposure_s == 0 ? 0
                                          : std::numeric_limits<double>::infinity());
  result.peak_duration_feasible =
      result.next_peak_exposure_s <= model.maximum_peak_duration_s;
  consider(result.peak_duration_ratio, WM_ACTUATOR_LIMIT_PEAK_DURATION,
           input.nominal_effort, input.nominal_velocity, 0, 0);
  result.robust_feasible = result.peak_feasible && result.speed_feasible &&
                           result.envelope_feasible && result.quadrant_feasible &&
                           result.peak_duration_feasible;
  result.limiting_constraint = limiting_constraint;
  output.maximum_constraint_ratio = joint_worst;
  output.limiting_constraint = limiting_constraint;
  output.above_continuous = above_continuous ? 1u : 0u;
  return true;
}

extern "C" uint32_t wm_evaluate_live_combined_interval_actuator_feasibility(
    const wm_live_combined_interval_actuator_request* request,
    wm_live_combined_interval_actuator_certificate* output,
    wm_live_combined_interval_actuator_summary* output_summary) {
  if (!request || !output || !output_summary || !request->combined_dynamics ||
      !request->state_intervals || !request->parameter_interval || !request->assembly ||
      !request->effort || !request->uncertainty || !request->registry)
    return invalid;
  const void* inputs[] = {request, request->combined_dynamics, request->state_intervals,
                          request->parameter_interval, request->assembly, request->effort,
                          request->uncertainty, request->registry};
  const size_t sizes[] = {sizeof(*request), sizeof(*request->combined_dynamics),
                          sizeof(*request->state_intervals), sizeof(*request->parameter_interval),
                          sizeof(*request->assembly), sizeof(*request->effort),
                          sizeof(*request->uncertainty), sizeof(*request->registry)};
  if (overlaps(output, sizeof(*output), output_summary, sizeof(*output_summary))) return alias;
  for (size_t i = 0; i < 8; ++i)
    if (overlaps(output, sizeof(*output), inputs[i], sizes[i]) ||
        overlaps(output_summary, sizeof(*output_summary), inputs[i], sizes[i]))
      return alias;
  if (request->struct_size != sizeof(*request) || request->abi_version != 215 ||
      request->proposal_only != 1 || !request->revision || request->time_unit != 3 ||
      request->reserved0 || request->reserved1 || request->reserved2 ||
      !request->evidence_hash || !request->evaluation_id || !request->provenance_hash ||
      !is_finite(request->timestamp_s) || request->timestamp_s < 0 ||
      !request->expected_combined_dynamics_identity ||
      !request->expected_state_intervals_identity ||
      !request->expected_parameter_interval_identity || !request->expected_assembly_identity ||
      !request->expected_effort_identity || !request->expected_uncertainty_identity ||
      !request->expected_registry_identity ||
      request->expected_combined_dynamics_identity !=
          content_id(request->combined_dynamics, sizeof(*request->combined_dynamics)) ||
      request->expected_state_intervals_identity !=
          content_id(request->state_intervals, sizeof(*request->state_intervals)) ||
      request->expected_parameter_interval_identity !=
          content_id(request->parameter_interval, sizeof(*request->parameter_interval)) ||
      request->expected_assembly_identity !=
          content_id(request->assembly, sizeof(*request->assembly)) ||
      request->expected_effort_identity != content_id(request->effort, sizeof(*request->effort)) ||
      request->expected_uncertainty_identity !=
          content_id(request->uncertainty, sizeof(*request->uncertainty)) ||
      request->expected_registry_identity !=
          content_id(request->registry, sizeof(*request->registry)))
    return invalid;
  if (!replay_combined(*request)) return invalid;
  if (!validate_registry_and_nominal(*request)) return invalid;

  const auto& combined = *request->combined_dynamics;
  const auto& state = *request->state_intervals;
  const auto& nominal = *request->effort;
  const auto& registry = *request->registry;
  if (combined.state_intervals_identity != request->expected_state_intervals_identity ||
      combined.parameter_interval_identity != request->expected_parameter_interval_identity ||
      combined.assembly_identity != request->expected_assembly_identity ||
      combined.effort_identity != request->expected_effort_identity ||
      combined.uncertainty_identity != request->expected_uncertainty_identity)
    return invalid;

  auto& certificate = scratch;
  std::memset(&certificate, 0, sizeof(certificate));
  certificate.struct_size = sizeof(certificate);
  certificate.abi_version = 215;
  certificate.accepted = 1;
  certificate.revision = request->revision;
  certificate.demand_count = combined.active_joint_count;
  certificate.proposal_only = 1;
  certificate.evidence_hash = request->evidence_hash;
  certificate.evaluation_id = request->evaluation_id;
  certificate.provenance_hash = request->provenance_hash;
  certificate.combined_dynamics_identity = request->expected_combined_dynamics_identity;
  certificate.combined_dynamics_id = combined.interval_effort_id;
  certificate.state_intervals_identity = request->expected_state_intervals_identity;
  certificate.state_intervals_id = state.state_intervals_id;
  certificate.parameter_interval_identity = request->expected_parameter_interval_identity;
  certificate.parameter_interval_id = request->parameter_interval->interval_effort_id;
  certificate.assembly_identity = request->expected_assembly_identity;
  certificate.assembly_id = request->assembly->assembly_id;
  certificate.effort_identity = request->expected_effort_identity;
  certificate.effort_id = nominal.effort_id;
  certificate.uncertainty_identity = request->expected_uncertainty_identity;
  certificate.uncertainty_id = request->uncertainty->uncertainty_id;
  certificate.registry_identity = request->expected_registry_identity;
  certificate.registry_id = registry.registry_id;
  certificate.model_id = combined.model_id;
  certificate.embodiment_id = combined.embodiment_id;
  certificate.action_space_id = combined.action_space_id;
  certificate.timestamp_s = request->timestamp_s;
  auto abstain = [&](uint32_t reason) {
    certificate.status = WM_LIVE_COMBINED_INTERVAL_ACTUATOR_ABSTAINED;
    certificate.abstained = 1;
    certificate.abstention_reason = reason;
    summarize(certificate, *output_summary);
    std::memcpy(output, &certificate, sizeof(certificate));
    return uint32_t(0);
  };

  bool all_feasible = true;
  double system_worst = -1;
  for (uint32_t body = 0; body < combined.body_count; ++body) {
    const auto& demand = combined.results[body];
    if (!demand.active_joint) continue;
    const int state_position = state_index(state, demand.joint_id);
    if (state_position < 0) return invalid;
    const auto& velocity = state.results[state_position];
    if (velocity.body_id != demand.body_id || velocity.body_index != body ||
        velocity.velocity_nominal != nominal.results[body].joint_velocity)
      return invalid;
    int model_position = -1;
    for (uint32_t i = 0; i < registry.model_count; ++i)
      if (registry.models[i].model.joint_id == demand.joint_id) {
        if (model_position >= 0) return invalid;
        model_position = static_cast<int>(i);
      }
    if (model_position < 0)
      return abstain(WM_LIVE_COMBINED_INTERVAL_ACTUATOR_ABSTAIN_MODEL_MISSING);
    const auto& model_entry = registry.models[model_position];
    const auto& model = model_entry.model;
    if (model_entry.dimension_kind != demand.dimension_kind) return invalid;

    int exposure_position = -1;
    for (uint32_t i = 0; i < registry.prior_exposure_count; ++i)
      if (registry.prior_exposures[i].actuator_id == model.actuator_id) {
        if (exposure_position >= 0) return invalid;
        exposure_position = static_cast<int>(i);
      }
    double prior_exposure = 0, elapsed = 0;
    if (exposure_position >= 0) {
      const auto& prior = registry.prior_exposures[exposure_position];
      if (request->timestamp_s < prior.last_timestamp_s ||
          request->timestamp_s - prior.last_timestamp_s > model.max_sample_gap_s)
        return invalid;
      prior_exposure = prior.peak_exposure_s;
      elapsed = subtract(point(request->timestamp_s), point(prior.last_timestamp_s)).upper;
    }

    wm_live_interval_actuator_kernel_input_internal kernel_input{};
    kernel_input.model = &model;
    kernel_input.result_index = certificate.evaluated_count;
    kernel_input.body_index = body;
    kernel_input.joint_type = demand.joint_type;
    kernel_input.dimension_kind = demand.dimension_kind;
    kernel_input.effort_unit = demand.effort_unit;
    kernel_input.velocity_unit = velocity.velocity_unit;
    kernel_input.body_id = demand.body_id;
    kernel_input.joint_id = demand.joint_id;
    kernel_input.nominal_effort = demand.nominal_effort;
    kernel_input.effort_lower = demand.effort_lower;
    kernel_input.effort_upper = demand.effort_upper;
    kernel_input.nominal_velocity = velocity.velocity_nominal;
    kernel_input.velocity_lower = velocity.velocity_lower;
    kernel_input.velocity_upper = velocity.velocity_upper;
    kernel_input.prior_peak_exposure_s = prior_exposure;
    kernel_input.elapsed_s = elapsed;
    wm_live_interval_actuator_kernel_output_internal kernel_output{};
    if (!wm_evaluate_live_interval_actuator_kernel_internal(kernel_input,
                                                            kernel_output))
      return invalid;
    auto& result = certificate.results[certificate.evaluated_count];
    result = kernel_output.result;
    const double joint_worst = kernel_output.maximum_constraint_ratio;
    const uint32_t limiting_constraint = kernel_output.limiting_constraint;
    all_feasible = all_feasible && result.robust_feasible;
    auto& next = certificate.next_exposures[certificate.evaluated_count];
    next.struct_size = sizeof(next);
    next.abi_version = 10;
    next.initialized = 1;
    next.actuator_id = model.actuator_id;
    next.last_timestamp_s = request->timestamp_s;
    next.peak_exposure_s = result.next_peak_exposure_s;
    if (demand.dimension_kind == WM_LIVE_ACTION_DIMENSION_TORQUE)
      ++certificate.torque_count;
    else
      ++certificate.force_count;
    ++certificate.evaluated_count;
    if (joint_worst > system_worst ||
        (joint_worst == system_worst &&
         (!certificate.limiting_actuator_id ||
          model.actuator_id < certificate.limiting_actuator_id))) {
      system_worst = joint_worst;
      certificate.maximum_constraint_ratio = joint_worst;
      certificate.limiting_constraint = limiting_constraint;
      certificate.limiting_actuator_id = model.actuator_id;
      certificate.limiting_joint_id = demand.joint_id;
    }
  }
  if (certificate.evaluated_count != certificate.demand_count) return invalid;
  certificate.robust_actuator_feasible = all_feasible;
  certificate.lineage_valid = 1;
  certificate.registry_valid = 1;
  certificate.combined_dynamics_reproduced = 1;
  certificate.state_velocity_intervals_valid = 1;
  certificate.finite_candidate_extrema_complete = 1;
  certificate.outward_rounding_applied = 1;
  certificate.cartesian_superset_used = 1;
  certificate.nominal_containment_verified = 1;
  certificate.exposure_updated_once = 1;
  certificate.evaluated = 1;
  certificate.status = WM_LIVE_COMBINED_INTERVAL_ACTUATOR_EVALUATED;
  summarize(certificate, *output_summary);
  std::memcpy(output, &certificate, sizeof(certificate));
  return 0;
}
