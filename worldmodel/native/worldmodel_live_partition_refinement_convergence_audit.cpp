#include "worldmodel_live_partition_refinement_convergence_audit.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>
#include <memory>
#include <new>

namespace {
constexpr uint32_t invalid = 1, alias = 7;

bool finite_nonnegative(double value) {
  return std::isfinite(value) != 0 && value >= 0.0;
}
bool overlaps(const void* a, size_t an, const void* b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  if (!an || !bn) return false;
  return x < y ? y - x < an : x - y < bn;
}
uint64_t content_id(const void* data, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char*>(data), size);
}
bool no_worse(double refined, double previous) {
  if (std::isinf(previous)) return true;
  for (uint32_t i = 0; i < 8; ++i)
    previous = std::nextafter(previous,
                              std::numeric_limits<double>::infinity());
  return refined <= previous;
}
bool same_source(
    const wm_live_adaptive_state_partition_actuator_certificate& a,
    const wm_live_adaptive_state_partition_actuator_certificate& b) {
  return a.baseline_partition_identity == b.baseline_partition_identity &&
         a.baseline_partition_id == b.baseline_partition_id &&
         a.witness_id == b.witness_id &&
         a.state_intervals_id == b.state_intervals_id &&
         a.parameter_interval_id == b.parameter_interval_id &&
         a.registry_id == b.registry_id && a.model_id == b.model_id &&
         a.embodiment_id == b.embodiment_id &&
         a.action_space_id == b.action_space_id;
}
bool contains_leaf(const wm_live_adaptive_state_partition_leaf_result& parent,
                   const wm_live_adaptive_state_partition_leaf_result& child,
                   uint32_t joint_count) {
  for (uint32_t j = 0; j < joint_count; ++j)
    if (child.position_lower[j] < parent.position_lower[j] ||
        child.position_upper[j] > parent.position_upper[j] ||
        child.velocity_lower[j] < parent.velocity_lower[j] ||
        child.velocity_upper[j] > parent.velocity_upper[j])
      return false;
  return true;
}
bool nested(const wm_live_adaptive_state_partition_actuator_certificate& previous,
            const wm_live_adaptive_state_partition_actuator_certificate& current) {
  if (current.achieved_leaf_count < previous.achieved_leaf_count ||
      current.active_joint_count != previous.active_joint_count)
    return false;
  bool parent_seen[WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_MAX_LEAVES]{};
  for (uint32_t c = 0; c < current.achieved_leaf_count; ++c) {
    uint32_t owners = 0;
    for (uint32_t p = 0; p < previous.achieved_leaf_count; ++p)
      if (contains_leaf(previous.leaves[p], current.leaves[c],
                        current.active_joint_count)) {
        parent_seen[p] = true;
        ++owners;
      }
    if (owners != 1) return false;
  }
  for (uint32_t p = 0; p < previous.achieved_leaf_count; ++p)
    if (!parent_seen[p]) return false;
  return true;
}
void summarize(const wm_live_partition_refinement_convergence_certificate& c,
               wm_live_partition_refinement_convergence_summary& s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 219;
  s.status = c.status;
  s.accepted = c.accepted;
  s.evaluated = c.evaluated;
  s.step_count = c.step_count;
  s.required_consecutive_tolerance_steps =
      c.required_consecutive_tolerance_steps;
  s.achieved_consecutive_tolerance_steps =
      c.achieved_consecutive_tolerance_steps;
  s.all_certificates_replayed = c.all_certificates_replayed;
  s.nested_deterministic_split_lineage =
      c.nested_deterministic_split_lineage;
  s.worst_ratio_monotone = c.worst_ratio_monotone;
  s.practical_tolerance_attained = c.practical_tolerance_attained;
  s.robust_verdict_stable = c.robust_verdict_stable;
  s.stable_feasible = c.stable_feasible;
  s.stable_infeasible = c.stable_infeasible;
  s.execution_authorized = c.execution_authorized;
  s.evaluation_id = c.evaluation_id;
  s.baseline_partition_id = c.baseline_partition_id;
  s.witness_id = c.witness_id;
  s.state_intervals_id = c.state_intervals_id;
  s.registry_id = c.registry_id;
  const auto& final = c.steps[c.step_count - 1];
  s.final_limiting_leaf_id = final.limiting_leaf_id;
  s.final_limiting_actuator_id = final.limiting_actuator_id;
  s.final_limiting_joint_id = final.limiting_joint_id;
  s.absolute_tolerance = c.absolute_tolerance;
  s.relative_tolerance = c.relative_tolerance;
  s.initial_maximum_constraint_ratio = c.initial_maximum_constraint_ratio;
  s.final_maximum_constraint_ratio = c.final_maximum_constraint_ratio;
  s.total_absolute_improvement = c.total_absolute_improvement;
  s.total_relative_improvement = c.total_relative_improvement;
}
}

extern "C" uint32_t wm_audit_live_partition_refinement_convergence(
    const wm_live_partition_refinement_convergence_request* request,
    wm_live_partition_refinement_convergence_certificate* output,
    wm_live_partition_refinement_convergence_summary* output_summary) {
  if (!request || !output || !output_summary || !request->step_requests ||
      !request->step_certificates)
    return invalid;
  if (request->struct_size != sizeof(*request) || request->abi_version != 219 ||
      request->proposal_only != 1 || !request->revision || request->reserved0 ||
      request->reserved1 || !request->evidence_hash || !request->evaluation_id ||
      !request->provenance_hash || request->step_count < 3 ||
      request->step_count > WM_LIVE_PARTITION_REFINEMENT_CONVERGENCE_MAX_STEPS ||
      request->required_consecutive_tolerance_steps < 2 ||
      request->required_consecutive_tolerance_steps >= request->step_count ||
      !finite_nonnegative(request->absolute_tolerance) ||
      !finite_nonnegative(request->relative_tolerance) ||
      (request->absolute_tolerance == 0.0 && request->relative_tolerance == 0.0))
    return invalid;
  const size_t requests_size = sizeof(*request->step_requests) * request->step_count;
  const size_t certificates_size =
      sizeof(*request->step_certificates) * request->step_count;
  const void* inputs[] = {request, request->step_requests,
                          request->step_certificates};
  const size_t sizes[] = {sizeof(*request), requests_size, certificates_size};
  if (overlaps(output, sizeof(*output), output_summary,
               sizeof(*output_summary)))
    return alias;
  for (uint32_t i = 0; i < 3; ++i)
    if (overlaps(output, sizeof(*output), inputs[i], sizes[i]) ||
        overlaps(output_summary, sizeof(*output_summary), inputs[i], sizes[i]))
      return alias;

  auto staged = std::unique_ptr<wm_live_partition_refinement_convergence_certificate>(
      new (std::nothrow) wm_live_partition_refinement_convergence_certificate{});
  if (!staged) return invalid;
  auto& c = *staged;
  c.struct_size = sizeof(c);
  c.abi_version = 219;
  c.accepted = 1;
  c.status = WM_LIVE_PARTITION_REFINEMENT_CONVERGENCE_EVALUATED;
  c.evaluated = 1;
  c.step_count = request->step_count;
  c.required_consecutive_tolerance_steps =
      request->required_consecutive_tolerance_steps;
  c.all_certificates_replayed = 1;
  c.common_source_lineage = 1;
  c.nested_deterministic_split_lineage = 1;
  c.worst_ratio_monotone = 1;
  c.tolerance_is_finite_resolution_only = 1;
  c.proposal_only = 1;
  c.evidence_hash = request->evidence_hash;
  c.evaluation_id = request->evaluation_id;
  c.provenance_hash = request->provenance_hash;
  c.absolute_tolerance = request->absolute_tolerance;
  c.relative_tolerance = request->relative_tolerance;

  uint32_t tolerance_run = 0;
  uint32_t verdict_run = 1;
  for (uint32_t i = 0; i < request->step_count; ++i) {
    const auto& step_request = request->step_requests[i];
    const auto& supplied = request->step_certificates[i];
    wm_live_adaptive_state_partition_actuator_certificate replay{};
    wm_live_adaptive_state_partition_actuator_summary replay_summary{};
    if (wm_evaluate_live_adaptive_state_partition_actuator_feasibility(
            &step_request, &replay, &replay_summary) != 0 ||
        std::memcmp(&replay, &supplied, sizeof(replay)) != 0 ||
        supplied.accepted != 1 || supplied.evaluated != 1 ||
        supplied.abi_version != 218 ||
        supplied.requested_leaf_budget != step_request.requested_leaf_budget)
      return invalid;
    if (i && (step_request.requested_leaf_budget <=
                  request->step_requests[i - 1].requested_leaf_budget ||
              !same_source(request->step_certificates[0], supplied) ||
              !nested(request->step_certificates[i - 1], supplied) ||
              !no_worse(supplied.maximum_constraint_ratio,
                        request->step_certificates[i - 1]
                            .maximum_constraint_ratio)))
      return invalid;

    auto& result = c.steps[i];
    result.struct_size = sizeof(result);
    result.abi_version = 219;
    result.step_index = i;
    result.requested_leaf_budget = supplied.requested_leaf_budget;
    result.achieved_leaf_count = supplied.achieved_leaf_count;
    result.maximum_split_depth = supplied.maximum_split_depth;
    result.robust_actuator_feasible = supplied.robust_actuator_feasible;
    result.stop_reason = supplied.stop_reason;
    result.limiting_constraint = supplied.limiting_constraint;
    result.certificate_id = content_id(&supplied, sizeof(supplied));
    result.limiting_leaf_id = supplied.limiting_leaf_id;
    result.limiting_actuator_id = supplied.limiting_actuator_id;
    result.limiting_joint_id = supplied.limiting_joint_id;
    result.maximum_constraint_ratio = supplied.maximum_constraint_ratio;
    if (i) {
      const double previous =
          request->step_certificates[i - 1].maximum_constraint_ratio;
      result.monotone_from_previous = 1;
      result.verdict_stable_from_previous =
          supplied.robust_actuator_feasible ==
          request->step_certificates[i - 1].robust_actuator_feasible;
      verdict_run = result.verdict_stable_from_previous ? verdict_run + 1 : 1;
      result.absolute_improvement = std::max(0.0, previous - result.maximum_constraint_ratio);
      result.relative_improvement = previous > 0.0 && std::isfinite(previous)
          ? result.absolute_improvement / previous
          : 0.0;
      result.effective_tolerance = std::max(
          request->absolute_tolerance,
          request->relative_tolerance * std::abs(previous));
      result.within_declared_tolerance =
          result.absolute_improvement <= result.effective_tolerance;
      tolerance_run = result.within_declared_tolerance ? tolerance_run + 1 : 0;
    }
    c.budget_exhaustion_observed |=
        supplied.stop_reason == WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_STOP_BUDGET;
    c.unsplittable_observed |=
        supplied.stop_reason == WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_STOP_UNSPLITTABLE;
    c.zero_contribution_observed |= supplied.stop_reason ==
        WM_LIVE_ADAPTIVE_STATE_PARTITION_ACTUATOR_STOP_ZERO_CONTRIBUTION;
  }

  const auto& first = request->step_certificates[0];
  const auto& last = request->step_certificates[request->step_count - 1];
  c.baseline_partition_identity = first.baseline_partition_identity;
  c.baseline_partition_id = first.baseline_partition_id;
  c.witness_id = first.witness_id;
  c.state_intervals_id = first.state_intervals_id;
  c.parameter_interval_id = first.parameter_interval_id;
  c.registry_id = first.registry_id;
  c.model_id = first.model_id;
  c.embodiment_id = first.embodiment_id;
  c.action_space_id = first.action_space_id;
  c.achieved_consecutive_tolerance_steps = tolerance_run;
  c.practical_tolerance_attained =
      tolerance_run >= request->required_consecutive_tolerance_steps;
  c.one_step_plateau_rejected = request->required_consecutive_tolerance_steps >= 2;
  c.robust_verdict_stable = verdict_run >
      request->required_consecutive_tolerance_steps;
  c.stable_feasible = c.robust_verdict_stable &&
                      last.robust_actuator_feasible;
  c.stable_infeasible = c.robust_verdict_stable &&
                        !last.robust_actuator_feasible;
  c.initial_maximum_constraint_ratio = first.maximum_constraint_ratio;
  c.final_maximum_constraint_ratio = last.maximum_constraint_ratio;
  c.total_absolute_improvement = std::max(
      0.0, c.initial_maximum_constraint_ratio - c.final_maximum_constraint_ratio);
  c.total_relative_improvement = c.initial_maximum_constraint_ratio > 0.0 &&
          std::isfinite(c.initial_maximum_constraint_ratio)
      ? c.total_absolute_improvement / c.initial_maximum_constraint_ratio
      : 0.0;

  wm_live_partition_refinement_convergence_summary summary{};
  summarize(c, summary);
  std::memcpy(output, &c, sizeof(c));
  std::memcpy(output_summary, &summary, sizeof(summary));
  return 0;
}
