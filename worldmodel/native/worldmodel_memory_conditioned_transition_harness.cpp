#include "worldmodel_memory_conditioned_transition.h"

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

void fill_entity(wm_unified_world_entity& entity, uint32_t index,
                 uint64_t entity_id, uint64_t frame, double position,
                 double velocity) {
  std::memset(&entity, 0, sizeof(entity));
  entity.struct_size = sizeof(entity);
  entity.abi_version = 226;
  entity.entity_index = index;
  entity.entity_kind = index ? WM_UNIFIED_ENTITY_RIGID_OBJECT
                             : WM_UNIFIED_ENTITY_ROBOT;
  entity.lifecycle = WM_UNIFIED_ENTITY_ACTIVE;
  entity.geometry_kind = WM_UNIFIED_GEOMETRY_BOX;
  entity.observed = 1;
  entity.entity_id = entity_id;
  entity.canonical_frame_id = frame;
  entity.observation_source_id = 71;
  entity.last_observed_tick = 10;
  entity.provenance_hash = 72 + index;
  for (auto& value : entity.position_m) value = exact(0);
  entity.position_m[0] = exact(position);
  for (auto& value : entity.orientation_xyzw) value = exact(0);
  entity.orientation_xyzw[3] = exact(1);
  for (auto& value : entity.linear_velocity_m_s) value = exact(0);
  entity.linear_velocity_m_s[0] = exact(velocity);
  for (auto& value : entity.angular_velocity_rad_s) value = exact(0);
  for (auto& value : entity.extent_m) value = exact(0.1);
  entity.mass_kg = exact(1);
  entity.friction_coefficient = exact(0.5);
  entity.restitution_coefficient = exact(0);
}

void fill_memory(wm_persistent_world_memory_certificate& memory,
                 uint32_t entity_count) {
  std::memset(&memory, 0, sizeof(memory));
  memory.struct_size = sizeof(memory);
  memory.abi_version = 227;
  memory.accepted = memory.complete = 1;
  memory.status = WM_PERSISTENT_WORLD_MEMORY_COMPLETE;
  memory.revision = 1;
  memory.prior_lineage_valid = memory.ingress_lineage_valid = 1;
  memory.endpoint_integrity = memory.permutation_invariant = 1;
  memory.atomic_update = memory.explicit_association_only = 1;
  memory.evidence_hash = 1;
  memory.update_id = 2;
  memory.provenance_hash = 3;
  memory.prior_world_identity = 4;
  memory.ingress_identity = 5;
  auto& world = memory.world;
  world.struct_size = sizeof(world);
  world.abi_version = 226;
  world.proposal_only = 1;
  world.revision = 1;
  world.entity_count = entity_count;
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
  fill_entity(world.entities[0], 0, 100, world.canonical_frame_id, 1, 2);
  if (entity_count > 1)
    fill_entity(world.entities[1], 1, 200, world.canonical_frame_id, 4, 0);
  memory.output_world_identity = id(&world, sizeof(world));
}

void fill_action(wm_observed_transition_action& action,
                 const wm_unified_physical_world_state& world,
                 uint32_t channels) {
  std::memset(&action, 0, sizeof(action));
  action.struct_size = sizeof(action);
  action.abi_version = 128;
  action.proposal_only = 1;
  action.action_revision = 1;
  action.source_kind = WM_TRANSITION_ACTION_COMMANDED;
  action.channel_count = channels;
  action.action_evidence_hash = 31;
  action.action_id = 32;
  action.action_provenance_hash = 33;
  action.candidate_id = 34;
  action.embodiment_id = world.embodiment_id;
  action.action_space_id = world.action_space_id;
  action.clock_domain_id = world.clock_domain_id;
  action.interval_start_tick = 10;
  action.interval_end_tick = 20;
  if (channels) {
    action.axis_ids[0] = 1;
    action.axis_units[0] = WM_STATE_UNIT_METER_PER_SECOND;
    action.values[0] = action.lower_bounds[0] = action.upper_bounds[0] = 3;
  }
}

void fill_timing(wm_exact_transition_timing& timing,
                 const wm_unified_physical_world_state& world) {
  std::memset(&timing, 0, sizeof(timing));
  timing.struct_size = sizeof(timing);
  timing.abi_version = 128;
  timing.proposal_only = 1;
  timing.timing_revision = 1;
  timing.timing_evidence_hash = 41;
  timing.timing_id = 42;
  timing.timing_provenance_hash = 43;
  timing.clock_domain_id = world.clock_domain_id;
  timing.before_tick = 10;
  timing.after_tick = 20;
  timing.seconds_numerator = 1;
  timing.ticks_denominator = 10;
  timing.elapsed_seconds_numerator = 1;
  timing.elapsed_seconds_denominator = 1;
}

void fill_request(wm_memory_conditioned_transition_request& request,
                  const wm_persistent_world_memory_certificate& memory,
                  const wm_observed_transition_action& action,
                  const wm_exact_transition_timing& timing, uint32_t model) {
  std::memset(&request, 0, sizeof(request));
  request.struct_size = sizeof(request);
  request.abi_version = 228;
  request.proposal_only = 1;
  request.revision = 1;
  request.reference_model_kind = model;
  request.requested_alternative_capacity = 4;
  request.evidence_hash = 51;
  request.cycle_id = 52;
  request.provenance_hash = 53;
  request.sealing_identity = 54;
  request.provider_id = 55;
  request.memory_certificate = &memory;
  request.action = &action;
  request.timing = &timing;
  request.expected_memory_certificate_identity = id(&memory, sizeof(memory));
  request.expected_action_identity = id(&action, sizeof(action));
  request.expected_timing_identity = id(&timing, sizeof(timing));
}
}

int main() {
  auto memory = std::make_unique<wm_persistent_world_memory_certificate>();
  auto action = std::make_unique<wm_observed_transition_action>();
  auto timing = std::make_unique<wm_exact_transition_timing>();
  auto request = std::make_unique<wm_memory_conditioned_transition_request>();
  auto output =
      std::make_unique<wm_memory_conditioned_transition_certificate>();
  auto replay =
      std::make_unique<wm_memory_conditioned_transition_certificate>();
  auto summary = std::make_unique<wm_memory_conditioned_transition_summary>();
  auto replay_summary =
      std::make_unique<wm_memory_conditioned_transition_summary>();

  fill_memory(*memory, 1);
  fill_action(*action, memory->world, 0);
  fill_timing(*timing, memory->world);
  fill_request(*request, *memory, *action, *timing,
               WM_UNIFIED_REFERENCE_CONSTANT_VELOCITY);
  const auto memory_before = *memory;
  if (wm_predict_from_persistent_world_memory(request.get(), output.get(),
                                               summary.get()) ||
      !output->memory_lineage_valid ||
      !output->memory_world_identity_valid ||
      !output->memory_is_observation_anchor ||
      !output->prediction_hypotheses_only ||
      output->prediction_committed_to_memory ||
      !output->observation_required_for_memory_update ||
      output->alternative_count != 1 ||
      std::abs(output->transition.alternatives[0].next_world.entities[0]
                   .position_m[0].nominal - 3.0) > 1e-12 ||
      output->alternative_selected || output->planning_performed ||
      output->execution_authorized ||
      std::memcmp(memory.get(), &memory_before, sizeof(*memory)))
    return 1;
  if (wm_predict_from_persistent_world_memory(
          request.get(), replay.get(), replay_summary.get()) ||
      std::memcmp(output.get(), replay.get(), sizeof(*output)) ||
      std::memcmp(summary.get(), replay_summary.get(), sizeof(*summary)))
    return 2;

  auto provider =
      std::make_unique<wm_unified_world_transition_provider_result>();
  provider->struct_size = sizeof(*provider);
  provider->abi_version = 226;
  provider->proposal_only = 1;
  provider->revision = 1;
  provider->provider_kind = WM_UNIFIED_PROVIDER_LEARNED;
  provider->alternative_count = 2;
  provider->canonical_order = 1;
  provider->evidence_hash = 61;
  provider->result_id = 62;
  provider->provenance_hash = 63;
  provider->provider_id = 55;
  provider->input_world_identity = memory->output_world_identity;
  provider->action_identity = id(action.get(), sizeof(*action));
  provider->timing_identity = id(timing.get(), sizeof(*timing));
  for (uint32_t i = 0; i < 2; ++i) {
    provider->alternatives[i] = output->transition.alternatives[0];
    provider->alternatives[i].alternative_index = i;
    provider->alternatives[i].provider_kind = WM_UNIFIED_PROVIDER_LEARNED;
    provider->alternatives[i].alternative_id = 1000 + i;
    provider->alternatives[i].provider_result_id = provider->result_id;
    provider->alternatives[i].probability = {0.3, 0.5, 0.7};
    provider->alternatives[i].epistemic_uncertainty = {0.1, 0.2, 0.3};
    provider->alternatives[i].aleatoric_uncertainty = {0, 0.1, 0.2};
  }
  fill_request(*request, *memory, *action, *timing,
               WM_UNIFIED_REFERENCE_EXTERNAL_RESULT);
  request->provider_result = provider.get();
  request->expected_provider_result_identity =
      id(provider.get(), sizeof(*provider));
  if (wm_predict_from_persistent_world_memory(request.get(), output.get(),
                                               summary.get()) ||
      output->alternative_count != 2 ||
      output->transition.provider_kind != WM_UNIFIED_PROVIDER_LEARNED ||
      !output->probability_envelope_valid ||
      output->calibrated_probability_proven ||
      !output->prediction_hypotheses_only || output->alternative_selected)
    return 9;

  fill_memory(*memory, 2);
  fill_action(*action, memory->world, 1);
  fill_timing(*timing, memory->world);
  fill_request(*request, *memory, *action, *timing,
               WM_UNIFIED_REFERENCE_KINEMATIC_PUSH);
  request->causal_intervention = 1;
  request->intervention_actor_entity_id = 100;
  request->intervention_target_entity_id = 200;
  const auto push_memory_before = *memory;
  if (wm_predict_from_persistent_world_memory(request.get(), output.get(),
                                               summary.get()) ||
      output->transition.alternatives[0].next_world.relation_count != 1 ||
      output->transition.alternatives[0].next_world.relations[0].relation_kind !=
          WM_UNIFIED_RELATION_CONTACT ||
      std::abs(output->transition.alternatives[0].next_world.entities[1]
                   .position_m[0].nominal - 7.0) > 1e-12 ||
      std::memcmp(memory.get(), &push_memory_before, sizeof(*memory)))
    return 3;

  const auto output_before = *output;
  const auto summary_before = *summary;
  ++request->expected_memory_certificate_identity;
  if (wm_predict_from_persistent_world_memory(request.get(), output.get(),
                                               summary.get()) == 0 ||
      std::memcmp(output.get(), &output_before, sizeof(*output)) ||
      std::memcmp(summary.get(), &summary_before, sizeof(*summary)))
    return 4;
  request->expected_memory_certificate_identity = id(memory.get(), sizeof(*memory));

  ++memory->output_world_identity;
  request->expected_memory_certificate_identity = id(memory.get(), sizeof(*memory));
  if (wm_predict_from_persistent_world_memory(request.get(), output.get(),
                                               summary.get()) == 0 ||
      std::memcmp(output.get(), &output_before, sizeof(*output)) ||
      std::memcmp(summary.get(), &summary_before, sizeof(*summary)))
    return 5;
  --memory->output_world_identity;
  memory->execution_authorized = 1;
  request->expected_memory_certificate_identity = id(memory.get(), sizeof(*memory));
  if (wm_predict_from_persistent_world_memory(request.get(), output.get(),
                                               summary.get()) == 0 ||
      std::memcmp(output.get(), &output_before, sizeof(*output)) ||
      std::memcmp(summary.get(), &summary_before, sizeof(*summary)))
    return 6;
  memory->execution_authorized = 0;
  request->expected_memory_certificate_identity = id(memory.get(), sizeof(*memory));

  timing->elapsed_seconds_numerator = 2;
  request->expected_timing_identity = id(timing.get(), sizeof(*timing));
  if (wm_predict_from_persistent_world_memory(request.get(), output.get(),
                                               summary.get()) == 0 ||
      std::memcmp(output.get(), &output_before, sizeof(*output)) ||
      std::memcmp(summary.get(), &summary_before, sizeof(*summary)))
    return 7;
  timing->elapsed_seconds_numerator = 1;
  request->expected_timing_identity = id(timing.get(), sizeof(*timing));

  alignas(wm_memory_conditioned_transition_certificate)
      unsigned char alias_storage[sizeof(wm_memory_conditioned_transition_certificate)]{};
  auto* alias_output = reinterpret_cast<wm_memory_conditioned_transition_certificate*>(
      alias_storage);
  auto* alias_summary = reinterpret_cast<wm_memory_conditioned_transition_summary*>(
      alias_storage);
  if (wm_predict_from_persistent_world_memory(request.get(), alias_output,
                                               alias_summary) != 7)
    return 8;

  std::puts("ABI228 memory-conditioned transition cycle: valid");
  return 0;
}
