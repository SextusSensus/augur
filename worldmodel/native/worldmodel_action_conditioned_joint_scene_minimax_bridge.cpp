#include "worldmodel_action_conditioned_joint_scene_minimax_bridge.h"

#include "worldmodel_certificate_arena.h"

#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>
#include <memory>

namespace {
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  return x < y ? y - x < an : x - y < bn;
}
uint64_t id(const void *value, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(value), size);
}
uint64_t minimax_id(const wm_joint_scene_minimax_action_certificate &certificate) {
  auto material = certificate;
  material.certificate_id = 0U;
  return id(&material, sizeof(material));
}
uint64_t coupled_id(
    const wm_action_conditioned_coupled_scene_certificate &certificate) {
  auto material = certificate;
  material.certificate_id = 0U;
  return id(&material, sizeof(material));
}
}  // namespace

extern "C" uint32_t wm_bridge_action_conditioned_joint_scene_minimax(
    const wm_action_coupled_minimax_bridge_request *request,
    wm_action_coupled_minimax_bridge_certificate *output,
    wm_action_coupled_minimax_bridge_summary *summary) {
  if (request == nullptr || output == nullptr || summary == nullptr ||
      request->minimax_request == nullptr ||
      request->minimax_certificate == nullptr ||
      request->coupled_request == nullptr ||
      request->coupled_certificate == nullptr)
    return 1U;
  if (overlaps(request, sizeof(*request), output, sizeof(*output)) ||
      overlaps(request, sizeof(*request), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), request->minimax_certificate,
               sizeof(*request->minimax_certificate)) ||
      overlaps(output, sizeof(*output), request->coupled_certificate,
               sizeof(*request->coupled_certificate)))
    return 7U;
  if (request->struct_size != sizeof(*request) ||
      request->abi_version != WM_ACTION_COUPLED_MINIMAX_BRIDGE_ABI_VERSION ||
      request->analysis_only != 1U || request->revision == 0U ||
      request->reserved0 != 0U || request->reserved1 != 0U ||
      request->reserved2 != 0U || request->reserved3 != 0U ||
      request->evidence_hash == 0U || request->request_id == 0U ||
      request->provenance_hash == 0U || request->sealing_identity == 0U ||
      request->expected_minimax_certificate_identity == 0U ||
      request->expected_coupled_certificate_identity == 0U ||
      request->target_object_entity_id == 0U || request->goal_frame_id == 0U ||
      !std::isfinite(request->goal_cost_weight) ||
      request->goal_cost_weight <= 0.0 ||
      !std::isfinite(request->cost_tie_tolerance) ||
      request->cost_tie_tolerance < 0.0)
    return 1U;
  uint32_t active_components = 0U;
  for (uint32_t axis = 0; axis < 3U; ++axis) {
    if (!std::isfinite(request->target_position_world_m[axis]) ||
        !std::isfinite(request->component_weights[axis]) ||
        request->component_weights[axis] < 0.0)
      return 1U;
    if (request->component_weights[axis] > 0.0) ++active_components;
  }
  if (active_components == 0U) return 1U;

  auto rebuilt_minimax =
      std::make_unique<wm_joint_scene_minimax_action_certificate>();
  auto rebuilt_minimax_summary =
      std::make_unique<wm_joint_scene_minimax_action_summary>();
  auto rebuilt_coupled =
      std::make_unique<wm_action_conditioned_coupled_scene_certificate>();
  auto rebuilt_coupled_summary =
      std::make_unique<wm_action_conditioned_coupled_scene_summary>();
  if (!rebuilt_minimax || !rebuilt_minimax_summary || !rebuilt_coupled ||
      !rebuilt_coupled_summary ||
      wm_select_joint_scene_minimax_action(
          request->minimax_request, rebuilt_minimax.get(),
          rebuilt_minimax_summary.get()) != 0U ||
      std::memcmp(rebuilt_minimax.get(), request->minimax_certificate,
                  sizeof(*rebuilt_minimax)) != 0 ||
      minimax_id(*rebuilt_minimax) != rebuilt_minimax->certificate_id ||
      request->expected_minimax_certificate_identity !=
          rebuilt_minimax->certificate_id ||
      wm_predict_action_conditioned_coupled_scene_transition(
          request->coupled_request, rebuilt_coupled.get(),
          rebuilt_coupled_summary.get()) != 0U ||
      std::memcmp(rebuilt_coupled.get(), request->coupled_certificate,
                  sizeof(*rebuilt_coupled)) != 0 ||
      coupled_id(*rebuilt_coupled) != rebuilt_coupled->certificate_id ||
      request->expected_coupled_certificate_identity !=
          rebuilt_coupled->certificate_id ||
      rebuilt_minimax->candidate_count != rebuilt_coupled->action_count ||
      rebuilt_minimax->candidate_count > WM_ACTION_COUPLED_MAX_ACTIONS ||
      request->goal_frame_id != rebuilt_coupled->world_frame_id ||
      request->target_object_entity_id != request->coupled_request->object.entity_id)
    return 1U;

  wm_action_coupled_minimax_bridge_certificate result{};
  result.struct_size = sizeof(result);
  result.abi_version = WM_ACTION_COUPLED_MINIMAX_BRIDGE_ABI_VERSION;
  result.accepted = 1U;
  result.status = WM_ACTION_COUPLED_MINIMAX_BRIDGE_COMPLETE;
  result.revision = request->revision;
  result.candidate_count = rebuilt_minimax->candidate_count;
  result.scene_count = rebuilt_minimax->scenario_count;
  result.lower_certificates_recomputed = 1U;
  result.complete_matrix_joined = 1U;
  result.causal_consequences_in_cost = 1U;
  result.worst_case_minimax_proven = 1U;
  result.evidence_hash = request->evidence_hash;
  result.request_id = request->request_id;
  result.provenance_hash = request->provenance_hash;
  result.minimax_certificate_identity = rebuilt_minimax->certificate_id;
  result.coupled_certificate_identity = rebuilt_coupled->certificate_id;

  for (uint32_t candidate = 0; candidate < result.candidate_count; ++candidate) {
    auto &receipt = result.candidates[candidate];
    receipt.candidate_index = candidate;
    receipt.scene_count = result.scene_count;
    receipt.action_id = rebuilt_minimax->candidates[candidate].action_candidate_id;
    const wm_action_coupled_transition_result *coupled = nullptr;
    for (uint32_t action = 0; action < rebuilt_coupled->action_count; ++action)
      if (rebuilt_coupled->results[action].action_id == receipt.action_id) {
        coupled = &rebuilt_coupled->results[action];
        break;
      }
    if (coupled == nullptr ||
        coupled->object_entity_id != request->target_object_entity_id)
      return 1U;
    receipt.coupled_transition_identity = coupled->transition_identity;
    for (uint32_t axis = 0; axis < 3U; ++axis)
      receipt.causal_goal_distance_m +=
          request->component_weights[axis] *
          std::abs(coupled->object_position_world_m[axis] -
                   request->target_position_world_m[axis]);
    receipt.robustly_admissible =
        coupled->status != WM_ACTION_COUPLED_UNRESOLVED;
    double worst_scene = -std::numeric_limits<double>::infinity();
    for (uint32_t scene = 0; scene < result.scene_count; ++scene) {
      const auto &cell =
          rebuilt_minimax->cells[candidate * result.scene_count + scene];
      if (cell.action_candidate_id != receipt.action_id ||
          cell.scenario_id == 0U)
        return 1U;
      if (!cell.admissible || !std::isfinite(cell.total_cost)) {
        receipt.robustly_admissible = 0U;
        continue;
      }
      ++receipt.admissible_scene_count;
      if (cell.total_cost > worst_scene) {
        worst_scene = cell.total_cost;
        receipt.worst_scenario_id = cell.scenario_id;
      }
    }
    if (receipt.robustly_admissible &&
        receipt.admissible_scene_count == result.scene_count) {
      receipt.worst_scene_cost = worst_scene;
      receipt.worst_total_cost =
          worst_scene + request->goal_cost_weight *
                            receipt.causal_goal_distance_m;
      ++result.robust_candidate_count;
    } else {
      receipt.robustly_admissible = 0U;
      receipt.worst_scenario_id = 0U;
    }
  }

  uint32_t best = UINT32_MAX;
  double best_cost = std::numeric_limits<double>::infinity();
  for (uint32_t candidate = 0; candidate < result.candidate_count; ++candidate) {
    const auto &receipt = result.candidates[candidate];
    if (!receipt.robustly_admissible) continue;
    if (receipt.worst_total_cost < best_cost - request->cost_tie_tolerance) {
      best = candidate;
      best_cost = receipt.worst_total_cost;
      result.minimax_tie_count = 1U;
    } else if (std::abs(receipt.worst_total_cost - best_cost) <=
               request->cost_tie_tolerance) {
      ++result.minimax_tie_count;
    }
  }
  if (best == UINT32_MAX) {
    result.abstained = 1U;
    result.abstention_reason =
        WM_ACTION_COUPLED_MINIMAX_BRIDGE_ABSTAIN_NO_ROBUST;
  } else if (result.minimax_tie_count != 1U) {
    result.abstained = 1U;
    result.abstention_reason =
        WM_ACTION_COUPLED_MINIMAX_BRIDGE_ABSTAIN_NONUNIQUE;
  } else {
    result.proposed = 1U;
    result.action_selection_performed = 1U;
    result.selected_action_id = result.candidates[best].action_id;
    result.worst_scenario_id = result.candidates[best].worst_scenario_id;
    result.selected_worst_total_cost = result.candidates[best].worst_total_cost;
  }
  struct input_material {
    uint64_t minimax, coupled, request_id, target;
    double goal[3], weights[3], goal_weight, tie;
  } input{result.minimax_certificate_identity,
          result.coupled_certificate_identity, result.request_id,
          request->target_object_entity_id, {}, {}, request->goal_cost_weight,
          request->cost_tie_tolerance};
  std::memcpy(input.goal, request->target_position_world_m, sizeof(input.goal));
  std::memcpy(input.weights, request->component_weights, sizeof(input.weights));
  result.input_content_identity = id(&input, sizeof(input));
  auto sealed = result;
  sealed.certificate_id = 0U;
  result.certificate_id = id(&sealed, sizeof(sealed));

  wm_action_coupled_minimax_bridge_summary result_summary{};
  result_summary.struct_size = sizeof(result_summary);
  result_summary.abi_version = WM_ACTION_COUPLED_MINIMAX_BRIDGE_ABI_VERSION;
  result_summary.status = result.status;
  result_summary.accepted = result.accepted;
  result_summary.proposed = result.proposed;
  result_summary.abstained = result.abstained;
  result_summary.abstention_reason = result.abstention_reason;
  result_summary.robust_candidate_count = result.robust_candidate_count;
  result_summary.request_id = result.request_id;
  result_summary.certificate_id = result.certificate_id;
  result_summary.selected_action_id = result.selected_action_id;
  result_summary.selected_worst_total_cost = result.selected_worst_total_cost;
  std::memcpy(output, &result, sizeof(result));
  std::memcpy(summary, &result_summary, sizeof(result_summary));
  return 0U;
}
