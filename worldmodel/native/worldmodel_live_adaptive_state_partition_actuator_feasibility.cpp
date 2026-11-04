#include "worldmodel_live_adaptive_state_partition_actuator_feasibility.h"

#include "worldmodel_live_interval_actuator_kernel_internal.h"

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

struct Leaf {
  double q_lower[WM_MAX_DYNAMICS_BODIES]{};
  double q_upper[WM_MAX_DYNAMICS_BODIES]{};
  double v_lower[WM_MAX_DYNAMICS_BODIES]{};
  double v_upper[WM_MAX_DYNAMICS_BODIES]{};
  uint64_t parent_id{};
  uint32_t depth{};
};

struct LeafIdentity {
  double q_lower[WM_MAX_DYNAMICS_BODIES];
  double q_upper[WM_MAX_DYNAMICS_BODIES];
  double v_lower[WM_MAX_DYNAMICS_BODIES];
  double v_upper[WM_MAX_DYNAMICS_BODIES];
};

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
uint64_t leaf_id(const Leaf& leaf) {
  LeafIdentity identity{};
  std::memcpy(identity.q_lower, leaf.q_lower, sizeof(identity.q_lower));
  std::memcpy(identity.q_upper, leaf.q_upper, sizeof(identity.q_upper));
  std::memcpy(identity.v_lower, leaf.v_lower, sizeof(identity.v_lower));
  std::memcpy(identity.v_upper, leaf.v_upper, sizeof(identity.v_upper));
  return content_id(&identity, sizeof(identity));
}
bool no_worse(double refined, double baseline) {
  if (std::isinf(baseline)) return true;
  for (uint32_t i = 0; i < 8; ++i)
    baseline = std::nextafter(baseline, infinity);
  return refined <= baseline;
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
void summarize(
    const wm_live_adaptive_state_partition_actuator_certificate& certificate,
    wm_live_adaptive_state_partition_actuator_summary& summary) {
  std::memset(&summary, 0, sizeof(summary));
  summary.struct_size = sizeof(summary);
  summary.abi_version = 218;
  summary.status = certificate.status;
  summary.accepted = certificate.accepted;
  summary.evaluated = certificate.evaluated;
  summary.requested_leaf_budget = certificate.requested_leaf_budget;
  summary.achieved_leaf_count = certificate.achieved_leaf_count;
  summary.split_count = certificate.split_count;
  summary.maximum_split_depth = certificate.maximum_split_depth;
  summary.active_joint_count = certificate.active_joint_count;
  summary.robust_actuator_feasible = certificate.robust_actuator_feasible;
  summary.cover_complete = certificate.cover_complete;
  summary.repeated_non_nominal_splitting_supported =
      certificate.repeated_non_nominal_splitting_supported;
  summary.partition_bound_nonworsening = certificate.partition_bound_nonworsening;
  summary.execution_authorized = certificate.execution_authorized;
  summary.limiting_constraint = certificate.limiting_constraint;
  summary.evaluation_id = certificate.evaluation_id;
  summary.baseline_partition_id = certificate.baseline_partition_id;
  summary.witness_id = certificate.witness_id;
  summary.state_intervals_id = certificate.state_intervals_id;
  summary.registry_id = certificate.registry_id;
  summary.limiting_leaf_id = certificate.limiting_leaf_id;
  summary.limiting_actuator_id = certificate.limiting_actuator_id;
  summary.limiting_joint_id = certificate.limiting_joint_id;
  summary.baseline_maximum_constraint_ratio =
      certificate.baseline_maximum_constraint_ratio;
  summary.maximum_constraint_ratio = certificate.maximum_constraint_ratio;
}
}

extern "C" uint32_t wm_evaluate_live_adaptive_state_partition_actuator_feasibility(
    const wm_live_adaptive_state_partition_actuator_request* request,
    wm_live_adaptive_state_partition_actuator_certificate* output,
    wm_live_adaptive_state_partition_actuator_summary* output_summary) {
  if (!request || !output || !output_summary ||
      !request->baseline_partition_request ||
      !request->baseline_partition_certificate)
    return invalid;
  const void* inputs[] = {request, request->baseline_partition_request,
                          request->baseline_partition_certificate};
  const size_t sizes[] = {sizeof(*request), sizeof(*request->baseline_partition_request),
                          sizeof(*request->baseline_partition_certificate)};
  if (overlaps(output, sizeof(*output), output_summary, sizeof(*output_summary)))
    return alias;
  for (uint32_t i = 0; i < 3; ++i)
    if (overlaps(output, sizeof(*output), inputs[i], sizes[i]) ||
        overlaps(output_summary, sizeof(*output_summary), inputs[i], sizes[i]))
      return alias;
  if (request->struct_size != sizeof(*request) || request->abi_version != 218 ||
      request->proposal_only != 1 || !request->revision || request->reserved0 ||
      request->reserved1 || request->reserved2 || !request->requested_leaf_budget ||
      request->requested_leaf_budget >
          WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES ||
      !request->evidence_hash || !request->evaluation_id ||
      !request->provenance_hash || !request->expected_baseline_partition_identity ||
      request->expected_baseline_partition_identity !=
          content_id(request->baseline_partition_certificate,
                     sizeof(*request->baseline_partition_certificate)))
    return invalid;

  const auto& baseline_request = *request->baseline_partition_request;
  const auto& baseline = *request->baseline_partition_certificate;
  if (!baseline_request.baseline_request || !baseline_request.baseline_certificate ||
      !baseline_request.witnesses || baseline.abi_version != 216 ||
      baseline.accepted != 1 || baseline.evaluated != 1)
    return invalid;
  wm_live_partitioned_state_actuator_certificate replay{};
  wm_live_partitioned_state_actuator_summary replay_summary{};
  if (wm_evaluate_live_partitioned_state_actuator_feasibility(
          &baseline_request, &replay, &replay_summary) != 0 ||
      std::memcmp(&replay, &baseline, sizeof(replay)) != 0)
    return invalid;

  const auto& combined_request = *baseline_request.baseline_request;
  const auto& combined_baseline = *baseline_request.baseline_certificate;
  if (!combined_request.combined_dynamics || !combined_request.state_intervals ||
      !combined_request.parameter_interval || !combined_request.assembly ||
      !combined_request.effort || !combined_request.uncertainty ||
      !combined_request.registry || combined_baseline.abi_version != 215 ||
      combined_baseline.evaluated != 1 || combined_baseline.abstained)
    return invalid;
  const auto& source = *combined_request.state_intervals;
  const auto& source_dynamics = *combined_request.combined_dynamics;
  const auto& registry = *combined_request.registry;
  if (!source.active_joint_count ||
      source.active_joint_count > WM_MAX_DYNAMICS_BODIES)
    return invalid;
  for (uint32_t i = 0; i < source.active_joint_count; ++i)
    if (!finite_value(baseline_request.position_scales[i]) ||
        !finite_value(baseline_request.velocity_scales[i]) ||
        baseline_request.position_scales[i] <= 0 ||
        baseline_request.velocity_scales[i] <= 0)
      return invalid;

  Leaf leaves[WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES]{};
  for (uint32_t i = 0; i < source.active_joint_count; ++i) {
    leaves[0].q_lower[i] = source.results[i].position_lower;
    leaves[0].q_upper[i] = source.results[i].position_upper;
    leaves[0].v_lower[i] = source.results[i].velocity_lower;
    leaves[0].v_upper[i] = source.results[i].velocity_upper;
  }
  uint32_t leaf_count = 1;
  bool unsplittable = false;
  bool zero_contribution = false;
  while (leaf_count < request->requested_leaf_budget) {
    int selected_leaf = -1, selected_joint = -1, selected_dimension = -1;
    double selected_score = -1;
    uint64_t selected_joint_id = 0;
    double selected_midpoint = 0;
    for (uint32_t leaf = 0; leaf < leaf_count; ++leaf) {
      for (uint32_t joint = 0; joint < source.active_joint_count; ++joint) {
        const double lowers[] = {leaves[leaf].q_lower[joint],
                                 leaves[leaf].v_lower[joint]};
        const double uppers[] = {leaves[leaf].q_upper[joint],
                                 leaves[leaf].v_upper[joint]};
        const double source_widths[] = {
            source.results[joint].position_upper -
                source.results[joint].position_lower,
            source.results[joint].velocity_upper -
                source.results[joint].velocity_lower};
        const double scales[] = {baseline_request.position_scales[joint],
                                 baseline_request.velocity_scales[joint]};
        for (uint32_t dimension = 0; dimension < 2; ++dimension) {
          const double midpoint = lowers[dimension] +
              (uppers[dimension] - lowers[dimension]) * .5;
          if (!(midpoint > lowers[dimension] && midpoint < uppers[dimension]) ||
              source_widths[dimension] <= 0)
            continue;
          const double score = ((uppers[dimension] - lowers[dimension]) /
                                source_widths[dimension]) * scales[dimension];
          const uint64_t joint_id = source.results[joint].joint_id;
          const bool better = score > selected_score ||
              (score == selected_score &&
               (selected_joint_id == 0 || joint_id < selected_joint_id ||
                (joint_id == selected_joint_id &&
                 (static_cast<int>(dimension) < selected_dimension ||
                  (static_cast<int>(dimension) == selected_dimension &&
                   static_cast<int>(leaf) < selected_leaf)))));
          if (better) {
            selected_score = score;
            selected_leaf = static_cast<int>(leaf);
            selected_joint = static_cast<int>(joint);
            selected_dimension = static_cast<int>(dimension);
            selected_joint_id = joint_id;
            selected_midpoint = midpoint;
          }
        }
      }
    }
    if (selected_leaf < 0) {
      unsplittable = true;
      break;
    }
    if (!(selected_score > 0)) {
      zero_contribution = true;
      break;
    }
    const Leaf parent = leaves[selected_leaf];
    const uint64_t parent_id = leaf_id(parent);
    Leaf right = parent;
    leaves[selected_leaf].parent_id = parent_id;
    right.parent_id = parent_id;
    leaves[selected_leaf].depth = right.depth = parent.depth + 1;
    if (selected_dimension == 0) {
      leaves[selected_leaf].q_upper[selected_joint] = selected_midpoint;
      right.q_lower[selected_joint] = selected_midpoint;
    } else {
      leaves[selected_leaf].v_upper[selected_joint] = selected_midpoint;
      right.v_lower[selected_joint] = selected_midpoint;
    }
    leaves[leaf_count++] = right;
  }

  std::unique_ptr<wm_live_adaptive_state_partition_actuator_certificate> staged(
      new (std::nothrow) wm_live_adaptive_state_partition_actuator_certificate{});
  if (!staged) return invalid;
  auto& certificate = *staged;
  std::memset(&certificate, 0, sizeof(certificate));
  certificate.struct_size = sizeof(certificate);
  certificate.abi_version = 218;
  certificate.accepted = 1;
  certificate.status = WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_EVALUATED;
  certificate.requested_leaf_budget = request->requested_leaf_budget;
  certificate.achieved_leaf_count = leaf_count;
  certificate.stop_reason = unsplittable
      ? WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_STOP_UNSPLITTABLE
      : zero_contribution
          ? WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_STOP_ZERO_CONTRIBUTION
          : WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_STOP_BUDGET;
  certificate.split_count = leaf_count - 1;
  certificate.active_joint_count = source.active_joint_count;
  certificate.baseline_robust_actuator_feasible =
      combined_baseline.robust_actuator_feasible;
  certificate.baseline_maximum_constraint_ratio =
      combined_baseline.maximum_constraint_ratio;
  certificate.proposal_only = 1;
  certificate.evidence_hash = request->evidence_hash;
  certificate.evaluation_id = request->evaluation_id;
  certificate.provenance_hash = request->provenance_hash;
  certificate.baseline_partition_identity =
      request->expected_baseline_partition_identity;
  certificate.baseline_partition_id = baseline.evaluation_id;
  certificate.witness_id = baseline.witness_id;
  certificate.state_intervals_id = source.state_intervals_id;
  certificate.parameter_interval_id =
      combined_request.parameter_interval->interval_effort_id;
  certificate.registry_id = registry.registry_id;
  certificate.model_id = source.model_id;
  certificate.embodiment_id = source.embodiment_id;
  certificate.action_space_id = source.action_space_id;
  certificate.maximum_constraint_ratio = -1;
  certificate.robust_actuator_feasible = 1;
  for (uint32_t joint = 0; joint < source.active_joint_count; ++joint) {
    auto& result = certificate.results[joint];
    const auto& state = source.results[joint];
    const auto& effort = source_dynamics.results[state.body_index];
    const int model_position = registry_index(registry, state.joint_id);
    if (model_position < 0) return invalid;
    const auto& model = registry.models[model_position].model;
    result.struct_size = sizeof(result);
    result.abi_version = 218;
    result.result_index = joint;
    result.body_index = state.body_index;
    result.joint_type = state.joint_type;
    result.dimension_kind = effort.dimension_kind;
    result.robust_actuator_feasible = 1;
    result.actuator_id = model.actuator_id;
    result.body_id = state.body_id;
    result.joint_id = state.joint_id;
    result.maximum_constraint_ratio = -1;
  }

  for (uint32_t leaf = 0; leaf < leaf_count; ++leaf) {
    const uint64_t current_leaf_id = leaf_id(leaves[leaf]);
    wm_live_arbitrary_state_cell_dynamics_request cell_request{};
    cell_request.struct_size = sizeof(cell_request);
    cell_request.abi_version = 217;
    cell_request.proposal_only = 1;
    cell_request.revision = request->revision;
    cell_request.cell_count = source.active_joint_count;
    cell_request.evidence_hash = request->evidence_hash;
    cell_request.provenance_hash = request->provenance_hash;
    cell_request.expected_source_dynamics_identity =
        combined_request.expected_combined_dynamics_identity;
    cell_request.expected_state_intervals_identity =
        combined_request.expected_state_intervals_identity;
    cell_request.expected_parameter_interval_identity =
        combined_request.expected_parameter_interval_identity;
    cell_request.expected_assembly_identity = combined_request.expected_assembly_identity;
    cell_request.expected_effort_identity = combined_request.expected_effort_identity;
    cell_request.expected_uncertainty_identity =
        combined_request.expected_uncertainty_identity;
    cell_request.expected_witness_identity = baseline_request.expected_witness_identity;
    cell_request.source_dynamics = combined_request.combined_dynamics;
    cell_request.state_intervals = combined_request.state_intervals;
    cell_request.parameter_interval = combined_request.parameter_interval;
    cell_request.assembly = combined_request.assembly;
    cell_request.effort = combined_request.effort;
    cell_request.uncertainty = combined_request.uncertainty;
    cell_request.witnesses = baseline_request.witnesses;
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
      cell.position_lower = leaves[leaf].q_lower[joint];
      cell.position_upper = leaves[leaf].q_upper[joint];
      cell.velocity_lower = leaves[leaf].v_lower[joint];
      cell.velocity_upper = leaves[leaf].v_upper[joint];
    }
    cell_request.cell_id = content_id(cell_request.cells,
                                      sizeof(cell_request.cells));
    wm_live_arbitrary_state_cell_dynamics_certificate dynamics{};
    wm_live_arbitrary_state_cell_dynamics_summary dynamics_summary{};
    if (wm_evaluate_live_arbitrary_state_cell_interval_dynamics(
            &cell_request, &dynamics, &dynamics_summary) != 0)
      return invalid;
    auto& leaf_result = certificate.leaves[leaf];
    leaf_result.struct_size = sizeof(leaf_result);
    leaf_result.abi_version = 218;
    leaf_result.leaf_index = leaf;
    leaf_result.split_depth = leaves[leaf].depth;
    leaf_result.active_joint_count = source.active_joint_count;
    leaf_result.robust_actuator_feasible = 1;
    leaf_result.leaf_id = current_leaf_id;
    leaf_result.parent_leaf_id = leaves[leaf].parent_id;
    leaf_result.maximum_constraint_ratio = -1;
    certificate.maximum_split_depth =
        std::max(certificate.maximum_split_depth, leaves[leaf].depth);
    for (uint32_t joint = 0; joint < source.active_joint_count; ++joint) {
      const auto& state = source.results[joint];
      const uint32_t body = state.body_index;
      const auto& demand = dynamics.results[body];
      const auto& nominal_demand = source_dynamics.results[body];
      const int model_position = registry_index(registry, state.joint_id);
      if (model_position < 0) return invalid;
      const auto& model = registry.models[model_position].model;
      double prior_exposure = 0, elapsed = 0;
      int exposure_position = -1;
      for (uint32_t i = 0; i < registry.prior_exposure_count; ++i)
        if (registry.prior_exposures[i].actuator_id == model.actuator_id) {
          if (exposure_position >= 0) return invalid;
          exposure_position = static_cast<int>(i);
        }
      if (exposure_position >= 0) {
        const auto& prior = registry.prior_exposures[exposure_position];
        if (combined_request.timestamp_s < prior.last_timestamp_s ||
            combined_request.timestamp_s - prior.last_timestamp_s >
                model.max_sample_gap_s)
          return invalid;
        prior_exposure = prior.peak_exposure_s;
        elapsed = std::nextafter(combined_request.timestamp_s - prior.last_timestamp_s,
                                 infinity);
      }
      wm_live_interval_actuator_kernel_input_internal kernel_input{};
      kernel_input.model = &model;
      kernel_input.result_index = joint;
      kernel_input.body_index = body;
      kernel_input.joint_type = state.joint_type;
      kernel_input.dimension_kind = demand.dimension_kind;
      kernel_input.effort_unit = demand.effort_unit;
      kernel_input.velocity_unit = state.velocity_unit;
      kernel_input.body_id = state.body_id;
      kernel_input.joint_id = state.joint_id;
      kernel_input.nominal_effort = nominal_demand.nominal_effort;
      kernel_input.effort_lower = demand.effort_lower;
      kernel_input.effort_upper = demand.effort_upper;
      kernel_input.nominal_velocity = state.velocity_nominal;
      kernel_input.velocity_lower = leaves[leaf].v_lower[joint];
      kernel_input.velocity_upper = leaves[leaf].v_upper[joint];
      kernel_input.prior_peak_exposure_s = prior_exposure;
      kernel_input.elapsed_s = elapsed;
      wm_live_interval_actuator_kernel_output_internal kernel_output{};
      if (!wm_evaluate_live_interval_actuator_kernel_internal(kernel_input,
                                                              kernel_output))
        return invalid;
      for (uint32_t i = 0; i < source.active_joint_count; ++i) {
        leaf_result.position_lower[i] = leaves[leaf].q_lower[i];
        leaf_result.position_upper[i] = leaves[leaf].q_upper[i];
        leaf_result.velocity_lower[i] = leaves[leaf].v_lower[i];
        leaf_result.velocity_upper[i] = leaves[leaf].v_upper[i];
      }
      leaf_result.acceleration_lower[joint] = demand.acceleration_lower;
      leaf_result.acceleration_upper[joint] = demand.acceleration_upper;
      leaf_result.effort_lower[joint] = demand.effort_lower;
      leaf_result.effort_upper[joint] = demand.effort_upper;
      leaf_result.robust_actuator_feasible =
          leaf_result.robust_actuator_feasible &&
          kernel_output.result.robust_feasible;
      if (kernel_output.maximum_constraint_ratio >
              leaf_result.maximum_constraint_ratio ||
          (kernel_output.maximum_constraint_ratio ==
               leaf_result.maximum_constraint_ratio &&
           (!leaf_result.limiting_actuator_id ||
            model.actuator_id < leaf_result.limiting_actuator_id))) {
        leaf_result.maximum_constraint_ratio =
            kernel_output.maximum_constraint_ratio;
        leaf_result.limiting_constraint = kernel_output.limiting_constraint;
        leaf_result.limiting_actuator_id = model.actuator_id;
        leaf_result.limiting_joint_id = state.joint_id;
      }
      auto& joint_result = certificate.results[joint];
      joint_result.robust_actuator_feasible =
          joint_result.robust_actuator_feasible &&
          kernel_output.result.robust_feasible;
      joint_result.next_peak_exposure_s =
          std::max(joint_result.next_peak_exposure_s,
                   kernel_output.result.next_peak_exposure_s);
      if (kernel_output.maximum_constraint_ratio >
              joint_result.maximum_constraint_ratio ||
          (kernel_output.maximum_constraint_ratio ==
               joint_result.maximum_constraint_ratio &&
           (!joint_result.limiting_leaf_id ||
            current_leaf_id < joint_result.limiting_leaf_id))) {
        joint_result.maximum_constraint_ratio =
            kernel_output.maximum_constraint_ratio;
        joint_result.limiting_constraint = kernel_output.limiting_constraint;
        joint_result.limiting_leaf_id = current_leaf_id;
        joint_result.limiting_joint_effort =
            kernel_output.result.limiting_joint_effort;
        joint_result.limiting_joint_velocity =
            kernel_output.result.limiting_joint_velocity;
      }
    }
    certificate.robust_actuator_feasible =
        certificate.robust_actuator_feasible &&
        leaf_result.robust_actuator_feasible;
    if (leaf_result.maximum_constraint_ratio >
            certificate.maximum_constraint_ratio ||
        (leaf_result.maximum_constraint_ratio ==
             certificate.maximum_constraint_ratio &&
         (!certificate.limiting_leaf_id ||
          current_leaf_id < certificate.limiting_leaf_id))) {
      certificate.maximum_constraint_ratio = leaf_result.maximum_constraint_ratio;
      certificate.limiting_constraint = leaf_result.limiting_constraint;
      certificate.limiting_leaf_id = current_leaf_id;
      certificate.limiting_actuator_id = leaf_result.limiting_actuator_id;
      certificate.limiting_joint_id = leaf_result.limiting_joint_id;
    }
  }
  for (uint32_t joint = 0; joint < source.active_joint_count; ++joint) {
    auto& next = certificate.next_exposures[joint];
    next.struct_size = sizeof(next);
    next.abi_version = 10;
    next.initialized = 1;
    next.actuator_id = certificate.results[joint].actuator_id;
    next.last_timestamp_s = combined_request.timestamp_s;
    next.peak_exposure_s = certificate.results[joint].next_peak_exposure_s;
  }
  if (!no_worse(certificate.maximum_constraint_ratio,
                certificate.baseline_maximum_constraint_ratio))
    return invalid;
  certificate.baseline_partition_reproduced = 1;
  certificate.arbitrary_cell_dynamics_replayed = 1;
  certificate.shared_actuator_kernel_used = 1;
  certificate.cover_complete = 1;
  certificate.leaves_inside_source = 1;
  certificate.repeated_non_nominal_splitting_supported = 1;
  certificate.midpoint_partition = 1;
  certificate.same_leaf_actuator_evaluated = 1;
  certificate.outward_rounding_applied = 1;
  certificate.exposure_updated_once = 1;
  certificate.partition_bound_nonworsening = 1;
  certificate.finite_partition_correlation_recovered = leaf_count > 1;
  certificate.evaluated = 1;
  summarize(certificate, *output_summary);
  std::memcpy(output, &certificate, sizeof(certificate));
  return 0;
}
