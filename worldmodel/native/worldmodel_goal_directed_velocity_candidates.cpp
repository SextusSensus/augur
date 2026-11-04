#include "worldmodel_goal_directed_velocity_candidates.h"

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
bool memory_valid(const wm_persistent_world_memory_certificate& memory) {
  return memory.struct_size == sizeof(memory) && memory.abi_version == 227 &&
         memory.accepted == 1 &&
         memory.status == WM_PERSISTENT_WORLD_MEMORY_COMPLETE &&
         memory.complete == 1 && memory.abstained == 0 &&
         memory.prior_lineage_valid == 1 && memory.ingress_lineage_valid == 1 &&
         memory.endpoint_integrity == 1 && memory.permutation_invariant == 1 &&
         memory.atomic_update == 1 && memory.explicit_association_only == 1 &&
         memory.perception_performed == 0 && memory.association_inferred == 0 &&
         memory.planning_performed == 0 && memory.policy_authorized == 0 &&
         memory.execution_authorized == 0 &&
         memory.output_world_identity ==
             content_id(&memory.world, sizeof(memory.world));
}
bool goal_valid(const wm_physical_goal_specification& goal) {
  if (goal.struct_size != sizeof(goal) || goal.abi_version != 229 ||
      goal.proposal_only != 1 || !goal.revision ||
      goal.goal_kind != WM_GOAL_KIND_ENTITY_POSITION ||
      !goal.active_component_mask || goal.active_component_mask > 7 ||
      goal.reserved0 || goal.reserved1 || !goal.evidence_hash || !goal.goal_id ||
      !goal.provenance_hash || !goal.target_entity_id ||
      !goal.canonical_frame_id || !goal.cost_semantics_id)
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
const wm_unified_world_entity* entity(const wm_unified_physical_world_state& world,
                                      uint64_t entity_id) {
  for (uint32_t i = 0; i < world.entity_count; ++i)
    if (world.entities[i].entity_id == entity_id) return &world.entities[i];
  return nullptr;
}
void summarize(const wm_goal_directed_velocity_candidates_certificate& c,
               wm_goal_directed_velocity_candidates_summary& s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 231;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.abstention_reason = c.abstention_reason;
  s.proposal_only = 1;
  s.candidate_count = c.candidate_count;
  s.action_dimension = c.action_dimension;
  s.goal_direction_included = c.goal_direction_included;
  s.action_selection_performed = c.action_selection_performed;
  s.execution_authorized = c.execution_authorized;
  s.generator_id = c.generator_id;
  s.goal_id = c.goal_id;
  s.actor_entity_id = c.actor_entity_id;
  s.target_entity_id = c.target_entity_id;
  s.interval_start_tick = c.interval_start_tick;
  s.interval_end_tick = c.interval_end_tick;
  s.input_content_identity = c.input_content_identity;
}
}

extern "C" uint32_t wm_generate_goal_directed_velocity_candidates(
    const wm_goal_directed_velocity_candidates_request* request,
    wm_goal_directed_velocity_candidates_certificate* output,
    wm_goal_directed_velocity_candidates_summary* output_summary) {
  if (!request || !output || !output_summary || !request->memory || !request->goal ||
      !request->specification)
    return invalid;
  if (request->struct_size != sizeof(*request) || request->abi_version != 231 ||
      request->proposal_only != 1 || !request->revision || request->reserved0 ||
      request->reserved1 || request->reserved2 || request->reserved3 ||
      !request->evidence_hash || !request->generator_id ||
      !request->provenance_hash || !request->sealing_identity ||
      !request->expected_memory_identity || !request->expected_goal_identity ||
      !request->expected_specification_identity ||
      request->expected_memory_identity !=
          content_id(request->memory, sizeof(*request->memory)) ||
      request->expected_goal_identity !=
          content_id(request->goal, sizeof(*request->goal)) ||
      request->expected_specification_identity !=
          content_id(request->specification, sizeof(*request->specification)))
    return invalid;
  const void* inputs[] = {request, request->memory, request->goal,
                          request->specification};
  const size_t sizes[] = {sizeof(*request), sizeof(*request->memory),
                          sizeof(*request->goal), sizeof(*request->specification)};
  if (overlaps(output, sizeof(*output), output_summary, sizeof(*output_summary)))
    return alias;
  for (uint32_t i = 0; i < 4; ++i)
    if (overlaps(output, sizeof(*output), inputs[i], sizes[i]) ||
        overlaps(output_summary, sizeof(*output_summary), inputs[i], sizes[i]))
      return alias;
  if (!memory_valid(*request->memory) || !goal_valid(*request->goal)) return invalid;
  const auto& spec = *request->specification;
  if (spec.struct_size != sizeof(spec) || spec.abi_version != 231 ||
      spec.proposal_only != 1 || !spec.revision || spec.include_hold > 1 ||
      spec.include_axis_probes > 1 || spec.include_goal_direction > 1 ||
      (!spec.include_hold && !spec.include_axis_probes &&
       !spec.include_goal_direction) ||
      spec.reserved0 || !spec.evidence_hash || !spec.specification_id ||
      !spec.provenance_hash || !spec.actor_entity_id || !spec.horizon_ticks ||
      !std::isfinite(spec.speed_m_s) || !(spec.speed_m_s > 0) ||
      request->memory->world.observation_tick >
          UINT64_MAX - spec.horizon_ticks ||
      request->goal->canonical_frame_id !=
          request->memory->world.canonical_frame_id)
    return invalid;
  uint32_t dimension = 0;
  for (uint32_t i = 0; i < 3; ++i) {
    const bool active = (request->goal->active_component_mask &
                         (UINT32_C(1) << i)) != 0;
    if ((active && !spec.axis_ids[i]) || (!active && spec.axis_ids[i]))
      return invalid;
    if (active) {
      ++dimension;
      for (uint32_t j = i + 1; j < 3; ++j)
        if (spec.axis_ids[i] == spec.axis_ids[j]) return invalid;
    }
  }
  const auto* actor = entity(request->memory->world, spec.actor_entity_id);
  const auto* target = entity(request->memory->world,
                              request->goal->target_entity_id);
  if (!actor || !target || actor->canonical_frame_id != request->goal->canonical_frame_id ||
      target->canonical_frame_id != request->goal->canonical_frame_id)
    return invalid;
  for (uint32_t i = 0; i < 3; ++i)
    if (!interval_valid(target->position_m[i])) return invalid;

  auto staged = std::unique_ptr<wm_goal_directed_velocity_candidates_certificate>(
      new (std::nothrow) wm_goal_directed_velocity_candidates_certificate{});
  if (!staged) return invalid;
  auto& c = *staged;
  c.struct_size = sizeof(c);
  c.abi_version = 231;
  c.accepted = c.complete = 1;
  c.status = WM_GOAL_VELOCITY_CANDIDATES_COMPLETE;
  c.revision = request->revision;
  c.action_dimension = dimension;
  c.canonical_order = c.memory_lineage_valid = c.goal_lineage_valid = 1;
  c.finite_values = c.speed_bound_respected = c.temporal_interval_valid = 1;
  c.candidate_generation_performed = 1;
  c.evidence_hash = request->evidence_hash;
  c.generator_id = request->generator_id;
  c.provenance_hash = request->provenance_hash;
  c.memory_identity = request->expected_memory_identity;
  c.memory_world_identity = request->memory->output_world_identity;
  c.memory_world_id = request->memory->world.world_state_id;
  c.goal_identity = request->expected_goal_identity;
  c.goal_id = request->goal->goal_id;
  c.specification_identity = request->expected_specification_identity;
  c.specification_id = spec.specification_id;
  c.actor_entity_id = spec.actor_entity_id;
  c.target_entity_id = request->goal->target_entity_id;
  c.interval_start_tick = request->memory->world.observation_tick;
  c.interval_end_tick = c.interval_start_tick + spec.horizon_ticks;

  double vectors[WM_GOAL_VELOCITY_MAX_CANDIDATES][3]{};
  auto add_vector = [&](const double vector[3]) {
    for (uint32_t i = 0; i < c.candidate_count; ++i)
      if (std::memcmp(vectors[i], vector, sizeof(vectors[i])) == 0) {
        c.duplicate_vectors_removed = 1;
        return true;
      }
    if (c.candidate_count >= WM_GOAL_VELOCITY_MAX_CANDIDATES) return false;
    std::memcpy(vectors[c.candidate_count], vector, sizeof(vectors[0]));
    ++c.candidate_count;
    return true;
  };
  const double zero[3]{0, 0, 0};
  if (spec.include_hold) {
    if (!add_vector(zero)) return invalid;
    c.hold_included = 1;
  }
  if (spec.include_axis_probes) {
    for (uint32_t i = 0; i < 3; ++i) {
      if (!(request->goal->active_component_mask & (UINT32_C(1) << i))) continue;
      double negative[3]{0, 0, 0};
      double positive[3]{0, 0, 0};
      negative[i] = -spec.speed_m_s;
      positive[i] = spec.speed_m_s;
      if (!add_vector(negative) || !add_vector(positive)) return invalid;
    }
    c.axis_probes_included = 1;
  }
  if (spec.include_goal_direction) {
    double direction[3]{0, 0, 0};
    double norm_squared = 0;
    for (uint32_t i = 0; i < 3; ++i) {
      if (!(request->goal->active_component_mask & (UINT32_C(1) << i))) continue;
      direction[i] = request->goal->target_position_m[i].nominal -
                     target->position_m[i].nominal;
      norm_squared += direction[i] * direction[i];
    }
    if (!std::isfinite(norm_squared)) return invalid;
    if (norm_squared > 0) {
      const double scale = spec.speed_m_s / std::sqrt(norm_squared);
      for (double& value : direction) value *= scale;
      const uint32_t before = c.candidate_count;
      if (!add_vector(direction)) return invalid;
      c.goal_direction_included = c.candidate_count != before;
    } else {
      c.duplicate_vectors_removed = 1;
    }
  }
  if (!c.candidate_count) return invalid;
  for (uint32_t i = 0; i < c.candidate_count; ++i) {
    auto& action = c.actions[i];
    action.struct_size = sizeof(action);
    action.abi_version = 128;
    action.proposal_only = 1;
    action.action_revision = request->revision;
    action.source_kind = WM_TRANSITION_ACTION_COMMANDED;
    action.channel_count = dimension;
    action.embodiment_id = request->memory->world.embodiment_id;
    action.action_space_id = request->memory->world.action_space_id;
    action.clock_domain_id = request->memory->world.clock_domain_id;
    action.interval_start_tick = c.interval_start_tick;
    action.interval_end_tick = c.interval_end_tick;
    uint32_t channel = 0;
    for (uint32_t component = 0; component < 3; ++component) {
      if (!(request->goal->active_component_mask &
            (UINT32_C(1) << component)))
        continue;
      action.axis_ids[channel] = spec.axis_ids[component];
      action.axis_units[channel] = WM_STATE_UNIT_METER_PER_SECOND;
      action.values[channel] = action.lower_bounds[channel] =
          action.upper_bounds[channel] = vectors[i][component];
      ++channel;
    }
    struct ActionKey {
      uint64_t generator, specification, goal, actor;
      uint32_t ordinal, reserved;
      double values[3];
    } key{};
    key.generator = request->generator_id;
    key.specification = spec.specification_id;
    key.goal = request->goal->goal_id;
    key.actor = spec.actor_entity_id;
    key.ordinal = i;
    std::memcpy(key.values, vectors[i], sizeof(key.values));
    action.action_id = content_id(&key, sizeof(key));
    key.ordinal += WM_GOAL_VELOCITY_MAX_CANDIDATES;
    action.candidate_id = content_id(&key, sizeof(key));
    key.ordinal += WM_GOAL_VELOCITY_MAX_CANDIDATES;
    action.action_evidence_hash = content_id(&key, sizeof(key));
    key.ordinal += WM_GOAL_VELOCITY_MAX_CANDIDATES;
    action.action_provenance_hash = content_id(&key, sizeof(key));
    if (!action.action_id || !action.candidate_id || !action.action_evidence_hash ||
        !action.action_provenance_hash)
      return invalid;
  }
  struct InputIdentity {
    uint64_t memory, goal, specification, generator;
  } identity{c.memory_identity, c.goal_identity, c.specification_identity,
             c.generator_id};
  c.input_content_identity = content_id(&identity, sizeof(identity));
  wm_goal_directed_velocity_candidates_summary summary{};
  summarize(c, summary);
  std::memcpy(output, &c, sizeof(c));
  std::memcpy(output_summary, &summary, sizeof(summary));
  return 0;
}

