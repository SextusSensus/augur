#include "worldmodel_live_adaptive_leaf_evaluation_internal.h"

#include <algorithm>
#include <cmath>
#include <cstring>
#include <limits>

namespace {
constexpr double infinity = std::numeric_limits<double>::infinity();
uint64_t content_id(const void* data, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char*>(data), size);
}
int registry_index(const wm_live_actuator_model_registry& registry,
                   uint64_t joint_id) {
  int found = -1;
  for (uint32_t i = 0; i < registry.model_count; ++i)
    if (registry.models[i].model.joint_id == joint_id) {
      if (found >= 0) return -2;
      found = static_cast<int>(i);
    }
  return found;
}
}

bool wm_evaluate_live_adaptive_leaf_internal(
    const wm_live_adaptive_leaf_evaluation_input_internal& input,
    wm_live_adaptive_leaf_evaluation_output_internal& output) {
  if (!input.request || !input.combined_request || !input.partition_request ||
      !input.source || !input.source_dynamics || !input.registry)
    return false;
  const auto& request = *input.request;
  const auto& combined = *input.combined_request;
  const auto& partition = *input.partition_request;
  const auto& source = *input.source;
  const auto& source_dynamics = *input.source_dynamics;
  const auto& registry = *input.registry;
  if (!source.active_joint_count ||
      source.active_joint_count > WM_MAX_DYNAMICS_BODIES)
    return false;

  wm_live_arbitrary_state_cell_dynamics_request cell_request{};
  cell_request.struct_size = sizeof(cell_request);
  cell_request.abi_version = 217;
  cell_request.proposal_only = 1;
  cell_request.revision = request.revision;
  cell_request.cell_count = source.active_joint_count;
  cell_request.evidence_hash = request.evidence_hash;
  cell_request.provenance_hash = request.provenance_hash;
  cell_request.expected_source_dynamics_identity =
      combined.expected_combined_dynamics_identity;
  cell_request.expected_state_intervals_identity =
      combined.expected_state_intervals_identity;
  cell_request.expected_parameter_interval_identity =
      combined.expected_parameter_interval_identity;
  cell_request.expected_assembly_identity = combined.expected_assembly_identity;
  cell_request.expected_effort_identity = combined.expected_effort_identity;
  cell_request.expected_uncertainty_identity = combined.expected_uncertainty_identity;
  cell_request.expected_witness_identity = partition.expected_witness_identity;
  cell_request.source_dynamics = combined.combined_dynamics;
  cell_request.state_intervals = combined.state_intervals;
  cell_request.parameter_interval = combined.parameter_interval;
  cell_request.assembly = combined.assembly;
  cell_request.effort = combined.effort;
  cell_request.uncertainty = combined.uncertainty;
  cell_request.witnesses = partition.witnesses;
  for (uint32_t joint = 0; joint < source.active_joint_count; ++joint) {
    const auto& state = source.results[joint];
    auto& cell = cell_request.cells[joint];
    cell.struct_size = sizeof(cell);
    cell.abi_version = 217;
    cell.cell_index = joint;
    cell.body_index = state.body_index;
    cell.joint_type = state.joint_type;
    cell.coordinate_unit = state.coordinate_unit;
    cell.velocity_unit = state.velocity_unit;
    cell.body_id = state.body_id;
    cell.joint_id = state.joint_id;
    cell.entity_id = state.entity_id;
    cell.target_channel_id = state.target_channel_id;
    cell.position_lower = input.position_lower[joint];
    cell.position_upper = input.position_upper[joint];
    cell.velocity_lower = input.velocity_lower[joint];
    cell.velocity_upper = input.velocity_upper[joint];
  }
  cell_request.cell_id = content_id(cell_request.cells,
                                    sizeof(cell_request.cells));
  wm_live_arbitrary_state_cell_dynamics_certificate dynamics{};
  wm_live_arbitrary_state_cell_dynamics_summary dynamics_summary{};
  if (wm_evaluate_live_arbitrary_state_cell_interval_dynamics(
          &cell_request, &dynamics, &dynamics_summary) != 0)
    return false;

  std::memset(&output, 0, sizeof(output));
  auto& leaf = output.leaf;
  leaf.struct_size = sizeof(leaf);
  leaf.abi_version = 218;
  leaf.leaf_index = input.leaf_index;
  leaf.split_depth = input.split_depth;
  leaf.active_joint_count = source.active_joint_count;
  leaf.robust_actuator_feasible = 1;
  leaf.leaf_id = input.leaf_id;
  leaf.parent_leaf_id = input.parent_leaf_id;
  leaf.maximum_constraint_ratio = -1;
  for (uint32_t i = 0; i < source.active_joint_count; ++i) {
    leaf.position_lower[i] = input.position_lower[i];
    leaf.position_upper[i] = input.position_upper[i];
    leaf.velocity_lower[i] = input.velocity_lower[i];
    leaf.velocity_upper[i] = input.velocity_upper[i];
  }
  for (uint32_t joint = 0; joint < source.active_joint_count; ++joint) {
    const auto& state = source.results[joint];
    const uint32_t body = state.body_index;
    const auto& demand = dynamics.results[body];
    const auto& nominal_demand = source_dynamics.results[body];
    const int model_position = registry_index(registry, state.joint_id);
    if (model_position < 0) return false;
    const auto& model = registry.models[model_position].model;
    double prior_exposure = 0, elapsed = 0;
    int exposure_position = -1;
    for (uint32_t i = 0; i < registry.prior_exposure_count; ++i)
      if (registry.prior_exposures[i].actuator_id == model.actuator_id) {
        if (exposure_position >= 0) return false;
        exposure_position = static_cast<int>(i);
      }
    if (exposure_position >= 0) {
      const auto& prior = registry.prior_exposures[exposure_position];
      if (combined.timestamp_s < prior.last_timestamp_s ||
          combined.timestamp_s - prior.last_timestamp_s > model.max_sample_gap_s)
        return false;
      prior_exposure = prior.peak_exposure_s;
      elapsed = std::nextafter(combined.timestamp_s - prior.last_timestamp_s,
                               infinity);
    }
    wm_live_interval_actuator_kernel_input_internal kernel{};
    kernel.model = &model;
    kernel.result_index = joint;
    kernel.body_index = body;
    kernel.joint_type = state.joint_type;
    kernel.dimension_kind = demand.dimension_kind;
    kernel.effort_unit = demand.effort_unit;
    kernel.velocity_unit = state.velocity_unit;
    kernel.body_id = state.body_id;
    kernel.joint_id = state.joint_id;
    kernel.nominal_effort = nominal_demand.nominal_effort;
    kernel.effort_lower = demand.effort_lower;
    kernel.effort_upper = demand.effort_upper;
    kernel.nominal_velocity = state.velocity_nominal;
    kernel.velocity_lower = input.velocity_lower[joint];
    kernel.velocity_upper = input.velocity_upper[joint];
    kernel.prior_peak_exposure_s = prior_exposure;
    kernel.elapsed_s = elapsed;
    auto& joint_output = output.joints[joint];
    if (!wm_evaluate_live_interval_actuator_kernel_internal(kernel, joint_output))
      return false;
    leaf.acceleration_lower[joint] = demand.acceleration_lower;
    leaf.acceleration_upper[joint] = demand.acceleration_upper;
    leaf.effort_lower[joint] = demand.effort_lower;
    leaf.effort_upper[joint] = demand.effort_upper;
    leaf.robust_actuator_feasible = leaf.robust_actuator_feasible &&
                                    joint_output.result.robust_feasible;
    if (joint_output.maximum_constraint_ratio > leaf.maximum_constraint_ratio ||
        (joint_output.maximum_constraint_ratio == leaf.maximum_constraint_ratio &&
         (!leaf.limiting_actuator_id ||
          model.actuator_id < leaf.limiting_actuator_id ||
          (model.actuator_id == leaf.limiting_actuator_id &&
           state.joint_id < leaf.limiting_joint_id)))) {
      leaf.maximum_constraint_ratio = joint_output.maximum_constraint_ratio;
      leaf.limiting_constraint = joint_output.limiting_constraint;
      leaf.limiting_actuator_id = model.actuator_id;
      leaf.limiting_joint_id = state.joint_id;
    }
  }
  return true;
}
