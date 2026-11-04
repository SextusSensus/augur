#include "worldmodel_bounded_joint_scene_behavior_scenarios.h"

#include "worldmodel_certificate_arena.h"

#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>

namespace {

constexpr uint32_t kComplete = 1U;
constexpr uint32_t kMaximumFamilies = WM_OCCLUSION_IDENTITY_MAX_HYPOTHESES;
constexpr uint32_t kMaximumModesPerEntity = 4U;

bool overlaps(const void *a, size_t a_size, const void *b, size_t b_size) {
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  return x < y ? y - x < a_size : x - y < b_size;
}

uint64_t identity(const void *value, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(value), size);
}

uint64_t behavior_certificate_identity(
    const wm_multimode_behavior_prediction_certificate &certificate) {
  auto material = certificate;
  material.certificate_id = 0U;
  return identity(&material, sizeof(material));
}

uint64_t mode_identity(const wm_behavior_mode_prediction &mode) {
  auto material = mode;
  material.mode_prediction_id = 0U;
  material.conservative_obstacle.hypothesis_id = 0U;
  return identity(&material, sizeof(material));
}

uint64_t request_identity(const wm_joint_scene_behavior_request &request) {
  auto material = request;
  material.behavior_certificate = nullptr;
  return identity(&material, sizeof(material));
}

uint64_t scenario_identity(const wm_joint_scene_behavior_scenario &scenario) {
  auto material = scenario;
  material.scenario_id = 0U;
  return identity(&material, sizeof(material));
}

uint64_t certificate_identity(
    const wm_joint_scene_behavior_certificate &certificate) {
  auto material = certificate;
  material.certificate_id = 0U;
  return identity(&material, sizeof(material));
}

struct mode_group {
  uint64_t entity_id{};
  uint64_t track_id{};
  uint32_t count{};
  std::array<const wm_behavior_mode_prediction *, kMaximumModesPerEntity> modes{};
};

struct family {
  uint64_t parent_hypothesis_id{};
  uint64_t history_id{};
  uint64_t world_frame_id{};
  uint64_t prediction_epoch_id{};
  uint32_t parent_state{};
  uint32_t source_hypothesis_index{};
  uint32_t group_count{};
  double reference_time_s{};
  double horizon_s{};
  std::array<mode_group, WM_JOINT_SCENE_MAX_ENTITIES> groups{};
};

bool group_less(const mode_group &a, const mode_group &b) {
  return a.entity_id < b.entity_id ||
         (a.entity_id == b.entity_id && a.track_id < b.track_id);
}

bool mode_less(const wm_behavior_mode_prediction *a,
               const wm_behavior_mode_prediction *b) {
  return a->mode < b->mode;
}

bool family_less(const family &a, const family &b) {
  return a.history_id < b.history_id ||
         (a.history_id == b.history_id &&
          a.parent_hypothesis_id < b.parent_hypothesis_id);
}

bool scenario_less(const wm_joint_scene_behavior_scenario &a,
                   const wm_joint_scene_behavior_scenario &b) {
  return a.identity_history_id < b.identity_history_id ||
         (a.identity_history_id == b.identity_history_id &&
          a.scenario_id < b.scenario_id);
}

}  // namespace

extern "C" uint32_t wm_construct_bounded_joint_scene_behavior_scenarios(
    const wm_joint_scene_behavior_request *request,
    wm_joint_scene_behavior_certificate *certificate,
    wm_joint_scene_behavior_summary *summary) {
  if (request == nullptr || certificate == nullptr || summary == nullptr) {
    return 1U;
  }
  if (overlaps(request, sizeof(*request), certificate, sizeof(*certificate)) ||
      overlaps(request, sizeof(*request), summary, sizeof(*summary)) ||
      overlaps(certificate, sizeof(*certificate), summary, sizeof(*summary))) {
    return 7U;
  }
  if (request->struct_size != sizeof(*request) ||
      request->abi_version != WM_JOINT_SCENE_BEHAVIOR_ABI_VERSION ||
      request->analysis_only != 1U || request->revision == 0U ||
      request->maximum_scenarios == 0U ||
      request->maximum_scenarios > WM_JOINT_SCENE_MAX_SCENARIOS ||
      request->reserved0 != 0U || request->reserved1 != 0U ||
      request->reserved2 != 0U || request->evidence_hash == 0U ||
      request->request_id == 0U || request->provenance_hash == 0U ||
      request->sealing_identity == 0U || request->world_frame_id == 0U ||
      request->environment_snapshot_id == 0U ||
      request->prediction_epoch_id == 0U ||
      request->expected_behavior_certificate_identity == 0U ||
      request->behavior_certificate == nullptr) {
    return 1U;
  }
  const auto &prior = *request->behavior_certificate;
  if (prior.struct_size != sizeof(prior) ||
      prior.abi_version != WM_MULTIMODE_BEHAVIOR_ABI_VERSION ||
      prior.accepted != 1U || prior.status != kComplete ||
      prior.certificate_id != request->expected_behavior_certificate_identity ||
      behavior_certificate_identity(prior) != prior.certificate_id ||
      prior.world_frame_id != request->world_frame_id ||
      prior.environment_snapshot_id != request->environment_snapshot_id ||
      prior.prediction_epoch_id != request->prediction_epoch_id ||
      prior.mode_count == 0U || prior.mode_count > WM_MULTIMODE_BEHAVIOR_MAX_MODES) {
    return 1U;
  }

  std::array<family, kMaximumFamilies> families{};
  uint32_t family_count = 0U;
  for (uint32_t mode_index = 0; mode_index < prior.mode_count; ++mode_index) {
    const auto &mode = prior.modes[mode_index];
    if (mode.struct_size != sizeof(mode) ||
        mode.abi_version != WM_MULTIMODE_BEHAVIOR_ABI_VERSION ||
        mode.mode_prediction_id == 0U ||
        mode_identity(mode) != mode.mode_prediction_id ||
        mode.conservative_obstacle.hypothesis_id != mode.mode_prediction_id ||
        mode.entity_id == 0U || mode.track_id == 0U ||
        mode.parent_hypothesis_id == 0U || mode.identity_history_id == 0U ||
        mode.world_frame_id != request->world_frame_id ||
        mode.reference_time_s != prior.reasoning_time_s ||
        mode.horizon_s != prior.prediction_horizon_s ||
        mode.mode < WM_BEHAVIOR_MODE_COAST ||
        mode.mode > WM_BEHAVIOR_MODE_TURN_RIGHT) {
      return 1U;
    }
    family *target_family = nullptr;
    for (uint32_t index = 0; index < family_count; ++index) {
      if (families[index].history_id == mode.identity_history_id) {
        target_family = &families[index];
        break;
      }
    }
    if (target_family == nullptr) {
      if (family_count >= kMaximumFamilies) return 1U;
      target_family = &families[family_count++];
      target_family->parent_hypothesis_id = mode.parent_hypothesis_id;
      target_family->history_id = mode.identity_history_id;
      target_family->world_frame_id = mode.world_frame_id;
      target_family->prediction_epoch_id = prior.prediction_epoch_id;
      target_family->parent_state = mode.parent_state;
      target_family->source_hypothesis_index = mode.source_hypothesis_index;
      target_family->reference_time_s = mode.reference_time_s;
      target_family->horizon_s = mode.horizon_s;
    } else if (target_family->parent_hypothesis_id != mode.parent_hypothesis_id ||
               target_family->parent_state != mode.parent_state ||
               target_family->source_hypothesis_index !=
                   mode.source_hypothesis_index) {
      return 1U;
    }
    mode_group *target_group = nullptr;
    for (uint32_t index = 0; index < target_family->group_count; ++index) {
      auto &group = target_family->groups[index];
      if (group.entity_id == mode.entity_id && group.track_id == mode.track_id) {
        target_group = &group;
        break;
      }
      if (group.entity_id == mode.entity_id || group.track_id == mode.track_id) {
        return 1U;
      }
    }
    if (target_group == nullptr) {
      if (target_family->group_count >= WM_JOINT_SCENE_MAX_ENTITIES) return 1U;
      target_group = &target_family->groups[target_family->group_count++];
      target_group->entity_id = mode.entity_id;
      target_group->track_id = mode.track_id;
    }
    if (target_group->count >= kMaximumModesPerEntity) return 1U;
    for (uint32_t index = 0; index < target_group->count; ++index) {
      if (target_group->modes[index]->mode == mode.mode) return 1U;
    }
    target_group->modes[target_group->count++] = &mode;
  }
  if (family_count == 0U) return 1U;

  std::sort(families.begin(), families.begin() + family_count, family_less);
  uint64_t required_scenarios = 0U;
  uint32_t source_track_count = 0U;
  for (uint32_t family_index = 0; family_index < family_count; ++family_index) {
    auto &item = families[family_index];
    if (item.group_count == 0U) return 1U;
    std::sort(item.groups.begin(), item.groups.begin() + item.group_count,
              group_less);
    uint64_t product = 1U;
    for (uint32_t group_index = 0; group_index < item.group_count; ++group_index) {
      auto &group = item.groups[group_index];
      if (group.count == 0U) return 1U;
      std::sort(group.modes.begin(), group.modes.begin() + group.count, mode_less);
      product *= group.count;
      if (product > request->maximum_scenarios) return 1U;
    }
    required_scenarios += product;
    source_track_count += item.group_count;
    if (required_scenarios > request->maximum_scenarios) return 1U;
  }
  if (source_track_count != prior.source_track_count) return 1U;

  wm_joint_scene_behavior_certificate result{};
  result.struct_size = sizeof(result);
  result.abi_version = WM_JOINT_SCENE_BEHAVIOR_ABI_VERSION;
  result.accepted = 1U;
  result.status = kComplete;
  result.parent_family_count = family_count;
  result.source_track_count = source_track_count;
  result.cartesian_product_complete = 1U;
  result.alternatives_preserved = required_scenarios > family_count;
  result.evidence_hash = request->evidence_hash;
  result.request_id = request->request_id;
  result.provenance_hash = request->provenance_hash;
  result.world_frame_id = request->world_frame_id;
  result.environment_snapshot_id = request->environment_snapshot_id;
  result.prediction_epoch_id = request->prediction_epoch_id;
  result.behavior_certificate_identity = prior.certificate_id;

  for (uint32_t family_index = 0; family_index < family_count; ++family_index) {
    const auto &item = families[family_index];
    std::array<uint32_t, WM_JOINT_SCENE_MAX_ENTITIES> choices{};
    bool done = false;
    while (!done) {
      auto &scenario = result.scenarios[result.scenario_count++];
      scenario.struct_size = sizeof(scenario);
      scenario.abi_version = WM_JOINT_SCENE_BEHAVIOR_ABI_VERSION;
      scenario.entity_count = item.group_count;
      scenario.parent_state = item.parent_state;
      scenario.source_hypothesis_index = item.source_hypothesis_index;
      scenario.parent_hypothesis_id = item.parent_hypothesis_id;
      scenario.identity_history_id = item.history_id;
      scenario.world_frame_id = item.world_frame_id;
      scenario.prediction_epoch_id = item.prediction_epoch_id;
      scenario.reference_time_s = item.reference_time_s;
      scenario.horizon_s = item.horizon_s;
      result.maximum_entities_per_scenario =
          std::max(result.maximum_entities_per_scenario, item.group_count);
      for (uint32_t group_index = 0; group_index < item.group_count; ++group_index) {
        const auto &mode = *item.groups[group_index].modes[choices[group_index]];
        scenario.entity_ids[group_index] = mode.entity_id;
        scenario.track_ids[group_index] = mode.track_id;
        scenario.mode_prediction_ids[group_index] = mode.mode_prediction_id;
        scenario.modes[group_index] = mode.mode;
        scenario.obstacles[group_index] = mode.conservative_obstacle;
      }
      scenario.scenario_id = scenario_identity(scenario);

      for (uint32_t group_index = item.group_count; group_index-- > 0U;) {
        ++choices[group_index];
        if (choices[group_index] < item.groups[group_index].count) break;
        choices[group_index] = 0U;
        if (group_index == 0U) done = true;
      }
    }
  }
  if (result.scenario_count != required_scenarios) return 1U;
  std::sort(result.scenarios, result.scenarios + result.scenario_count,
            scenario_less);
  for (uint32_t index = 1; index < result.scenario_count; ++index) {
    if (result.scenarios[index - 1U].scenario_id ==
        result.scenarios[index].scenario_id) {
      return 1U;
    }
  }
  result.input_content_identity = request_identity(*request);
  result.certificate_id = certificate_identity(result);

  wm_joint_scene_behavior_summary result_summary{};
  result_summary.struct_size = sizeof(result_summary);
  result_summary.abi_version = WM_JOINT_SCENE_BEHAVIOR_ABI_VERSION;
  result_summary.status = kComplete;
  result_summary.accepted = 1U;
  result_summary.scenario_count = result.scenario_count;
  result_summary.parent_family_count = result.parent_family_count;
  result_summary.source_track_count = result.source_track_count;
  result_summary.cartesian_product_complete = 1U;
  result_summary.request_id = result.request_id;
  result_summary.certificate_id = result.certificate_id;
  result_summary.prediction_epoch_id = result.prediction_epoch_id;
  *certificate = result;
  *summary = result_summary;
  return 0U;
}
