#include "worldmodel_live_alternating_depth_two_refinement.h"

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
  double midpoint{}, post_maximum{}, reduction{};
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
bool better_split(const Split& a, const Split& b) {
  if (a.post_maximum != b.post_maximum)
    return a.post_maximum < b.post_maximum;
  if (a.reduction != b.reduction) return a.reduction > b.reduction;
  return identity_less(a, b);
}
bool better_pair(const Pair& a, const Pair& b) {
  if (a.final_maximum != b.final_maximum)
    return a.final_maximum < b.final_maximum;
  if (a.reduction != b.reduction) return a.reduction > b.reduction;
  if (a.intermediate != b.intermediate) return a.intermediate < b.intermediate;
  if (identity_less(a.first, b.first)) return true;
  if (identity_less(b.first, a.first)) return false;
  return identity_less(a.second, b.second);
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
void fill_choice(wm_live_depth_two_split_choice& out, const Split& split,
                 uint32_t post_count, double realized_maximum) {
  out.leaf_index = split.leaf_index;
  out.joint_index = split.joint_index;
  out.dimension_kind = split.dimension == 0
      ? WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_DIMENSION_POSITION
      : WM_LIVE_LIMITING_WITNESS_GUIDED_PARTITION_DIMENSION_VELOCITY;
  out.post_split_leaf_count = post_count;
  out.parent_leaf_id = split.leaf_id;
  out.coordinate_joint_id = split.joint_id;
  out.left_child_leaf_id = leaf_id(split.left);
  out.right_child_leaf_id = leaf_id(split.right);
  out.midpoint = split.midpoint;
  out.predicted_global_maximum_constraint_ratio = split.post_maximum;
  out.realized_global_maximum_constraint_ratio = realized_maximum;
  out.prediction_exactly_reproduced = split.post_maximum == realized_maximum;
}
bool overlaps(const void* a, size_t an, const void* b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  if (!an || !bn) return false;
  return x < y ? y - x < an : x - y < bn;
}
void summarize(const wm_live_alternating_depth_two_refinement_certificate& c,
               wm_live_alternating_depth_two_refinement_summary& s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 224;
  s.status = c.status;
  s.accepted = c.accepted;
  s.evaluated = c.evaluated;
  s.stop_reason = c.stop_reason;
  s.initial_leaf_count = c.initial_leaf_count;
  s.achieved_leaf_count = c.achieved_leaf_count;
  s.event_count = c.event_count;
  s.greedy_event_count = c.greedy_event_count;
  s.depth_two_event_count = c.depth_two_event_count;
  s.joint_plateau_verified = c.joint_plateau_verified;
  s.execution_authorized = c.execution_authorized;
  s.evaluation_id = c.evaluation_id;
  s.total_one_step_enumerated = c.total_one_step_enumerated;
  s.total_depth_two_inner = c.total_depth_two_inner;
  s.total_valid_ordered_pairs = c.total_valid_ordered_pairs;
  s.initial_global_maximum_constraint_ratio =
      c.initial_global_maximum_constraint_ratio;
  s.maximum_constraint_ratio = c.maximum_constraint_ratio;
  s.total_realized_reduction = c.total_realized_reduction;
}
}

extern "C" uint32_t wm_evaluate_live_alternating_depth_two_refinement(
    const wm_live_alternating_depth_two_refinement_request* request,
    wm_live_alternating_depth_two_refinement_certificate* output,
    wm_live_alternating_depth_two_refinement_summary* output_summary) {
  if (!request || !output || !output_summary || !request->depth_two_request ||
      !request->depth_two_certificate)
    return invalid;
  if (request->struct_size != sizeof(*request) || request->abi_version != 224 ||
      request->proposal_only != 1 || !request->revision || request->reserved0 ||
      request->reserved1 || request->reserved2 || !request->requested_leaf_budget ||
      request->requested_leaf_budget >
          WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES ||
      !request->evidence_hash || !request->evaluation_id ||
      !request->provenance_hash || !request->expected_depth_two_lookahead_identity ||
      request->expected_depth_two_lookahead_identity !=
          content_id(request->depth_two_certificate,
                     sizeof(*request->depth_two_certificate)))
    return invalid;
  const auto& input_depth_request = *request->depth_two_request;
  if (!input_depth_request.one_step_request ||
      !input_depth_request.one_step_certificate)
    return invalid;
  const auto& input_one_step_request = *input_depth_request.one_step_request;
  if (!input_one_step_request.cohort_request ||
      !input_one_step_request.cohort_certificate)
    return invalid;
  const auto& input_cohort_request = *input_one_step_request.cohort_request;
  if (!input_cohort_request.guided_request ||
      !input_cohort_request.guided_certificate)
    return invalid;
  const auto& input_guided_request = *input_cohort_request.guided_request;
  if (!input_guided_request.geometry_request ||
      !input_guided_request.geometry_certificate)
    return invalid;
  const size_t sequence_requests_size = input_guided_request.convergence_request
      ? sizeof(*input_guided_request.convergence_request->step_requests) *
            input_guided_request.convergence_request->step_count
      : 0;
  const size_t sequence_certificates_size = input_guided_request.convergence_request
      ? sizeof(*input_guided_request.convergence_request->step_certificates) *
            input_guided_request.convergence_request->step_count
      : 0;
  const void* inputs[] = {request, request->depth_two_request,
      request->depth_two_certificate, input_depth_request.one_step_request,
      input_depth_request.one_step_certificate,
      input_one_step_request.cohort_request,
      input_one_step_request.cohort_certificate,
      input_cohort_request.guided_request,
      input_cohort_request.guided_certificate,
      input_guided_request.geometry_request,
      input_guided_request.geometry_certificate,
      input_guided_request.convergence_request,
      input_guided_request.convergence_certificate,
      input_guided_request.convergence_request
          ? input_guided_request.convergence_request->step_requests : nullptr,
      input_guided_request.convergence_request
          ? input_guided_request.convergence_request->step_certificates : nullptr};
  const size_t sizes[] = {sizeof(*request), sizeof(*request->depth_two_request),
      sizeof(*request->depth_two_certificate),
      sizeof(*input_depth_request.one_step_request),
      sizeof(*input_depth_request.one_step_certificate),
      sizeof(*input_one_step_request.cohort_request),
      sizeof(*input_one_step_request.cohort_certificate),
      sizeof(*input_cohort_request.guided_request),
      sizeof(*input_cohort_request.guided_certificate),
      sizeof(*input_guided_request.geometry_request),
      sizeof(*input_guided_request.geometry_certificate),
      input_guided_request.convergence_request
          ? sizeof(*input_guided_request.convergence_request) : 0,
      input_guided_request.convergence_certificate
          ? sizeof(*input_guided_request.convergence_certificate) : 0,
      sequence_requests_size, sequence_certificates_size};
  if (overlaps(output, sizeof(*output), output_summary, sizeof(*output_summary)))
    return alias;
  for (uint32_t i = 0; i < 15; ++i)
    if (overlaps(output, sizeof(*output), inputs[i], sizes[i]) ||
        overlaps(output_summary, sizeof(*output_summary), inputs[i], sizes[i]))
      return alias;

  auto replay = std::make_unique<wm_live_depth_two_split_lookahead_certificate>();
  if (!replay) return invalid;
  wm_live_depth_two_split_lookahead_summary replay_summary{};
  if (wm_evaluate_live_depth_two_split_lookahead(
          request->depth_two_request, replay.get(), &replay_summary) != 0 ||
      std::memcmp(replay.get(), request->depth_two_certificate,
                  sizeof(*replay)) != 0 ||
      request->requested_leaf_budget != replay->requested_leaf_budget ||
      replay->achieved_leaf_count > request->requested_leaf_budget)
    return invalid;

  const bool budget_terminal =
      replay->achieved_leaf_count == request->requested_leaf_budget;
  const bool plateau_terminal =
      replay->stop_reason ==
          WM_LIVE_DEPTH_TWO_SPLIT_LOOKAHEAD_STOP_ZERO_NET_REDUCTION ||
      replay->stop_reason ==
          WM_LIVE_DEPTH_TWO_SPLIT_LOOKAHEAD_STOP_NO_REPRESENTABLE_PAIR;
  auto staged = std::unique_ptr<
      wm_live_alternating_depth_two_refinement_certificate>(
          new (std::nothrow)
              wm_live_alternating_depth_two_refinement_certificate{});
  if (!staged) return invalid;
  auto& c = *staged;
  c.struct_size = sizeof(c);
  c.abi_version = 224;
  c.accepted = c.evaluated = 1;
  c.status = WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_EVALUATED;
  c.requested_leaf_budget = request->requested_leaf_budget;
  c.initial_leaf_count = c.achieved_leaf_count = replay->achieved_leaf_count;
  c.depth_two_lookahead_replayed = 1;
  c.starts_from_realized_partition = 1;
  c.fresh_evaluation_after_every_event = 1;
  c.every_one_step_candidate_enumerated = 1;
  c.every_triggered_ordered_pair_enumerated = 1;
  c.unchanged_leaves_in_counterfactual_maxima = 1;
  c.predictions_exactly_reproduced = 1;
  c.joint_plateau_verified = plateau_terminal;
  c.cover_complete = replay->cover_complete;
  c.leaves_inside_source = replay->leaves_inside_source;
  c.midpoint_partition = replay->midpoint_partition;
  c.proposal_only = 1;
  c.limiting_constraint = replay->limiting_constraint;
  c.evidence_hash = request->evidence_hash;
  c.evaluation_id = request->evaluation_id;
  c.provenance_hash = request->provenance_hash;
  c.depth_two_lookahead_identity =
      request->expected_depth_two_lookahead_identity;
  c.baseline_partition_id = replay->baseline_partition_id;
  c.witness_id = replay->witness_id;
  c.state_intervals_id = replay->state_intervals_id;
  c.parameter_interval_id = replay->parameter_interval_id;
  c.registry_id = replay->registry_id;
  c.model_id = replay->model_id;
  c.embodiment_id = replay->embodiment_id;
  c.action_space_id = replay->action_space_id;
  c.initial_global_maximum_constraint_ratio =
      replay->selected_final_global_maximum_constraint_ratio;
  c.maximum_constraint_ratio = c.initial_global_maximum_constraint_ratio;

  if (budget_terminal || plateau_terminal) {
    c.stop_reason = budget_terminal
        ? WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_STOP_BUDGET
        : WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_STOP_JOINT_PLATEAU;
    c.joint_plateau_verified = plateau_terminal;
    c.active_joint_count = request->depth_two_request->one_step_certificate
        ? request->depth_two_request->one_step_certificate->active_joint_count : 0;
    c.robust_actuator_feasible = replay->robust_actuator_feasible;
    c.limiting_constraint = replay->limiting_constraint;
    c.limiting_leaf_id = replay->limiting_leaf_id;
    c.limiting_actuator_id = replay->limiting_actuator_id;
    c.limiting_joint_id = replay->limiting_joint_id;
    std::memcpy(c.results, replay->results, sizeof(c.results));
    std::memcpy(c.next_exposures, replay->next_exposures,
                sizeof(c.next_exposures));
    std::memcpy(c.leaves, replay->leaves, sizeof(c.leaves));
  } else {
    const auto& depth_request = *request->depth_two_request;
    if (!depth_request.one_step_request || !depth_request.one_step_certificate)
      return invalid;
    const auto& one_request = *depth_request.one_step_request;
    if (!one_request.cohort_request) return invalid;
    const auto& cohort_request = *one_request.cohort_request;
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
    c.active_joint_count = source.active_joint_count;

    Leaf leaves[WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES]{};
    uint32_t leaf_count = replay->achieved_leaf_count;
    for (uint32_t i = 0; i < leaf_count; ++i) {
      std::memcpy(leaves[i].q_lower, replay->leaves[i].position_lower,
                  sizeof(leaves[i].q_lower));
      std::memcpy(leaves[i].q_upper, replay->leaves[i].position_upper,
                  sizeof(leaves[i].q_upper));
      std::memcpy(leaves[i].v_lower, replay->leaves[i].velocity_lower,
                  sizeof(leaves[i].v_lower));
      std::memcpy(leaves[i].v_upper, replay->leaves[i].velocity_upper,
                  sizeof(leaves[i].v_upper));
      leaves[i].parent_id = replay->leaves[i].parent_leaf_id;
      leaves[i].depth = replay->leaves[i].split_depth;
      if (leaf_id(leaves[i]) != replay->leaves[i].leaf_id) return invalid;
    }
    auto evaluations = std::make_unique<
        wm_live_adaptive_leaf_evaluation_output_internal[]>(
            WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES);
    if (!evaluations) return invalid;
    auto evaluate_one = [&](const Leaf& leaf, uint32_t index,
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
    auto evaluate_all = [&](const Leaf* cells, uint32_t count, double& maximum,
                            wm_live_adaptive_leaf_evaluation_output_internal* outs) {
      maximum = -1.0;
      for (uint32_t i = 0; i < count; ++i) {
        wm_live_adaptive_leaf_evaluation_output_internal temporary{};
        auto& out = outs ? outs[i] : temporary;
        if (!evaluate_one(cells[i], i, out)) return false;
        maximum = std::max(maximum, out.leaf.maximum_constraint_ratio);
      }
      return true;
    };
    double global_maximum = -1;
    if (!evaluate_all(leaves, leaf_count, global_maximum, evaluations.get()) ||
        global_maximum != replay->selected_final_global_maximum_constraint_ratio)
      return invalid;

    bool stopped = false;
    while (!stopped && leaf_count < request->requested_leaf_budget &&
           c.event_count < WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_MAX_EVENTS) {
      auto& event = c.events[c.event_count];
      event.struct_size = sizeof(event);
      event.abi_version = 224;
      event.event_index = c.event_count;
      event.pre_event_leaf_count = leaf_count;
      event.pre_event_global_maximum_constraint_ratio = global_maximum;
      event.intermediate_global_maximum_constraint_ratio = global_maximum;
      event.complete_search = 1;

      Split best{};
      bool have_best = false;
      uint32_t tied = 0;
      for (uint32_t leaf = 0; leaf < leaf_count; ++leaf)
        for (uint32_t joint = 0; joint < source.active_joint_count; ++joint)
          for (uint32_t dimension = 0; dimension < 2; ++dimension) {
            ++event.one_step_enumerated_count;
            const double lower = dimension == 0
                ? leaves[leaf].q_lower[joint] : leaves[leaf].v_lower[joint];
            const double upper = dimension == 0
                ? leaves[leaf].q_upper[joint] : leaves[leaf].v_upper[joint];
            double midpoint = 0;
            if (!representable(lower, upper, midpoint)) {
              ++event.one_step_invalid_count;
              continue;
            }
            ++event.one_step_valid_count;
            Split candidate{};
            candidate.leaf_index = leaf;
            candidate.joint_index = joint;
            candidate.dimension = dimension;
            candidate.leaf_id = leaf_id(leaves[leaf]);
            candidate.joint_id = source.results[joint].joint_id;
            candidate.midpoint = midpoint;
            split_leaf(leaves[leaf], joint, dimension, midpoint,
                       candidate.left, candidate.right);
            Leaf trial[WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES]{};
            std::memcpy(trial, leaves, sizeof(leaves));
            trial[leaf] = candidate.left;
            trial[leaf_count] = candidate.right;
            if (!evaluate_all(trial, leaf_count + 1,
                              candidate.post_maximum, nullptr))
              return invalid;
            candidate.reduction = std::max(
                0.0, global_maximum - candidate.post_maximum);
            const bool metrics_tied = have_best &&
                candidate.post_maximum == best.post_maximum &&
                candidate.reduction == best.reduction;
            if (!have_best || better_split(candidate, best)) {
              best = candidate;
              have_best = true;
              tied = metrics_tied ? tied + 1 : 1;
            } else if (metrics_tied) ++tied;
          }
      event.one_step_tied_best_count = tied;
      c.total_one_step_enumerated += event.one_step_enumerated_count;
      c.total_one_step_valid += event.one_step_valid_count;
      c.total_one_step_invalid += event.one_step_invalid_count;
      if (!have_best) {
        c.stop_reason = WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_STOP_UNSPLITTABLE;
        stopped = true;
        continue;
      }
      if (best.reduction > 0) {
        event.event_kind = WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_EVENT_GREEDY;
        event.predicted_post_event_global_maximum_constraint_ratio =
            best.post_maximum;
        event.predicted_net_reduction = best.reduction;
        leaves[best.leaf_index] = best.left;
        leaves[leaf_count] = best.right;
        ++leaf_count;
        if (!evaluate_all(leaves, leaf_count, global_maximum, evaluations.get()))
          return invalid;
        event.post_event_leaf_count = leaf_count;
        event.realized_post_event_global_maximum_constraint_ratio = global_maximum;
        event.realized_net_reduction = std::max(
            0.0, event.pre_event_global_maximum_constraint_ratio - global_maximum);
        event.prediction_exactly_reproduced =
            event.predicted_post_event_global_maximum_constraint_ratio == global_maximum &&
            event.predicted_net_reduction == event.realized_net_reduction;
        fill_choice(event.first_split, best, leaf_count, global_maximum);
        if (!event.prediction_exactly_reproduced) return invalid;
        ++c.greedy_event_count;
        ++c.event_count;
        continue;
      }
      if (request->requested_leaf_budget - leaf_count < 2) {
        c.stop_reason = WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_STOP_BUDGET;
        stopped = true;
        continue;
      }

      Pair best_pair{};
      bool have_pair = false;
      uint64_t pair_tied = 0;
      for (uint32_t outer_leaf = 0; outer_leaf < leaf_count; ++outer_leaf)
        for (uint32_t outer_joint = 0; outer_joint < source.active_joint_count;
             ++outer_joint)
          for (uint32_t outer_dimension = 0; outer_dimension < 2;
               ++outer_dimension) {
            ++event.depth_two_outer_count;
            const double lower = outer_dimension == 0
                ? leaves[outer_leaf].q_lower[outer_joint]
                : leaves[outer_leaf].v_lower[outer_joint];
            const double upper = outer_dimension == 0
                ? leaves[outer_leaf].q_upper[outer_joint]
                : leaves[outer_leaf].v_upper[outer_joint];
            double midpoint = 0;
            if (!representable(lower, upper, midpoint)) continue;
            Leaf first_cells[WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES]{};
            std::memcpy(first_cells, leaves, sizeof(leaves));
            Split first{};
            first.leaf_index = outer_leaf;
            first.joint_index = outer_joint;
            first.dimension = outer_dimension;
            first.leaf_id = leaf_id(leaves[outer_leaf]);
            first.joint_id = source.results[outer_joint].joint_id;
            first.midpoint = midpoint;
            split_leaf(leaves[outer_leaf], outer_joint, outer_dimension, midpoint,
                       first.left, first.right);
            first_cells[outer_leaf] = first.left;
            first_cells[leaf_count] = first.right;
            if (!evaluate_all(first_cells, leaf_count + 1,
                              first.post_maximum, nullptr))
              return invalid;
            for (uint32_t inner_leaf = 0; inner_leaf < leaf_count + 1;
                 ++inner_leaf)
              for (uint32_t inner_joint = 0;
                   inner_joint < source.active_joint_count; ++inner_joint)
                for (uint32_t inner_dimension = 0; inner_dimension < 2;
                     ++inner_dimension) {
                  ++event.depth_two_inner_count;
                  const double inner_lower = inner_dimension == 0
                      ? first_cells[inner_leaf].q_lower[inner_joint]
                      : first_cells[inner_leaf].v_lower[inner_joint];
                  const double inner_upper = inner_dimension == 0
                      ? first_cells[inner_leaf].q_upper[inner_joint]
                      : first_cells[inner_leaf].v_upper[inner_joint];
                  double inner_midpoint = 0;
                  if (!representable(inner_lower, inner_upper, inner_midpoint)) {
                    ++event.depth_two_invalid_pair_count;
                    continue;
                  }
                  ++event.depth_two_valid_pair_count;
                  Leaf second_cells[WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES]{};
                  std::memcpy(second_cells, first_cells, sizeof(first_cells));
                  Pair candidate{};
                  candidate.first = first;
                  candidate.intermediate = first.post_maximum;
                  auto& second = candidate.second;
                  second.leaf_index = inner_leaf;
                  second.joint_index = inner_joint;
                  second.dimension = inner_dimension;
                  second.leaf_id = leaf_id(first_cells[inner_leaf]);
                  second.joint_id = source.results[inner_joint].joint_id;
                  second.midpoint = inner_midpoint;
                  split_leaf(first_cells[inner_leaf], inner_joint,
                             inner_dimension, inner_midpoint,
                             second.left, second.right);
                  second_cells[inner_leaf] = second.left;
                  second_cells[leaf_count + 1] = second.right;
                  if (!evaluate_all(second_cells, leaf_count + 2,
                                    candidate.final_maximum, nullptr))
                    return invalid;
                  second.post_maximum = candidate.final_maximum;
                  candidate.reduction = std::max(
                      0.0, global_maximum - candidate.final_maximum);
                  const bool metrics_tied = have_pair &&
                      candidate.final_maximum == best_pair.final_maximum &&
                      candidate.reduction == best_pair.reduction &&
                      candidate.intermediate == best_pair.intermediate;
                  if (!have_pair || better_pair(candidate, best_pair)) {
                    best_pair = candidate;
                    have_pair = true;
                    pair_tied = metrics_tied ? pair_tied + 1 : 1;
                  } else if (metrics_tied) ++pair_tied;
                }
          }
      event.depth_two_tied_best_pair_count = pair_tied;
      c.total_depth_two_outer += event.depth_two_outer_count;
      c.total_depth_two_inner += event.depth_two_inner_count;
      c.total_valid_ordered_pairs += event.depth_two_valid_pair_count;
      c.total_invalid_ordered_pairs += event.depth_two_invalid_pair_count;
      if (!have_pair) {
        c.stop_reason = WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_STOP_UNSPLITTABLE;
        stopped = true;
      } else if (!(best_pair.reduction > 0)) {
        event.event_kind = WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_EVENT_PLATEAU;
        event.post_event_leaf_count = leaf_count;
        event.predicted_post_event_global_maximum_constraint_ratio =
            best_pair.final_maximum;
        event.realized_post_event_global_maximum_constraint_ratio = global_maximum;
        event.prediction_exactly_reproduced =
            best_pair.final_maximum == global_maximum;
        ++c.plateau_event_count;
        ++c.event_count;
        c.joint_plateau_verified = 1;
        c.stop_reason = WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_STOP_JOINT_PLATEAU;
        stopped = true;
      } else {
        event.event_kind = WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_EVENT_DEPTH_TWO;
        event.intermediate_global_maximum_constraint_ratio = best_pair.intermediate;
        event.predicted_post_event_global_maximum_constraint_ratio =
            best_pair.final_maximum;
        event.predicted_net_reduction = best_pair.reduction;
        leaves[best_pair.first.leaf_index] = best_pair.first.left;
        leaves[leaf_count] = best_pair.first.right;
        double intermediate = -1;
        if (!evaluate_all(leaves, leaf_count + 1, intermediate, nullptr) ||
            intermediate != best_pair.intermediate)
          return invalid;
        leaves[best_pair.second.leaf_index] = best_pair.second.left;
        leaves[leaf_count + 1] = best_pair.second.right;
        leaf_count += 2;
        if (!evaluate_all(leaves, leaf_count, global_maximum, evaluations.get()) ||
            global_maximum != best_pair.final_maximum)
          return invalid;
        event.post_event_leaf_count = leaf_count;
        event.realized_post_event_global_maximum_constraint_ratio = global_maximum;
        event.realized_net_reduction = std::max(
            0.0, event.pre_event_global_maximum_constraint_ratio - global_maximum);
        event.prediction_exactly_reproduced =
            event.predicted_net_reduction == event.realized_net_reduction;
        fill_choice(event.first_split, best_pair.first, leaf_count - 1, intermediate);
        fill_choice(event.second_split, best_pair.second, leaf_count, global_maximum);
        if (!event.prediction_exactly_reproduced) return invalid;
        ++c.depth_two_event_count;
        ++c.event_count;
      }
    }
    if (!stopped)
      c.stop_reason = WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_STOP_BUDGET;
    c.achieved_leaf_count = leaf_count;
    c.maximum_constraint_ratio = global_maximum;
    c.total_realized_reduction = std::max(
        0.0, c.initial_global_maximum_constraint_ratio - global_maximum);
    c.robust_actuator_feasible = 1;
    for (uint32_t joint = 0; joint < source.active_joint_count; ++joint) {
      const int model_position = registry_index(registry, source.results[joint].joint_id);
      if (model_position < 0) return invalid;
      auto& result = c.results[joint];
      result.struct_size = sizeof(result);
      result.abi_version = 218;
      result.result_index = joint;
      result.body_index = source.results[joint].body_index;
      result.joint_type = source.results[joint].joint_type;
      result.dimension_kind =
          source_dynamics.results[source.results[joint].body_index].dimension_kind;
      result.robust_actuator_feasible = 1;
      result.actuator_id = registry.models[model_position].model.actuator_id;
      result.body_id = source.results[joint].body_id;
      result.joint_id = source.results[joint].joint_id;
      result.maximum_constraint_ratio = -1;
    }
    for (uint32_t leaf = 0; leaf < leaf_count; ++leaf) {
      c.leaves[leaf] = evaluations[leaf].leaf;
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
  }
  wm_live_alternating_depth_two_refinement_summary summary{};
  summarize(c, summary);
  std::memcpy(output, &c, sizeof(c));
  std::memcpy(output_summary, &summary, sizeof(summary));
  return 0;
}
