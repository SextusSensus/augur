#include "worldmodel_live_limiting_witness_guided_partition.h"

#include "worldmodel_live_adaptive_leaf_evaluation_internal.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>
#include <memory>
#include <new>

namespace {
constexpr uint32_t invalid = 1, alias = 7;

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
uint64_t leaf_id(const Leaf& leaf) {
  LeafIdentity identity{};
  std::memcpy(identity.q_lower, leaf.q_lower, sizeof(identity.q_lower));
  std::memcpy(identity.q_upper, leaf.q_upper, sizeof(identity.q_upper));
  std::memcpy(identity.v_lower, leaf.v_lower, sizeof(identity.v_lower));
  std::memcpy(identity.v_upper, leaf.v_upper, sizeof(identity.v_upper));
  return content_id(&identity, sizeof(identity));
}
bool overlaps(const void* a, size_t an, const void* b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  if (!an || !bn) return false;
  return x < y ? y - x < an : x - y < bn;
}
bool finite_value(double value) { return std::isfinite(value) != 0; }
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
void summarize(const wm_live_limiting_witness_guided_partition_certificate& c,
               wm_live_limiting_witness_guided_partition_summary& s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 220;
  s.status = c.status;
  s.accepted = c.accepted;
  s.evaluated = c.evaluated;
  s.requested_leaf_budget = c.requested_leaf_budget;
  s.achieved_leaf_count = c.achieved_leaf_count;
  s.split_count = c.split_count;
  s.maximum_split_depth = c.maximum_split_depth;
  s.active_joint_count = c.active_joint_count;
  s.robust_actuator_feasible = c.robust_actuator_feasible;
  s.equal_budget_comparison = c.equal_budget_comparison;
  s.cover_complete = c.cover_complete;
  s.execution_authorized = c.execution_authorized;
  s.limiting_constraint = c.limiting_constraint;
  s.evaluation_id = c.evaluation_id;
  s.baseline_partition_id = c.baseline_partition_id;
  s.witness_id = c.witness_id;
  s.state_intervals_id = c.state_intervals_id;
  s.registry_id = c.registry_id;
  s.limiting_leaf_id = c.limiting_leaf_id;
  s.limiting_actuator_id = c.limiting_actuator_id;
  s.limiting_joint_id = c.limiting_joint_id;
  s.geometry_maximum_constraint_ratio = c.geometry_maximum_constraint_ratio;
  s.maximum_constraint_ratio = c.maximum_constraint_ratio;
  s.signed_equal_budget_improvement = c.signed_equal_budget_improvement;
}
}

extern "C" uint32_t wm_evaluate_live_limiting_witness_guided_partition(
    const wm_live_limiting_witness_guided_partition_request* request,
    wm_live_limiting_witness_guided_partition_certificate* output,
    wm_live_limiting_witness_guided_partition_summary* output_summary) {
  if (!request || !output || !output_summary || !request->geometry_request ||
      !request->geometry_certificate || !request->convergence_request ||
      !request->convergence_certificate)
    return invalid;
  if (request->struct_size != sizeof(*request) || request->abi_version != 220 ||
      request->proposal_only != 1 || !request->revision || request->reserved0 ||
      request->reserved1 || request->reserved2 || !request->evidence_hash ||
      !request->evaluation_id || !request->provenance_hash ||
      !request->requested_leaf_budget ||
      request->requested_leaf_budget >
          WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES ||
      !request->expected_geometry_partition_identity ||
      !request->expected_convergence_audit_identity ||
      request->expected_geometry_partition_identity !=
          content_id(request->geometry_certificate,
                     sizeof(*request->geometry_certificate)) ||
      request->expected_convergence_audit_identity !=
          content_id(request->convergence_certificate,
                     sizeof(*request->convergence_certificate)))
    return invalid;
  const size_t sequence_requests_size =
      sizeof(*request->convergence_request->step_requests) *
      request->convergence_request->step_count;
  const size_t sequence_certificates_size =
      sizeof(*request->convergence_request->step_certificates) *
      request->convergence_request->step_count;
  const void* inputs[] = {
      request, request->geometry_request, request->geometry_certificate,
      request->convergence_request, request->convergence_certificate,
      request->convergence_request->step_requests,
      request->convergence_request->step_certificates};
  const size_t sizes[] = {
      sizeof(*request), sizeof(*request->geometry_request),
      sizeof(*request->geometry_certificate),
      sizeof(*request->convergence_request),
      sizeof(*request->convergence_certificate), sequence_requests_size,
      sequence_certificates_size};
  if (overlaps(output, sizeof(*output), output_summary,
               sizeof(*output_summary)))
    return alias;
  for (uint32_t i = 0; i < 7; ++i)
    if (overlaps(output, sizeof(*output), inputs[i], sizes[i]) ||
        overlaps(output_summary, sizeof(*output_summary), inputs[i], sizes[i]))
      return alias;

  wm_live_adaptive_state_partition_actuator_certificate geometry_replay{};
  wm_live_adaptive_state_partition_actuator_summary geometry_summary{};
  if (wm_evaluate_live_adaptive_state_partition_actuator_feasibility(
          request->geometry_request, &geometry_replay, &geometry_summary) != 0 ||
      std::memcmp(&geometry_replay, request->geometry_certificate,
                  sizeof(geometry_replay)) != 0 ||
      geometry_replay.requested_leaf_budget != request->requested_leaf_budget)
    return invalid;
  wm_live_partition_refinement_convergence_certificate convergence_replay{};
  wm_live_partition_refinement_convergence_summary convergence_summary{};
  if (wm_audit_live_partition_refinement_convergence(
          request->convergence_request, &convergence_replay,
          &convergence_summary) != 0 ||
      std::memcmp(&convergence_replay, request->convergence_certificate,
                  sizeof(convergence_replay)) != 0)
    return invalid;
  bool geometry_in_trajectory = false;
  for (uint32_t i = 0; i < convergence_replay.step_count; ++i)
    geometry_in_trajectory = geometry_in_trajectory ||
        convergence_replay.steps[i].certificate_id ==
            request->expected_geometry_partition_identity;
  if (!geometry_in_trajectory ||
      convergence_replay.baseline_partition_identity !=
          geometry_replay.baseline_partition_identity ||
      convergence_replay.state_intervals_id != geometry_replay.state_intervals_id ||
      convergence_replay.registry_id != geometry_replay.registry_id)
    return invalid;

  const auto& geometry_request = *request->geometry_request;
  if (!geometry_request.baseline_partition_request ||
      !geometry_request.baseline_partition_certificate)
    return invalid;
  const auto& partition_request = *geometry_request.baseline_partition_request;
  if (!partition_request.baseline_request ||
      !partition_request.baseline_certificate || !partition_request.witnesses)
    return invalid;
  const auto& combined = *partition_request.baseline_request;
  if (!combined.state_intervals || !combined.combined_dynamics ||
      !combined.registry || !combined.parameter_interval)
    return invalid;
  const auto& source = *combined.state_intervals;
  const auto& source_dynamics = *combined.combined_dynamics;
  const auto& registry = *combined.registry;
  if (!source.active_joint_count ||
      source.active_joint_count > WM_MAX_DYNAMICS_BODIES)
    return invalid;
  for (uint32_t i = 0; i < source.active_joint_count; ++i)
    if (!finite_value(partition_request.position_scales[i]) ||
        !finite_value(partition_request.velocity_scales[i]) ||
        partition_request.position_scales[i] <= 0 ||
        partition_request.velocity_scales[i] <= 0)
      return invalid;

  Leaf leaves[WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES]{};
  for (uint32_t i = 0; i < source.active_joint_count; ++i) {
    leaves[0].q_lower[i] = source.results[i].position_lower;
    leaves[0].q_upper[i] = source.results[i].position_upper;
    leaves[0].v_lower[i] = source.results[i].velocity_lower;
    leaves[0].v_upper[i] = source.results[i].velocity_upper;
  }
  auto evaluations = std::make_unique<
      wm_live_adaptive_leaf_evaluation_output_internal[]>(
          WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES);
  if (!evaluations) return invalid;
  auto evaluate_all = [&](uint32_t leaf_count, double& maximum) {
    maximum = -1.0;
    for (uint32_t leaf = 0; leaf < leaf_count; ++leaf) {
      wm_live_adaptive_leaf_evaluation_input_internal input{};
      input.request = &geometry_request;
      input.combined_request = &combined;
      input.partition_request = &partition_request;
      input.source = &source;
      input.source_dynamics = &source_dynamics;
      input.registry = &registry;
      input.leaf_index = leaf;
      input.split_depth = leaves[leaf].depth;
      input.leaf_id = leaf_id(leaves[leaf]);
      input.parent_leaf_id = leaves[leaf].parent_id;
      std::memcpy(input.position_lower, leaves[leaf].q_lower,
                  sizeof(input.position_lower));
      std::memcpy(input.position_upper, leaves[leaf].q_upper,
                  sizeof(input.position_upper));
      std::memcpy(input.velocity_lower, leaves[leaf].v_lower,
                  sizeof(input.velocity_lower));
      std::memcpy(input.velocity_upper, leaves[leaf].v_upper,
                  sizeof(input.velocity_upper));
      if (!wm_evaluate_live_adaptive_leaf_internal(input, evaluations[leaf]))
        return false;
      maximum = std::max(maximum,
                         evaluations[leaf].leaf.maximum_constraint_ratio);
    }
    return true;
  };

  auto staged = std::unique_ptr<wm_live_limiting_witness_guided_partition_certificate>(
      new (std::nothrow) wm_live_limiting_witness_guided_partition_certificate{});
  if (!staged) return invalid;
  uint32_t leaf_count = 1;
  bool unsplittable = false, zero_contribution = false;
  double global_maximum = -1;
  if (!evaluate_all(leaf_count, global_maximum)) return invalid;
  while (leaf_count < request->requested_leaf_budget) {
    int selected_leaf = -1;
    for (uint32_t leaf = 0; leaf < leaf_count; ++leaf) {
      const auto& candidate = evaluations[leaf].leaf;
      if (selected_leaf < 0) {
        selected_leaf = static_cast<int>(leaf);
        continue;
      }
      const auto& incumbent = evaluations[selected_leaf].leaf;
      if (candidate.maximum_constraint_ratio >
              incumbent.maximum_constraint_ratio ||
          (candidate.maximum_constraint_ratio ==
               incumbent.maximum_constraint_ratio &&
           (candidate.limiting_actuator_id < incumbent.limiting_actuator_id ||
            (candidate.limiting_actuator_id == incumbent.limiting_actuator_id &&
             (candidate.limiting_joint_id < incumbent.limiting_joint_id ||
              (candidate.limiting_joint_id == incumbent.limiting_joint_id &&
               candidate.leaf_id < incumbent.leaf_id))))))
        selected_leaf = static_cast<int>(leaf);
    }
    int selected_joint = -1, selected_dimension = -1;
    uint64_t selected_joint_id = 0;
    double selected_score = -1, selected_midpoint = 0;
    for (uint32_t joint = 0; joint < source.active_joint_count; ++joint) {
      const double lowers[] = {leaves[selected_leaf].q_lower[joint],
                               leaves[selected_leaf].v_lower[joint]};
      const double uppers[] = {leaves[selected_leaf].q_upper[joint],
                               leaves[selected_leaf].v_upper[joint]};
      const double source_widths[] = {
          source.results[joint].position_upper -
              source.results[joint].position_lower,
          source.results[joint].velocity_upper -
              source.results[joint].velocity_lower};
      const double scales[] = {partition_request.position_scales[joint],
                               partition_request.velocity_scales[joint]};
      for (uint32_t dimension = 0; dimension < 2; ++dimension) {
        const double midpoint = lowers[dimension] +
            (uppers[dimension] - lowers[dimension]) * .5;
        if (!(midpoint > lowers[dimension] && midpoint < uppers[dimension]) ||
            !(source_widths[dimension] > 0))
          continue;
        const double score = (uppers[dimension] - lowers[dimension]) /
                             source_widths[dimension] * scales[dimension];
        const uint64_t joint_id = source.results[joint].joint_id;
        if (score > selected_score ||
            (score == selected_score &&
             (selected_joint_id == 0 || joint_id < selected_joint_id ||
              (joint_id == selected_joint_id &&
               static_cast<int>(dimension) < selected_dimension)))) {
          selected_score = score;
          selected_joint = static_cast<int>(joint);
          selected_dimension = static_cast<int>(dimension);
          selected_joint_id = joint_id;
          selected_midpoint = midpoint;
        }
      }
    }
    if (selected_joint < 0) {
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
    leaves[leaf_count] = right;
    auto& trace = staged->splits[leaf_count - 1];
    trace.struct_size = sizeof(trace);
    trace.abi_version = 220;
    trace.split_index = leaf_count - 1;
    trace.pre_split_leaf_count = leaf_count;
    trace.selected_leaf_index = static_cast<uint32_t>(selected_leaf);
    trace.selected_joint_index = static_cast<uint32_t>(selected_joint);
    trace.selected_dimension_kind = selected_dimension == 0
        ? WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_DIMENSION_POSITION
        : WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_DIMENSION_VELOCITY;
    trace.post_split_leaf_count = leaf_count + 1;
    trace.selected_parent_leaf_id = parent_id;
    trace.selected_limiting_actuator_id =
        evaluations[selected_leaf].leaf.limiting_actuator_id;
    trace.selected_limiting_joint_id =
        evaluations[selected_leaf].leaf.limiting_joint_id;
    trace.selected_coordinate_joint_id = selected_joint_id;
    trace.selected_leaf_maximum_constraint_ratio =
        evaluations[selected_leaf].leaf.maximum_constraint_ratio;
    trace.selected_coordinate_scaled_width = selected_score;
    trace.split_midpoint = selected_midpoint;
    trace.pre_split_global_maximum_constraint_ratio = global_maximum;
    ++leaf_count;
    trace.left_child_leaf_id = leaf_id(leaves[selected_leaf]);
    trace.right_child_leaf_id = leaf_id(leaves[leaf_count - 1]);
    if (!evaluate_all(leaf_count, global_maximum)) return invalid;
    trace.post_split_global_maximum_constraint_ratio = global_maximum;
  }

  auto& c = *staged;
  c.struct_size = sizeof(c);
  c.abi_version = 220;
  c.accepted = 1;
  c.status = WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_EVALUATED;
  c.evaluated = 1;
  c.requested_leaf_budget = request->requested_leaf_budget;
  c.achieved_leaf_count = leaf_count;
  c.stop_reason = unsplittable
      ? WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_STOP_UNSPLITTABLE
      : zero_contribution
          ? WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_STOP_ZERO_CONTRIBUTION
          : WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_STOP_BUDGET;
  c.split_count = leaf_count - 1;
  c.active_joint_count = source.active_joint_count;
  c.robust_actuator_feasible = 1;
  c.geometry_robust_actuator_feasible = geometry_replay.robust_actuator_feasible;
  c.proposal_only = 1;
  c.evidence_hash = request->evidence_hash;
  c.evaluation_id = request->evaluation_id;
  c.provenance_hash = request->provenance_hash;
  c.geometry_partition_identity = request->expected_geometry_partition_identity;
  c.convergence_audit_identity = request->expected_convergence_audit_identity;
  c.baseline_partition_id = geometry_replay.baseline_partition_id;
  c.witness_id = geometry_replay.witness_id;
  c.state_intervals_id = geometry_replay.state_intervals_id;
  c.parameter_interval_id = geometry_replay.parameter_interval_id;
  c.registry_id = geometry_replay.registry_id;
  c.model_id = geometry_replay.model_id;
  c.embodiment_id = geometry_replay.embodiment_id;
  c.action_space_id = geometry_replay.action_space_id;
  c.geometry_maximum_constraint_ratio = geometry_replay.maximum_constraint_ratio;
  c.maximum_constraint_ratio = global_maximum;
  c.signed_equal_budget_improvement =
      c.geometry_maximum_constraint_ratio - c.maximum_constraint_ratio;
  c.equal_budget_comparison = c.signed_equal_budget_improvement > 0
      ? WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_IMPROVED
      : c.signed_equal_budget_improvement < 0
          ? WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_REGRESSED
          : WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_EQUAL;
  for (uint32_t joint = 0; joint < source.active_joint_count; ++joint) {
    const auto& state = source.results[joint];
    const int model_position = registry_index(registry, state.joint_id);
    if (model_position < 0) return invalid;
    const auto& model = registry.models[model_position].model;
    auto& result = c.results[joint];
    result.struct_size = sizeof(result);
    result.abi_version = 218;
    result.result_index = joint;
    result.body_index = state.body_index;
    result.joint_type = state.joint_type;
    result.dimension_kind = source_dynamics.results[state.body_index].dimension_kind;
    result.robust_actuator_feasible = 1;
    result.actuator_id = model.actuator_id;
    result.body_id = state.body_id;
    result.joint_id = state.joint_id;
    result.maximum_constraint_ratio = -1;
  }
  c.maximum_split_depth = 0;
  for (uint32_t leaf = 0; leaf < leaf_count; ++leaf) {
    c.leaves[leaf] = evaluations[leaf].leaf;
    c.maximum_split_depth = std::max(c.maximum_split_depth,
                                     evaluations[leaf].leaf.split_depth);
    c.robust_actuator_feasible = c.robust_actuator_feasible &&
        evaluations[leaf].leaf.robust_actuator_feasible;
    if (evaluations[leaf].leaf.maximum_constraint_ratio == global_maximum &&
        (!c.limiting_leaf_id ||
         evaluations[leaf].leaf.leaf_id < c.limiting_leaf_id)) {
      c.limiting_constraint = evaluations[leaf].leaf.limiting_constraint;
      c.limiting_leaf_id = evaluations[leaf].leaf.leaf_id;
      c.limiting_actuator_id = evaluations[leaf].leaf.limiting_actuator_id;
      c.limiting_joint_id = evaluations[leaf].leaf.limiting_joint_id;
    }
    for (uint32_t joint = 0; joint < source.active_joint_count; ++joint) {
      const auto& kernel = evaluations[leaf].joints[joint];
      auto& result = c.results[joint];
      result.robust_actuator_feasible = result.robust_actuator_feasible &&
                                        kernel.result.robust_feasible;
      result.next_peak_exposure_s = std::max(
          result.next_peak_exposure_s, kernel.result.next_peak_exposure_s);
      if (kernel.maximum_constraint_ratio > result.maximum_constraint_ratio ||
          (kernel.maximum_constraint_ratio == result.maximum_constraint_ratio &&
           (!result.limiting_leaf_id ||
            evaluations[leaf].leaf.leaf_id < result.limiting_leaf_id))) {
        result.maximum_constraint_ratio = kernel.maximum_constraint_ratio;
        result.limiting_constraint = kernel.limiting_constraint;
        result.limiting_leaf_id = evaluations[leaf].leaf.leaf_id;
        result.limiting_joint_effort = kernel.result.limiting_joint_effort;
        result.limiting_joint_velocity = kernel.result.limiting_joint_velocity;
      }
    }
  }
  for (uint32_t joint = 0; joint < source.active_joint_count; ++joint) {
    auto& exposure = c.next_exposures[joint];
    exposure.struct_size = sizeof(exposure);
    exposure.abi_version = 10;
    exposure.initialized = 1;
    exposure.actuator_id = c.results[joint].actuator_id;
    exposure.last_timestamp_s = combined.timestamp_s;
    exposure.peak_exposure_s = c.results[joint].next_peak_exposure_s;
  }
  c.geometry_partition_replayed = 1;
  c.convergence_audit_replayed = 1;
  c.limiting_witness_best_first = 1;
  c.deterministic_tie_order_applied = 1;
  c.arbitrary_cell_dynamics_replayed = 1;
  c.shared_actuator_kernel_used = 1;
  c.cover_complete = 1;
  c.leaves_inside_source = 1;
  c.midpoint_partition = 1;
  c.same_leaf_actuator_evaluated = 1;
  c.outward_rounding_applied = 1;
  c.exposure_updated_once = 1;
  wm_live_limiting_witness_guided_partition_summary summary{};
  summarize(c, summary);
  std::memcpy(output, &c, sizeof(c));
  std::memcpy(output_summary, &summary, sizeof(summary));
  return 0;
}
