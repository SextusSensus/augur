#include "worldmodel_live_split_bound_reduction_lookahead.h"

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
struct LookaheadCandidate {
  uint32_t leaf_index, joint_index, dimension;
  uint64_t leaf_id, coordinate_joint_id;
  double midpoint, post_split_maximum, reduction;
  Leaf left, right;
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
void summarize(const wm_live_split_bound_reduction_lookahead_certificate& c,
               wm_live_split_bound_reduction_lookahead_summary& s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 222;
  s.status = c.status;
  s.accepted = c.accepted;
  s.evaluated = c.evaluated;
  s.requested_leaf_budget = c.requested_leaf_budget;
  s.achieved_leaf_count = c.achieved_leaf_count;
  s.split_count = c.split_count;
  s.robust_actuator_feasible = c.robust_actuator_feasible;
  s.equal_budget_geometry_comparison = c.equal_budget_geometry_comparison;
  s.equal_budget_guided_comparison = c.equal_budget_guided_comparison;
  s.equal_budget_cohort_comparison = c.equal_budget_cohort_comparison;
  s.one_step_midpoint_selection_optimal = c.one_step_midpoint_selection_optimal;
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
  s.total_enumerated_candidates = c.total_enumerated_candidates;
  s.total_valid_candidates = c.total_valid_candidates;
  s.geometry_maximum_constraint_ratio = c.geometry_maximum_constraint_ratio;
  s.guided_maximum_constraint_ratio = c.guided_maximum_constraint_ratio;
  s.cohort_maximum_constraint_ratio = c.cohort_maximum_constraint_ratio;
  s.maximum_constraint_ratio = c.maximum_constraint_ratio;
}
}

extern "C" uint32_t wm_evaluate_live_split_bound_reduction_lookahead(
    const wm_live_split_bound_reduction_lookahead_request* request,
    wm_live_split_bound_reduction_lookahead_certificate* output,
    wm_live_split_bound_reduction_lookahead_summary* output_summary) {
  if (!request || !output || !output_summary || !request->cohort_request ||
      !request->cohort_certificate)
    return invalid;
  if (request->struct_size != sizeof(*request) || request->abi_version != 222 ||
      request->proposal_only != 1 || !request->revision || request->reserved0 ||
      request->reserved1 || request->reserved2 || !request->evidence_hash ||
      !request->evaluation_id || !request->provenance_hash ||
      !request->requested_leaf_budget ||
      request->requested_leaf_budget >
          WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES ||
      !request->expected_cohort_partition_identity ||
      request->expected_cohort_partition_identity !=
          content_id(request->cohort_certificate,
                     sizeof(*request->cohort_certificate)))
    return invalid;
  const auto& cohort_request = *request->cohort_request;
  if (!cohort_request.guided_request || !cohort_request.guided_certificate ||
      cohort_request.requested_leaf_budget != request->requested_leaf_budget)
    return invalid;
  const auto& guided_request = *cohort_request.guided_request;
  if (!guided_request.geometry_request || !guided_request.geometry_certificate ||
      !guided_request.convergence_request ||
      !guided_request.convergence_certificate ||
      guided_request.requested_leaf_budget != request->requested_leaf_budget)
    return invalid;
  const size_t sequence_requests_size =
      sizeof(*guided_request.convergence_request->step_requests) *
      guided_request.convergence_request->step_count;
  const size_t sequence_certificates_size =
      sizeof(*guided_request.convergence_request->step_certificates) *
      guided_request.convergence_request->step_count;
  const void* inputs[] = {
      request, request->cohort_request, request->cohort_certificate,
      cohort_request.guided_request, cohort_request.guided_certificate,
      guided_request.geometry_request, guided_request.geometry_certificate,
      guided_request.convergence_request, guided_request.convergence_certificate,
      guided_request.convergence_request->step_requests,
      guided_request.convergence_request->step_certificates};
  const size_t sizes[] = {
      sizeof(*request), sizeof(*request->cohort_request),
      sizeof(*request->cohort_certificate),
      sizeof(*cohort_request.guided_request),
      sizeof(*cohort_request.guided_certificate),
      sizeof(*guided_request.geometry_request),
      sizeof(*guided_request.geometry_certificate),
      sizeof(*guided_request.convergence_request),
      sizeof(*guided_request.convergence_certificate), sequence_requests_size,
      sequence_certificates_size};
  if (overlaps(output, sizeof(*output), output_summary,
               sizeof(*output_summary)))
    return alias;
  for (uint32_t i = 0; i < 11; ++i)
    if (overlaps(output, sizeof(*output), inputs[i], sizes[i]) ||
        overlaps(output_summary, sizeof(*output_summary), inputs[i], sizes[i]))
      return alias;

  wm_live_colimiting_cohort_partition_certificate cohort_replay{};
  wm_live_colimiting_cohort_partition_summary cohort_summary{};
  if (wm_evaluate_live_colimiting_cohort_partition(
          &cohort_request, &cohort_replay, &cohort_summary) != 0 ||
      std::memcmp(&cohort_replay, request->cohort_certificate,
                  sizeof(cohort_replay)) != 0)
    return invalid;
  const auto& guided_replay = *cohort_request.guided_certificate;
  const auto& geometry_request = *guided_request.geometry_request;
  const auto& geometry_replay = *guided_request.geometry_certificate;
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
  auto evaluate_one = [&](const Leaf& leaf, uint32_t index,
                          wm_live_adaptive_leaf_evaluation_output_internal& result) {
    wm_live_adaptive_leaf_evaluation_input_internal input{};
    input.request = &geometry_request;
    input.combined_request = &combined;
    input.partition_request = &partition_request;
    input.source = &source;
    input.source_dynamics = &source_dynamics;
    input.registry = &registry;
    input.leaf_index = index;
    input.split_depth = leaf.depth;
    input.leaf_id = leaf_id(leaf);
    input.parent_leaf_id = leaf.parent_id;
    std::memcpy(input.position_lower, leaf.q_lower,
                sizeof(input.position_lower));
    std::memcpy(input.position_upper, leaf.q_upper,
                sizeof(input.position_upper));
    std::memcpy(input.velocity_lower, leaf.v_lower,
                sizeof(input.velocity_lower));
    std::memcpy(input.velocity_upper, leaf.v_upper,
                sizeof(input.velocity_upper));
    return wm_evaluate_live_adaptive_leaf_internal(input, result);
  };
  auto evaluate_all = [&](uint32_t leaf_count, double& maximum) {
    maximum = -1.0;
    for (uint32_t leaf = 0; leaf < leaf_count; ++leaf) {
      if (!evaluate_one(leaves[leaf], leaf, evaluations[leaf]))
        return false;
      maximum = std::max(maximum,
                         evaluations[leaf].leaf.maximum_constraint_ratio);
    }
    return true;
  };

  auto staged = std::unique_ptr<wm_live_split_bound_reduction_lookahead_certificate>(
      new (std::nothrow) wm_live_split_bound_reduction_lookahead_certificate{});
  if (!staged) return invalid;
  uint32_t leaf_count = 1;
  bool unsplittable = false, zero_reduction = false;
  double global_maximum = -1;
  if (!evaluate_all(leaf_count, global_maximum)) return invalid;
  while (leaf_count < request->requested_leaf_budget) {
    LookaheadCandidate best{};
    bool have_best = false;
    uint32_t enumerated = 0, valid = 0, invalid_count = 0, tied_best = 0;
    for (uint32_t leaf = 0; leaf < leaf_count; ++leaf) {
      for (uint32_t joint = 0; joint < source.active_joint_count; ++joint) {
        const double lowers[] = {leaves[leaf].q_lower[joint],
                                 leaves[leaf].v_lower[joint]};
        const double uppers[] = {leaves[leaf].q_upper[joint],
                                 leaves[leaf].v_upper[joint]};
        for (uint32_t dimension = 0; dimension < 2; ++dimension) {
          ++enumerated;
          const double midpoint = lowers[dimension] +
              (uppers[dimension] - lowers[dimension]) * .5;
          if (!(midpoint > lowers[dimension] && midpoint < uppers[dimension])) {
            ++invalid_count;
            continue;
          }
          ++valid;
          LookaheadCandidate candidate{};
          candidate.leaf_index = leaf;
          candidate.joint_index = joint;
          candidate.dimension = dimension;
          candidate.leaf_id = leaf_id(leaves[leaf]);
          candidate.coordinate_joint_id = source.results[joint].joint_id;
          candidate.midpoint = midpoint;
          candidate.left = leaves[leaf];
          candidate.right = leaves[leaf];
          const uint64_t parent_id = candidate.leaf_id;
          candidate.left.parent_id = candidate.right.parent_id = parent_id;
          candidate.left.depth = candidate.right.depth = leaves[leaf].depth + 1;
          if (dimension == 0) {
            candidate.left.q_upper[joint] = midpoint;
            candidate.right.q_lower[joint] = midpoint;
          } else {
            candidate.left.v_upper[joint] = midpoint;
            candidate.right.v_lower[joint] = midpoint;
          }
          wm_live_adaptive_leaf_evaluation_output_internal left{}, right{};
          if (!evaluate_one(candidate.left, leaf, left) ||
              !evaluate_one(candidate.right, leaf_count, right))
            return invalid;
          double unchanged_maximum = -1;
          for (uint32_t other = 0; other < leaf_count; ++other)
            if (other != leaf)
              unchanged_maximum = std::max(
                  unchanged_maximum,
                  evaluations[other].leaf.maximum_constraint_ratio);
          candidate.post_split_maximum = std::max(
              {unchanged_maximum, left.leaf.maximum_constraint_ratio,
               right.leaf.maximum_constraint_ratio});
          candidate.reduction = std::max(
              0.0, global_maximum - candidate.post_split_maximum);
          const bool better = !have_best ||
              candidate.post_split_maximum < best.post_split_maximum ||
              (candidate.post_split_maximum == best.post_split_maximum &&
               (candidate.reduction > best.reduction ||
                (candidate.reduction == best.reduction &&
                 (candidate.leaf_id < best.leaf_id ||
                  (candidate.leaf_id == best.leaf_id &&
                   (candidate.coordinate_joint_id < best.coordinate_joint_id ||
                    (candidate.coordinate_joint_id == best.coordinate_joint_id &&
                     candidate.dimension < best.dimension)))))));
          if (better) {
            best = candidate;
            have_best = true;
            tied_best = 1;
          } else if (candidate.post_split_maximum == best.post_split_maximum &&
                     candidate.reduction == best.reduction) {
            ++tied_best;
          }
        }
      }
    }
    if (!have_best) {
      unsplittable = true;
      break;
    }
    auto& step = staged->steps[leaf_count - 1];
    step.struct_size = sizeof(step);
    step.abi_version = 222;
    step.step_index = leaf_count - 1;
    step.pre_split_leaf_count = leaf_count;
    step.enumerated_candidate_count = enumerated;
    step.valid_candidate_count = valid;
    step.invalid_candidate_count = invalid_count;
    step.tied_best_candidate_count = tied_best;
    step.selected_leaf_index = best.leaf_index;
    step.selected_joint_index = best.joint_index;
    step.selected_dimension_kind = best.dimension == 0
        ? WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_DIMENSION_POSITION
        : WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_DIMENSION_VELOCITY;
    step.selected_parent_leaf_id = best.leaf_id;
    step.selected_coordinate_joint_id = best.coordinate_joint_id;
    step.selected_midpoint = best.midpoint;
    step.pre_split_global_maximum_constraint_ratio = global_maximum;
    step.predicted_post_split_global_maximum_constraint_ratio =
        best.post_split_maximum;
    step.predicted_bound_reduction = best.reduction;
    step.selected_from_tie = tied_best > 1;
    staged->total_enumerated_candidates += enumerated;
    staged->total_valid_candidates += valid;
    staged->total_invalid_candidates += invalid_count;
    staged->total_tied_best_candidates += tied_best;
    if (!(best.reduction > 0)) {
      zero_reduction = true;
      break;
    }
    leaves[best.leaf_index] = best.left;
    leaves[leaf_count] = best.right;
    ++leaf_count;
    step.post_split_leaf_count = leaf_count;
    step.left_child_leaf_id = leaf_id(best.left);
    step.right_child_leaf_id = leaf_id(best.right);
    if (!evaluate_all(leaf_count, global_maximum)) return invalid;
    step.realized_post_split_global_maximum_constraint_ratio = global_maximum;
    step.realized_bound_reduction = std::max(
        0.0, step.pre_split_global_maximum_constraint_ratio - global_maximum);
    step.prediction_exactly_reproduced =
        step.predicted_post_split_global_maximum_constraint_ratio == global_maximum &&
        step.predicted_bound_reduction == step.realized_bound_reduction;
    if (!step.prediction_exactly_reproduced) return invalid;
  }

  auto& c = *staged;
  c.struct_size = sizeof(c);
  c.abi_version = 222;
  c.accepted = 1;
  c.status = WM_LIVE_SPLIT_BOUND_REDUCTION_LOOKAHEAD_EVALUATED;
  c.evaluated = 1;
  c.requested_leaf_budget = request->requested_leaf_budget;
  c.achieved_leaf_count = leaf_count;
  c.stop_reason = unsplittable
      ? WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_STOP_UNSPLITTABLE
      : zero_reduction
          ? WM_LIVE_SPLIT_BOUND_REDUCTION_LOOKAHEAD_STOP_ZERO_REDUCTION
          : WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_STOP_BUDGET;
  c.split_count = leaf_count - 1;
  c.active_joint_count = source.active_joint_count;
  c.robust_actuator_feasible = 1;
  c.proposal_only = 1;
  c.evidence_hash = request->evidence_hash;
  c.evaluation_id = request->evaluation_id;
  c.provenance_hash = request->provenance_hash;
  c.cohort_partition_identity = request->expected_cohort_partition_identity;
  c.guided_partition_identity = cohort_replay.guided_partition_identity;
  c.geometry_partition_identity = cohort_replay.geometry_partition_identity;
  c.convergence_audit_identity = cohort_replay.convergence_audit_identity;
  c.baseline_partition_id = geometry_replay.baseline_partition_id;
  c.witness_id = geometry_replay.witness_id;
  c.state_intervals_id = geometry_replay.state_intervals_id;
  c.parameter_interval_id = geometry_replay.parameter_interval_id;
  c.registry_id = geometry_replay.registry_id;
  c.model_id = geometry_replay.model_id;
  c.embodiment_id = geometry_replay.embodiment_id;
  c.action_space_id = geometry_replay.action_space_id;
  c.geometry_maximum_constraint_ratio = geometry_replay.maximum_constraint_ratio;
  c.guided_maximum_constraint_ratio = guided_replay.maximum_constraint_ratio;
  c.cohort_maximum_constraint_ratio = cohort_replay.maximum_constraint_ratio;
  c.maximum_constraint_ratio = global_maximum;
  c.signed_geometry_improvement =
      c.geometry_maximum_constraint_ratio - c.maximum_constraint_ratio;
  c.signed_guided_improvement =
      c.guided_maximum_constraint_ratio - c.maximum_constraint_ratio;
  c.signed_cohort_improvement =
      c.cohort_maximum_constraint_ratio - c.maximum_constraint_ratio;
  c.equal_budget_geometry_comparison = c.signed_geometry_improvement > 0
      ? WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_IMPROVED
      : c.signed_geometry_improvement < 0
          ? WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_REGRESSED
          : WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_EQUAL;
  c.equal_budget_guided_comparison = c.signed_guided_improvement > 0
      ? WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_IMPROVED
      : c.signed_guided_improvement < 0
          ? WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_REGRESSED
          : WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_EQUAL;
  c.equal_budget_cohort_comparison = c.signed_cohort_improvement > 0
      ? WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_IMPROVED
      : c.signed_cohort_improvement < 0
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
  c.guided_partition_replayed = 1;
  c.cohort_partition_replayed = 1;
  c.every_midpoint_candidate_enumerated = 1;
  c.unchanged_leaves_in_counterfactual_maximum = 1;
  c.one_step_midpoint_selection_optimal = 1;
  c.predicted_reductions_reproduced = 1;
  c.arbitrary_cell_dynamics_replayed = 1;
  c.shared_actuator_kernel_used = 1;
  c.cover_complete = 1;
  c.leaves_inside_source = 1;
  c.midpoint_partition = 1;
  c.same_leaf_actuator_evaluated = 1;
  c.outward_rounding_applied = 1;
  c.exposure_updated_once = 1;
  wm_live_split_bound_reduction_lookahead_summary summary{};
  summarize(c, summary);
  std::memcpy(output, &c, sizeof(c));
  std::memcpy(output_summary, &summary, sizeof(summary));
  return 0;
}
