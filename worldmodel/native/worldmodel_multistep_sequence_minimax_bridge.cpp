#include "worldmodel_multistep_sequence_minimax_bridge.h"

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
uint64_t content_id(const void *value, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(value), size);
}
uint64_t minimax_id(const wm_joint_scene_minimax_action_certificate &value) {
  auto material = value;
  material.certificate_id = 0U;
  return content_id(&material, sizeof(material));
}
uint64_t rollout_id(
    const wm_multistep_action_conditioned_scene_rollout_certificate &value) {
  auto material = value;
  material.certificate_id = 0U;
  return content_id(&material, sizeof(material));
}
}  // namespace

extern "C" uint32_t wm_bridge_multistep_sequence_minimax(
    const wm_multistep_sequence_minimax_request *request,
    wm_multistep_sequence_minimax_certificate *output,
    wm_multistep_sequence_minimax_summary *summary) {
  if (request == nullptr || output == nullptr || summary == nullptr ||
      request->minimax_request == nullptr || request->minimax_certificate == nullptr)
    return 1U;
  if (overlaps(request, sizeof(*request), output, sizeof(*output)) ||
      overlaps(request, sizeof(*request), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), summary, sizeof(*summary)))
    return 7U;
  if (request->struct_size != sizeof(*request) ||
      request->abi_version != WM_MULTISTEP_SEQUENCE_MINIMAX_ABI_VERSION ||
      request->analysis_only != 1U || request->revision == 0U ||
      request->sequence_count == 0U ||
      request->sequence_count > WM_MULTISTEP_SEQUENCE_MINIMAX_MAX_SEQUENCES ||
      request->reserved0 != 0U || request->reserved1 != 0U ||
      request->reserved2 != 0U || request->evidence_hash == 0U ||
      request->request_id == 0U || request->provenance_hash == 0U ||
      request->sealing_identity == 0U ||
      request->expected_minimax_certificate_identity == 0U ||
      request->target_object_entity_id == 0U || request->goal_frame_id == 0U ||
      !std::isfinite(request->goal_cost_weight) || request->goal_cost_weight <= 0.0 ||
      !std::isfinite(request->cost_tie_tolerance) || request->cost_tie_tolerance < 0.0)
    return 1U;
  uint32_t active_components = 0U;
  for (uint32_t axis = 0; axis < 3U; ++axis) {
    if (!std::isfinite(request->target_position_world_m[axis]) ||
        !std::isfinite(request->component_weights[axis]) ||
        request->component_weights[axis] < 0.0)
      return 1U;
    active_components += request->component_weights[axis] > 0.0 ? 1U : 0U;
  }
  if (active_components == 0U) return 1U;
  for (uint32_t index = 0; index < WM_MULTISTEP_SEQUENCE_MINIMAX_MAX_SEQUENCES;
       ++index) {
    const bool active = index < request->sequence_count;
    if ((request->rollout_requests[index] == nullptr) != !active ||
        (request->rollout_certificates[index] == nullptr) != !active ||
        (request->expected_rollout_certificate_identities[index] == 0U) == active)
      return 1U;
    if (active &&
        overlaps(output, sizeof(*output), request->rollout_certificates[index],
                 sizeof(*request->rollout_certificates[index])))
      return 7U;
  }

  auto rebuilt_minimax =
      std::make_unique<wm_joint_scene_minimax_action_certificate>();
  auto rebuilt_minimax_summary =
      std::make_unique<wm_joint_scene_minimax_action_summary>();
  if (!rebuilt_minimax || !rebuilt_minimax_summary ||
      wm_select_joint_scene_minimax_action(request->minimax_request,
                                           rebuilt_minimax.get(),
                                           rebuilt_minimax_summary.get()) != 0U ||
      std::memcmp(rebuilt_minimax.get(), request->minimax_certificate,
                  sizeof(*rebuilt_minimax)) != 0 ||
      minimax_id(*rebuilt_minimax) != rebuilt_minimax->certificate_id ||
      rebuilt_minimax->certificate_id !=
          request->expected_minimax_certificate_identity ||
      rebuilt_minimax->candidate_count != request->sequence_count)
    return 1U;

  wm_multistep_sequence_minimax_certificate result{};
  result.struct_size = sizeof(result);
  result.abi_version = WM_MULTISTEP_SEQUENCE_MINIMAX_ABI_VERSION;
  result.accepted = 1U;
  result.status = WM_MULTISTEP_SEQUENCE_MINIMAX_COMPLETE;
  result.revision = request->revision;
  result.candidate_count = request->sequence_count;
  result.scene_count = rebuilt_minimax->scenario_count;
  result.lower_certificates_recomputed = 1U;
  result.complete_matrix_joined = 1U;
  result.multistep_consequences_in_cost = 1U;
  result.worst_case_minimax_proven = 1U;
  result.evidence_hash = request->evidence_hash;
  result.request_id = request->request_id;
  result.provenance_hash = request->provenance_hash;
  result.minimax_certificate_identity = rebuilt_minimax->certificate_id;

  for (uint32_t candidate = 0; candidate < result.candidate_count; ++candidate) {
    auto rebuilt =
        std::make_unique<wm_multistep_action_conditioned_scene_rollout_certificate>();
    auto rebuilt_summary =
        std::make_unique<wm_multistep_action_conditioned_scene_rollout_summary>();
    const auto *rollout_request = request->rollout_requests[candidate];
    const auto *provided = request->rollout_certificates[candidate];
    if (!rebuilt || !rebuilt_summary ||
        wm_rollout_multistep_action_conditioned_scene(
            rollout_request, rebuilt.get(), rebuilt_summary.get()) != 0U ||
        std::memcmp(rebuilt.get(), provided, sizeof(*rebuilt)) != 0 ||
        rollout_id(*rebuilt) != rebuilt->certificate_id ||
        rebuilt->certificate_id !=
            request->expected_rollout_certificate_identities[candidate] ||
        rollout_request->rollout_id !=
            rebuilt_minimax->candidates[candidate].action_candidate_id ||
        rebuilt->world_frame_id != request->goal_frame_id ||
        rollout_request->initial_object.entity_id !=
            request->target_object_entity_id ||
        rebuilt->completed_step_count == 0U)
      return 1U;
    auto &receipt = result.candidates[candidate];
    receipt.candidate_index = candidate;
    receipt.scene_count = result.scene_count;
    receipt.sequence_id = rollout_request->rollout_id;
    receipt.rollout_certificate_id = rebuilt->certificate_id;
    receipt.final_state_identity = rebuilt->final_state_identity;
    receipt.completed_step_count = rebuilt->completed_step_count;
    receipt.unresolved_step_count = rebuilt->unresolved_step_count;
    const auto &final = rebuilt->receipts[rebuilt->completed_step_count - 1U];
    std::memcpy(receipt.final_object_position_world_m,
                final.object_state.center_world_m,
                sizeof(receipt.final_object_position_world_m));
    for (uint32_t axis = 0; axis < 3U; ++axis)
      receipt.causal_goal_distance_m +=
          request->component_weights[axis] *
          std::abs(receipt.final_object_position_world_m[axis] -
                   request->target_position_world_m[axis]);
    receipt.robustly_admissible = rebuilt->unresolved_step_count == 0U;
    double worst_scene = -std::numeric_limits<double>::infinity();
    for (uint32_t scene = 0; scene < result.scene_count; ++scene) {
      const auto &cell =
          rebuilt_minimax->cells[candidate * result.scene_count + scene];
      if (cell.action_candidate_id != receipt.sequence_id || cell.scenario_id == 0U)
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
          worst_scene + request->goal_cost_weight * receipt.causal_goal_distance_m;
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
    result.abstention_reason = WM_MULTISTEP_SEQUENCE_MINIMAX_ABSTAIN_NO_ROBUST;
  } else if (result.minimax_tie_count != 1U) {
    result.abstained = 1U;
    result.abstention_reason = WM_MULTISTEP_SEQUENCE_MINIMAX_ABSTAIN_NONUNIQUE;
  } else {
    result.proposed = 1U;
    result.sequence_selection_performed = 1U;
    result.selected_sequence_id = result.candidates[best].sequence_id;
    result.worst_scenario_id = result.candidates[best].worst_scenario_id;
    result.selected_worst_total_cost = result.candidates[best].worst_total_cost;
  }
  struct input_material {
    uint64_t minimax, request_id, target, rollouts[3];
    double goal[3], weights[3], goal_weight, tie;
  } input{result.minimax_certificate_identity, result.request_id,
          request->target_object_entity_id, {}, {}, {}, request->goal_cost_weight,
          request->cost_tie_tolerance};
  for (uint32_t index = 0; index < request->sequence_count; ++index)
    input.rollouts[index] = result.candidates[index].rollout_certificate_id;
  std::memcpy(input.goal, request->target_position_world_m, sizeof(input.goal));
  std::memcpy(input.weights, request->component_weights, sizeof(input.weights));
  result.input_content_identity = content_id(&input, sizeof(input));
  auto sealed = result;
  sealed.certificate_id = 0U;
  result.certificate_id = content_id(&sealed, sizeof(sealed));

  wm_multistep_sequence_minimax_summary result_summary{};
  result_summary.struct_size = sizeof(result_summary);
  result_summary.abi_version = WM_MULTISTEP_SEQUENCE_MINIMAX_ABI_VERSION;
  result_summary.status = result.status;
  result_summary.accepted = result.accepted;
  result_summary.proposed = result.proposed;
  result_summary.abstained = result.abstained;
  result_summary.abstention_reason = result.abstention_reason;
  result_summary.robust_candidate_count = result.robust_candidate_count;
  result_summary.request_id = result.request_id;
  result_summary.certificate_id = result.certificate_id;
  result_summary.selected_sequence_id = result.selected_sequence_id;
  result_summary.selected_worst_total_cost = result.selected_worst_total_cost;
  std::memcpy(output, &result, sizeof(result));
  std::memcpy(summary, &result_summary, sizeof(result_summary));
  return 0U;
}
