#include "worldmodel_memory_candidate_obstacle_admissibility.h"

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>

namespace {
uint64_t id(const void* value, size_t size) {
  return wm_certificate_content_id(
      static_cast<const unsigned char*>(value), size);
}
wm_unified_interval exact(double value) { return {value, value, value}; }
void entity(wm_unified_world_entity& value, uint32_t index, uint64_t entity_id,
            uint32_t kind, uint32_t geometry, double x, double y) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 226;
  value.entity_index = index;
  value.entity_kind = kind;
  value.lifecycle = WM_UNIFIED_ENTITY_ACTIVE;
  value.geometry_kind = geometry;
  value.observed = 1;
  value.entity_id = entity_id;
  value.canonical_frame_id = 19;
  value.observation_source_id = 70;
  value.last_observed_tick = 10;
  value.provenance_hash = 80 + entity_id;
  value.position_m[0] = exact(x);
  value.position_m[1] = exact(y);
  value.position_m[2] = exact(0);
  for (auto& item : value.orientation_xyzw) item = exact(0);
  value.orientation_xyzw[3] = exact(1);
  for (auto& item : value.linear_velocity_m_s) item = exact(0);
  for (auto& item : value.angular_velocity_rad_s) item = exact(0);
  for (auto& item : value.extent_m) item = exact(0.2);
  value.mass_kg = exact(1);
  value.friction_coefficient = exact(0.5);
  value.restitution_coefficient = exact(0);
}
void memory(wm_persistent_world_memory_certificate& value) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 227;
  value.accepted = value.complete = 1;
  value.status = WM_PERSISTENT_WORLD_MEMORY_COMPLETE;
  value.revision = 1;
  value.prior_lineage_valid = value.ingress_lineage_valid = 1;
  value.endpoint_integrity = value.permutation_invariant = 1;
  value.atomic_update = value.explicit_association_only = 1;
  value.evidence_hash = 1;
  value.update_id = 2;
  value.provenance_hash = 3;
  value.prior_world_identity = 4;
  value.ingress_identity = 5;
  auto& world = value.world;
  world.struct_size = sizeof(world);
  world.abi_version = 226;
  world.proposal_only = 1;
  world.revision = 1;
  world.entity_count = 2;
  world.canonical_order = 1;
  world.evidence_hash = 11;
  world.world_state_id = 12;
  world.provenance_hash = 13;
  world.sealing_identity = 14;
  world.live_state_identity = 15;
  world.model_id = 16;
  world.embodiment_id = 17;
  world.action_space_id = 18;
  world.canonical_frame_id = 19;
  world.clock_domain_id = 20;
  world.observation_tick = 10;
  auto& snapshot = world.physical_snapshot;
  snapshot.struct_size = sizeof(snapshot);
  snapshot.abi_version = 127;
  snapshot.proposal_only = 1;
  snapshot.snapshot_revision = 1;
  snapshot.snapshot_evidence_hash = 21;
  snapshot.snapshot_id = 22;
  snapshot.snapshot_provenance_hash = 23;
  snapshot.live_state_identity = 15;
  snapshot.embodiment_id = 17;
  snapshot.action_space_id = 18;
  snapshot.clock_domain_id = 20;
  snapshot.observation_tick = 10;
  world.physical_snapshot_identity = id(&snapshot, sizeof(snapshot));
  entity(world.entities[0], 0, 100, WM_UNIFIED_ENTITY_ROBOT,
         WM_UNIFIED_GEOMETRY_SPHERE, 0, 0);
  entity(world.entities[1], 1, 300, WM_UNIFIED_ENTITY_RIGID_OBJECT,
         WM_UNIFIED_GEOMETRY_BOX, 1, 0);
  value.output_world_identity = id(&world, sizeof(world));
}
void goal(wm_physical_goal_specification& value) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 229;
  value.proposal_only = 1;
  value.revision = 1;
  value.goal_kind = WM_GOAL_KIND_ENTITY_POSITION;
  value.active_component_mask = 3;
  value.evidence_hash = 31;
  value.goal_id = 32;
  value.provenance_hash = 33;
  value.target_entity_id = 100;
  value.canonical_frame_id = 19;
  value.cost_semantics_id = 34;
  value.target_position_m[0] = exact(2);
  value.target_position_m[1] = exact(1);
  value.target_position_m[2] = exact(0);
  value.component_weights[0] = value.component_weights[1] = 1;
}
void generate(const wm_persistent_world_memory_certificate& state,
              const wm_physical_goal_specification& target,
              wm_goal_directed_velocity_candidates_certificate& output) {
  wm_goal_velocity_candidate_specification specification{};
  specification.struct_size = sizeof(specification);
  specification.abi_version = 231;
  specification.proposal_only = 1;
  specification.revision = 1;
  specification.include_hold = specification.include_axis_probes = 1;
  specification.include_goal_direction = 1;
  specification.evidence_hash = 41;
  specification.specification_id = 42;
  specification.provenance_hash = 43;
  specification.actor_entity_id = 100;
  specification.horizon_ticks = 10;
  specification.axis_ids[0] = 101;
  specification.axis_ids[1] = 102;
  specification.speed_m_s = 2;
  wm_goal_directed_velocity_candidates_request request{};
  request.struct_size = sizeof(request);
  request.abi_version = 231;
  request.proposal_only = 1;
  request.revision = 1;
  request.evidence_hash = 51;
  request.generator_id = 52;
  request.provenance_hash = 53;
  request.sealing_identity = 54;
  request.memory = &state;
  request.goal = &target;
  request.specification = &specification;
  request.expected_memory_identity = id(&state, sizeof(state));
  request.expected_goal_identity = id(&target, sizeof(target));
  request.expected_specification_identity = id(&specification, sizeof(specification));
  wm_goal_directed_velocity_candidates_summary summary{};
  if (wm_generate_goal_directed_velocity_candidates(&request, &output, &summary))
    std::abort();
}
void specification(wm_memory_obstacle_filter_specification& value) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 233;
  value.proposal_only = 1;
  value.revision = 1;
  value.obstacle_count = 1;
  value.slices = 32;
  value.component_indices[0] = 0;
  value.component_indices[1] = 1;
  value.evidence_hash = 61;
  value.specification_id = 62;
  value.provenance_hash = 63;
  value.actor_entity_id = 100;
  value.obstacle_entity_ids[0] = 300;
  value.duration_seconds = 1;
  value.robot_radius_m = 0.1;
  value.safety_margin_m = 0.05;
  value.strict_clearance_epsilon_m = 1e-6;
}
void request(wm_memory_candidate_obstacle_admissibility_request& value,
             const wm_persistent_world_memory_certificate& state,
             const wm_goal_directed_velocity_candidates_certificate& candidates,
             const wm_memory_obstacle_filter_specification& spec) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 233;
  value.proposal_only = 1;
  value.revision = 1;
  value.evidence_hash = 71;
  value.filter_id = 72;
  value.provenance_hash = 73;
  value.sealing_identity = 74;
  value.memory = &state;
  value.candidates = &candidates;
  value.specification = &spec;
  value.expected_memory_identity = id(&state, sizeof(state));
  value.expected_candidates_identity = id(&candidates, sizeof(candidates));
  value.expected_specification_identity = id(&spec, sizeof(spec));
}
bool unchanged_invalid(wm_memory_candidate_obstacle_admissibility_request query,
                       wm_memory_candidate_obstacle_admissibility_certificate& out,
                       wm_memory_candidate_obstacle_admissibility_summary& summary) {
  const auto before = out;
  const auto before_summary = summary;
  return wm_filter_memory_candidates_against_obstacles(&query, &out, &summary) != 0 &&
         std::memcmp(&out, &before, sizeof(out)) == 0 &&
         std::memcmp(&summary, &before_summary, sizeof(summary)) == 0;
}
} // namespace

int main() {
  auto state = std::make_unique<wm_persistent_world_memory_certificate>();
  auto target = std::make_unique<wm_physical_goal_specification>();
  auto candidates =
      std::make_unique<wm_goal_directed_velocity_candidates_certificate>();
  auto spec = std::make_unique<wm_memory_obstacle_filter_specification>();
  auto query =
      std::make_unique<wm_memory_candidate_obstacle_admissibility_request>();
  auto result =
      std::make_unique<wm_memory_candidate_obstacle_admissibility_certificate>();
  auto replay =
      std::make_unique<wm_memory_candidate_obstacle_admissibility_certificate>();
  auto summary =
      std::make_unique<wm_memory_candidate_obstacle_admissibility_summary>();
  auto replay_summary =
      std::make_unique<wm_memory_candidate_obstacle_admissibility_summary>();
  memory(*state);
  goal(*target);
  generate(*state, *target, *candidates);
  specification(*spec);
  request(*query, *state, *candidates, *spec);
  const auto state_before = *state;
  const auto candidates_before = *candidates;
  if (wm_filter_memory_candidates_against_obstacles(
          query.get(), result.get(), summary.get()) ||
      result->input_candidate_count != candidates->candidate_count ||
      !result->blocked_count || !result->admissible_count ||
      result->admissible_count + result->blocked_count !=
          result->input_candidate_count ||
      result->prediction_performed || result->goal_ranking_performed ||
      result->action_selection_performed || result->collision_free ||
      result->safety_authorized || result->execution_authorized ||
      std::memcmp(state.get(), &state_before, sizeof(*state)) ||
      std::memcmp(candidates.get(), &candidates_before, sizeof(*candidates)))
    return 1;
  bool positive_x_blocked = false, positive_y_safe = false, hold_safe = false;
  for (uint32_t i = 0; i < candidates->candidate_count; ++i) {
    const auto& action = candidates->actions[i];
    if (action.values[0] == 2 && action.values[1] == 0)
      positive_x_blocked = !result->receipts[i].safe &&
          result->receipts[i].blocking_obstacle_entity_id == 300;
    if (action.values[0] == 0 && action.values[1] == 2)
      positive_y_safe = result->receipts[i].safe != 0;
    if (action.values[0] == 0 && action.values[1] == 0)
      hold_safe = result->receipts[i].safe != 0;
  }
  if (!positive_x_blocked || !positive_y_safe || !hold_safe) return 2;
  if (wm_filter_memory_candidates_against_obstacles(
          query.get(), replay.get(), replay_summary.get()) ||
      std::memcmp(result.get(), replay.get(), sizeof(*result)) ||
      std::memcmp(summary.get(), replay_summary.get(), sizeof(*summary)))
    return 3;

  state->world.entities[1].position_m[0] = exact(2.35);
  state->output_world_identity = id(&state->world, sizeof(state->world));
  generate(*state, *target, *candidates);
  request(*query, *state, *candidates, *spec);
  if (wm_filter_memory_candidates_against_obstacles(
          query.get(), result.get(), summary.get()))
    return 4;
  bool boundary_blocked = false;
  for (uint32_t i = 0; i < candidates->candidate_count; ++i)
    if (candidates->actions[i].values[0] == 2 &&
        candidates->actions[i].values[1] == 0)
      boundary_blocked = !result->receipts[i].safe;
  if (!boundary_blocked) return 5;

  spec->strict_clearance_epsilon_m = 0;
  request(*query, *state, *candidates, *spec);
  if (wm_filter_memory_candidates_against_obstacles(
          query.get(), result.get(), summary.get()))
    return 6;
  bool tangent_nonpenetrating = false;
  for (uint32_t i = 0; i < candidates->candidate_count; ++i)
    if (candidates->actions[i].values[0] == 2 &&
        candidates->actions[i].values[1] == 0)
      tangent_nonpenetrating = result->receipts[i].safe != 0;
  if (!tangent_nonpenetrating) return 7;
  specification(*spec);

  state->world.entities[1].position_m[0] = exact(0);
  for (auto& extent : state->world.entities[1].extent_m) extent = exact(1);
  state->output_world_identity = id(&state->world, sizeof(state->world));
  generate(*state, *target, *candidates);
  request(*query, *state, *candidates, *spec);
  if (wm_filter_memory_candidates_against_obstacles(
          query.get(), result.get(), summary.get()) ||
      result->admissible_count != 0 ||
      result->blocked_count != result->input_candidate_count)
    return 8;

  memory(*state);
  generate(*state, *target, *candidates);
  request(*query, *state, *candidates, *spec);
  ++query->expected_memory_identity;
  if (!unchanged_invalid(*query, *result, *summary)) return 9;
  request(*query, *state, *candidates, *spec);
  spec->obstacle_entity_ids[0] = 100;
  query->expected_specification_identity = id(spec.get(), sizeof(*spec));
  if (!unchanged_invalid(*query, *result, *summary)) return 10;
  specification(*spec);
  request(*query, *state, *candidates, *spec);
  state->world.entities[1].linear_velocity_m_s[0] = exact(0.1);
  state->output_world_identity = id(&state->world, sizeof(state->world));
  query->expected_memory_identity = id(state.get(), sizeof(*state));
  if (!unchanged_invalid(*query, *result, *summary)) return 11;
  memory(*state);
  state->world.entities[1].orientation_xyzw[2] = exact(0.1);
  state->world.entities[1].orientation_xyzw[3] = exact(0.995);
  state->output_world_identity = id(&state->world, sizeof(state->world));
  generate(*state, *target, *candidates);
  request(*query, *state, *candidates, *spec);
  if (!unchanged_invalid(*query, *result, *summary)) return 12;
  memory(*state);
  state->world.entities[1].position_m[0] = {0.9, 1.0, 1.1};
  state->output_world_identity = id(&state->world, sizeof(state->world));
  generate(*state, *target, *candidates);
  request(*query, *state, *candidates, *spec);
  if (!unchanged_invalid(*query, *result, *summary)) return 13;
  memory(*state);
  request(*query, *state, *candidates, *spec);
  alignas(wm_memory_candidate_obstacle_admissibility_certificate)
      unsigned char storage[
          sizeof(wm_memory_candidate_obstacle_admissibility_certificate)]{};
  if (wm_filter_memory_candidates_against_obstacles(
          query.get(),
          reinterpret_cast<wm_memory_candidate_obstacle_admissibility_certificate*>(
              storage),
          reinterpret_cast<wm_memory_candidate_obstacle_admissibility_summary*>(
              storage)) != 7)
    return 14;
  std::puts("ABI233 memory candidate obstacle admissibility: valid");
  return 0;
}
