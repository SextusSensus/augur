#include "worldmodel_live_depth_two_split_lookahead.h"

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
struct Split {
  uint32_t leaf_index{}, joint_index{}, dimension{};
  uint64_t leaf_id{}, joint_id{};
  double midpoint{}, post_maximum{};
  Leaf left{}, right{};
};
struct Pair {
  Split first{}, second{};
  double intermediate{}, final_maximum{}, reduction{};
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
bool representable(double lower, double upper, double& midpoint) {
  midpoint = lower + (upper - lower) * .5;
  return std::isfinite(midpoint) && midpoint > lower && midpoint < upper;
}
void split_leaf(const Leaf& parent, uint32_t joint, uint32_t dimension,
                double midpoint, Leaf& left, Leaf& right) {
  left = right = parent;
  left.parent_id = right.parent_id = leaf_id(parent);
  left.depth = right.depth = parent.depth + 1;
  if (dimension == 0) {
    left.q_upper[joint] = midpoint;
    right.q_lower[joint] = midpoint;
  } else {
    left.v_upper[joint] = midpoint;
    right.v_lower[joint] = midpoint;
  }
}
bool identity_less(const Split& a, const Split& b) {
  if (a.leaf_id != b.leaf_id) return a.leaf_id < b.leaf_id;
  if (a.joint_id != b.joint_id) return a.joint_id < b.joint_id;
  return a.dimension < b.dimension;
}
bool better(const Pair& a, const Pair& b) {
  if (a.final_maximum != b.final_maximum)
    return a.final_maximum < b.final_maximum;
  if (a.reduction != b.reduction) return a.reduction > b.reduction;
  if (a.intermediate != b.intermediate) return a.intermediate < b.intermediate;
  if (identity_less(a.first, b.first)) return true;
  if (identity_less(b.first, a.first)) return false;
  return identity_less(a.second, b.second);
}
void summarize(const wm_live_depth_two_split_lookahead_certificate& c,
               wm_live_depth_two_split_lookahead_summary& s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 223;
  s.status = c.status;
  s.accepted = c.accepted;
  s.evaluated = c.evaluated;
  s.stop_reason = c.stop_reason;
  s.initial_leaf_count = c.initial_leaf_count;
  s.achieved_leaf_count = c.achieved_leaf_count;
  s.depth_two_search_triggered = c.depth_two_search_triggered;
  s.pair_applied = c.pair_applied;
  s.depth_two_finite_midpoint_selection_optimal =
      c.depth_two_finite_midpoint_selection_optimal;
  s.execution_authorized = c.execution_authorized;
  s.evaluation_id = c.evaluation_id;
  s.outer_candidate_count = c.outer_candidate_count;
  s.inner_candidate_count = c.inner_candidate_count;
  s.valid_ordered_pair_count = c.valid_ordered_pair_count;
  s.invalid_ordered_pair_count = c.invalid_ordered_pair_count;
  s.original_global_maximum_constraint_ratio =
      c.original_global_maximum_constraint_ratio;
  s.selected_final_global_maximum_constraint_ratio =
      c.selected_final_global_maximum_constraint_ratio;
  s.selected_net_two_step_reduction = c.selected_net_two_step_reduction;
}
}

extern "C" uint32_t wm_evaluate_live_depth_two_split_lookahead(
    const wm_live_depth_two_split_lookahead_request* request,
    wm_live_depth_two_split_lookahead_certificate* output,
    wm_live_depth_two_split_lookahead_summary* output_summary) {
  if (!request || !output || !output_summary || !request->one_step_request ||
      !request->one_step_certificate)
    return invalid;
  if (request->struct_size != sizeof(*request) || request->abi_version != 223 ||
      request->proposal_only != 1 || !request->revision || request->reserved0 ||
      request->reserved1 || request->reserved2 || request->reserved3 ||
      !request->evidence_hash || !request->evaluation_id ||
      !request->provenance_hash || !request->expected_one_step_lookahead_identity ||
      request->expected_one_step_lookahead_identity !=
          content_id(request->one_step_certificate,
                     sizeof(*request->one_step_certificate)))
    return invalid;
  const auto& prior_request = *request->one_step_request;
  if (!prior_request.cohort_request || !prior_request.cohort_certificate)
    return invalid;
  const auto& cohort_request = *prior_request.cohort_request;
  if (!cohort_request.guided_request) return invalid;
  const auto& guided_request = *cohort_request.guided_request;
  if (!guided_request.geometry_request) return invalid;
  const auto& geometry_request = *guided_request.geometry_request;
  if (!geometry_request.baseline_partition_request) return invalid;
  const auto& partition_request = *geometry_request.baseline_partition_request;
  if (!partition_request.baseline_request) return invalid;
  const auto& combined = *partition_request.baseline_request;
  if (!combined.state_intervals || !combined.combined_dynamics ||
      !combined.registry)
    return invalid;
  const auto& source = *combined.state_intervals;
  const auto& source_dynamics = *combined.combined_dynamics;
  const auto& registry = *combined.registry;

  const size_t sequence_requests_size = guided_request.convergence_request
      ? sizeof(*guided_request.convergence_request->step_requests) *
            guided_request.convergence_request->step_count
      : 0;
  const size_t sequence_certificates_size = guided_request.convergence_request
      ? sizeof(*guided_request.convergence_request->step_certificates) *
            guided_request.convergence_request->step_count
      : 0;
  const void* inputs[] = {request, request->one_step_request,
      request->one_step_certificate, prior_request.cohort_request,
      prior_request.cohort_certificate, cohort_request.guided_request,
      cohort_request.guided_certificate, guided_request.geometry_request,
      guided_request.geometry_certificate, guided_request.convergence_request,
      guided_request.convergence_certificate,
      guided_request.convergence_request
          ? guided_request.convergence_request->step_requests : nullptr,
      guided_request.convergence_request
          ? guided_request.convergence_request->step_certificates : nullptr};
  const size_t sizes[] = {sizeof(*request), sizeof(*request->one_step_request),
      sizeof(*request->one_step_certificate), sizeof(*prior_request.cohort_request),
      sizeof(*prior_request.cohort_certificate),
      sizeof(*cohort_request.guided_request),
      sizeof(*cohort_request.guided_certificate),
      sizeof(*guided_request.geometry_request),
      sizeof(*guided_request.geometry_certificate),
      guided_request.convergence_request
          ? sizeof(*guided_request.convergence_request) : 0,
      guided_request.convergence_certificate
          ? sizeof(*guided_request.convergence_certificate) : 0,
      sequence_requests_size, sequence_certificates_size};
  if (overlaps(output, sizeof(*output), output_summary, sizeof(*output_summary)))
    return alias;
  for (uint32_t i = 0; i < 13; ++i)
    if (overlaps(output, sizeof(*output), inputs[i], sizes[i]) ||
        overlaps(output_summary, sizeof(*output_summary), inputs[i], sizes[i]))
      return alias;

  auto replay_storage = std::make_unique<
      wm_live_split_bound_reduction_lookahead_certificate>();
  if (!replay_storage) return invalid;
  wm_live_split_bound_reduction_lookahead_summary replay_summary{};
  if (wm_evaluate_live_split_bound_reduction_lookahead(
          &prior_request, replay_storage.get(), &replay_summary) != 0 ||
      std::memcmp(replay_storage.get(), request->one_step_certificate,
                  sizeof(*replay_storage)) != 0)
    return invalid;
  const auto& replay = *replay_storage;

  auto staged = std::unique_ptr<wm_live_depth_two_split_lookahead_certificate>(
      new (std::nothrow) wm_live_depth_two_split_lookahead_certificate{});
  if (!staged) return invalid;
  auto& c = *staged;
  c.struct_size = sizeof(c);
  c.abi_version = 223;
  c.accepted = c.evaluated = 1;
  c.status = WM_LIVE_DEPTH_TWO_SPLIT_LOOKAHEAD_EVALUATED;
  c.requested_leaf_budget = replay.requested_leaf_budget;
  c.initial_leaf_count = c.achieved_leaf_count = replay.achieved_leaf_count;
  c.proposal_only = 1;
  c.evidence_hash = request->evidence_hash;
  c.evaluation_id = request->evaluation_id;
  c.provenance_hash = request->provenance_hash;
  c.one_step_lookahead_identity = request->expected_one_step_lookahead_identity;
  c.baseline_partition_id = replay.baseline_partition_id;
  c.witness_id = replay.witness_id;
  c.state_intervals_id = replay.state_intervals_id;
  c.parameter_interval_id = replay.parameter_interval_id;
  c.registry_id = replay.registry_id;
  c.model_id = replay.model_id;
  c.embodiment_id = replay.embodiment_id;
  c.action_space_id = replay.action_space_id;
  c.original_global_maximum_constraint_ratio = replay.maximum_constraint_ratio;
  c.selected_intermediate_global_maximum_constraint_ratio =
      replay.maximum_constraint_ratio;
  c.selected_final_global_maximum_constraint_ratio = replay.maximum_constraint_ratio;
  c.robust_actuator_feasible = replay.robust_actuator_feasible;
  c.cover_complete = replay.cover_complete;
  c.leaves_inside_source = replay.leaves_inside_source;
  c.midpoint_partition = replay.midpoint_partition;
  std::memcpy(c.results, replay.results, sizeof(c.results));
  std::memcpy(c.next_exposures, replay.next_exposures, sizeof(c.next_exposures));
  std::memcpy(c.leaves, replay.leaves, sizeof(c.leaves));
  c.limiting_constraint = replay.limiting_constraint;
  c.limiting_leaf_id = replay.limiting_leaf_id;
  c.limiting_actuator_id = replay.limiting_actuator_id;
  c.limiting_joint_id = replay.limiting_joint_id;

  if (replay.stop_reason !=
      WM_LIVE_SPLIT_BOUND_REDUCTION_LOOKAHEAD_STOP_ZERO_REDUCTION) {
    c.stop_reason = WM_LIVE_DEPTH_TWO_SPLIT_LOOKAHEAD_STOP_NOT_PLATEAU;
  } else if (replay.requested_leaf_budget - replay.achieved_leaf_count < 2) {
    c.one_step_plateau_verified = 1;
    c.stop_reason = WM_LIVE_DEPTH_TWO_SPLIT_LOOKAHEAD_STOP_BUDGET;
  } else {
    c.depth_two_search_triggered = c.one_step_plateau_verified = 1;
    c.two_budget_slots_verified = 1;
    const uint32_t initial_count = replay.achieved_leaf_count;
    Leaf initial[WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES]{};
    for (uint32_t i = 0; i < initial_count; ++i) {
      std::memcpy(initial[i].q_lower, replay.leaves[i].position_lower,
                  sizeof(initial[i].q_lower));
      std::memcpy(initial[i].q_upper, replay.leaves[i].position_upper,
                  sizeof(initial[i].q_upper));
      std::memcpy(initial[i].v_lower, replay.leaves[i].velocity_lower,
                  sizeof(initial[i].v_lower));
      std::memcpy(initial[i].v_upper, replay.leaves[i].velocity_upper,
                  sizeof(initial[i].v_upper));
      initial[i].parent_id = replay.leaves[i].parent_leaf_id;
      initial[i].depth = replay.leaves[i].split_depth;
      if (leaf_id(initial[i]) != replay.leaves[i].leaf_id) return invalid;
    }
    auto evaluate = [&](const Leaf& leaf, uint32_t index,
                        wm_live_adaptive_leaf_evaluation_output_internal& out) {
      wm_live_adaptive_leaf_evaluation_input_internal in{};
      in.request = &geometry_request;
      in.combined_request = &combined;
      in.partition_request = &partition_request;
      in.source = &source;
      in.source_dynamics = &source_dynamics;
      in.registry = &registry;
      in.leaf_index = index;
      in.split_depth = leaf.depth;
      in.leaf_id = leaf_id(leaf);
      in.parent_leaf_id = leaf.parent_id;
      std::memcpy(in.position_lower, leaf.q_lower, sizeof(in.position_lower));
      std::memcpy(in.position_upper, leaf.q_upper, sizeof(in.position_upper));
      std::memcpy(in.velocity_lower, leaf.v_lower, sizeof(in.velocity_lower));
      std::memcpy(in.velocity_upper, leaf.v_upper, sizeof(in.velocity_upper));
      return wm_evaluate_live_adaptive_leaf_internal(in, out);
    };
    auto evaluate_partition = [&](const Leaf* leaves, uint32_t count,
                                  double& maximum) {
      maximum = -1.0;
      for (uint32_t i = 0; i < count; ++i) {
        wm_live_adaptive_leaf_evaluation_output_internal out{};
        if (!evaluate(leaves[i], i, out)) return false;
        maximum = std::max(maximum, out.leaf.maximum_constraint_ratio);
      }
      return true;
    };

    Pair best{};
    bool have_best = false;
    uint64_t tied = 0;
    for (uint32_t outer_leaf = 0; outer_leaf < initial_count; ++outer_leaf)
      for (uint32_t outer_joint = 0; outer_joint < source.active_joint_count;
           ++outer_joint)
        for (uint32_t outer_dimension = 0; outer_dimension < 2;
             ++outer_dimension) {
          ++c.outer_candidate_count;
          const double lower = outer_dimension == 0
              ? initial[outer_leaf].q_lower[outer_joint]
              : initial[outer_leaf].v_lower[outer_joint];
          const double upper = outer_dimension == 0
              ? initial[outer_leaf].q_upper[outer_joint]
              : initial[outer_leaf].v_upper[outer_joint];
          double outer_midpoint = 0;
          if (!representable(lower, upper, outer_midpoint)) {
            ++c.invalid_outer_candidate_count;
            continue;
          }
          ++c.valid_outer_candidate_count;
          Leaf after_first[WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES]{};
          std::memcpy(after_first, initial, sizeof(initial));
          Split first{};
          first.leaf_index = outer_leaf;
          first.joint_index = outer_joint;
          first.dimension = outer_dimension;
          first.leaf_id = leaf_id(initial[outer_leaf]);
          first.joint_id = source.results[outer_joint].joint_id;
          first.midpoint = outer_midpoint;
          split_leaf(initial[outer_leaf], outer_joint, outer_dimension,
                     outer_midpoint, first.left, first.right);
          after_first[outer_leaf] = first.left;
          after_first[initial_count] = first.right;
          if (!evaluate_partition(after_first, initial_count + 1,
                                  first.post_maximum))
            return invalid;
          for (uint32_t inner_leaf = 0; inner_leaf < initial_count + 1;
               ++inner_leaf)
            for (uint32_t inner_joint = 0;
                 inner_joint < source.active_joint_count; ++inner_joint)
              for (uint32_t inner_dimension = 0; inner_dimension < 2;
                   ++inner_dimension) {
                ++c.inner_candidate_count;
                const double inner_lower = inner_dimension == 0
                    ? after_first[inner_leaf].q_lower[inner_joint]
                    : after_first[inner_leaf].v_lower[inner_joint];
                const double inner_upper = inner_dimension == 0
                    ? after_first[inner_leaf].q_upper[inner_joint]
                    : after_first[inner_leaf].v_upper[inner_joint];
                double inner_midpoint = 0;
                if (!representable(inner_lower, inner_upper, inner_midpoint)) {
                  ++c.invalid_ordered_pair_count;
                  continue;
                }
                ++c.valid_ordered_pair_count;
                Leaf after_second[WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES]{};
                std::memcpy(after_second, after_first, sizeof(after_first));
                Pair candidate{};
                candidate.first = first;
                candidate.intermediate = first.post_maximum;
                auto& second = candidate.second;
                second.leaf_index = inner_leaf;
                second.joint_index = inner_joint;
                second.dimension = inner_dimension;
                second.leaf_id = leaf_id(after_first[inner_leaf]);
                second.joint_id = source.results[inner_joint].joint_id;
                second.midpoint = inner_midpoint;
                split_leaf(after_first[inner_leaf], inner_joint, inner_dimension,
                           inner_midpoint, second.left, second.right);
                after_second[inner_leaf] = second.left;
                after_second[initial_count + 1] = second.right;
                if (!evaluate_partition(after_second, initial_count + 2,
                                        candidate.final_maximum))
                  return invalid;
                second.post_maximum = candidate.final_maximum;
                candidate.reduction = std::max(
                    0.0, replay.maximum_constraint_ratio - candidate.final_maximum);
                const bool metrics_tied = have_best &&
                    candidate.final_maximum == best.final_maximum &&
                    candidate.reduction == best.reduction &&
                    candidate.intermediate == best.intermediate;
                if (!have_best || better(candidate, best)) {
                  best = candidate;
                  have_best = true;
                  tied = metrics_tied ? tied + 1 : 1;
                } else if (metrics_tied) {
                  ++tied;
                }
              }
        }
    c.tied_best_pair_count = tied;
    c.every_ordered_pair_enumerated = 1;
    c.unchanged_leaves_in_both_counterfactual_maxima = 1;
    c.depth_two_finite_midpoint_selection_optimal = 1;
    if (!have_best) {
      c.stop_reason = WM_LIVE_DEPTH_TWO_SPLIT_LOOKAHEAD_STOP_NO_REPRESENTABLE_PAIR;
    } else {
      c.selected_intermediate_global_maximum_constraint_ratio = best.intermediate;
      c.selected_final_global_maximum_constraint_ratio = best.final_maximum;
      c.selected_net_two_step_reduction = best.reduction;
      if (!(best.reduction > 0)) {
        c.stop_reason = WM_LIVE_DEPTH_TWO_SPLIT_LOOKAHEAD_STOP_ZERO_NET_REDUCTION;
      } else {
        Leaf realized[WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES]{};
        std::memcpy(realized, initial, sizeof(initial));
        realized[best.first.leaf_index] = best.first.left;
        realized[initial_count] = best.first.right;
        double intermediate = -1;
        if (!evaluate_partition(realized, initial_count + 1, intermediate))
          return invalid;
        realized[best.second.leaf_index] = best.second.left;
        realized[initial_count + 1] = best.second.right;
        double final_maximum = -1;
        if (!evaluate_partition(realized, initial_count + 2, final_maximum))
          return invalid;
        if (intermediate != best.intermediate ||
            final_maximum != best.final_maximum)
          return invalid;
        auto fill_choice = [&](wm_live_depth_two_split_choice& out,
                               const Split& split, uint32_t count,
                               double realized_maximum) {
          out.leaf_index = split.leaf_index;
          out.joint_index = split.joint_index;
          out.dimension_kind = split.dimension == 0
              ? WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_DIMENSION_POSITION
              : WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_DIMENSION_VELOCITY;
          out.post_split_leaf_count = count;
          out.parent_leaf_id = split.leaf_id;
          out.coordinate_joint_id = split.joint_id;
          out.left_child_leaf_id = leaf_id(split.left);
          out.right_child_leaf_id = leaf_id(split.right);
          out.midpoint = split.midpoint;
          out.predicted_global_maximum_constraint_ratio = split.post_maximum;
          out.realized_global_maximum_constraint_ratio = realized_maximum;
          out.prediction_exactly_reproduced = split.post_maximum == realized_maximum;
        };
        fill_choice(c.first_split, best.first, initial_count + 1, intermediate);
        fill_choice(c.second_split, best.second, initial_count + 2, final_maximum);
        c.predicted_intermediate_and_final_bounds_reproduced = 1;
        c.pair_applied = 1;
        c.achieved_leaf_count = initial_count + 2;
        c.stop_reason = WM_LIVE_DEPTH_TWO_SPLIT_LOOKAHEAD_STOP_PAIR_APPLIED;
        c.robust_actuator_feasible = 1;
        c.limiting_leaf_id = c.limiting_actuator_id = c.limiting_joint_id = 0;
        c.limiting_constraint = 0;
        for (uint32_t joint = 0; joint < source.active_joint_count; ++joint) {
          c.results[joint] = {};
          c.results[joint].struct_size = sizeof(c.results[joint]);
          c.results[joint].abi_version = 218;
          c.results[joint].result_index = joint;
          c.results[joint].body_index = source.results[joint].body_index;
          c.results[joint].joint_type = source.results[joint].joint_type;
          c.results[joint].dimension_kind =
              source_dynamics.results[source.results[joint].body_index].dimension_kind;
          c.results[joint].robust_actuator_feasible = 1;
          c.results[joint].maximum_constraint_ratio = -1;
        }
        for (uint32_t i = 0; i < c.achieved_leaf_count; ++i) {
          wm_live_adaptive_leaf_evaluation_output_internal evaluation{};
          if (!evaluate(realized[i], i, evaluation)) return invalid;
          c.leaves[i] = evaluation.leaf;
          c.robust_actuator_feasible = c.robust_actuator_feasible &&
              evaluation.leaf.robust_actuator_feasible;
          if (evaluation.leaf.maximum_constraint_ratio == final_maximum &&
              (!c.limiting_leaf_id ||
               evaluation.leaf.leaf_id < c.limiting_leaf_id)) {
            c.limiting_constraint = evaluation.leaf.limiting_constraint;
            c.limiting_leaf_id = evaluation.leaf.leaf_id;
            c.limiting_actuator_id = evaluation.leaf.limiting_actuator_id;
            c.limiting_joint_id = evaluation.leaf.limiting_joint_id;
          }
          for (uint32_t joint = 0; joint < source.active_joint_count; ++joint) {
            const auto& kernel = evaluation.joints[joint];
            auto& result = c.results[joint];
            result.actuator_id = kernel.result.actuator_id;
            result.body_id = source.results[joint].body_id;
            result.joint_id = source.results[joint].joint_id;
            result.robust_actuator_feasible = result.robust_actuator_feasible &&
                                                kernel.result.robust_feasible;
            result.next_peak_exposure_s = std::max(
                result.next_peak_exposure_s, kernel.result.next_peak_exposure_s);
            if (kernel.maximum_constraint_ratio > result.maximum_constraint_ratio) {
              result.maximum_constraint_ratio = kernel.maximum_constraint_ratio;
              result.limiting_constraint = kernel.limiting_constraint;
              result.limiting_leaf_id = evaluation.leaf.leaf_id;
              result.limiting_joint_effort = kernel.result.limiting_joint_effort;
              result.limiting_joint_velocity = kernel.result.limiting_joint_velocity;
            }
          }
        }
        for (uint32_t joint = 0; joint < source.active_joint_count; ++joint) {
          c.next_exposures[joint] = {};
          c.next_exposures[joint].struct_size = sizeof(c.next_exposures[joint]);
          c.next_exposures[joint].abi_version = 10;
          c.next_exposures[joint].initialized = 1;
          c.next_exposures[joint].actuator_id = c.results[joint].actuator_id;
          c.next_exposures[joint].last_timestamp_s = combined.timestamp_s;
          c.next_exposures[joint].peak_exposure_s =
              c.results[joint].next_peak_exposure_s;
        }
      }
    }
  }
  wm_live_depth_two_split_lookahead_summary summary{};
  summarize(c, summary);
  std::memcpy(output, &c, sizeof(c));
  std::memcpy(output_summary, &summary, sizeof(summary));
  return 0;
}
