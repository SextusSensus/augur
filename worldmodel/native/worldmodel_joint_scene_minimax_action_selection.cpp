#include "worldmodel_joint_scene_minimax_action_selection.h"

#include "worldmodel_certificate_arena.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>

namespace {
constexpr uint32_t invalid = 1U;
constexpr uint32_t alias = 7U;
constexpr uint32_t maximum_cells =
    WM_JOINT_MINIMAX_MAX_CANDIDATES * WM_JOINT_SCENE_MAX_SCENARIOS;

bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  return x < y ? y - x < an : x - y < bn;
}
uint64_t id(const void *value, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(value), size);
}
uint64_t scene_request_id(const wm_joint_scene_behavior_request &request) {
  auto material = request;
  material.behavior_certificate = nullptr;
  return id(&material, sizeof(material));
}
uint64_t scene_certificate_id(
    const wm_joint_scene_behavior_certificate &certificate) {
  auto material = certificate;
  material.certificate_id = 0U;
  return id(&material, sizeof(material));
}
uint64_t candidate_id(const wm_joint_minimax_candidate_receipt &receipt,
                      const wm_joint_minimax_cell_receipt *cells,
                      uint32_t count) {
  struct header {
    uint64_t action;
    uint32_t count;
    uint32_t reserved;
  } value{receipt.action_candidate_id, count, 0U};
  uint64_t result = id(&value, sizeof(value));
  for (uint32_t i = 0; i < count; ++i) {
    struct link {
      uint64_t prior, scenario, schedule;
      uint32_t decision, admissible;
      double cost;
    } item{result, cells[i].scenario_id, cells[i].schedule_certificate_id,
           cells[i].decision, cells[i].admissible, cells[i].total_cost};
    result = id(&item, sizeof(item));
  }
  return result;
}
bool obstacle_matches(const wm_moving_sphere_hypothesis &a,
                      const wm_moving_sphere_hypothesis &b) {
  return std::memcmp(&a, &b, sizeof(a)) == 0;
}
struct row {
  wm_joint_minimax_candidate_receipt candidate{};
  std::array<wm_joint_minimax_cell_receipt, WM_JOINT_SCENE_MAX_SCENARIOS> cells{};
};
bool row_less(const row &a, const row &b) {
  return a.candidate.action_candidate_id < b.candidate.action_candidate_id;
}
}  // namespace

extern "C" uint32_t wm_select_joint_scene_minimax_action(
    const wm_joint_scene_minimax_action_request *request,
    wm_joint_scene_minimax_action_certificate *output,
    wm_joint_scene_minimax_action_summary *summary) {
  if (request == nullptr || output == nullptr || summary == nullptr ||
      request->scene_request == nullptr || request->scene_certificate == nullptr)
    return invalid;
  if (overlaps(request, sizeof(*request), output, sizeof(*output)) ||
      overlaps(request, sizeof(*request), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), summary, sizeof(*summary)))
    return alias;
  if (request->struct_size != sizeof(*request) ||
      request->abi_version != WM_JOINT_SCENE_MINIMAX_ABI_VERSION ||
      request->analysis_only != 1U || request->revision == 0U ||
      request->candidate_count < 2U ||
      request->candidate_count > WM_JOINT_MINIMAX_MAX_CANDIDATES ||
      request->scenario_count == 0U ||
      request->scenario_count > WM_JOINT_SCENE_MAX_SCENARIOS ||
      request->reserved0 != 0U || request->reserved1 != 0U ||
      request->evidence_hash == 0U || request->request_id == 0U ||
      request->provenance_hash == 0U || request->sealing_identity == 0U ||
      !std::isfinite(request->cost_tie_tolerance) ||
      request->cost_tie_tolerance < 0.0)
    return invalid;

  wm_joint_scene_behavior_certificate rebuilt{};
  wm_joint_scene_behavior_summary rebuilt_summary{};
  if (request->expected_scene_request_identity !=
          scene_request_id(*request->scene_request) ||
      wm_construct_bounded_joint_scene_behavior_scenarios(
          request->scene_request, &rebuilt, &rebuilt_summary) != 0U ||
      std::memcmp(&rebuilt, request->scene_certificate, sizeof(rebuilt)) != 0 ||
      scene_certificate_id(rebuilt) != rebuilt.certificate_id ||
      request->expected_scene_certificate_identity != rebuilt.certificate_id ||
      request->scenario_count != rebuilt.scenario_count ||
      rebuilt.cartesian_product_complete != 1U)
    return invalid;

  const uint32_t cell_count = request->candidate_count * request->scenario_count;
  for (uint32_t i = cell_count; i < maximum_cells; ++i)
    if (request->schedule_requests[i] != nullptr ||
        request->schedule_certificates[i] != nullptr)
      return invalid;
  for (uint32_t i = request->candidate_count;
       i < WM_JOINT_MINIMAX_MAX_CANDIDATES; ++i)
    if (request->action_candidate_ids[i] != 0U) return invalid;

  std::array<row, WM_JOINT_MINIMAX_MAX_CANDIDATES> rows{};
  std::array<uint64_t, maximum_cells> seen_request_ids{};
  std::array<uint64_t, maximum_cells> seen_certificate_ids{};
  uint32_t seen_count = 0U;
  for (uint32_t candidate = 0; candidate < request->candidate_count; ++candidate) {
    if (request->action_candidate_ids[candidate] == 0U) return invalid;
    for (uint32_t prior = 0; prior < candidate; ++prior)
      if (request->action_candidate_ids[prior] ==
          request->action_candidate_ids[candidate])
        return invalid;
    auto &target = rows[candidate];
    target.candidate.action_candidate_id = request->action_candidate_ids[candidate];
    target.candidate.evaluated_scenario_count = request->scenario_count;
    target.candidate.robustly_admissible = 1U;
    double worst = -std::numeric_limits<double>::infinity();
    for (uint32_t scenario = 0; scenario < request->scenario_count; ++scenario) {
      const uint32_t source_index = candidate * request->scenario_count + scenario;
      const auto *schedule_request = request->schedule_requests[source_index];
      const auto *schedule_certificate = request->schedule_certificates[source_index];
      if (schedule_request == nullptr || schedule_certificate == nullptr ||
          schedule_request->moving_request == nullptr)
        return invalid;
      if (overlaps(output, sizeof(*output), schedule_request,
                   sizeof(*schedule_request)) ||
          overlaps(output, sizeof(*output), schedule_certificate,
                   sizeof(*schedule_certificate)))
        return alias;
      const auto &scene = rebuilt.scenarios[scenario];
      const auto &moving = *schedule_request->moving_request;
      if (schedule_request->prediction_epoch_id != rebuilt.prediction_epoch_id ||
          moving.world_frame_id != rebuilt.world_frame_id ||
          moving.environment_snapshot_id != rebuilt.environment_snapshot_id ||
          moving.prediction_epoch_id != rebuilt.prediction_epoch_id ||
          moving.obstacle_count != scene.entity_count)
        return invalid;
      for (uint32_t obstacle = 0; obstacle < scene.entity_count; ++obstacle)
        if (!obstacle_matches(moving.obstacles[obstacle], scene.obstacles[obstacle]))
          return invalid;
      wm_causal_start_time_decision_certificate verified{};
      wm_causal_start_time_decision_summary verified_summary{};
      if (wm_evaluate_causal_start_time_decision(
              schedule_request, &verified, &verified_summary) != 0U ||
          std::memcmp(&verified, schedule_certificate, sizeof(verified)) != 0 ||
          verified.accepted != 1U || verified.status != WM_CAUSAL_START_TIME_COMPLETE)
        return invalid;
      for (uint32_t seen = 0; seen < seen_count; ++seen)
        if (seen_request_ids[seen] == verified.schedule_request_id ||
            seen_certificate_ids[seen] == verified.schedule_certificate_id)
          return invalid;
      seen_request_ids[seen_count] = verified.schedule_request_id;
      seen_certificate_ids[seen_count++] = verified.schedule_certificate_id;
      auto &cell = target.cells[scenario];
      cell.candidate_index = candidate;
      cell.scenario_index = scenario;
      cell.action_candidate_id = target.candidate.action_candidate_id;
      cell.scenario_id = scene.scenario_id;
      cell.schedule_request_id = verified.schedule_request_id;
      cell.schedule_certificate_id = verified.schedule_certificate_id;
      cell.decision = verified.decision;
      cell.selected_schedule_index = verified.selected_schedule_index;
      cell.selected_path_candidate_id = verified.selected_candidate_id;
      if (!verified.abstained && verified.admissible_schedule_count > 0U &&
          (verified.decision == WM_START_TIME_DECISION_EXECUTE_NOW ||
           verified.decision == WM_START_TIME_DECISION_WAIT_THEN_EXECUTE) &&
          std::isfinite(verified.selected_total_cost)) {
        cell.status = WM_JOINT_MINIMAX_CELL_ADMISSIBLE;
        cell.admissible = 1U;
        cell.selected_start_delay_s = verified.selected_start_delay_s;
        cell.total_cost = verified.selected_total_cost;
        if (target.candidate.selected_path_candidate_id == 0U)
          target.candidate.selected_path_candidate_id =
              verified.selected_candidate_id;
        else if (target.candidate.selected_path_candidate_id !=
                 verified.selected_candidate_id)
          return invalid;
        ++target.candidate.admissible_scenario_count;
        if (cell.total_cost > worst) {
          worst = cell.total_cost;
          target.candidate.worst_scenario_id = cell.scenario_id;
          target.candidate.worst_schedule_certificate_id =
              cell.schedule_certificate_id;
        }
      } else {
        cell.status = WM_JOINT_MINIMAX_CELL_REPLAN;
        target.candidate.robustly_admissible = 0U;
      }
    }
    if (target.candidate.robustly_admissible == 1U) {
      target.candidate.worst_case_cost = worst;
    } else {
      target.candidate.worst_scenario_id = 0U;
      target.candidate.worst_schedule_certificate_id = 0U;
      target.candidate.worst_case_cost = 0.0;
    }
    target.candidate.candidate_identity = candidate_id(
        target.candidate, target.cells.data(), request->scenario_count);
  }

  std::sort(rows.begin(), rows.begin() + request->candidate_count, row_less);
  wm_joint_scene_minimax_action_certificate result{};
  result.struct_size = sizeof(result);
  result.abi_version = WM_JOINT_SCENE_MINIMAX_ABI_VERSION;
  result.accepted = 1U;
  result.status = WM_JOINT_MINIMAX_COMPLETE;
  result.revision = request->revision;
  result.candidate_count = request->candidate_count;
  result.scenario_count = request->scenario_count;
  result.matrix_cell_count = cell_count;
  result.complete_matrix_evaluated = 1U;
  result.lower_level_results_recomputed = 1U;
  result.scenario_set_complete = 1U;
  result.worst_case_minimax_proven = 1U;
  result.evidence_hash = request->evidence_hash;
  result.request_id = request->request_id;
  result.provenance_hash = request->provenance_hash;
  result.scene_certificate_identity = rebuilt.certificate_id;
  result.cost_tie_tolerance = request->cost_tie_tolerance;
  for (uint32_t candidate = 0; candidate < request->candidate_count; ++candidate) {
    rows[candidate].candidate.candidate_index = candidate;
    if (rows[candidate].candidate.robustly_admissible) ++result.robust_candidate_count;
    result.candidates[candidate] = rows[candidate].candidate;
    for (uint32_t scenario = 0; scenario < request->scenario_count; ++scenario) {
      rows[candidate].cells[scenario].candidate_index = candidate;
      result.cells[candidate * request->scenario_count + scenario] =
          rows[candidate].cells[scenario];
    }
  }

  uint32_t best = UINT32_MAX;
  double best_cost = std::numeric_limits<double>::infinity();
  for (uint32_t candidate = 0; candidate < request->candidate_count; ++candidate) {
    const auto &item = result.candidates[candidate];
    if (!item.robustly_admissible) continue;
    if (item.worst_case_cost < best_cost - request->cost_tie_tolerance) {
      best = candidate;
      best_cost = item.worst_case_cost;
      result.minimax_tie_count = 1U;
    } else if (std::fabs(item.worst_case_cost - best_cost) <=
               request->cost_tie_tolerance) {
      ++result.minimax_tie_count;
    }
  }
  if (best == UINT32_MAX) {
    result.abstained = 1U;
    result.abstention_reason = WM_JOINT_MINIMAX_ABSTAIN_NO_ROBUST_CANDIDATE;
  } else if (result.minimax_tie_count != 1U) {
    result.abstained = 1U;
    result.abstention_reason = WM_JOINT_MINIMAX_ABSTAIN_NONUNIQUE;
  } else {
    const auto &selected = result.candidates[best];
    result.proposed = 1U;
    result.action_selection_performed = 1U;
    result.selected_candidate_index = best;
    result.selected_action_candidate_id = selected.action_candidate_id;
    result.selected_candidate_identity = selected.candidate_identity;
    result.worst_scenario_id = selected.worst_scenario_id;
    result.selected_worst_case_cost = selected.worst_case_cost;
  }
  struct input_material {
    uint64_t scene, request;
    uint32_t candidates, scenarios;
    double tolerance;
    uint64_t candidate_identities[WM_JOINT_MINIMAX_MAX_CANDIDATES];
  } input{result.scene_certificate_identity, result.request_id,
          result.candidate_count, result.scenario_count,
          result.cost_tie_tolerance, {}};
  for (uint32_t i = 0; i < result.candidate_count; ++i)
    input.candidate_identities[i] = result.candidates[i].candidate_identity;
  result.input_content_identity = id(&input, sizeof(input));
  auto sealed = result;
  sealed.certificate_id = 0U;
  result.certificate_id = id(&sealed, sizeof(sealed));

  wm_joint_scene_minimax_action_summary result_summary{};
  result_summary.struct_size = sizeof(result_summary);
  result_summary.abi_version = WM_JOINT_SCENE_MINIMAX_ABI_VERSION;
  result_summary.status = result.status;
  result_summary.accepted = result.accepted;
  result_summary.proposed = result.proposed;
  result_summary.abstained = result.abstained;
  result_summary.abstention_reason = result.abstention_reason;
  result_summary.candidate_count = result.candidate_count;
  result_summary.scenario_count = result.scenario_count;
  result_summary.robust_candidate_count = result.robust_candidate_count;
  result_summary.minimax_tie_count = result.minimax_tie_count;
  result_summary.request_id = result.request_id;
  result_summary.certificate_id = result.certificate_id;
  result_summary.selected_action_candidate_id = result.selected_action_candidate_id;
  result_summary.worst_scenario_id = result.worst_scenario_id;
  result_summary.selected_worst_case_cost = result.selected_worst_case_cost;
  std::memcpy(output, &result, sizeof(result));
  std::memcpy(summary, &result_summary, sizeof(result_summary));
  return 0U;
}
