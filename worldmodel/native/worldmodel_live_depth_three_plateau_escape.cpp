#include "worldmodel_live_depth_three_plateau_escape.h"

#include "worldmodel_live_adaptive_leaf_evaluation_internal.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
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
struct Triple {
  Split first{}, second{}, third{};
  double first_maximum{}, second_maximum{}, final_maximum{}, reduction{};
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
bool split_less(const Split& a, const Split& b) {
  if (a.leaf_id != b.leaf_id) return a.leaf_id < b.leaf_id;
  if (a.joint_id != b.joint_id) return a.joint_id < b.joint_id;
  return a.dimension < b.dimension;
}
bool better(const Triple& a, const Triple& b) {
  if (a.final_maximum != b.final_maximum)
    return a.final_maximum < b.final_maximum;
  if (a.reduction != b.reduction) return a.reduction > b.reduction;
  if (a.second_maximum != b.second_maximum)
    return a.second_maximum < b.second_maximum;
  if (a.first_maximum != b.first_maximum)
    return a.first_maximum < b.first_maximum;
  if (split_less(a.first, b.first)) return true;
  if (split_less(b.first, a.first)) return false;
  if (split_less(a.second, b.second)) return true;
  if (split_less(b.second, a.second)) return false;
  return split_less(a.third, b.third);
}
bool overlaps(const void* a, size_t an, const void* b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  if (!an || !bn) return false;
  return x < y ? y - x < an : x - y < bn;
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
void summarize(const wm_live_depth_three_plateau_escape_certificate& c,
               wm_live_depth_three_plateau_escape_summary& s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 225;
  s.status = c.status;
  s.accepted = c.accepted;
  s.evaluated = c.evaluated;
  s.stop_reason = c.stop_reason;
  s.triple_search_triggered = c.triple_search_triggered;
  s.triple_applied = c.triple_applied;
  s.initial_leaf_count = c.initial_leaf_count;
  s.achieved_leaf_count = c.achieved_leaf_count;
  s.execution_authorized = c.execution_authorized;
  s.evaluation_id = c.evaluation_id;
  s.third_candidate_count = c.third_candidate_count;
  s.valid_ordered_triple_count = c.valid_ordered_triple_count;
  s.original_global_maximum_constraint_ratio =
      c.original_global_maximum_constraint_ratio;
  s.selected_final_global_maximum_constraint_ratio =
      c.selected_final_global_maximum_constraint_ratio;
  s.selected_net_three_step_reduction =
      c.selected_net_three_step_reduction;
}
}

extern "C" uint32_t wm_evaluate_live_depth_three_plateau_escape(
    const wm_live_depth_three_plateau_escape_request* request,
    wm_live_depth_three_plateau_escape_certificate* output,
    wm_live_depth_three_plateau_escape_summary* output_summary) {
  if (!request || !output || !output_summary || !request->alternating_request ||
      !request->alternating_certificate)
    return invalid;
  if (request->struct_size != sizeof(*request) || request->abi_version != 225 ||
      request->proposal_only != 1 || !request->revision || request->reserved0 ||
      request->reserved1 || request->reserved2 || request->reserved3 ||
      !request->evidence_hash || !request->evaluation_id ||
      !request->provenance_hash ||
      !request->expected_alternating_refinement_identity ||
      request->expected_alternating_refinement_identity !=
          content_id(request->alternating_certificate,
                     sizeof(*request->alternating_certificate)))
    return invalid;

  const auto& alternating_request = *request->alternating_request;
  if (!alternating_request.depth_two_request ||
      !alternating_request.depth_two_certificate)
    return invalid;
  const auto& depth_request = *alternating_request.depth_two_request;
  if (!depth_request.one_step_request || !depth_request.one_step_certificate)
    return invalid;
  const auto& one_request = *depth_request.one_step_request;
  if (!one_request.cohort_request || !one_request.cohort_certificate)
    return invalid;
  const auto& cohort_request = *one_request.cohort_request;
  if (!cohort_request.guided_request || !cohort_request.guided_certificate)
    return invalid;
  const auto& guided_request = *cohort_request.guided_request;
  if (!guided_request.geometry_request || !guided_request.geometry_certificate)
    return invalid;
  const auto& input_geometry_request = *guided_request.geometry_request;
  if (!input_geometry_request.baseline_partition_request ||
      !input_geometry_request.baseline_partition_certificate)
    return invalid;
  const auto& input_partition_request =
      *input_geometry_request.baseline_partition_request;
  if (!input_partition_request.baseline_request ||
      !input_partition_request.baseline_certificate ||
      !input_partition_request.witnesses)
    return invalid;
  const auto& input_combined_request = *input_partition_request.baseline_request;
  if (!input_combined_request.combined_dynamics ||
      !input_combined_request.state_intervals ||
      !input_combined_request.parameter_interval ||
      !input_combined_request.assembly || !input_combined_request.effort ||
      !input_combined_request.uncertainty || !input_combined_request.registry)
    return invalid;
  const size_t sequence_requests_size = guided_request.convergence_request
      ? sizeof(*guided_request.convergence_request->step_requests) *
            guided_request.convergence_request->step_count : 0;
  const size_t sequence_certificates_size = guided_request.convergence_request
      ? sizeof(*guided_request.convergence_request->step_certificates) *
            guided_request.convergence_request->step_count : 0;
  const void* inputs[] = {request, request->alternating_request,
      request->alternating_certificate, alternating_request.depth_two_request,
      alternating_request.depth_two_certificate, depth_request.one_step_request,
      depth_request.one_step_certificate, one_request.cohort_request,
      one_request.cohort_certificate, cohort_request.guided_request,
      cohort_request.guided_certificate, guided_request.geometry_request,
      guided_request.geometry_certificate, guided_request.convergence_request,
      guided_request.convergence_certificate,
      guided_request.convergence_request
          ? guided_request.convergence_request->step_requests : nullptr,
      guided_request.convergence_request
          ? guided_request.convergence_request->step_certificates : nullptr,
      input_geometry_request.baseline_partition_request,
      input_geometry_request.baseline_partition_certificate,
      input_partition_request.baseline_request,
      input_partition_request.baseline_certificate,
      input_partition_request.witnesses,
      input_combined_request.combined_dynamics,
      input_combined_request.state_intervals,
      input_combined_request.parameter_interval,
      input_combined_request.assembly, input_combined_request.effort,
      input_combined_request.uncertainty, input_combined_request.registry};
  const size_t sizes[] = {sizeof(*request), sizeof(*request->alternating_request),
      sizeof(*request->alternating_certificate),
      sizeof(*alternating_request.depth_two_request),
      sizeof(*alternating_request.depth_two_certificate),
      sizeof(*depth_request.one_step_request),
      sizeof(*depth_request.one_step_certificate), sizeof(*one_request.cohort_request),
      sizeof(*one_request.cohort_certificate),
      sizeof(*cohort_request.guided_request),
      sizeof(*cohort_request.guided_certificate),
      sizeof(*guided_request.geometry_request),
      sizeof(*guided_request.geometry_certificate),
      guided_request.convergence_request
          ? sizeof(*guided_request.convergence_request) : 0,
      guided_request.convergence_certificate
          ? sizeof(*guided_request.convergence_certificate) : 0,
      sequence_requests_size, sequence_certificates_size,
      sizeof(*input_geometry_request.baseline_partition_request),
      sizeof(*input_geometry_request.baseline_partition_certificate),
      sizeof(*input_partition_request.baseline_request),
      sizeof(*input_partition_request.baseline_certificate),
      sizeof(*input_partition_request.witnesses),
      sizeof(*input_combined_request.combined_dynamics),
      sizeof(*input_combined_request.state_intervals),
      sizeof(*input_combined_request.parameter_interval),
      sizeof(*input_combined_request.assembly),
      sizeof(*input_combined_request.effort),
      sizeof(*input_combined_request.uncertainty),
      sizeof(*input_combined_request.registry)};
  if (overlaps(output, sizeof(*output), output_summary, sizeof(*output_summary)))
    return alias;
  for (uint32_t i = 0; i < 29; ++i)
    if (overlaps(output, sizeof(*output), inputs[i], sizes[i]) ||
        overlaps(output_summary, sizeof(*output_summary), inputs[i], sizes[i]))
      return alias;

  auto replay = std::make_unique<
      wm_live_alternating_depth_two_refinement_certificate>();
  if (!replay) return invalid;
  wm_live_alternating_depth_two_refinement_summary replay_summary{};
  if (wm_evaluate_live_alternating_depth_two_refinement(
          request->alternating_request, replay.get(), &replay_summary) != 0 ||
      std::memcmp(replay.get(), request->alternating_certificate,
                  sizeof(*replay)) != 0 ||
      replay->stop_reason !=
          WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_STOP_JOINT_PLATEAU ||
      !replay->joint_plateau_verified || !replay->every_one_step_candidate_enumerated ||
      !replay->every_triggered_ordered_pair_enumerated ||
      !replay->predictions_exactly_reproduced)
    return invalid;

  auto staged = std::unique_ptr<wm_live_depth_three_plateau_escape_certificate>(
      new (std::nothrow) wm_live_depth_three_plateau_escape_certificate{});
  if (!staged) return invalid;
  auto& c = *staged;
  c.struct_size = sizeof(c);
  c.abi_version = 225;
  c.accepted = c.evaluated = 1;
  c.status = WM_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_EVALUATED;
  c.requested_leaf_budget = replay->requested_leaf_budget;
  c.initial_leaf_count = c.achieved_leaf_count = replay->achieved_leaf_count;
  c.alternating_refinement_replayed = 1;
  c.joint_plateau_precondition_verified = 1;
  c.unchanged_leaves_retained = 1;
  c.all_intermediate_bounds_reproduced = 1;
  c.cover_complete = replay->cover_complete;
  c.leaves_inside_source = replay->leaves_inside_source;
  c.midpoint_partition = replay->midpoint_partition;
  c.active_joint_count = replay->active_joint_count;
  c.robust_actuator_feasible = replay->robust_actuator_feasible;
  c.proposal_only = 1;
  c.limiting_constraint = replay->limiting_constraint;
  c.evidence_hash = request->evidence_hash;
  c.evaluation_id = request->evaluation_id;
  c.provenance_hash = request->provenance_hash;
  c.alternating_refinement_identity =
      request->expected_alternating_refinement_identity;
  c.baseline_partition_id = replay->baseline_partition_id;
  c.witness_id = replay->witness_id;
  c.state_intervals_id = replay->state_intervals_id;
  c.parameter_interval_id = replay->parameter_interval_id;
  c.registry_id = replay->registry_id;
  c.model_id = replay->model_id;
  c.embodiment_id = replay->embodiment_id;
  c.action_space_id = replay->action_space_id;
  c.limiting_leaf_id = replay->limiting_leaf_id;
  c.limiting_actuator_id = replay->limiting_actuator_id;
  c.limiting_joint_id = replay->limiting_joint_id;
  c.original_global_maximum_constraint_ratio = replay->maximum_constraint_ratio;
  c.selected_first_global_maximum_constraint_ratio = replay->maximum_constraint_ratio;
  c.selected_second_global_maximum_constraint_ratio = replay->maximum_constraint_ratio;
  c.selected_final_global_maximum_constraint_ratio = replay->maximum_constraint_ratio;

  if (replay->requested_leaf_budget - replay->achieved_leaf_count < 3) {
    c.stop_reason = WM_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_STOP_BUDGET;
    std::memcpy(c.results, replay->results, sizeof(c.results));
    std::memcpy(c.next_exposures, replay->next_exposures,
                sizeof(c.next_exposures));
    std::memcpy(c.leaves, replay->leaves, sizeof(c.leaves));
  } else {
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
    const uint32_t leaf_count = replay->achieved_leaf_count;
    auto leaves = std::make_unique<Leaf[]>(
        WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES);
    auto first_cells = std::make_unique<Leaf[]>(
        WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES);
    auto second_cells = std::make_unique<Leaf[]>(
        WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES);
    auto third_cells = std::make_unique<Leaf[]>(
        WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES);
    auto evaluations = std::make_unique<
        wm_live_adaptive_leaf_evaluation_output_internal[]>(
            WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES);
    if (!leaves || !first_cells || !second_cells || !third_cells || !evaluations)
      return invalid;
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
    double original = -1;
    if (!evaluate_all(leaves.get(), leaf_count, original, evaluations.get()) ||
        original != replay->maximum_constraint_ratio)
      return invalid;

    c.triple_search_triggered = 1;
    Triple best{};
    bool have_best = false;
    uint64_t tied = 0;
    for (uint32_t i = 0; i < leaf_count; ++i)
      for (uint32_t j = 0; j < source.active_joint_count; ++j)
        for (uint32_t d = 0; d < 2; ++d) {
          ++c.first_candidate_count;
          const double lower = d == 0 ? leaves[i].q_lower[j] : leaves[i].v_lower[j];
          const double upper = d == 0 ? leaves[i].q_upper[j] : leaves[i].v_upper[j];
          double midpoint = 0;
          if (!representable(lower, upper, midpoint)) {
            ++c.first_invalid_count;
            continue;
          }
          ++c.first_valid_count;
          std::memcpy(first_cells.get(), leaves.get(),
                      sizeof(Leaf) * WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES);
          Split first{};
          first.leaf_index = i; first.joint_index = j; first.dimension = d;
          first.leaf_id = leaf_id(leaves[i]);
          first.joint_id = source.results[j].joint_id;
          first.midpoint = midpoint;
          split_leaf(leaves[i], j, d, midpoint, first.left, first.right);
          first_cells[i] = first.left;
          first_cells[leaf_count] = first.right;
          if (!evaluate_all(first_cells.get(), leaf_count + 1,
                            first.post_maximum, nullptr)) return invalid;
          for (uint32_t i2 = 0; i2 < leaf_count + 1; ++i2)
            for (uint32_t j2 = 0; j2 < source.active_joint_count; ++j2)
              for (uint32_t d2 = 0; d2 < 2; ++d2) {
                ++c.second_candidate_count;
                const double lower2 = d2 == 0 ? first_cells[i2].q_lower[j2]
                                               : first_cells[i2].v_lower[j2];
                const double upper2 = d2 == 0 ? first_cells[i2].q_upper[j2]
                                               : first_cells[i2].v_upper[j2];
                double midpoint2 = 0;
                if (!representable(lower2, upper2, midpoint2)) {
                  ++c.second_invalid_count;
                  continue;
                }
                ++c.second_valid_count;
                std::memcpy(second_cells.get(), first_cells.get(),
                            sizeof(Leaf) * WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES);
                Split second{};
                second.leaf_index = i2; second.joint_index = j2; second.dimension = d2;
                second.leaf_id = leaf_id(first_cells[i2]);
                second.joint_id = source.results[j2].joint_id;
                second.midpoint = midpoint2;
                split_leaf(first_cells[i2], j2, d2, midpoint2,
                           second.left, second.right);
                second_cells[i2] = second.left;
                second_cells[leaf_count + 1] = second.right;
                if (!evaluate_all(second_cells.get(), leaf_count + 2,
                                  second.post_maximum, nullptr)) return invalid;
                for (uint32_t i3 = 0; i3 < leaf_count + 2; ++i3)
                  for (uint32_t j3 = 0; j3 < source.active_joint_count; ++j3)
                    for (uint32_t d3 = 0; d3 < 2; ++d3) {
                      ++c.third_candidate_count;
                      const double lower3 = d3 == 0 ? second_cells[i3].q_lower[j3]
                                                     : second_cells[i3].v_lower[j3];
                      const double upper3 = d3 == 0 ? second_cells[i3].q_upper[j3]
                                                     : second_cells[i3].v_upper[j3];
                      double midpoint3 = 0;
                      if (!representable(lower3, upper3, midpoint3)) {
                        ++c.invalid_third_candidate_count;
                        continue;
                      }
                      ++c.valid_ordered_triple_count;
                      std::memcpy(third_cells.get(), second_cells.get(),
                                  sizeof(Leaf) * WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES);
                      Triple candidate{};
                      candidate.first = first;
                      candidate.second = second;
                      candidate.first_maximum = first.post_maximum;
                      candidate.second_maximum = second.post_maximum;
                      auto& third = candidate.third;
                      third.leaf_index = i3; third.joint_index = j3;
                      third.dimension = d3;
                      third.leaf_id = leaf_id(second_cells[i3]);
                      third.joint_id = source.results[j3].joint_id;
                      third.midpoint = midpoint3;
                      split_leaf(second_cells[i3], j3, d3, midpoint3,
                                 third.left, third.right);
                      third_cells[i3] = third.left;
                      third_cells[leaf_count + 2] = third.right;
                      if (!evaluate_all(third_cells.get(), leaf_count + 3,
                                        candidate.final_maximum, nullptr))
                        return invalid;
                      third.post_maximum = candidate.final_maximum;
                      candidate.reduction = std::max(
                          0.0, original - candidate.final_maximum);
                      const bool metrics_tied = have_best &&
                          candidate.final_maximum == best.final_maximum &&
                          candidate.reduction == best.reduction &&
                          candidate.second_maximum == best.second_maximum &&
                          candidate.first_maximum == best.first_maximum;
                      if (!have_best || better(candidate, best)) {
                        best = candidate;
                        have_best = true;
                        tied = metrics_tied ? tied + 1 : 1;
                      } else if (metrics_tied) ++tied;
                    }
              }
        }
    c.tied_best_triple_count = tied;
    c.complete_search = 1;
    c.depth_three_midpoint_optimal = have_best;
    if (!have_best) {
      c.stop_reason =
          WM_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_STOP_NO_REPRESENTABLE_TRIPLE;
      std::memcpy(c.results, replay->results, sizeof(c.results));
      std::memcpy(c.next_exposures, replay->next_exposures,
                  sizeof(c.next_exposures));
      std::memcpy(c.leaves, replay->leaves, sizeof(c.leaves));
    } else {
      c.selected_first_global_maximum_constraint_ratio = best.first_maximum;
      c.selected_second_global_maximum_constraint_ratio = best.second_maximum;
      c.selected_final_global_maximum_constraint_ratio = best.final_maximum;
      c.selected_net_three_step_reduction = best.reduction;
      if (!(best.reduction > 0)) {
        c.stop_reason =
            WM_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_STOP_ZERO_NET_REDUCTION;
        fill_choice(c.first_split, best.first, leaf_count + 1,
                    best.first_maximum);
        fill_choice(c.second_split, best.second, leaf_count + 2,
                    best.second_maximum);
        fill_choice(c.third_split, best.third, leaf_count + 3,
                    best.final_maximum);
        std::memcpy(c.results, replay->results, sizeof(c.results));
        std::memcpy(c.next_exposures, replay->next_exposures,
                    sizeof(c.next_exposures));
        std::memcpy(c.leaves, replay->leaves, sizeof(c.leaves));
      } else {
        leaves[best.first.leaf_index] = best.first.left;
        leaves[leaf_count] = best.first.right;
        double realized_first = -1;
        if (!evaluate_all(leaves.get(), leaf_count + 1, realized_first, nullptr) ||
            realized_first != best.first_maximum) return invalid;
        leaves[best.second.leaf_index] = best.second.left;
        leaves[leaf_count + 1] = best.second.right;
        double realized_second = -1;
        if (!evaluate_all(leaves.get(), leaf_count + 2, realized_second, nullptr) ||
            realized_second != best.second_maximum) return invalid;
        leaves[best.third.leaf_index] = best.third.left;
        leaves[leaf_count + 2] = best.third.right;
        double realized_final = -1;
        if (!evaluate_all(leaves.get(), leaf_count + 3, realized_final,
                          evaluations.get()) ||
            realized_final != best.final_maximum) return invalid;
        fill_choice(c.first_split, best.first, leaf_count + 1, realized_first);
        fill_choice(c.second_split, best.second, leaf_count + 2, realized_second);
        fill_choice(c.third_split, best.third, leaf_count + 3, realized_final);
        if (!c.first_split.prediction_exactly_reproduced ||
            !c.second_split.prediction_exactly_reproduced ||
            !c.third_split.prediction_exactly_reproduced) return invalid;
        c.stop_reason = WM_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_STOP_TRIPLE_APPLIED;
        c.triple_applied = 1;
        c.achieved_leaf_count = leaf_count + 3;
        c.robust_actuator_feasible = 1;
        c.limiting_constraint = 0;
        c.limiting_leaf_id = c.limiting_actuator_id = c.limiting_joint_id = 0;
        for (uint32_t joint = 0; joint < source.active_joint_count; ++joint) {
          const int model_position = registry_index(
              registry, source.results[joint].joint_id);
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
        for (uint32_t leaf = 0; leaf < c.achieved_leaf_count; ++leaf) {
          c.leaves[leaf] = evaluations[leaf].leaf;
          c.robust_actuator_feasible = c.robust_actuator_feasible &&
              evaluations[leaf].leaf.robust_actuator_feasible;
          if (evaluations[leaf].leaf.maximum_constraint_ratio == realized_final &&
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
    }
  }
  wm_live_depth_three_plateau_escape_summary summary{};
  summarize(c, summary);
  std::memcpy(output, &c, sizeof(c));
  std::memcpy(output_summary, &summary, sizeof(summary));
  return 0;
}
