#include "worldmodel_observed_receding_horizon_feedback.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <memory>
#include <new>

namespace {
constexpr uint32_t invalid = 1;
constexpr uint32_t alias = 7;
uint64_t content_id(const void* value, size_t size) {
  return wm_certificate_content_id(
      static_cast<const unsigned char*>(value), size);
}
bool overlaps(const void* left, size_t left_size,
              const void* right, size_t right_size) {
  const auto l = reinterpret_cast<uintptr_t>(left);
  const auto r = reinterpret_cast<uintptr_t>(right);
  return l < r + right_size && r < l + left_size;
}
bool interval_valid(const wm_unified_interval& value) {
  return std::isfinite(value.lower) && std::isfinite(value.nominal) &&
         std::isfinite(value.upper) && value.lower <= value.nominal &&
         value.nominal <= value.upper;
}
bool goal_valid(const wm_physical_goal_specification& goal) {
  if (goal.struct_size != sizeof(goal) || goal.abi_version != 229 ||
      goal.proposal_only != 1 || !goal.revision ||
      goal.goal_kind != WM_GOAL_KIND_ENTITY_POSITION ||
      !goal.active_component_mask || goal.active_component_mask > 7 ||
      goal.reserved0 || goal.reserved1 || !goal.evidence_hash || !goal.goal_id ||
      !goal.provenance_hash || !goal.target_entity_id ||
      !goal.canonical_frame_id || !goal.cost_semantics_id ||
      !std::isfinite(goal.tolerance_m) || goal.tolerance_m < 0)
    return false;
  for (uint32_t i = 0; i < 3; ++i) {
    if (!interval_valid(goal.target_position_m[i]) ||
        !std::isfinite(goal.component_weights[i]))
      return false;
    const bool active = (goal.active_component_mask & (UINT32_C(1) << i)) != 0;
    if ((active && !(goal.component_weights[i] > 0)) ||
        (!active && goal.component_weights[i] != 0))
      return false;
  }
  return true;
}
bool memory_valid(const wm_persistent_world_memory_certificate& memory) {
  return memory.struct_size == sizeof(memory) && memory.abi_version == 227 &&
         memory.accepted == 1 &&
         memory.status == WM_PERSISTENT_WORLD_MEMORY_COMPLETE &&
         memory.complete == 1 && memory.abstained == 0 &&
         memory.abstention_reason == 0 && memory.revision != 0 &&
         memory.prior_lineage_valid == 1 && memory.ingress_lineage_valid == 1 &&
         memory.endpoint_integrity == 1 && memory.permutation_invariant == 1 &&
         memory.atomic_update == 1 && memory.explicit_association_only == 1 &&
         memory.perception_performed == 0 && memory.association_inferred == 0 &&
         memory.planning_performed == 0 && memory.policy_authorized == 0 &&
         memory.controller_authorized == 0 && memory.safety_authorized == 0 &&
         memory.hardware_approved == 0 && memory.deployment_authorized == 0 &&
         memory.runtime_active == 0 && memory.execution_authorized == 0 &&
         memory.output_world_identity ==
             content_id(&memory.world, sizeof(memory.world));
}
bool proposal_valid(
    const wm_goal_conditioned_minimax_action_certificate& proposal) {
  return proposal.struct_size == sizeof(proposal) && proposal.abi_version == 229 &&
         proposal.accepted == 1 && proposal.status == WM_GOAL_MINIMAX_PROPOSED &&
         proposal.proposed == 1 && proposal.abstained == 0 &&
         proposal.abstention_reason == 0 && proposal.revision != 0 &&
         proposal.goal_valid == 1 && proposal.common_memory_anchor == 1 &&
         proposal.all_alternatives_evaluated == 1 &&
         proposal.finite_candidate_minimax_proven == 1 &&
         proposal.action_selection_performed == 1 &&
         proposal.selected_action_id != 0 &&
         proposal.selected_action.action_id == proposal.selected_action_id &&
         proposal.selected_action_identity ==
             content_id(&proposal.selected_action, sizeof(proposal.selected_action)) &&
         proposal.candidate_set_complete == 0 &&
         proposal.global_action_optimality_proven == 0 &&
         proposal.long_horizon_planning_performed == 0 &&
         proposal.policy_authorized == 0 && proposal.controller_authorized == 0 &&
         proposal.collision_free == 0 && proposal.safety_authorized == 0 &&
         proposal.hardware_approved == 0 && proposal.deployment_authorized == 0 &&
         proposal.runtime_active == 0 && proposal.execution_authorized == 0;
}
const wm_unified_world_entity* entity(const wm_unified_physical_world_state& world,
                                      uint64_t entity_id) {
  for (uint32_t i = 0; i < world.entity_count; ++i)
    if (world.entities[i].entity_id == entity_id) return &world.entities[i];
  return nullptr;
}
wm_unified_interval distance(const wm_unified_world_entity& state,
                             const wm_physical_goal_specification& goal) {
  wm_unified_interval total{0, 0, 0};
  for (uint32_t i = 0; i < 3; ++i) {
    if (!(goal.active_component_mask & (UINT32_C(1) << i))) continue;
    const auto& x = state.position_m[i];
    const auto& g = goal.target_position_m[i];
    double lower = 0;
    if (x.upper < g.lower) lower = g.lower - x.upper;
    else if (g.upper < x.lower) lower = x.lower - g.upper;
    const double nominal = std::abs(x.nominal - g.nominal);
    const double upper = std::max(std::abs(x.lower - g.upper),
                                  std::abs(x.upper - g.lower));
    total.lower += goal.component_weights[i] * lower;
    total.nominal += goal.component_weights[i] * nominal;
    total.upper += goal.component_weights[i] * upper;
  }
  return total;
}
bool action_schema_match(const wm_observed_transition_action& proposed,
                         const wm_observed_transition_action& observed) {
  if (observed.struct_size != sizeof(observed) || observed.abi_version != 128 ||
      observed.proposal_only != 1 || !observed.action_revision ||
      observed.source_kind < WM_TRANSITION_ACTION_MEASURED ||
      observed.source_kind > WM_TRANSITION_ACTION_VIRTUAL ||
      observed.channel_count != proposed.channel_count ||
      observed.candidate_id != proposed.candidate_id ||
      observed.embodiment_id != proposed.embodiment_id ||
      observed.action_space_id != proposed.action_space_id ||
      observed.clock_domain_id != proposed.clock_domain_id)
    return false;
  for (uint32_t i = 0; i < observed.channel_count; ++i)
    if (observed.axis_ids[i] != proposed.axis_ids[i] ||
        observed.axis_units[i] != proposed.axis_units[i] ||
        !std::isfinite(observed.values[i]) ||
        !std::isfinite(observed.lower_bounds[i]) ||
        !std::isfinite(observed.upper_bounds[i]) ||
        observed.lower_bounds[i] > observed.values[i] ||
        observed.values[i] > observed.upper_bounds[i])
      return false;
  return true;
}
void summarize(const wm_observed_receding_horizon_feedback_certificate& c,
               wm_observed_receding_horizon_feedback_summary& s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 230;
  s.status = c.status;
  s.accepted = c.accepted;
  s.decision = c.decision;
  s.abstained = c.abstained;
  s.abstention_reason = c.abstention_reason;
  s.proposal_only = 1;
  s.replan_required = c.replan_required;
  s.goal_within_tolerance = c.goal_within_tolerance;
  s.observed_progress = c.observed_progress;
  s.observed_divergence = c.observed_divergence;
  s.execution_authorized = c.execution_authorized;
  s.feedback_id = c.feedback_id;
  s.goal_id = c.goal_id;
  s.selected_action_id = c.selected_action_id;
  s.prior_world_id = c.prior_world_id;
  s.next_world_id = c.next_world_id;
  s.prior_tick = c.prior_tick;
  s.next_tick = c.next_tick;
  s.before_goal_distance_m = c.before_goal_distance_m;
  s.after_goal_distance_m = c.after_goal_distance_m;
  s.observed_progress_m = c.observed_progress_m;
}
}

extern "C" uint32_t wm_evaluate_observed_receding_horizon_feedback(
    const wm_observed_receding_horizon_feedback_request* request,
    wm_observed_receding_horizon_feedback_certificate* output,
    wm_observed_receding_horizon_feedback_summary* output_summary) {
  if (!request || !output || !output_summary || !request->goal ||
      !request->proposal || !request->prior_memory || !request->next_memory ||
      !request->outcome || !request->outcome->observed_action)
    return invalid;
  if (request->struct_size != sizeof(*request) || request->abi_version != 230 ||
      request->proposal_only != 1 || !request->revision || request->reserved0 ||
      request->reserved1 || request->reserved2 || request->reserved3 ||
      !request->evidence_hash || !request->feedback_id ||
      !request->provenance_hash || !request->sealing_identity ||
      !request->expected_goal_identity || !request->expected_proposal_identity ||
      !request->expected_prior_memory_identity ||
      !request->expected_next_memory_identity || !request->expected_outcome_identity ||
      !std::isfinite(request->minimum_progress_m) ||
      request->minimum_progress_m < 0 ||
      request->expected_goal_identity != content_id(request->goal, sizeof(*request->goal)) ||
      request->expected_proposal_identity !=
          content_id(request->proposal, sizeof(*request->proposal)) ||
      request->expected_prior_memory_identity !=
          content_id(request->prior_memory, sizeof(*request->prior_memory)) ||
      request->expected_next_memory_identity !=
          content_id(request->next_memory, sizeof(*request->next_memory)) ||
      request->expected_outcome_identity !=
          content_id(request->outcome, sizeof(*request->outcome)))
    return invalid;
  const void* inputs[] = {request, request->goal, request->proposal,
                          request->prior_memory, request->next_memory,
                          request->outcome, request->outcome->observed_action};
  const size_t sizes[] = {sizeof(*request), sizeof(*request->goal),
                          sizeof(*request->proposal), sizeof(*request->prior_memory),
                          sizeof(*request->next_memory), sizeof(*request->outcome),
                          sizeof(*request->outcome->observed_action)};
  if (overlaps(output, sizeof(*output), output_summary, sizeof(*output_summary)))
    return alias;
  for (uint32_t i = 0; i < 7; ++i)
    if (overlaps(output, sizeof(*output), inputs[i], sizes[i]) ||
        overlaps(output_summary, sizeof(*output_summary), inputs[i], sizes[i]))
      return alias;
  if (!goal_valid(*request->goal) || !proposal_valid(*request->proposal) ||
      !memory_valid(*request->prior_memory) ||
      !memory_valid(*request->next_memory))
    return invalid;
  const auto& outcome = *request->outcome;
  if (outcome.struct_size != sizeof(outcome) || outcome.abi_version != 230 ||
      outcome.proposal_only != 1 || !outcome.revision || outcome.attempted > 1 ||
      outcome.measured > 1 || outcome.completed > 1 || outcome.reserved0 ||
      outcome.reserved1 || outcome.reserved2 || outcome.reserved3 ||
      !outcome.evidence_hash || !outcome.outcome_id || !outcome.provenance_hash ||
      outcome.proposed_action_identity != request->proposal->selected_action_identity ||
      outcome.observed_action_identity !=
          content_id(outcome.observed_action, sizeof(*outcome.observed_action)) ||
      outcome.interval_start_tick != outcome.observed_action->interval_start_tick ||
      outcome.interval_end_tick != outcome.observed_action->interval_end_tick ||
      outcome.source_kind != outcome.observed_action->source_kind ||
      !action_schema_match(request->proposal->selected_action,
                           *outcome.observed_action))
    return invalid;
  if (request->proposal->goal_identity != request->expected_goal_identity ||
      request->proposal->goal_id != request->goal->goal_id ||
      request->proposal->target_entity_id != request->goal->target_entity_id ||
      request->proposal->memory_certificate_identity !=
          request->expected_prior_memory_identity ||
      request->proposal->memory_world_identity !=
          request->prior_memory->output_world_identity ||
      request->proposal->memory_world_id != request->prior_memory->world.world_state_id)
    return invalid;
  const auto& before_world = request->prior_memory->world;
  const auto& after_world = request->next_memory->world;
  if (before_world.canonical_frame_id != request->goal->canonical_frame_id ||
      after_world.canonical_frame_id != request->goal->canonical_frame_id ||
      before_world.model_id != after_world.model_id ||
      before_world.embodiment_id != after_world.embodiment_id ||
      before_world.action_space_id != after_world.action_space_id ||
      before_world.clock_domain_id != after_world.clock_domain_id ||
      before_world.observation_tick >= after_world.observation_tick ||
      outcome.interval_start_tick < before_world.observation_tick ||
      outcome.interval_end_tick > after_world.observation_tick ||
      outcome.interval_start_tick >= outcome.interval_end_tick)
    return invalid;
  const auto* before_entity = entity(before_world, request->goal->target_entity_id);
  const auto* after_entity = entity(after_world, request->goal->target_entity_id);
  if (!before_entity) return invalid;
  for (uint32_t i = 0; i < 3; ++i)
    if (!interval_valid(before_entity->position_m[i]) ||
        (after_entity && !interval_valid(after_entity->position_m[i])))
      return invalid;

  auto staged = std::unique_ptr<wm_observed_receding_horizon_feedback_certificate>(
      new (std::nothrow) wm_observed_receding_horizon_feedback_certificate{});
  if (!staged) return invalid;
  auto& c = *staged;
  c.struct_size = sizeof(c);
  c.abi_version = 230;
  c.accepted = 1;
  c.revision = request->revision;
  c.goal_valid = c.proposal_lineage_valid = c.prior_memory_lineage_valid = 1;
  c.next_memory_lineage_valid = c.temporal_order_valid = 1;
  c.action_schema_match = 1;
  c.action_attempt_reported = outcome.attempted;
  c.action_measurement_reported = outcome.measured;
  c.action_completion_reported = outcome.completed;
  c.evidence_hash = request->evidence_hash;
  c.feedback_id = request->feedback_id;
  c.provenance_hash = request->provenance_hash;
  c.goal_identity = request->expected_goal_identity;
  c.goal_id = request->goal->goal_id;
  c.proposal_identity = request->expected_proposal_identity;
  c.proposal_id = request->proposal->proposal_id;
  c.prior_memory_identity = request->expected_prior_memory_identity;
  c.next_memory_identity = request->expected_next_memory_identity;
  c.prior_world_id = before_world.world_state_id;
  c.next_world_id = after_world.world_state_id;
  c.selected_action_id = request->proposal->selected_action_id;
  c.observed_action_identity = outcome.observed_action_identity;
  c.observed_action_id = outcome.observed_action->action_id;
  c.outcome_identity = request->expected_outcome_identity;
  c.prior_tick = before_world.observation_tick;
  c.next_tick = after_world.observation_tick;
  c.before_goal_distance_m = distance(*before_entity, *request->goal);
  const bool fresh_target = after_entity && after_entity->observed == 1 &&
      after_entity->lifecycle == WM_UNIFIED_ENTITY_ACTIVE &&
      after_entity->last_observed_tick == after_world.observation_tick;
  c.target_freshly_observed = fresh_target;
  if (!outcome.attempted || !outcome.measured || !outcome.completed) {
    c.status = c.decision = WM_FEEDBACK_DECISION_ABSTAINED;
    c.abstained = 1;
    c.abstention_reason = WM_FEEDBACK_ABSTAIN_ACTION_UNOBSERVED;
  } else if (!fresh_target) {
    c.status = c.decision = WM_FEEDBACK_DECISION_ABSTAINED;
    c.abstained = 1;
    c.abstention_reason = WM_FEEDBACK_ABSTAIN_TARGET_UNOBSERVED;
  } else {
    c.after_goal_distance_m = distance(*after_entity, *request->goal);
    c.observed_progress_m = {
        c.before_goal_distance_m.lower - c.after_goal_distance_m.upper,
        c.before_goal_distance_m.nominal - c.after_goal_distance_m.nominal,
        c.before_goal_distance_m.upper - c.after_goal_distance_m.lower};
    const double upper_improvement =
        c.before_goal_distance_m.upper - c.after_goal_distance_m.upper;
    if (c.after_goal_distance_m.upper <= request->goal->tolerance_m) {
      c.status = c.decision = WM_FEEDBACK_DECISION_GOAL_REACHED;
      c.goal_within_tolerance = 1;
    } else if (upper_improvement >= request->minimum_progress_m) {
      c.status = c.decision = WM_FEEDBACK_DECISION_PROGRESS_REPLAN;
      c.observed_progress = 1;
      c.replan_required = 1;
    } else if (upper_improvement < 0) {
      c.status = c.decision = WM_FEEDBACK_DECISION_DIVERGED_REPLAN;
      c.observed_divergence = 1;
      c.replan_required = 1;
    } else {
      c.status = c.decision = WM_FEEDBACK_DECISION_NO_PROGRESS_REPLAN;
      c.replan_required = 1;
    }
  }
  struct InputIdentity {
    uint64_t goal, proposal, before, after, outcome, feedback;
  } identity{c.goal_identity, c.proposal_identity, c.prior_memory_identity,
             c.next_memory_identity, c.outcome_identity, c.feedback_id};
  c.input_content_identity = content_id(&identity, sizeof(identity));
  wm_observed_receding_horizon_feedback_summary summary{};
  summarize(c, summary);
  std::memcpy(output, &c, sizeof(c));
  std::memcpy(output_summary, &summary, sizeof(summary));
  return 0;
}
