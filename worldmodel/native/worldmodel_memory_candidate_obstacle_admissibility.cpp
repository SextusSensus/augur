#include "worldmodel_memory_candidate_obstacle_admissibility.h"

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
bool overlaps(const void* a, size_t an, const void* b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool exact(const wm_unified_interval& value) {
  return std::isfinite(value.nominal) && value.lower == value.nominal &&
         value.nominal == value.upper;
}
const wm_unified_world_entity* entity(const wm_unified_physical_world_state& world,
                                      uint64_t id) {
  const wm_unified_world_entity* result = nullptr;
  for (uint32_t i = 0; i < world.entity_count; ++i)
    if (world.entities[i].entity_id == id) {
      if (result) return nullptr;
      result = &world.entities[i];
    }
  return result;
}
bool memory_valid(const wm_persistent_world_memory_certificate& memory) {
  return memory.struct_size == sizeof(memory) && memory.abi_version == 227 &&
         memory.accepted == 1 && memory.complete == 1 && memory.abstained == 0 &&
         memory.status == WM_PERSISTENT_WORLD_MEMORY_COMPLETE &&
         memory.prior_lineage_valid == 1 && memory.ingress_lineage_valid == 1 &&
         memory.endpoint_integrity == 1 && memory.permutation_invariant == 1 &&
         memory.atomic_update == 1 && memory.explicit_association_only == 1 &&
         memory.perception_performed == 0 && memory.association_inferred == 0 &&
         memory.environment_complete == 0 && memory.causality_proven == 0 &&
         memory.planning_performed == 0 && memory.policy_authorized == 0 &&
         memory.controller_authorized == 0 && memory.collision_free == 0 &&
         memory.safety_authorized == 0 && memory.hardware_approved == 0 &&
         memory.deployment_authorized == 0 && memory.runtime_active == 0 &&
         memory.execution_authorized == 0 && memory.output_world_identity ==
             content_id(&memory.world, sizeof(memory.world));
}
bool candidates_valid(
    const wm_goal_directed_velocity_candidates_certificate& value,
    const wm_persistent_world_memory_certificate& memory) {
  return value.struct_size == sizeof(value) && value.abi_version == 231 &&
         value.accepted == 1 && value.complete == 1 && value.abstained == 0 &&
         value.status == WM_GOAL_VELOCITY_CANDIDATES_COMPLETE &&
         value.candidate_count &&
         value.candidate_count <= WM_GOAL_VELOCITY_MAX_CANDIDATES &&
         value.action_dimension && value.action_dimension <= 3 &&
         value.canonical_order == 1 && value.memory_lineage_valid == 1 &&
         value.goal_lineage_valid == 1 && value.finite_values == 1 &&
         value.speed_bound_respected == 1 && value.temporal_interval_valid == 1 &&
         value.candidate_generation_performed == 1 &&
         value.prediction_performed == 0 && value.ranking_performed == 0 &&
         value.action_selection_performed == 0 && value.collision_free == 0 &&
         value.safety_authorized == 0 && value.execution_authorized == 0 &&
         value.memory_identity == content_id(&memory, sizeof(memory)) &&
         value.memory_world_identity == memory.output_world_identity &&
         value.memory_world_id == memory.world.world_state_id &&
         value.interval_start_tick == memory.world.observation_tick;
}
void summarize(const wm_memory_candidate_obstacle_admissibility_certificate& c,
               wm_memory_candidate_obstacle_admissibility_summary& s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 233;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.abstention_reason = c.abstention_reason;
  s.proposal_only = 1;
  s.input_candidate_count = c.input_candidate_count;
  s.admissible_count = c.admissible_count;
  s.blocked_count = c.blocked_count;
  s.obstacle_count = c.obstacle_count;
  s.action_selection_performed = c.action_selection_performed;
  s.execution_authorized = c.execution_authorized;
  s.filter_id = c.filter_id;
  s.actor_entity_id = c.actor_entity_id;
  s.input_content_identity = c.input_content_identity;
}
} // namespace

extern "C" uint32_t wm_filter_memory_candidates_against_obstacles(
    const wm_memory_candidate_obstacle_admissibility_request* request,
    wm_memory_candidate_obstacle_admissibility_certificate* output,
    wm_memory_candidate_obstacle_admissibility_summary* output_summary) {
  if (!request || !output || !output_summary || !request->memory ||
      !request->candidates || !request->specification)
    return invalid;
  if (request->struct_size != sizeof(*request) || request->abi_version != 233 ||
      request->proposal_only != 1 || !request->revision || request->reserved0 ||
      request->reserved1 || request->reserved2 || request->reserved3 ||
      !request->evidence_hash || !request->filter_id ||
      !request->provenance_hash || !request->sealing_identity ||
      !request->expected_memory_identity || !request->expected_candidates_identity ||
      !request->expected_specification_identity ||
      request->expected_memory_identity !=
          content_id(request->memory, sizeof(*request->memory)) ||
      request->expected_candidates_identity !=
          content_id(request->candidates, sizeof(*request->candidates)) ||
      request->expected_specification_identity !=
          content_id(request->specification, sizeof(*request->specification)))
    return invalid;
  if (overlaps(output, sizeof(*output), output_summary, sizeof(*output_summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(output_summary, sizeof(*output_summary), request, sizeof(*request)) ||
      overlaps(output, sizeof(*output), request->memory, sizeof(*request->memory)) ||
      overlaps(output, sizeof(*output), request->candidates,
               sizeof(*request->candidates)) ||
      overlaps(output, sizeof(*output), request->specification,
               sizeof(*request->specification)) ||
      overlaps(output_summary, sizeof(*output_summary), request->memory,
               sizeof(*request->memory)) ||
      overlaps(output_summary, sizeof(*output_summary), request->candidates,
               sizeof(*request->candidates)) ||
      overlaps(output_summary, sizeof(*output_summary), request->specification,
               sizeof(*request->specification)))
    return alias;
  if (!memory_valid(*request->memory) ||
      !candidates_valid(*request->candidates, *request->memory))
    return invalid;
  const auto& spec = *request->specification;
  const auto& candidates = *request->candidates;
  if (spec.struct_size != sizeof(spec) || spec.abi_version != 233 ||
      spec.proposal_only != 1 || !spec.revision || spec.reserved0 ||
      !spec.obstacle_count ||
      spec.obstacle_count > WM_OBSTACLE_ADMISSIBILITY_MAX_OBSTACLES ||
      !spec.slices || spec.slices > WM_MAX_SLICES || !spec.evidence_hash ||
      !spec.specification_id || !spec.provenance_hash || !spec.actor_entity_id ||
      !std::isfinite(spec.duration_seconds) || !(spec.duration_seconds > 0) ||
      !std::isfinite(spec.robot_radius_m) || spec.robot_radius_m < 0 ||
      !std::isfinite(spec.safety_margin_m) || spec.safety_margin_m < 0 ||
      !std::isfinite(spec.strict_clearance_epsilon_m) ||
      spec.strict_clearance_epsilon_m < 0 ||
      !std::isfinite(spec.confidence_sigma) || spec.confidence_sigma < 0 ||
      !std::isfinite(spec.angular_jerk_bound_rad_s3) ||
      spec.angular_jerk_bound_rad_s3 < 0 ||
      candidates.actor_entity_id != spec.actor_entity_id)
    return invalid;
  uint32_t component_mask = 0;
  for (uint32_t i = 0; i < candidates.action_dimension; ++i) {
    if (spec.component_indices[i] > 2 ||
        (component_mask & (UINT32_C(1) << spec.component_indices[i])))
      return invalid;
    component_mask |= UINT32_C(1) << spec.component_indices[i];
  }
  for (uint32_t i = candidates.action_dimension; i < 3; ++i)
    if (spec.component_indices[i]) return invalid;
  const auto* actor = entity(request->memory->world, spec.actor_entity_id);
  if (!actor || actor->lifecycle != WM_UNIFIED_ENTITY_ACTIVE ||
      actor->canonical_frame_id != request->memory->world.canonical_frame_id)
    return invalid;
  for (const auto& position : actor->position_m)
    if (!exact(position)) return invalid;

  wm_obstacle_belief obstacles[WM_OBSTACLE_ADMISSIBILITY_MAX_OBSTACLES]{};
  uint64_t previous_obstacle = 0;
  for (uint32_t i = 0; i < spec.obstacle_count; ++i) {
    const uint64_t obstacle_id = spec.obstacle_entity_ids[i];
    if (!obstacle_id || obstacle_id <= previous_obstacle ||
        obstacle_id == spec.actor_entity_id)
      return invalid;
    previous_obstacle = obstacle_id;
    const auto* obstacle = entity(request->memory->world, obstacle_id);
    if (!obstacle || obstacle->lifecycle != WM_UNIFIED_ENTITY_ACTIVE ||
        obstacle->canonical_frame_id != request->memory->world.canonical_frame_id ||
        (obstacle->geometry_kind != WM_UNIFIED_GEOMETRY_BOX &&
         obstacle->geometry_kind != WM_UNIFIED_GEOMETRY_SPHERE))
      return invalid;
    for (uint32_t axis = 0; axis < 3; ++axis)
      if (!exact(obstacle->position_m[axis]) ||
          !exact(obstacle->linear_velocity_m_s[axis]) ||
          obstacle->linear_velocity_m_s[axis].nominal != 0 ||
          !exact(obstacle->angular_velocity_rad_s[axis]) ||
          obstacle->angular_velocity_rad_s[axis].nominal != 0 ||
          !exact(obstacle->extent_m[axis]) ||
          !(obstacle->extent_m[axis].nominal > 0))
        return invalid;
    for (uint32_t axis = 0; axis < 4; ++axis)
      if (!exact(obstacle->orientation_xyzw[axis]) ||
          obstacle->orientation_xyzw[axis].nominal != (axis == 3 ? 1.0 : 0.0))
        return invalid;
    auto& belief = obstacles[i];
    belief.struct_size = sizeof(belief);
    belief.abi_version = WM_ABI_VERSION;
    belief.obstacle_id = obstacle_id;
    for (uint32_t axis = 0; axis < 3; ++axis) {
      belief.center_start_world_m[axis] = obstacle->position_m[axis].nominal;
      belief.center_end_world_m[axis] = obstacle->position_m[axis].nominal;
      belief.semi_axes_obstacle_m[axis] = obstacle->extent_m[axis].nominal;
    }
    belief.orientation_obstacle_to_world[0] = 1;
    belief.orientation_obstacle_to_world[4] = 1;
    belief.orientation_obstacle_to_world[8] = 1;
  }

  wm_action_segment segments[WM_GOAL_VELOCITY_MAX_CANDIDATES]{};
  for (uint32_t i = 0; i < candidates.candidate_count; ++i) {
    const auto& action = candidates.actions[i];
    if (action.channel_count != candidates.action_dimension ||
        action.interval_start_tick != candidates.interval_start_tick ||
        action.interval_end_tick != candidates.interval_end_tick)
      return invalid;
    auto& segment = segments[i];
    segment.struct_size = sizeof(segment);
    segment.abi_version = WM_ABI_VERSION;
    segment.action_id = action.action_id;
    for (uint32_t axis = 0; axis < 3; ++axis)
      segment.start_world_m[axis] = segment.end_world_m[axis] =
          actor->position_m[axis].nominal;
    for (uint32_t channel = 0; channel < action.channel_count; ++channel) {
      if (action.axis_units[channel] != WM_STATE_UNIT_METER_PER_SECOND ||
          action.lower_bounds[channel] != action.values[channel] ||
          action.values[channel] != action.upper_bounds[channel])
        return invalid;
      const uint32_t component = spec.component_indices[channel];
      segment.end_world_m[component] +=
          action.values[channel] * spec.duration_seconds;
    }
  }
  wm_filter_config config{};
  config.struct_size = sizeof(config);
  config.abi_version = WM_ABI_VERSION;
  config.dt = spec.duration_seconds;
  config.confidence_sigma = spec.confidence_sigma;
  config.robot_radius = spec.robot_radius_m;
  config.safety_margin =
      spec.safety_margin_m + spec.strict_clearance_epsilon_m;
  if (!std::isfinite(config.safety_margin)) return invalid;
  config.angular_jerk_bound = spec.angular_jerk_bound_rad_s3;
  config.slices = spec.slices;
  config.position_unit = WM_UNIT_METER;
  config.angle_unit = WM_UNIT_RADIAN;
  config.time_unit = WM_UNIT_SECOND;
  config.world_frame = WM_FRAME_WORLD;
  config.obstacle_local_frame = WM_FRAME_OBSTACLE_LOCAL;
  config.proposal_only = 1;
  wm_action_filter_result results[WM_GOAL_VELOCITY_MAX_CANDIDATES]{};
  wm_filter_summary filter_summary{};
  filter_summary.struct_size = sizeof(filter_summary);
  filter_summary.abi_version = WM_ABI_VERSION;
  if (wm_filter_actions(&config, segments, candidates.candidate_count, obstacles,
                        spec.obstacle_count, results,
                        WM_GOAL_VELOCITY_MAX_CANDIDATES, &filter_summary))
    return invalid;

  auto staged =
      std::unique_ptr<wm_memory_candidate_obstacle_admissibility_certificate>(
          new (std::nothrow)
              wm_memory_candidate_obstacle_admissibility_certificate{});
  if (!staged) return invalid;
  auto& c = *staged;
  c.struct_size = sizeof(c);
  c.abi_version = 233;
  c.accepted = c.complete = 1;
  c.status = WM_OBSTACLE_ADMISSIBILITY_COMPLETE;
  c.revision = request->revision;
  c.input_candidate_count = candidates.candidate_count;
  c.obstacle_count = spec.obstacle_count;
  c.canonical_order = c.memory_lineage_valid = c.candidate_lineage_valid = 1;
  c.specification_valid = c.exact_reference_domain = 1;
  c.swept_filter_applied = c.actor_state_immutable = 1;
  c.input_candidates_immutable = 1;
  c.evidence_hash = request->evidence_hash;
  c.filter_id = request->filter_id;
  c.provenance_hash = request->provenance_hash;
  c.memory_identity = request->expected_memory_identity;
  c.memory_world_identity = request->memory->output_world_identity;
  c.candidates_identity = request->expected_candidates_identity;
  c.specification_identity = request->expected_specification_identity;
  c.actor_entity_id = spec.actor_entity_id;
  for (uint32_t i = 0; i < candidates.candidate_count; ++i) {
    auto& receipt = c.receipts[i];
    receipt.candidate_index = i;
    receipt.safe = results[i].safe;
    receipt.evaluated_obstacle_count = results[i].evaluated_pairs;
    receipt.action_id = results[i].action_id;
    receipt.blocking_obstacle_entity_id = results[i].blocking_obstacle_id;
    receipt.minimum_quadratic_margin = results[i].minimum_quadratic_margin;
    if (results[i].safe)
      c.actions[c.admissible_count++] = candidates.actions[i];
    else
      ++c.blocked_count;
  }
  struct InputKey { uint64_t memory, candidates, specification, filter; } key{
      c.memory_identity, c.candidates_identity, c.specification_identity,
      c.filter_id};
  c.input_content_identity = content_id(&key, sizeof(key));
  wm_memory_candidate_obstacle_admissibility_summary staged_summary{};
  summarize(c, staged_summary);
  std::memcpy(output, &c, sizeof(c));
  std::memcpy(output_summary, &staged_summary, sizeof(staged_summary));
  return 0;
}
