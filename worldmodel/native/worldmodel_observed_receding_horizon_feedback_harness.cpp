#include "worldmodel_observed_receding_horizon_feedback.h"

#include <cmath>
#include <cstdio>
#include <cstring>

namespace {
uint64_t id(const void* value, size_t size) {
  return wm_certificate_content_id(
      static_cast<const unsigned char*>(value), size);
}
wm_unified_interval exact(double value) { return {value, value, value}; }
void goal(wm_physical_goal_specification& value) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 229;
  value.proposal_only = 1;
  value.revision = 1;
  value.goal_kind = WM_GOAL_KIND_ENTITY_POSITION;
  value.active_component_mask = 1;
  value.evidence_hash = 11;
  value.goal_id = 12;
  value.provenance_hash = 13;
  value.target_entity_id = 200;
  value.canonical_frame_id = 19;
  value.cost_semantics_id = 14;
  value.target_position_m[0] = exact(10);
  value.target_position_m[1] = value.target_position_m[2] = exact(0);
  value.component_weights[0] = 1;
  value.tolerance_m = 0.5;
}
void memory(wm_persistent_world_memory_certificate& value, uint64_t update_id,
            uint64_t world_id, uint64_t tick, double position, bool observed) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 227;
  value.accepted = value.complete = 1;
  value.status = WM_PERSISTENT_WORLD_MEMORY_COMPLETE;
  value.revision = static_cast<uint32_t>(tick);
  value.prior_lineage_valid = value.ingress_lineage_valid = 1;
  value.endpoint_integrity = value.permutation_invariant = 1;
  value.atomic_update = value.explicit_association_only = 1;
  value.evidence_hash = 20 + tick;
  value.update_id = update_id;
  value.provenance_hash = 30 + tick;
  value.prior_world_identity = 40 + tick;
  value.ingress_identity = 50 + tick;
  auto& world = value.world;
  world.struct_size = sizeof(world);
  world.abi_version = 226;
  world.proposal_only = 1;
  world.revision = static_cast<uint32_t>(tick);
  world.entity_count = 1;
  world.canonical_order = 1;
  world.evidence_hash = 60 + tick;
  world.world_state_id = world_id;
  world.provenance_hash = 70 + tick;
  world.sealing_identity = 80 + tick;
  world.live_state_identity = 15;
  world.model_id = 16;
  world.embodiment_id = 17;
  world.action_space_id = 18;
  world.canonical_frame_id = 19;
  world.clock_domain_id = 20;
  world.observation_tick = tick;
  auto& entity = world.entities[0];
  entity.struct_size = sizeof(entity);
  entity.abi_version = 226;
  entity.entity_kind = WM_UNIFIED_ENTITY_RIGID_OBJECT;
  entity.lifecycle = observed ? WM_UNIFIED_ENTITY_ACTIVE
                              : WM_UNIFIED_ENTITY_OCCLUDED;
  entity.geometry_kind = WM_UNIFIED_GEOMETRY_BOX;
  entity.observed = observed ? 1u : 0u;
  entity.persisted = observed ? 0u : 1u;
  entity.entity_id = 200;
  entity.canonical_frame_id = 19;
  entity.last_observed_tick = observed ? tick : tick - 1;
  entity.position_m[0] = exact(position);
  entity.position_m[1] = entity.position_m[2] = exact(0);
  value.output_world_identity = id(&world, sizeof(world));
}
void commanded(wm_observed_transition_action& value) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 128;
  value.proposal_only = 1;
  value.action_revision = 1;
  value.source_kind = WM_TRANSITION_ACTION_COMMANDED;
  value.channel_count = 1;
  value.action_evidence_hash = 91;
  value.action_id = 92;
  value.action_provenance_hash = 93;
  value.candidate_id = 94;
  value.embodiment_id = 17;
  value.action_space_id = 18;
  value.clock_domain_id = 20;
  value.interval_start_tick = 10;
  value.interval_end_tick = 20;
  value.axis_ids[0] = 1;
  value.axis_units[0] = WM_STATE_UNIT_METER_PER_SECOND;
  value.values[0] = value.lower_bounds[0] = value.upper_bounds[0] = 2;
}
void proposal(wm_goal_conditioned_minimax_action_certificate& value,
              const wm_physical_goal_specification& goal_value,
              const wm_persistent_world_memory_certificate& prior,
              const wm_observed_transition_action& action) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 229;
  value.accepted = value.proposed = 1;
  value.status = WM_GOAL_MINIMAX_PROPOSED;
  value.revision = 1;
  value.candidate_count = value.minimax_tie_count = 1;
  value.goal_valid = value.common_memory_anchor = 1;
  value.all_alternatives_evaluated = value.exact_tie_abstention = 1;
  value.finite_candidate_minimax_proven = value.action_selection_performed = 1;
  value.evidence_hash = 101;
  value.proposal_id = 102;
  value.provenance_hash = 103;
  value.goal_identity = id(&goal_value, sizeof(goal_value));
  value.goal_id = goal_value.goal_id;
  value.target_entity_id = goal_value.target_entity_id;
  value.memory_certificate_identity = id(&prior, sizeof(prior));
  value.memory_world_identity = prior.output_world_identity;
  value.memory_world_id = prior.world.world_state_id;
  value.selected_cycle_id = 104;
  value.selected_action_id = action.action_id;
  value.selected_action_identity = id(&action, sizeof(action));
  value.selected_action = action;
}
void outcome(wm_receding_horizon_action_outcome_evidence& value,
             wm_observed_transition_action& observed,
             const wm_goal_conditioned_minimax_action_certificate& proposal_value,
             bool complete) {
  observed = proposal_value.selected_action;
  observed.source_kind = WM_TRANSITION_ACTION_MEASURED;
  observed.action_id = 192;
  observed.action_evidence_hash = 191;
  observed.action_provenance_hash = 193;
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 230;
  value.proposal_only = 1;
  value.revision = 1;
  value.source_kind = observed.source_kind;
  value.attempted = value.measured = value.completed = complete ? 1u : 0u;
  value.evidence_hash = 201;
  value.outcome_id = 202;
  value.provenance_hash = 203;
  value.proposed_action_identity = proposal_value.selected_action_identity;
  value.observed_action_identity = id(&observed, sizeof(observed));
  value.interval_start_tick = observed.interval_start_tick;
  value.interval_end_tick = observed.interval_end_tick;
  value.observed_action = &observed;
}
void request(wm_observed_receding_horizon_feedback_request& value,
             const wm_physical_goal_specification& goal_value,
             const wm_goal_conditioned_minimax_action_certificate& proposal_value,
             const wm_persistent_world_memory_certificate& prior,
             const wm_persistent_world_memory_certificate& next,
             const wm_receding_horizon_action_outcome_evidence& outcome_value) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 230;
  value.proposal_only = 1;
  value.revision = 1;
  value.evidence_hash = 211;
  value.feedback_id = 212;
  value.provenance_hash = 213;
  value.sealing_identity = 214;
  value.minimum_progress_m = 1;
  value.goal = &goal_value;
  value.proposal = &proposal_value;
  value.prior_memory = &prior;
  value.next_memory = &next;
  value.outcome = &outcome_value;
  value.expected_goal_identity = id(&goal_value, sizeof(goal_value));
  value.expected_proposal_identity = id(&proposal_value, sizeof(proposal_value));
  value.expected_prior_memory_identity = id(&prior, sizeof(prior));
  value.expected_next_memory_identity = id(&next, sizeof(next));
  value.expected_outcome_identity = id(&outcome_value, sizeof(outcome_value));
}
}

int main() {
  auto goal_value = new wm_physical_goal_specification{};
  auto prior = new wm_persistent_world_memory_certificate{};
  auto next = new wm_persistent_world_memory_certificate{};
  auto command = new wm_observed_transition_action{};
  auto observed = new wm_observed_transition_action{};
  auto proposal_value = new wm_goal_conditioned_minimax_action_certificate{};
  auto outcome_value = new wm_receding_horizon_action_outcome_evidence{};
  auto query = new wm_observed_receding_horizon_feedback_request{};
  auto result = new wm_observed_receding_horizon_feedback_certificate{};
  auto replay = new wm_observed_receding_horizon_feedback_certificate{};
  auto summary = new wm_observed_receding_horizon_feedback_summary{};
  auto replay_summary = new wm_observed_receding_horizon_feedback_summary{};
  goal(*goal_value);
  memory(*prior, 301, 302, 10, 0, true);
  commanded(*command);
  proposal(*proposal_value, *goal_value, *prior, *command);
  outcome(*outcome_value, *observed, *proposal_value, true);
  memory(*next, 303, 304, 20, 4, true);
  request(*query, *goal_value, *proposal_value, *prior, *next, *outcome_value);
  if (wm_evaluate_observed_receding_horizon_feedback(query, result, summary) ||
      result->decision != WM_FEEDBACK_DECISION_PROGRESS_REPLAN ||
      !result->observed_progress || !result->replan_required ||
      result->after_goal_distance_m.upper != 6 ||
      result->observed_progress_m.nominal != 4 ||
      result->causal_attribution_proven || result->physical_execution_proven ||
      result->closed_loop_convergence_proven || result->execution_authorized)
    return 1;
  if (wm_evaluate_observed_receding_horizon_feedback(
          query, replay, replay_summary) ||
      std::memcmp(result, replay, sizeof(*result)) ||
      std::memcmp(summary, replay_summary, sizeof(*summary)))
    return 2;

  memory(*next, 303, 305, 20, 9.8, true);
  request(*query, *goal_value, *proposal_value, *prior, *next, *outcome_value);
  if (wm_evaluate_observed_receding_horizon_feedback(query, result, summary) ||
      result->decision != WM_FEEDBACK_DECISION_GOAL_REACHED ||
      !result->goal_within_tolerance || result->replan_required ||
      result->task_success_proven)
    return 3;

  memory(*next, 303, 306, 20, 0.5, true);
  request(*query, *goal_value, *proposal_value, *prior, *next, *outcome_value);
  if (wm_evaluate_observed_receding_horizon_feedback(query, result, summary) ||
      result->decision != WM_FEEDBACK_DECISION_NO_PROGRESS_REPLAN ||
      !result->replan_required || result->observed_progress)
    return 4;

  memory(*next, 303, 307, 20, -1, true);
  request(*query, *goal_value, *proposal_value, *prior, *next, *outcome_value);
  if (wm_evaluate_observed_receding_horizon_feedback(query, result, summary) ||
      result->decision != WM_FEEDBACK_DECISION_DIVERGED_REPLAN ||
      !result->observed_divergence || !result->replan_required)
    return 5;

  outcome(*outcome_value, *observed, *proposal_value, false);
  memory(*next, 303, 308, 20, 4, true);
  request(*query, *goal_value, *proposal_value, *prior, *next, *outcome_value);
  if (wm_evaluate_observed_receding_horizon_feedback(query, result, summary) ||
      result->decision != WM_FEEDBACK_DECISION_ABSTAINED ||
      result->abstention_reason != WM_FEEDBACK_ABSTAIN_ACTION_UNOBSERVED)
    return 6;

  outcome(*outcome_value, *observed, *proposal_value, true);
  memory(*next, 303, 309, 20, 4, false);
  request(*query, *goal_value, *proposal_value, *prior, *next, *outcome_value);
  if (wm_evaluate_observed_receding_horizon_feedback(query, result, summary) ||
      result->abstention_reason != WM_FEEDBACK_ABSTAIN_TARGET_UNOBSERVED)
    return 7;

  memory(*next, 303, 310, 20, 4, true);
  request(*query, *goal_value, *proposal_value, *prior, *next, *outcome_value);
  const auto result_before = *result;
  const auto summary_before = *summary;
  ++query->expected_next_memory_identity;
  if (wm_evaluate_observed_receding_horizon_feedback(query, result, summary) == 0 ||
      std::memcmp(result, &result_before, sizeof(*result)) ||
      std::memcmp(summary, &summary_before, sizeof(*summary)))
    return 8;
  query->expected_next_memory_identity = id(next, sizeof(*next));
  observed->interval_end_tick = 21;
  outcome_value->observed_action_identity = id(observed, sizeof(*observed));
  outcome_value->interval_end_tick = 21;
  query->expected_outcome_identity = id(outcome_value, sizeof(*outcome_value));
  if (wm_evaluate_observed_receding_horizon_feedback(query, result, summary) == 0 ||
      std::memcmp(result, &result_before, sizeof(*result)) ||
      std::memcmp(summary, &summary_before, sizeof(*summary)))
    return 9;

  alignas(wm_observed_receding_horizon_feedback_certificate)
      unsigned char storage[sizeof(wm_observed_receding_horizon_feedback_certificate)]{};
  if (wm_evaluate_observed_receding_horizon_feedback(
          query,
          reinterpret_cast<wm_observed_receding_horizon_feedback_certificate*>(storage),
          reinterpret_cast<wm_observed_receding_horizon_feedback_summary*>(storage)) != 7)
    return 10;
  delete goal_value; delete prior; delete next; delete command; delete observed;
  delete proposal_value; delete outcome_value; delete query; delete result;
  delete replay; delete summary; delete replay_summary;
  std::puts("ABI230 observed receding-horizon feedback: valid");
  return 0;
}

