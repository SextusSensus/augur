#include "worldmodel_live_arbitrary_state_cell_interval_dynamics.h"

#include "worldmodel_live_state_parameter_interval_dynamics_internal.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>
#include <memory>
#include <new>

namespace {
constexpr uint32_t invalid = 1, alias = 7;
constexpr double infinity = std::numeric_limits<double>::infinity();
struct Interval { double lower, upper; };

uint64_t content_id(const void* data, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char*>(data), size);
}
bool finite_value(double value) { return std::isfinite(value) != 0; }
bool overlaps(const void* a, size_t an, const void* b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  if (!an || !bn) return false;
  return x < y ? y - x < an : x - y < bn;
}
bool zeroed(const void* data, size_t size) {
  const auto* bytes = static_cast<const unsigned char*>(data);
  for (size_t i = 0; i < size; ++i)
    if (bytes[i]) return false;
  return true;
}
double down(double value) { return std::nextafter(value, -infinity); }
double up(double value) { return std::nextafter(value, infinity); }
Interval add(Interval a, Interval b) {
  return {down(a.lower + b.lower), up(a.upper + b.upper)};
}
Interval multiply(double gain, Interval value) {
  const double first = gain * value.lower;
  const double second = gain * value.upper;
  return {down(std::min(first, second)), up(std::max(first, second))};
}
double expanded_down(double value) {
  for (uint32_t i = 0; i < 8; ++i) value = std::nextafter(value, -infinity);
  return value;
}
double expanded_up(double value) {
  for (uint32_t i = 0; i < 8; ++i) value = std::nextafter(value, infinity);
  return value;
}

int source_index(const wm_live_inverse_dynamics_state_intervals_certificate& state,
                 uint64_t joint_id) {
  int found = -1;
  for (uint32_t i = 0; i < state.active_joint_count; ++i)
    if (state.results[i].joint_id == joint_id) {
      if (found >= 0) return -2;
      found = static_cast<int>(i);
    }
  return found;
}
int witness_index(const wm_live_affine_acceleration_witness_certificate& witnesses,
                  uint64_t target_channel_id, uint64_t entity_id) {
  int found = -1;
  for (uint32_t i = 0; i < witnesses.witness_count; ++i)
    if (witnesses.witnesses[i].target_channel_id == target_channel_id &&
        witnesses.witnesses[i].entity_id == entity_id) {
      if (found >= 0) return -2;
      found = static_cast<int>(i);
    }
  return found;
}
bool source_affine_exact(
    const wm_live_inverse_dynamics_joint_state_interval& state,
    const wm_live_affine_acceleration_channel_witness& witness) {
  const double bias = state.acceleration_nominal -
      witness.position_gain * state.position_nominal -
      witness.velocity_gain * state.velocity_nominal;
  const double q0 = witness.position_gain * state.position_lower;
  const double q1 = witness.position_gain * state.position_upper;
  const double v0 = witness.velocity_gain * state.velocity_lower;
  const double v1 = witness.velocity_gain * state.velocity_upper;
  return finite_value(bias) &&
      std::min(q0, q1) + std::min(v0, v1) + bias == state.acceleration_lower &&
      std::max(q0, q1) + std::max(v0, v1) + bias == state.acceleration_upper;
}
Interval cell_acceleration(
    const wm_live_inverse_dynamics_joint_state_interval& state,
    const wm_live_affine_acceleration_channel_witness& witness,
    const wm_live_arbitrary_state_cell_joint& cell) {
  const double bias = state.acceleration_nominal -
      witness.position_gain * state.position_nominal -
      witness.velocity_gain * state.velocity_nominal;
  return add(add(multiply(witness.position_gain,
                          {cell.position_lower, cell.position_upper}),
                 multiply(witness.velocity_gain,
                          {cell.velocity_lower, cell.velocity_upper})),
             {bias, bias});
}

bool replay_source(const wm_live_arbitrary_state_cell_dynamics_request& request) {
  wm_live_state_parameter_interval_dynamics_request replay{};
  replay.struct_size = sizeof(replay);
  replay.abi_version = 214;
  replay.proposal_only = 1;
  replay.revision = request.revision;
  replay.evidence_hash = request.source_dynamics->evidence_hash;
  replay.interval_effort_id = request.source_dynamics->interval_effort_id;
  replay.provenance_hash = request.source_dynamics->provenance_hash;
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
         std::memcmp(&actual, request.source_dynamics, sizeof(actual)) == 0;
}

void summarize(const wm_live_arbitrary_state_cell_dynamics_certificate& certificate,
               wm_live_arbitrary_state_cell_dynamics_summary& summary) {
  std::memset(&summary, 0, sizeof(summary));
  summary.struct_size = sizeof(summary);
  summary.abi_version = 217;
  summary.status = certificate.status;
  summary.accepted = certificate.accepted;
  summary.evaluated = certificate.evaluated;
  summary.body_count = certificate.body_count;
  summary.active_joint_count = certificate.active_joint_count;
  summary.proposal_only = 1;
  summary.source_dynamics_reproduced = certificate.source_dynamics_reproduced;
  summary.cell_inside_source = certificate.cell_inside_source;
  summary.cell_complete = certificate.cell_complete;
  summary.arbitrary_non_nominal_cell_supported =
      certificate.arbitrary_non_nominal_cell_supported;
  summary.outward_rounding_applied = certificate.outward_rounding_applied;
  summary.interval_inclusion_proven = certificate.interval_inclusion_proven;
  summary.source_box_isotonic = certificate.source_box_isotonic;
  summary.execution_authorized = certificate.execution_authorized;
  summary.cell_id = certificate.cell_id;
  summary.source_dynamics_id = certificate.source_dynamics_id;
  summary.state_intervals_id = certificate.state_intervals_id;
  summary.parameter_interval_id = certificate.parameter_interval_id;
  summary.assembly_id = certificate.assembly_id;
  summary.effort_id = certificate.effort_id;
  summary.uncertainty_id = certificate.uncertainty_id;
  summary.witness_id = certificate.witness_id;
  summary.widest_joint_id = certificate.widest_joint_id;
  summary.maximum_absolute_joint_id = certificate.maximum_absolute_joint_id;
  summary.maximum_effort_width = certificate.maximum_effort_width;
  summary.maximum_absolute_effort_bound = certificate.maximum_absolute_effort_bound;
}
}

extern "C" uint32_t wm_evaluate_live_arbitrary_state_cell_interval_dynamics(
    const wm_live_arbitrary_state_cell_dynamics_request* request,
    wm_live_arbitrary_state_cell_dynamics_certificate* output,
    wm_live_arbitrary_state_cell_dynamics_summary* output_summary) {
  if (!request || !output || !output_summary || !request->source_dynamics ||
      !request->state_intervals || !request->parameter_interval || !request->assembly ||
      !request->effort || !request->uncertainty || !request->witnesses)
    return invalid;
  const void* inputs[] = {request, request->source_dynamics, request->state_intervals,
                          request->parameter_interval, request->assembly, request->effort,
                          request->uncertainty, request->witnesses};
  const size_t sizes[] = {sizeof(*request), sizeof(*request->source_dynamics),
                          sizeof(*request->state_intervals),
                          sizeof(*request->parameter_interval), sizeof(*request->assembly),
                          sizeof(*request->effort), sizeof(*request->uncertainty),
                          sizeof(*request->witnesses)};
  if (overlaps(output, sizeof(*output), output_summary, sizeof(*output_summary)))
    return alias;
  for (uint32_t i = 0; i < 8; ++i)
    if (overlaps(output, sizeof(*output), inputs[i], sizes[i]) ||
        overlaps(output_summary, sizeof(*output_summary), inputs[i], sizes[i]))
      return alias;
  if (request->struct_size != sizeof(*request) || request->abi_version != 217 ||
      request->proposal_only != 1 || !request->revision || request->reserved0 ||
      request->reserved1 || request->reserved2 || !request->evidence_hash ||
      !request->cell_id || !request->provenance_hash || !request->cell_count ||
      request->cell_count > WM_MAX_DYNAMICS_BODIES ||
      request->cell_id != content_id(request->cells, sizeof(request->cells)) ||
      !request->expected_source_dynamics_identity ||
      !request->expected_state_intervals_identity ||
      !request->expected_parameter_interval_identity ||
      !request->expected_assembly_identity || !request->expected_effort_identity ||
      !request->expected_uncertainty_identity || !request->expected_witness_identity ||
      request->expected_source_dynamics_identity !=
          content_id(request->source_dynamics, sizeof(*request->source_dynamics)) ||
      request->expected_state_intervals_identity !=
          content_id(request->state_intervals, sizeof(*request->state_intervals)) ||
      request->expected_parameter_interval_identity !=
          content_id(request->parameter_interval, sizeof(*request->parameter_interval)) ||
      request->expected_assembly_identity !=
          content_id(request->assembly, sizeof(*request->assembly)) ||
      request->expected_effort_identity != content_id(request->effort, sizeof(*request->effort)) ||
      request->expected_uncertainty_identity !=
          content_id(request->uncertainty, sizeof(*request->uncertainty)) ||
      request->expected_witness_identity !=
          content_id(request->witnesses, sizeof(*request->witnesses)))
    return invalid;
  if (!replay_source(*request)) return invalid;
  const auto& source_dynamics = *request->source_dynamics;
  const auto& source = *request->state_intervals;
  const auto& assembly = *request->assembly;
  const auto& effort = *request->effort;
  const auto& uncertainty = *request->uncertainty;
  const auto& witnesses = *request->witnesses;
  if (source.active_joint_count != request->cell_count ||
      source.body_count != assembly.body_count ||
      source.witness_identity != request->expected_witness_identity ||
      source.witness_id != witnesses.witness_id ||
      witnesses.struct_size != sizeof(witnesses) || witnesses.abi_version != 207 ||
      witnesses.accepted != 1 || witnesses.evaluated != 1 || witnesses.abstained ||
      witnesses.witness_count != source.active_joint_count ||
      witnesses.lineage_valid != 1 || witnesses.interval_images_exact != 1 ||
      witnesses.proposal_only != 1)
    return invalid;

  wm_live_interval_dynamics_state_box_internal state_box{};
  state_box.body_count = assembly.body_count;
  Interval accelerations[WM_MAX_DYNAMICS_BODIES]{};
  for (uint32_t i = 0; i < request->cell_count; ++i) {
    const auto& cell = request->cells[i];
    if (cell.struct_size != sizeof(cell) || cell.abi_version != 217 ||
        cell.cell_index != i || cell.reserved0 || !cell.body_id || !cell.joint_id ||
        !cell.entity_id || !cell.target_channel_id ||
        !finite_value(cell.position_lower) || !finite_value(cell.position_upper) ||
        !finite_value(cell.velocity_lower) || !finite_value(cell.velocity_upper) ||
        cell.position_lower > cell.position_upper ||
        cell.velocity_lower > cell.velocity_upper)
      return invalid;
    const int si = source_index(source, cell.joint_id);
    if (si < 0) return invalid;
    const auto& original = source.results[si];
    if (cell.body_index != original.body_index || cell.body_id != original.body_id ||
        cell.entity_id != original.entity_id ||
        cell.target_channel_id != original.target_channel_id ||
        cell.joint_type != original.joint_type ||
        cell.coordinate_unit != original.coordinate_unit ||
        cell.velocity_unit != original.velocity_unit ||
        cell.position_lower < original.position_lower ||
        cell.position_upper > original.position_upper ||
        cell.velocity_lower < original.velocity_lower ||
        cell.velocity_upper > original.velocity_upper ||
        cell.body_index >= assembly.body_count || state_box.active[cell.body_index])
      return invalid;
    const int wi = witness_index(witnesses, original.target_channel_id,
                                 original.entity_id);
    if (wi < 0) return invalid;
    const auto& witness = witnesses.witnesses[wi];
    if (witness.struct_size != sizeof(witness) || witness.abi_version != 207 ||
        witness.interval_image_exact != 1 || witness.endpoint_equation_exact != 1 ||
        witness.reserved0 || !finite_value(witness.position_gain) ||
        !finite_value(witness.velocity_gain) || !finite_value(witness.bias) ||
        !source_affine_exact(original, witness))
      return invalid;
    const Interval acceleration = cell_acceleration(original, witness, cell);
    if (!finite_value(acceleration.lower) || !finite_value(acceleration.upper) ||
        acceleration.lower > acceleration.upper)
      return invalid;
    accelerations[cell.body_index] = acceleration;
    state_box.active[cell.body_index] = 1;
    state_box.joint_id[cell.body_index] = cell.joint_id;
    state_box.position_lower[cell.body_index] = cell.position_lower;
    state_box.position_upper[cell.body_index] = cell.position_upper;
    state_box.velocity_lower[cell.body_index] = cell.velocity_lower;
    state_box.velocity_upper[cell.body_index] = cell.velocity_upper;
    state_box.acceleration_lower[cell.body_index] = acceleration.lower;
    state_box.acceleration_upper[cell.body_index] = acceleration.upper;
  }
  for (uint32_t i = request->cell_count; i < WM_MAX_DYNAMICS_BODIES; ++i)
    if (!zeroed(&request->cells[i], sizeof(request->cells[i])))
      return invalid;

  wm_live_interval_dynamics_output_internal kernel{};
  if (!wm_evaluate_live_interval_dynamics_kernel_internal(
          assembly, uncertainty, state_box, kernel))
    return invalid;
  std::unique_ptr<wm_live_arbitrary_state_cell_dynamics_certificate> staged(
      new (std::nothrow) wm_live_arbitrary_state_cell_dynamics_certificate{});
  if (!staged) return invalid;
  auto& certificate = *staged;
  std::memset(&certificate, 0, sizeof(certificate));
  certificate.struct_size = sizeof(certificate);
  certificate.abi_version = 217;
  certificate.accepted = 1;
  certificate.status = WM_LIVE_ARBITRARY_STATE_CELL_DYNAMICS_EVALUATED;
  certificate.body_count = assembly.body_count;
  certificate.active_joint_count = assembly.active_joint_count;
  certificate.source_dynamics_reproduced = 1;
  certificate.source_acceleration_images_reproduced = 1;
  certificate.cell_inside_source = 1;
  certificate.cell_complete = 1;
  certificate.arbitrary_non_nominal_cell_supported = 1;
  certificate.outward_rounding_applied = 1;
  certificate.interval_inclusion_proven = 1;
  certificate.trigonometric_bounds_valid = 1;
  certificate.trigonometric_saturation_count =
      kernel.trigonometric_saturation_count;
  certificate.proposal_only = 1;
  certificate.evidence_hash = request->evidence_hash;
  certificate.cell_id = request->cell_id;
  certificate.provenance_hash = request->provenance_hash;
  certificate.source_dynamics_identity = request->expected_source_dynamics_identity;
  certificate.source_dynamics_id = source_dynamics.interval_effort_id;
  certificate.state_intervals_identity = request->expected_state_intervals_identity;
  certificate.state_intervals_id = source.state_intervals_id;
  certificate.parameter_interval_identity = request->expected_parameter_interval_identity;
  certificate.parameter_interval_id = request->parameter_interval->interval_effort_id;
  certificate.assembly_identity = request->expected_assembly_identity;
  certificate.assembly_id = assembly.assembly_id;
  certificate.effort_identity = request->expected_effort_identity;
  certificate.effort_id = effort.effort_id;
  certificate.uncertainty_identity = request->expected_uncertainty_identity;
  certificate.uncertainty_id = uncertainty.uncertainty_id;
  certificate.witness_identity = request->expected_witness_identity;
  certificate.witness_id = witnesses.witness_id;
  certificate.model_id = assembly.model_id;
  certificate.embodiment_id = assembly.embodiment_id;
  certificate.action_space_id = assembly.action_space_id;
  bool isotonic = true;
  double widest = -1, maximum_absolute = -1;
  for (uint32_t body = 0; body < assembly.body_count; ++body) {
    const auto& nominal = effort.results[body];
    const auto& bounds = kernel.bodies[body];
    const auto& source_bounds = source_dynamics.results[body];
    auto& result = certificate.results[body];
    result.struct_size = sizeof(result);
    result.abi_version = 217;
    result.body_index = body;
    result.joint_type = nominal.joint_type;
    result.active_joint = nominal.active_joint;
    result.dimension_kind = nominal.dimension_kind;
    result.effort_unit = nominal.effort_unit;
    result.body_id = nominal.body_id;
    result.joint_id = nominal.joint_id;
    result.effort_lower = bounds.effort_lower;
    result.effort_upper = bounds.effort_upper;
    result.effort_width = bounds.effort_upper - bounds.effort_lower;
    for (uint32_t component = 0; component < 6; ++component) {
      result.transmitted_wrench_lower[component] =
          bounds.transmitted_wrench_lower[component];
      result.transmitted_wrench_upper[component] =
          bounds.transmitted_wrench_upper[component];
      isotonic = isotonic &&
          bounds.transmitted_wrench_lower[component] >=
              expanded_down(source_bounds.transmitted_wrench_lower[component]) &&
          bounds.transmitted_wrench_upper[component] <=
              expanded_up(source_bounds.transmitted_wrench_upper[component]);
    }
    isotonic = isotonic &&
        bounds.effort_lower >= expanded_down(source_bounds.effort_lower) &&
        bounds.effort_upper <= expanded_up(source_bounds.effort_upper);
    if (nominal.active_joint) {
      int ci = -1;
      for (uint32_t i = 0; i < request->cell_count; ++i)
        if (request->cells[i].body_index == body) ci = static_cast<int>(i);
      if (ci < 0) return invalid;
      const auto& cell = request->cells[ci];
      const int si = source_index(source, cell.joint_id);
      const auto& original = source.results[si];
      result.velocity_unit = cell.velocity_unit;
      result.position_lower = cell.position_lower;
      result.position_upper = cell.position_upper;
      result.velocity_lower = cell.velocity_lower;
      result.velocity_upper = cell.velocity_upper;
      result.acceleration_lower = accelerations[body].lower;
      result.acceleration_upper = accelerations[body].upper;
      result.nominal_position_contained =
          cell.position_lower <= original.position_nominal &&
          original.position_nominal <= cell.position_upper;
      result.nominal_velocity_contained =
          cell.velocity_lower <= original.velocity_nominal &&
          original.velocity_nominal <= cell.velocity_upper;
      result.nominal_state_contained = result.nominal_position_contained &&
                                       result.nominal_velocity_contained;
      if (result.dimension_kind == WM_LIVE_ACTION_DIMENSION_TORQUE)
        ++certificate.torque_count;
      else
        ++certificate.force_count;
      const double absolute = std::max(std::fabs(result.effort_lower),
                                       std::fabs(result.effort_upper));
      if (result.effort_width > widest ||
          (result.effort_width == widest &&
           (!certificate.widest_joint_id || result.joint_id < certificate.widest_joint_id))) {
        widest = result.effort_width;
        certificate.maximum_effort_width = widest;
        certificate.widest_body_id = result.body_id;
        certificate.widest_joint_id = result.joint_id;
      }
      if (absolute > maximum_absolute ||
          (absolute == maximum_absolute &&
           (!certificate.maximum_absolute_joint_id ||
            result.joint_id < certificate.maximum_absolute_joint_id))) {
        maximum_absolute = absolute;
        certificate.maximum_absolute_effort_bound = absolute;
        certificate.maximum_absolute_body_id = result.body_id;
        certificate.maximum_absolute_joint_id = result.joint_id;
      }
    }
  }
  if (certificate.torque_count + certificate.force_count !=
          certificate.active_joint_count || !isotonic)
    return invalid;
  certificate.lineage_valid = 1;
  certificate.source_box_isotonic = 1;
  certificate.evaluated = 1;
  summarize(certificate, *output_summary);
  std::memcpy(output, &certificate, sizeof(certificate));
  return 0;
}
