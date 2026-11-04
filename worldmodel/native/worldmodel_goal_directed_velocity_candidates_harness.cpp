#include "worldmodel_goal_directed_velocity_candidates.h"

#include <cmath>
#include <cstdio>
#include <cstring>

namespace {
uint64_t id(const void* value, size_t size) {
  return wm_certificate_content_id(
      static_cast<const unsigned char*>(value), size);
}
wm_unified_interval exact(double value) { return {value, value, value}; }
void memory(wm_persistent_world_memory_certificate& value, double x, double y,
            double z) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 227;
  value.accepted = value.complete = 1;
  value.status = WM_PERSISTENT_WORLD_MEMORY_COMPLETE;
  value.revision = 1;
  value.prior_lineage_valid = value.ingress_lineage_valid = 1;
  value.endpoint_integrity = value.permutation_invariant = 1;
  value.atomic_update = value.explicit_association_only = 1;
  auto& world = value.world;
  world.struct_size = sizeof(world);
  world.abi_version = 226;
  world.proposal_only = 1;
  world.revision = 1;
  world.entity_count = 1;
  world.canonical_order = 1;
  world.world_state_id = 12;
  world.embodiment_id = 17;
  world.action_space_id = 18;
  world.canonical_frame_id = 19;
  world.clock_domain_id = 20;
  world.observation_tick = 10;
  auto& entity = world.entities[0];
  entity.struct_size = sizeof(entity);
  entity.abi_version = 226;
  entity.entity_kind = WM_UNIFIED_ENTITY_ROBOT;
  entity.lifecycle = WM_UNIFIED_ENTITY_ACTIVE;
  entity.geometry_kind = WM_UNIFIED_GEOMETRY_BOX;
  entity.observed = 1;
  entity.entity_id = 200;
  entity.canonical_frame_id = 19;
  entity.position_m[0] = exact(x);
  entity.position_m[1] = exact(y);
  entity.position_m[2] = exact(z);
  value.output_world_identity = id(&world, sizeof(world));
}
void goal(wm_physical_goal_specification& value, uint32_t mask,
          double x, double y, double z) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 229;
  value.proposal_only = 1;
  value.revision = 1;
  value.goal_kind = WM_GOAL_KIND_ENTITY_POSITION;
  value.active_component_mask = mask;
  value.evidence_hash = 21;
  value.goal_id = 22;
  value.provenance_hash = 23;
  value.target_entity_id = 200;
  value.canonical_frame_id = 19;
  value.cost_semantics_id = 24;
  value.target_position_m[0] = exact(x);
  value.target_position_m[1] = exact(y);
  value.target_position_m[2] = exact(z);
  for (uint32_t i = 0; i < 3; ++i)
    if (mask & (UINT32_C(1) << i)) value.component_weights[i] = 1;
}
void specification(wm_goal_velocity_candidate_specification& value,
                   uint32_t mask) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 231;
  value.proposal_only = 1;
  value.revision = 1;
  value.include_hold = value.include_axis_probes = value.include_goal_direction = 1;
  value.evidence_hash = 31;
  value.specification_id = 32;
  value.provenance_hash = 33;
  value.actor_entity_id = 200;
  value.horizon_ticks = 10;
  value.speed_m_s = 3;
  for (uint32_t i = 0; i < 3; ++i)
    if (mask & (UINT32_C(1) << i)) value.axis_ids[i] = 101 + i;
}
void request(wm_goal_directed_velocity_candidates_request& value,
             const wm_persistent_world_memory_certificate& memory_value,
             const wm_physical_goal_specification& goal_value,
             const wm_goal_velocity_candidate_specification& spec) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 231;
  value.proposal_only = 1;
  value.revision = 1;
  value.evidence_hash = 41;
  value.generator_id = 42;
  value.provenance_hash = 43;
  value.sealing_identity = 44;
  value.memory = &memory_value;
  value.goal = &goal_value;
  value.specification = &spec;
  value.expected_memory_identity = id(&memory_value, sizeof(memory_value));
  value.expected_goal_identity = id(&goal_value, sizeof(goal_value));
  value.expected_specification_identity = id(&spec, sizeof(spec));
}
}

int main() {
  auto state = new wm_persistent_world_memory_certificate{};
  auto target = new wm_physical_goal_specification{};
  auto spec = new wm_goal_velocity_candidate_specification{};
  auto query = new wm_goal_directed_velocity_candidates_request{};
  auto result = new wm_goal_directed_velocity_candidates_certificate{};
  auto replay = new wm_goal_directed_velocity_candidates_certificate{};
  auto summary = new wm_goal_directed_velocity_candidates_summary{};
  auto replay_summary = new wm_goal_directed_velocity_candidates_summary{};
  memory(*state, 0, 0, 0);
  goal(*target, 7, 1, 2, 2);
  specification(*spec, 7);
  request(*query, *state, *target, *spec);
  if (wm_generate_goal_directed_velocity_candidates(query, result, summary) ||
      result->candidate_count != 8 || result->action_dimension != 3 ||
      !result->hold_included || !result->axis_probes_included ||
      !result->goal_direction_included ||
      std::abs(result->actions[7].values[0] - 1) > 1e-12 ||
      std::abs(result->actions[7].values[1] - 2) > 1e-12 ||
      std::abs(result->actions[7].values[2] - 2) > 1e-12 ||
      result->actions[7].interval_start_tick != 10 ||
      result->actions[7].interval_end_tick != 20 ||
      !result->candidate_generation_performed || result->prediction_performed ||
      result->ranking_performed || result->action_selection_performed ||
      result->dynamic_feasibility_proven || result->execution_authorized)
    return 1;
  if (wm_generate_goal_directed_velocity_candidates(
          query, replay, replay_summary) ||
      std::memcmp(result, replay, sizeof(*result)) ||
      std::memcmp(summary, replay_summary, sizeof(*summary)))
    return 2;

  memory(*state, 1, 2, 2);
  request(*query, *state, *target, *spec);
  if (wm_generate_goal_directed_velocity_candidates(query, result, summary) ||
      result->candidate_count != 7 || result->goal_direction_included ||
      !result->duplicate_vectors_removed)
    return 3;

  memory(*state, 0, 0, 0);
  goal(*target, 1, 1, 0, 0);
  specification(*spec, 1);
  request(*query, *state, *target, *spec);
  if (wm_generate_goal_directed_velocity_candidates(query, result, summary) ||
      result->candidate_count != 3 || !result->duplicate_vectors_removed ||
      result->action_dimension != 1)
    return 4;

  const auto result_before = *result;
  const auto summary_before = *summary;
  spec->axis_ids[1] = spec->axis_ids[0];
  query->expected_specification_identity = id(spec, sizeof(*spec));
  if (wm_generate_goal_directed_velocity_candidates(query, result, summary) == 0 ||
      std::memcmp(result, &result_before, sizeof(*result)) ||
      std::memcmp(summary, &summary_before, sizeof(*summary)))
    return 5;
  spec->axis_ids[1] = 0;
  spec->speed_m_s = 0;
  query->expected_specification_identity = id(spec, sizeof(*spec));
  if (wm_generate_goal_directed_velocity_candidates(query, result, summary) == 0 ||
      std::memcmp(result, &result_before, sizeof(*result)))
    return 6;
  spec->speed_m_s = 3;
  query->expected_specification_identity = id(spec, sizeof(*spec));
  ++query->expected_memory_identity;
  if (wm_generate_goal_directed_velocity_candidates(query, result, summary) == 0 ||
      std::memcmp(result, &result_before, sizeof(*result)))
    return 7;
  query->expected_memory_identity = id(state, sizeof(*state));
  target->target_entity_id = 999;
  query->expected_goal_identity = id(target, sizeof(*target));
  if (wm_generate_goal_directed_velocity_candidates(query, result, summary) == 0 ||
      std::memcmp(result, &result_before, sizeof(*result)))
    return 8;

  alignas(wm_goal_directed_velocity_candidates_certificate)
      unsigned char storage[sizeof(wm_goal_directed_velocity_candidates_certificate)]{};
  if (wm_generate_goal_directed_velocity_candidates(
          query,
          reinterpret_cast<wm_goal_directed_velocity_candidates_certificate*>(storage),
          reinterpret_cast<wm_goal_directed_velocity_candidates_summary*>(storage)) != 7)
    return 9;
  delete state; delete target; delete spec; delete query; delete result;
  delete replay; delete summary; delete replay_summary;
  std::puts("ABI231 goal-directed velocity candidates: valid");
  return 0;
}

