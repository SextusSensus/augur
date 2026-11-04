#include "worldmodel_goal_conditioned_minimax_action.h"

#include <cmath>
#include <cstdio>
#include <cstring>
#include <utility>

namespace {
uint64_t id(const void* value, size_t size) {
  return wm_certificate_content_id(
      static_cast<const unsigned char*>(value), size);
}
wm_unified_interval interval(double lower, double nominal, double upper) {
  return {lower, nominal, upper};
}
void action(wm_observed_transition_action& value, uint64_t action_id,
            double velocity) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 128;
  value.proposal_only = 1;
  value.action_revision = 1;
  value.source_kind = WM_TRANSITION_ACTION_COMMANDED;
  value.channel_count = 1;
  value.action_evidence_hash = 100 + action_id;
  value.action_id = action_id;
  value.action_provenance_hash = 200 + action_id;
  value.candidate_id = 300 + action_id;
  value.embodiment_id = 17;
  value.action_space_id = 18;
  value.clock_domain_id = 20;
  value.interval_start_tick = 10;
  value.interval_end_tick = 20;
  value.axis_ids[0] = 1;
  value.axis_units[0] = WM_STATE_UNIT_METER_PER_SECOND;
  value.values[0] = value.lower_bounds[0] = value.upper_bounds[0] = velocity;
}
void candidate(wm_memory_conditioned_transition_certificate& value,
               const wm_observed_transition_action& action_value,
               uint64_t cycle_id, wm_unified_interval first,
               wm_unified_interval second, uint32_t alternatives = 2) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 228;
  value.accepted = value.complete = 1;
  value.status = WM_MEMORY_CONDITIONED_TRANSITION_COMPLETE;
  value.revision = 1;
  value.memory_lineage_valid = value.memory_world_identity_valid = 1;
  value.memory_is_observation_anchor = value.prediction_hypotheses_only = 1;
  value.observation_required_for_memory_update = 1;
  value.alternative_count = alternatives;
  value.probability_envelope_valid = 1;
  value.canonical_order = value.memory_input_immutable = 1;
  value.evidence_hash = 400 + cycle_id;
  value.cycle_id = cycle_id;
  value.provenance_hash = 500 + cycle_id;
  value.memory_certificate_identity = 600;
  value.memory_world_identity = 601;
  value.memory_world_id = 602;
  value.action_identity = id(&action_value, sizeof(action_value));
  value.action_id = action_value.action_id;
  value.timing_identity = 603;
  value.timing_id = 604;
  auto& transition = value.transition;
  transition.struct_size = sizeof(transition);
  transition.abi_version = 226;
  transition.accepted = transition.complete = 1;
  transition.status = WM_UNIFIED_TRANSITION_COMPLETE;
  transition.revision = 1;
  transition.alternative_count = alternatives;
  transition.probability_envelope_valid = 1;
  transition.canonical_order = 1;
  transition.input_world_identity = value.memory_world_identity;
  transition.input_world_id = value.memory_world_id;
  transition.action_identity = value.action_identity;
  transition.action_id = value.action_id;
  transition.timing_identity = value.timing_identity;
  transition.timing_id = value.timing_id;
  for (uint32_t i = 0; i < alternatives; ++i) {
    auto& alternative = transition.alternatives[i];
    alternative.struct_size = sizeof(alternative);
    alternative.abi_version = 226;
    alternative.alternative_index = i;
    alternative.provider_kind = WM_UNIFIED_PROVIDER_LEARNED;
    alternative.complete_next_world = 1;
    alternative.alternative_id = cycle_id * 10 + i + 1;
    alternative.provider_id = 700;
    alternative.provider_result_id = 701;
    alternative.provenance_hash = 702 + i;
    alternative.probability = alternatives == 1
                                  ? interval(1, 1, 1)
                                  : interval(0.3, 0.5, 0.7);
    alternative.epistemic_uncertainty = interval(0, 0.1, 0.2);
    alternative.aleatoric_uncertainty = interval(0, 0.1, 0.2);
    auto& world = alternative.next_world;
    world.struct_size = sizeof(world);
    world.abi_version = 226;
    world.proposal_only = 1;
    world.revision = 2;
    world.entity_count = 1;
    world.canonical_order = 1;
    world.evidence_hash = 800 + i;
    world.world_state_id = 810 + i;
    world.provenance_hash = 820 + i;
    world.sealing_identity = 830 + i;
    world.live_state_identity = 15;
    world.model_id = 16;
    world.embodiment_id = 17;
    world.action_space_id = 18;
    world.canonical_frame_id = 19;
    world.clock_domain_id = 20;
    world.observation_tick = 20;
    auto& entity = world.entities[0];
    entity.struct_size = sizeof(entity);
    entity.abi_version = 226;
    entity.entity_kind = WM_UNIFIED_ENTITY_RIGID_OBJECT;
    entity.lifecycle = WM_UNIFIED_ENTITY_ACTIVE;
    entity.geometry_kind = WM_UNIFIED_GEOMETRY_BOX;
    entity.entity_id = 200;
    entity.canonical_frame_id = 19;
    entity.position_m[0] = i ? second : first;
    entity.position_m[1] = entity.position_m[2] = interval(0, 0, 0);
  }
  value.transition_content_identity = id(&transition, sizeof(transition));
}
void goal(wm_physical_goal_specification& value) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 229;
  value.proposal_only = 1;
  value.revision = 1;
  value.goal_kind = WM_GOAL_KIND_ENTITY_POSITION;
  value.active_component_mask = 1;
  value.evidence_hash = 901;
  value.goal_id = 902;
  value.provenance_hash = 903;
  value.target_entity_id = 200;
  value.canonical_frame_id = 19;
  value.cost_semantics_id = 904;
  value.target_position_m[0] = interval(5, 5, 5);
  value.target_position_m[1] = value.target_position_m[2] = interval(0, 0, 0);
  value.component_weights[0] = 1;
  value.tolerance_m = 0.6;
}
void request(wm_goal_conditioned_minimax_action_request& value,
             const wm_physical_goal_specification& goal_value,
             wm_memory_conditioned_transition_certificate* candidates,
             wm_observed_transition_action* actions, uint32_t count) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 229;
  value.proposal_only = 1;
  value.revision = 1;
  value.candidate_count = count;
  value.evidence_hash = 1001;
  value.proposal_id = 1002;
  value.provenance_hash = 1003;
  value.sealing_identity = 1004;
  value.goal = &goal_value;
  value.expected_goal_identity = id(&goal_value, sizeof(goal_value));
  for (uint32_t i = 0; i < count; ++i) {
    value.candidates[i] = &candidates[i];
    value.actions[i] = &actions[i];
    value.expected_candidate_identities[i] = id(&candidates[i], sizeof(candidates[i]));
    value.expected_action_identities[i] = id(&actions[i], sizeof(actions[i]));
  }
}
}

int main() {
  auto goals = new wm_physical_goal_specification{};
  auto actions = new wm_observed_transition_action[3]{};
  auto candidates = new wm_memory_conditioned_transition_certificate[3]{};
  auto query = new wm_goal_conditioned_minimax_action_request{};
  auto output = new wm_goal_conditioned_minimax_action_certificate{};
  auto replay = new wm_goal_conditioned_minimax_action_certificate{};
  auto summary = new wm_goal_conditioned_minimax_action_summary{};
  auto replay_summary = new wm_goal_conditioned_minimax_action_summary{};
  goal(*goals);
  action(actions[0], 101, 1);
  action(actions[1], 102, 2);
  action(actions[2], 103, 3);
  candidate(candidates[0], actions[0], 201, interval(4, 4, 4),
            interval(4, 4, 4));
  candidate(candidates[1], actions[1], 202, interval(4.5, 5, 5.5),
            interval(5, 5, 5));
  candidate(candidates[2], actions[2], 203, interval(7, 7, 7),
            interval(7, 7, 7));
  request(*query, *goals, candidates, actions, 3);
  if (wm_propose_goal_conditioned_minimax_action(query, output, summary) ||
      !output->proposed || output->abstained ||
      output->selected_action_id != 102 ||
      output->selected_action.action_id != 102 ||
      std::abs(output->selected_robust_terminal_distance_m.upper - 0.5) > 1e-12 ||
      !output->selected_within_tolerance ||
      !output->finite_candidate_minimax_proven ||
      output->candidate_set_complete || output->global_action_optimality_proven ||
      output->long_horizon_planning_performed || !output->action_selection_performed ||
      output->policy_authorized || output->safety_authorized ||
      output->execution_authorized)
    return 1;
  if (wm_propose_goal_conditioned_minimax_action(query, replay, replay_summary) ||
      std::memcmp(output, replay, sizeof(*output)) ||
      std::memcmp(summary, replay_summary, sizeof(*summary)))
    return 2;

  std::swap(query->candidates[0], query->candidates[2]);
  std::swap(query->actions[0], query->actions[2]);
  std::swap(query->expected_candidate_identities[0],
            query->expected_candidate_identities[2]);
  std::swap(query->expected_action_identities[0],
            query->expected_action_identities[2]);
  if (wm_propose_goal_conditioned_minimax_action(query, replay, replay_summary) ||
      std::memcmp(output, replay, sizeof(*output)) ||
      std::memcmp(summary, replay_summary, sizeof(*summary)))
    return 3;

  candidate(candidates[0], actions[0], 201, interval(3, 5, 7),
            interval(3, 5, 7));
  candidate(candidates[1], actions[1], 202, interval(4, 4, 4),
            interval(4, 4, 4));
  request(*query, *goals, candidates, actions, 2);
  if (wm_propose_goal_conditioned_minimax_action(query, output, summary) ||
      output->selected_action_id != 102 ||
      output->receipts[0].robust_terminal_distance_m.upper != 2 ||
      output->receipts[1].robust_terminal_distance_m.upper != 1)
    return 4;

  candidate(candidates[0], actions[0], 201, interval(4, 4, 4),
            interval(4, 4, 4));
  candidate(candidates[1], actions[1], 202, interval(6, 6, 6),
            interval(6, 6, 6));
  request(*query, *goals, candidates, actions, 2);
  if (wm_propose_goal_conditioned_minimax_action(query, output, summary) ||
      output->proposed || !output->abstained || output->minimax_tie_count != 2 ||
      output->abstention_reason != WM_GOAL_MINIMAX_ABSTAIN_NONUNIQUE ||
      output->selected_action_id || output->action_selection_performed)
    return 5;

  candidates[1].transition.alternatives[1].next_world.entities[0].entity_id = 999;
  candidates[1].transition_content_identity =
      id(&candidates[1].transition, sizeof(candidates[1].transition));
  request(*query, *goals, candidates, actions, 2);
  if (wm_propose_goal_conditioned_minimax_action(query, output, summary) ||
      !output->abstained ||
      output->abstention_reason != WM_GOAL_MINIMAX_ABSTAIN_TARGET_MISSING)
    return 6;

  candidate(candidates[1], actions[1], 202, interval(6, 6, 6),
            interval(6, 6, 6));
  candidates[1].memory_world_id = 999;
  candidates[1].transition.input_world_id = 999;
  candidates[1].transition_content_identity =
      id(&candidates[1].transition, sizeof(candidates[1].transition));
  request(*query, *goals, candidates, actions, 2);
  const auto output_before = *output;
  const auto summary_before = *summary;
  if (wm_propose_goal_conditioned_minimax_action(query, output, summary) == 0 ||
      std::memcmp(output, &output_before, sizeof(*output)) ||
      std::memcmp(summary, &summary_before, sizeof(*summary)))
    return 7;

  candidate(candidates[1], actions[1], 202, interval(6, 6, 6),
            interval(6, 6, 6));
  request(*query, *goals, candidates, actions, 2);
  ++query->expected_candidate_identities[0];
  if (wm_propose_goal_conditioned_minimax_action(query, output, summary) == 0 ||
      std::memcmp(output, &output_before, sizeof(*output)) ||
      std::memcmp(summary, &summary_before, sizeof(*summary)))
    return 8;

  alignas(wm_goal_conditioned_minimax_action_certificate)
      unsigned char storage[sizeof(wm_goal_conditioned_minimax_action_certificate)]{};
  if (wm_propose_goal_conditioned_minimax_action(
          query, reinterpret_cast<wm_goal_conditioned_minimax_action_certificate*>(storage),
          reinterpret_cast<wm_goal_conditioned_minimax_action_summary*>(storage)) != 7)
    return 9;

  delete goals;
  delete[] actions;
  delete[] candidates;
  delete query;
  delete output;
  delete replay;
  delete summary;
  delete replay_summary;
  std::puts("ABI229 goal-conditioned finite minimax action: valid");
  return 0;
}
