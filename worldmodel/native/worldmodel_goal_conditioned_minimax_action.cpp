#include "worldmodel_goal_conditioned_minimax_action.h"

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
bool candidate_valid(
    const wm_memory_conditioned_transition_certificate& candidate) {
  return candidate.struct_size == sizeof(candidate) &&
         candidate.abi_version == 228 && candidate.accepted == 1 &&
         candidate.status == WM_MEMORY_CONDITIONED_TRANSITION_COMPLETE &&
         candidate.complete == 1 && candidate.abstained == 0 &&
         candidate.abstention_reason == 0 && candidate.revision != 0 &&
         candidate.memory_lineage_valid == 1 &&
         candidate.memory_world_identity_valid == 1 &&
         candidate.memory_is_observation_anchor == 1 &&
         candidate.prediction_hypotheses_only == 1 &&
         candidate.prediction_committed_to_memory == 0 &&
         candidate.observation_required_for_memory_update == 1 &&
         candidate.alternative_count > 0 &&
         candidate.alternative_count <= WM_UNIFIED_WORLD_MAX_ALTERNATIVES &&
         candidate.alternative_count == candidate.transition.alternative_count &&
         candidate.probability_envelope_valid == 1 &&
         candidate.canonical_order == 1 && candidate.memory_input_immutable == 1 &&
         candidate.alternative_selected == 0 &&
         candidate.planning_performed == 0 && candidate.policy_authorized == 0 &&
         candidate.controller_authorized == 0 && candidate.collision_free == 0 &&
         candidate.safety_authorized == 0 && candidate.hardware_approved == 0 &&
         candidate.deployment_authorized == 0 && candidate.runtime_active == 0 &&
         candidate.execution_authorized == 0 &&
         candidate.perception_performed == 0 &&
         candidate.image_processing_used == 0 &&
         candidate.video_processing_used == 0 &&
         candidate.world_generation_used == 0 && candidate.reserved0 == 0 &&
         candidate.evidence_hash != 0 && candidate.cycle_id != 0 &&
         candidate.provenance_hash != 0 &&
         candidate.memory_certificate_identity != 0 &&
         candidate.memory_world_identity != 0 && candidate.memory_world_id != 0 &&
         candidate.action_identity != 0 && candidate.action_id != 0 &&
         candidate.timing_identity != 0 && candidate.timing_id != 0 &&
         candidate.transition_content_identity ==
             content_id(&candidate.transition, sizeof(candidate.transition)) &&
         candidate.transition.struct_size == sizeof(candidate.transition) &&
         candidate.transition.abi_version == 226 &&
         candidate.transition.accepted == 1 &&
         candidate.transition.status == WM_UNIFIED_TRANSITION_COMPLETE &&
         candidate.transition.complete == 1 &&
         candidate.transition.abstained == 0 &&
         candidate.transition.abstention_reason == 0 &&
         candidate.transition.probability_envelope_valid == 1 &&
         candidate.transition.canonical_order == 1 &&
         candidate.transition.planning_performed == 0 &&
         candidate.transition.policy_authorized == 0 &&
         candidate.transition.controller_authorized == 0 &&
         candidate.transition.collision_free == 0 &&
         candidate.transition.safety_authorized == 0 &&
         candidate.transition.hardware_approved == 0 &&
         candidate.transition.deployment_authorized == 0 &&
         candidate.transition.runtime_active == 0 &&
         candidate.transition.execution_authorized == 0 &&
         candidate.transition.input_world_identity ==
             candidate.memory_world_identity &&
         candidate.transition.input_world_id == candidate.memory_world_id &&
         candidate.transition.action_identity == candidate.action_identity &&
         candidate.transition.action_id == candidate.action_id;
}
const wm_unified_world_entity* find_entity(
    const wm_unified_physical_world_state& world, uint64_t entity_id) {
  for (uint32_t i = 0; i < world.entity_count; ++i)
    if (world.entities[i].entity_id == entity_id) return &world.entities[i];
  return nullptr;
}
wm_unified_interval distance(const wm_unified_interval& state,
                             const wm_unified_interval& goal) {
  double lower = 0;
  if (state.upper < goal.lower) lower = goal.lower - state.upper;
  else if (goal.upper < state.lower) lower = state.lower - goal.upper;
  const double nominal = std::abs(state.nominal - goal.nominal);
  const double upper = std::max(std::abs(state.lower - goal.upper),
                                std::abs(state.upper - goal.lower));
  return {lower, nominal, upper};
}
void summarize(const wm_goal_conditioned_minimax_action_certificate& certificate,
               wm_goal_conditioned_minimax_action_summary& summary) {
  std::memset(&summary, 0, sizeof(summary));
  summary.struct_size = sizeof(summary);
  summary.abi_version = 229;
  summary.status = certificate.status;
  summary.accepted = certificate.accepted;
  summary.proposed = certificate.proposed;
  summary.abstained = certificate.abstained;
  summary.abstention_reason = certificate.abstention_reason;
  summary.proposal_only = 1;
  summary.candidate_count = certificate.candidate_count;
  summary.minimax_tie_count = certificate.minimax_tie_count;
  summary.selected_within_tolerance = certificate.selected_within_tolerance;
  summary.action_selection_performed = certificate.action_selection_performed;
  summary.execution_authorized = certificate.execution_authorized;
  summary.proposal_id = certificate.proposal_id;
  summary.goal_id = certificate.goal_id;
  summary.target_entity_id = certificate.target_entity_id;
  summary.selected_action_id = certificate.selected_action_id;
  summary.memory_world_id = certificate.memory_world_id;
  summary.selected_robust_terminal_distance_m =
      certificate.selected_robust_terminal_distance_m;
}
struct Evaluated {
  wm_goal_minimax_candidate_receipt receipt{};
  const wm_observed_transition_action* action{};
};
}

extern "C" uint32_t wm_propose_goal_conditioned_minimax_action(
    const wm_goal_conditioned_minimax_action_request* request,
    wm_goal_conditioned_minimax_action_certificate* output,
    wm_goal_conditioned_minimax_action_summary* output_summary) {
  if (!request || !output || !output_summary || !request->goal) return invalid;
  if (request->struct_size != sizeof(*request) || request->abi_version != 229 ||
      request->proposal_only != 1 || !request->revision || request->reserved0 ||
      request->reserved1 || request->reserved2 || !request->evidence_hash ||
      !request->proposal_id || !request->provenance_hash ||
      !request->sealing_identity || !request->expected_goal_identity ||
      !request->candidate_count ||
      request->candidate_count > WM_GOAL_MINIMAX_MAX_CANDIDATES ||
      request->expected_goal_identity !=
          content_id(request->goal, sizeof(*request->goal)) ||
      !goal_valid(*request->goal))
    return invalid;
  if (overlaps(output, sizeof(*output), output_summary,
               sizeof(*output_summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(output_summary, sizeof(*output_summary), request,
               sizeof(*request)) ||
      overlaps(output, sizeof(*output), request->goal, sizeof(*request->goal)) ||
      overlaps(output_summary, sizeof(*output_summary), request->goal,
               sizeof(*request->goal)))
    return alias;
  for (uint32_t i = 0; i < request->candidate_count; ++i) {
    if (!request->candidates[i] || !request->actions[i] ||
        overlaps(output, sizeof(*output), request->candidates[i],
                 sizeof(*request->candidates[i])) ||
        overlaps(output_summary, sizeof(*output_summary), request->candidates[i],
                 sizeof(*request->candidates[i])) ||
        overlaps(output, sizeof(*output), request->actions[i],
                 sizeof(*request->actions[i])) ||
        overlaps(output_summary, sizeof(*output_summary), request->actions[i],
                 sizeof(*request->actions[i])))
      return request->candidates[i] && request->actions[i] ? alias : invalid;
    if (!candidate_valid(*request->candidates[i]) ||
        request->expected_candidate_identities[i] !=
            content_id(request->candidates[i], sizeof(*request->candidates[i])) ||
        request->expected_action_identities[i] !=
            content_id(request->actions[i], sizeof(*request->actions[i])) ||
        request->expected_action_identities[i] !=
            request->candidates[i]->action_identity ||
        request->actions[i]->action_id != request->candidates[i]->action_id)
      return invalid;
    for (uint32_t j = i + 1; j < request->candidate_count; ++j)
      if (request->candidates[j] && request->actions[j] &&
          (request->candidates[i]->action_id == request->candidates[j]->action_id ||
           request->candidates[i]->cycle_id == request->candidates[j]->cycle_id))
        return invalid;
  }
  for (uint32_t i = request->candidate_count;
       i < WM_GOAL_MINIMAX_MAX_CANDIDATES; ++i)
    if (request->candidates[i] || request->actions[i] ||
        request->expected_candidate_identities[i] ||
        request->expected_action_identities[i])
      return invalid;

  auto staged = std::unique_ptr<wm_goal_conditioned_minimax_action_certificate>(
      new (std::nothrow) wm_goal_conditioned_minimax_action_certificate{});
  if (!staged) return invalid;
  Evaluated evaluated[WM_GOAL_MINIMAX_MAX_CANDIDATES]{};
  bool target_missing = false;
  const auto& first = *request->candidates[0];
  for (uint32_t i = 0; i < request->candidate_count; ++i) {
    const auto& candidate = *request->candidates[i];
    if (candidate.memory_certificate_identity !=
            first.memory_certificate_identity ||
        candidate.memory_world_identity != first.memory_world_identity ||
        candidate.memory_world_id != first.memory_world_id)
      return invalid;
    auto& item = evaluated[i];
    item.action = request->actions[i];
    item.receipt.candidate_index = i;
    item.receipt.alternative_count = candidate.alternative_count;
    item.receipt.cycle_id = candidate.cycle_id;
    item.receipt.action_id = candidate.action_id;
    item.receipt.candidate_identity = request->expected_candidate_identities[i];
    item.receipt.action_identity = request->expected_action_identities[i];
    wm_unified_interval robust{0, 0, 0};
    for (uint32_t j = 0; j < candidate.alternative_count; ++j) {
      const auto& alternative = candidate.transition.alternatives[j];
      if (alternative.next_world.canonical_frame_id !=
          request->goal->canonical_frame_id)
        return invalid;
      const auto* entity = find_entity(alternative.next_world,
                                      request->goal->target_entity_id);
      if (!entity) {
        target_missing = true;
        continue;
      }
      item.receipt.target_present = 1;
      wm_unified_interval loss{0, 0, 0};
      for (uint32_t k = 0; k < 3; ++k) {
        if (!(request->goal->active_component_mask & (UINT32_C(1) << k)))
          continue;
        if (!interval_valid(entity->position_m[k])) return invalid;
        const auto component = distance(entity->position_m[k],
                                        request->goal->target_position_m[k]);
        loss.lower += request->goal->component_weights[k] * component.lower;
        loss.nominal += request->goal->component_weights[k] * component.nominal;
        loss.upper += request->goal->component_weights[k] * component.upper;
      }
      robust.lower = std::max(robust.lower, loss.lower);
      robust.nominal = std::max(robust.nominal, loss.nominal);
      if (j == 0 || loss.upper > robust.upper) {
        robust.upper = loss.upper;
        item.receipt.worst_alternative_id = alternative.alternative_id;
      }
    }
    item.receipt.robust_terminal_distance_m = robust;
    item.receipt.within_tolerance =
        item.receipt.target_present && robust.upper <= request->goal->tolerance_m;
  }
  std::sort(evaluated, evaluated + request->candidate_count,
            [](const Evaluated& left, const Evaluated& right) {
              return left.receipt.action_id < right.receipt.action_id;
            });
  for (uint32_t i = 0; i < request->candidate_count; ++i)
    evaluated[i].receipt.candidate_index = i;

  auto& certificate = *staged;
  certificate.struct_size = sizeof(certificate);
  certificate.abi_version = 229;
  certificate.accepted = 1;
  certificate.revision = request->revision;
  certificate.candidate_count = request->candidate_count;
  certificate.goal_valid = certificate.common_memory_anchor = 1;
  certificate.all_alternatives_evaluated = 1;
  certificate.exact_tie_abstention = 1;
  certificate.finite_candidate_minimax_proven = 1;
  certificate.evidence_hash = request->evidence_hash;
  certificate.proposal_id = request->proposal_id;
  certificate.provenance_hash = request->provenance_hash;
  certificate.goal_identity = request->expected_goal_identity;
  certificate.goal_id = request->goal->goal_id;
  certificate.target_entity_id = request->goal->target_entity_id;
  certificate.memory_certificate_identity = first.memory_certificate_identity;
  certificate.memory_world_identity = first.memory_world_identity;
  certificate.memory_world_id = first.memory_world_id;
  for (uint32_t i = 0; i < request->candidate_count; ++i)
    certificate.receipts[i] = evaluated[i].receipt;

  if (target_missing) {
    certificate.status = WM_GOAL_MINIMAX_ABSTAINED;
    certificate.abstained = 1;
    certificate.abstention_reason = WM_GOAL_MINIMAX_ABSTAIN_TARGET_MISSING;
  } else {
    double best = evaluated[0].receipt.robust_terminal_distance_m.upper;
    uint32_t best_index = 0;
    uint32_t ties = 1;
    for (uint32_t i = 1; i < request->candidate_count; ++i) {
      const double score = evaluated[i].receipt.robust_terminal_distance_m.upper;
      if (score < best) {
        best = score;
        best_index = i;
        ties = 1;
      } else if (score == best) {
        ++ties;
      }
    }
    certificate.minimax_tie_count = ties;
    if (ties != 1) {
      certificate.status = WM_GOAL_MINIMAX_ABSTAINED;
      certificate.abstained = 1;
      certificate.abstention_reason = WM_GOAL_MINIMAX_ABSTAIN_NONUNIQUE;
    } else {
      certificate.status = WM_GOAL_MINIMAX_PROPOSED;
      certificate.proposed = 1;
      certificate.action_selection_performed = 1;
      certificate.selected_candidate_index = best_index;
      certificate.selected_within_tolerance =
          evaluated[best_index].receipt.within_tolerance;
      certificate.selected_cycle_id = evaluated[best_index].receipt.cycle_id;
      certificate.selected_action_id = evaluated[best_index].receipt.action_id;
      certificate.selected_action_identity =
          evaluated[best_index].receipt.action_identity;
      certificate.selected_robust_terminal_distance_m =
          evaluated[best_index].receipt.robust_terminal_distance_m;
      certificate.selected_action = *evaluated[best_index].action;
    }
  }
  struct InputIdentity {
    uint64_t goal, memory, world, proposal;
    wm_goal_minimax_candidate_receipt
        receipts[WM_GOAL_MINIMAX_MAX_CANDIDATES];
  } identity{};
  identity.goal = certificate.goal_identity;
  identity.memory = certificate.memory_certificate_identity;
  identity.world = certificate.memory_world_identity;
  identity.proposal = certificate.proposal_id;
  std::memcpy(identity.receipts, certificate.receipts,
              sizeof(identity.receipts));
  certificate.input_content_identity = content_id(&identity, sizeof(identity));
  wm_goal_conditioned_minimax_action_summary summary{};
  summarize(certificate, summary);
  std::memcpy(output, &certificate, sizeof(certificate));
  std::memcpy(output_summary, &summary, sizeof(summary));
  return 0;
}
