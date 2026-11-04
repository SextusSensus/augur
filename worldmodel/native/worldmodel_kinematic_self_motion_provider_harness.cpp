#include "worldmodel_kinematic_self_motion_provider.h"

#include <cmath>
#include <cstdio>
#include <cstring>
#include <memory>

namespace {
uint64_t id(const void* value, size_t size) {
  return wm_certificate_content_id(
      static_cast<const unsigned char*>(value), size);
}
wm_unified_interval exact(double value) { return {value, value, value}; }

void entity(wm_unified_world_entity& value, uint32_t index, uint64_t entity_id,
            uint32_t kind, double x, double y, double z) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 226;
  value.entity_index = index;
  value.entity_kind = kind;
  value.lifecycle = WM_UNIFIED_ENTITY_ACTIVE;
  value.geometry_kind = WM_UNIFIED_GEOMETRY_BOX;
  value.observed = 1;
  value.entity_id = entity_id;
  value.canonical_frame_id = 19;
  value.observation_source_id = 70;
  value.last_observed_tick = 10;
  value.provenance_hash = 80 + entity_id;
  value.position_m[0] = exact(x);
  value.position_m[1] = exact(y);
  value.position_m[2] = exact(z);
  for (auto& item : value.orientation_xyzw) item = exact(0);
  value.orientation_xyzw[3] = exact(1);
  for (auto& item : value.linear_velocity_m_s) item = exact(0);
  for (auto& item : value.angular_velocity_rad_s) item = exact(0);
  for (auto& item : value.extent_m) item = exact(0.1);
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
  snapshot.live_state_identity = world.live_state_identity;
  snapshot.embodiment_id = world.embodiment_id;
  snapshot.action_space_id = world.action_space_id;
  snapshot.clock_domain_id = world.clock_domain_id;
  snapshot.observation_tick = world.observation_tick;
  world.physical_snapshot_identity = id(&snapshot, sizeof(snapshot));
  entity(world.entities[0], 0, 100, WM_UNIFIED_ENTITY_ROBOT, 1, 2, 3);
  entity(world.entities[1], 1, 200, WM_UNIFIED_ENTITY_RIGID_OBJECT, 9, 8, 7);
  value.output_world_identity = id(&world, sizeof(world));
}

void action(wm_observed_transition_action& value,
            const wm_unified_physical_world_state& world) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 128;
  value.proposal_only = 1;
  value.action_revision = 1;
  value.source_kind = WM_TRANSITION_ACTION_COMMANDED;
  value.channel_count = 3;
  value.action_evidence_hash = 31;
  value.action_id = 32;
  value.action_provenance_hash = 33;
  value.candidate_id = 34;
  value.embodiment_id = world.embodiment_id;
  value.action_space_id = world.action_space_id;
  value.clock_domain_id = world.clock_domain_id;
  value.interval_start_tick = 10;
  value.interval_end_tick = 30;
  const double velocities[3]{2, -1, 0.5};
  for (uint32_t i = 0; i < 3; ++i) {
    value.axis_ids[i] = 101 + i;
    value.axis_units[i] = WM_STATE_UNIT_METER_PER_SECOND;
    value.values[i] = value.lower_bounds[i] = value.upper_bounds[i] =
        velocities[i];
  }
}

void timing(wm_exact_transition_timing& value) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 128;
  value.proposal_only = 1;
  value.timing_revision = 1;
  value.timing_evidence_hash = 41;
  value.timing_id = 42;
  value.timing_provenance_hash = 43;
  value.clock_domain_id = 20;
  value.before_tick = 10;
  value.after_tick = 30;
  value.seconds_numerator = 1;
  value.ticks_denominator = 10;
  value.elapsed_seconds_numerator = 2;
  value.elapsed_seconds_denominator = 1;
}

void request(wm_kinematic_self_motion_provider_request& value,
             const wm_persistent_world_memory_certificate& memory_value,
             const wm_observed_transition_action& action_value,
             const wm_exact_transition_timing& timing_value) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 232;
  value.proposal_only = 1;
  value.revision = 1;
  value.component_indices[0] = 0;
  value.component_indices[1] = 1;
  value.component_indices[2] = 2;
  value.evidence_hash = 51;
  value.result_id = 52;
  value.provenance_hash = 53;
  value.sealing_identity = 54;
  value.provider_id = 55;
  value.actor_entity_id = 100;
  value.memory = &memory_value;
  value.action = &action_value;
  value.timing = &timing_value;
  value.expected_memory_identity = id(&memory_value, sizeof(memory_value));
  value.expected_action_identity = id(&action_value, sizeof(action_value));
  value.expected_timing_identity = id(&timing_value, sizeof(timing_value));
}

bool unchanged_invalid(wm_kinematic_self_motion_provider_request query,
                       wm_kinematic_self_motion_provider_certificate& output,
                       wm_kinematic_self_motion_provider_summary& summary) {
  const auto before_output = output;
  const auto before_summary = summary;
  return wm_build_kinematic_self_motion_provider(&query, &output, &summary) != 0 &&
         std::memcmp(&output, &before_output, sizeof(output)) == 0 &&
         std::memcmp(&summary, &before_summary, sizeof(summary)) == 0;
}
} // namespace

int main() {
  auto state = std::make_unique<wm_persistent_world_memory_certificate>();
  auto command = std::make_unique<wm_observed_transition_action>();
  auto clock = std::make_unique<wm_exact_transition_timing>();
  auto query = std::make_unique<wm_kinematic_self_motion_provider_request>();
  auto result = std::make_unique<wm_kinematic_self_motion_provider_certificate>();
  auto replay = std::make_unique<wm_kinematic_self_motion_provider_certificate>();
  auto summary = std::make_unique<wm_kinematic_self_motion_provider_summary>();
  auto replay_summary = std::make_unique<wm_kinematic_self_motion_provider_summary>();
  memory(*state);
  action(*command, state->world);
  timing(*clock);
  request(*query, *state, *command, *clock);
  const auto memory_before = *state;
  if (wm_build_kinematic_self_motion_provider(query.get(), result.get(),
                                               summary.get()) ||
      !result->actor_only_motion || !result->prediction_hypotheses_only ||
      result->prediction_committed_to_memory || result->execution_authorized ||
      result->provider_result.alternative_count != 1 ||
      result->provider_result.alternatives[0].effect_count != 3 ||
      std::abs(result->provider_result.alternatives[0].next_world.entities[0]
                   .position_m[0].nominal - 5) > 1e-12 ||
      std::abs(result->provider_result.alternatives[0].next_world.entities[0]
                   .position_m[1].nominal - 0) > 1e-12 ||
      std::abs(result->provider_result.alternatives[0].next_world.entities[0]
                   .position_m[2].nominal - 4) > 1e-12 ||
      std::memcmp(&result->provider_result.alternatives[0].next_world.entities[1]
                       .position_m,
                  &state->world.entities[1].position_m,
                  sizeof(state->world.entities[1].position_m)) ||
      std::memcmp(state.get(), &memory_before, sizeof(*state)))
    return 1;
  if (wm_build_kinematic_self_motion_provider(query.get(), replay.get(),
                                               replay_summary.get()) ||
      std::memcmp(result.get(), replay.get(), sizeof(*result)) ||
      std::memcmp(summary.get(), replay_summary.get(), sizeof(*summary)))
    return 2;

  wm_memory_conditioned_transition_request compose{};
  compose.struct_size = sizeof(compose);
  compose.abi_version = 228;
  compose.proposal_only = 1;
  compose.revision = 1;
  compose.reference_model_kind = WM_UNIFIED_REFERENCE_EXTERNAL_RESULT;
  compose.requested_alternative_capacity = 1;
  compose.evidence_hash = 61;
  compose.cycle_id = 62;
  compose.provenance_hash = 63;
  compose.sealing_identity = 64;
  compose.provider_id = query->provider_id;
  compose.memory_certificate = state.get();
  compose.action = command.get();
  compose.timing = clock.get();
  compose.provider_result = &result->provider_result;
  compose.expected_memory_certificate_identity = id(state.get(), sizeof(*state));
  compose.expected_action_identity = id(command.get(), sizeof(*command));
  compose.expected_timing_identity = id(clock.get(), sizeof(*clock));
  compose.expected_provider_result_identity =
      id(&result->provider_result, sizeof(result->provider_result));
  auto composed = std::make_unique<wm_memory_conditioned_transition_certificate>();
  wm_memory_conditioned_transition_summary composed_summary{};
  if (wm_predict_from_persistent_world_memory(&compose, composed.get(),
                                               &composed_summary) ||
      composed->alternative_count != 1 || !composed->prediction_hypotheses_only ||
      composed->prediction_committed_to_memory || composed->execution_authorized)
    return 3;

  ++query->expected_memory_identity;
  if (!unchanged_invalid(*query, *result, *summary)) return 4;
  request(*query, *state, *command, *clock);
  query->actor_entity_id = 999;
  if (!unchanged_invalid(*query, *result, *summary)) return 5;
  request(*query, *state, *command, *clock);
  command->axis_units[0] = WM_STATE_UNIT_RADIAN_PER_SECOND;
  query->expected_action_identity = id(command.get(), sizeof(*command));
  if (!unchanged_invalid(*query, *result, *summary)) return 6;
  action(*command, state->world);
  request(*query, *state, *command, *clock);
  query->component_indices[1] = 0;
  if (!unchanged_invalid(*query, *result, *summary)) return 7;
  request(*query, *state, *command, *clock);
  clock->elapsed_seconds_numerator = 0;
  query->expected_timing_identity = id(clock.get(), sizeof(*clock));
  if (!unchanged_invalid(*query, *result, *summary)) return 8;
  timing(*clock);
  request(*query, *state, *command, *clock);
  clock->elapsed_seconds_numerator = 1;
  query->expected_timing_identity = id(clock.get(), sizeof(*clock));
  if (!unchanged_invalid(*query, *result, *summary)) return 9;
  timing(*clock);
  request(*query, *state, *command, *clock);
  state->execution_authorized = 1;
  query->expected_memory_identity = id(state.get(), sizeof(*state));
  if (!unchanged_invalid(*query, *result, *summary)) return 10;
  state->execution_authorized = 0;
  state->output_world_identity = id(&state->world, sizeof(state->world));
  request(*query, *state, *command, *clock);
  alignas(wm_kinematic_self_motion_provider_certificate)
      unsigned char storage[sizeof(wm_kinematic_self_motion_provider_certificate)]{};
  if (wm_build_kinematic_self_motion_provider(
          query.get(),
          reinterpret_cast<wm_kinematic_self_motion_provider_certificate*>(storage),
          reinterpret_cast<wm_kinematic_self_motion_provider_summary*>(storage)) != 7)
    return 11;
  std::puts("ABI232 kinematic self-motion provider: valid");
  return 0;
}
