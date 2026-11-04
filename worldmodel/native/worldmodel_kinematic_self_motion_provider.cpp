#include "worldmodel_kinematic_self_motion_provider.h"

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
         memory.execution_authorized == 0 && memory.image_processing_used == 0 &&
         memory.video_processing_used == 0 && memory.world_generation_used == 0 &&
         memory.evidence_hash && memory.update_id && memory.provenance_hash &&
         memory.prior_world_identity && memory.ingress_identity &&
         memory.output_world_identity == content_id(&memory.world,
                                                     sizeof(memory.world));
}
int actor_index(const wm_unified_physical_world_state& world, uint64_t id) {
  int result = -1;
  for (uint32_t i = 0; i < world.entity_count; ++i)
    if (world.entities[i].entity_id == id) {
      if (result >= 0) return -2;
      result = static_cast<int>(i);
    }
  return result;
}
wm_unified_interval add_scaled(const wm_unified_interval& position,
                               const wm_unified_interval& velocity,
                               double duration) {
  return {position.lower + velocity.lower * duration,
          position.nominal + velocity.nominal * duration,
          position.upper + velocity.upper * duration};
}
void update_snapshot(wm_physical_state_snapshot& snapshot, uint64_t entity,
                     uint32_t quantity, uint32_t component,
                     const wm_unified_interval& value) {
  for (uint32_t i = 0; i < snapshot.channel_count; ++i) {
    auto& channel = snapshot.channels[i];
    if (channel.entity_id == entity && channel.quantity_kind == quantity &&
        channel.component_index == component) {
      channel.lower_bound = value.lower;
      channel.nominal_value = value.nominal;
      channel.upper_bound = value.upper;
    }
  }
}
void summary(const wm_kinematic_self_motion_provider_certificate& c,
             wm_kinematic_self_motion_provider_summary& s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 232;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.abstention_reason = c.abstention_reason;
  s.proposal_only = 1;
  s.action_dimension = c.action_dimension;
  s.actor_only_motion = c.actor_only_motion;
  s.execution_authorized = c.execution_authorized;
  s.result_id = c.result_id;
  s.provider_id = c.provider_id;
  s.actor_entity_id = c.actor_entity_id;
  s.action_id = c.action_id;
  s.timing_id = c.timing_id;
  s.provider_result_identity = c.provider_result_identity;
}
} // namespace

extern "C" uint32_t wm_build_kinematic_self_motion_provider(
    const wm_kinematic_self_motion_provider_request* request,
    wm_kinematic_self_motion_provider_certificate* output,
    wm_kinematic_self_motion_provider_summary* output_summary) {
  if (!request || !output || !output_summary || !request->memory ||
      !request->action || !request->timing)
    return invalid;
  if (request->struct_size != sizeof(*request) || request->abi_version != 232 ||
      request->proposal_only != 1 || !request->revision || request->reserved0 ||
      !request->evidence_hash || !request->result_id ||
      !request->provenance_hash || !request->sealing_identity ||
      !request->provider_id || !request->actor_entity_id ||
      !request->expected_memory_identity || !request->expected_action_identity ||
      !request->expected_timing_identity ||
      request->expected_memory_identity !=
          content_id(request->memory, sizeof(*request->memory)) ||
      request->expected_action_identity !=
          content_id(request->action, sizeof(*request->action)) ||
      request->expected_timing_identity !=
          content_id(request->timing, sizeof(*request->timing)))
    return invalid;
  if (overlaps(output, sizeof(*output), output_summary, sizeof(*output_summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(output_summary, sizeof(*output_summary), request, sizeof(*request)) ||
      overlaps(output, sizeof(*output), request->memory, sizeof(*request->memory)) ||
      overlaps(output_summary, sizeof(*output_summary), request->memory,
               sizeof(*request->memory)) ||
      overlaps(output, sizeof(*output), request->action, sizeof(*request->action)) ||
      overlaps(output_summary, sizeof(*output_summary), request->action,
               sizeof(*request->action)) ||
      overlaps(output, sizeof(*output), request->timing, sizeof(*request->timing)) ||
      overlaps(output_summary, sizeof(*output_summary), request->timing,
               sizeof(*request->timing)))
    return alias;
  if (!memory_valid(*request->memory)) return invalid;
  const auto& world = request->memory->world;
  const auto& action = *request->action;
  const auto& timing = *request->timing;
  const int index = actor_index(world, request->actor_entity_id);
  if (index < 0 || world.entities[index].lifecycle != WM_UNIFIED_ENTITY_ACTIVE ||
      world.entities[index].canonical_frame_id != world.canonical_frame_id ||
      !action.channel_count || action.channel_count > 3 ||
      action.struct_size != sizeof(action) || action.abi_version != 128 ||
      action.proposal_only != 1 || !action.action_revision ||
      action.source_kind != WM_TRANSITION_ACTION_COMMANDED ||
      action.embodiment_id != world.embodiment_id ||
      action.action_space_id != world.action_space_id ||
      action.clock_domain_id != world.clock_domain_id ||
      action.interval_start_tick != world.observation_tick ||
      timing.struct_size != sizeof(timing) || timing.abi_version != 128 ||
      timing.proposal_only != 1 || !timing.timing_revision ||
      timing.clock_domain_id != world.clock_domain_id ||
      timing.before_tick != world.observation_tick ||
      timing.after_tick != action.interval_end_tick ||
      timing.after_tick <= timing.before_tick || !timing.elapsed_seconds_numerator ||
      !timing.elapsed_seconds_denominator)
    return invalid;
  const double duration = static_cast<double>(timing.elapsed_seconds_numerator) /
                          static_cast<double>(timing.elapsed_seconds_denominator);
  uint32_t component_mask = 0;
  uint64_t previous_axis = 0;
  for (uint32_t i = 0; i < action.channel_count; ++i) {
    const uint32_t component = request->component_indices[i];
    if (component > 2 || (component_mask & (UINT32_C(1) << component)) ||
        !action.axis_ids[i] || action.axis_ids[i] <= previous_axis ||
        action.axis_units[i] != WM_STATE_UNIT_METER_PER_SECOND ||
        !std::isfinite(action.lower_bounds[i]) ||
        !std::isfinite(action.values[i]) || !std::isfinite(action.upper_bounds[i]) ||
        action.lower_bounds[i] > action.values[i] ||
        action.values[i] > action.upper_bounds[i])
      return invalid;
    component_mask |= UINT32_C(1) << component;
    previous_axis = action.axis_ids[i];
  }
  for (uint32_t i = action.channel_count; i < 3; ++i)
    if (request->component_indices[i]) return invalid;
  if (!std::isfinite(duration) || !(duration > 0)) return invalid;

  auto staged = std::unique_ptr<wm_kinematic_self_motion_provider_certificate>(
      new (std::nothrow) wm_kinematic_self_motion_provider_certificate{});
  if (!staged) return invalid;
  auto& c = *staged;
  c.struct_size = sizeof(c);
  c.abi_version = 232;
  c.accepted = c.complete = 1;
  c.status = WM_KINEMATIC_SELF_MOTION_PROVIDER_COMPLETE;
  c.revision = request->revision;
  c.action_dimension = action.channel_count;
  c.actor_found = c.actor_only_motion = c.exact_kinematics_applied = 1;
  c.memory_lineage_valid = c.action_lineage_valid = c.timing_lineage_valid = 1;
  c.provider_result_valid = c.memory_input_immutable = 1;
  c.prediction_hypotheses_only = 1;
  c.evidence_hash = request->evidence_hash;
  c.result_id = request->result_id;
  c.provenance_hash = request->provenance_hash;
  c.provider_id = request->provider_id;
  c.actor_entity_id = request->actor_entity_id;
  c.memory_identity = request->expected_memory_identity;
  c.memory_world_identity = request->memory->output_world_identity;
  c.action_identity = request->expected_action_identity;
  c.action_id = action.action_id;
  c.timing_identity = request->expected_timing_identity;
  c.timing_id = timing.timing_id;

  auto& provider = c.provider_result;
  provider.struct_size = sizeof(provider);
  provider.abi_version = 226;
  provider.proposal_only = 1;
  provider.revision = request->revision;
  provider.provider_kind = WM_UNIFIED_PROVIDER_ANALYTIC;
  provider.alternative_count = 1;
  provider.canonical_order = 1;
  provider.evidence_hash = request->evidence_hash;
  provider.result_id = request->result_id;
  provider.provenance_hash = request->provenance_hash;
  provider.provider_id = request->provider_id;
  provider.input_world_identity = request->memory->output_world_identity;
  provider.action_identity = request->expected_action_identity;
  provider.timing_identity = request->expected_timing_identity;
  auto& alternative = provider.alternatives[0];
  alternative.struct_size = sizeof(alternative);
  alternative.abi_version = 226;
  alternative.provider_kind = WM_UNIFIED_PROVIDER_ANALYTIC;
  alternative.complete_next_world = 1;
  alternative.alternative_id = request->result_id;
  alternative.provider_id = request->provider_id;
  alternative.provider_result_id = request->result_id;
  alternative.provenance_hash = request->provenance_hash;
  alternative.probability = {1, 1, 1};
  alternative.epistemic_uncertainty = {0, 0, 0};
  alternative.aleatoric_uncertainty = {0, 0, 0};
  alternative.next_world = world;
  auto& next = alternative.next_world;
  next.revision += 1;
  next.evidence_hash = request->evidence_hash;
  struct WorldKey { uint64_t memory, action, timing, actor, result; } world_key{
      request->expected_memory_identity, request->expected_action_identity,
      request->expected_timing_identity, request->actor_entity_id,
      request->result_id};
  next.world_state_id = content_id(&world_key, sizeof(world_key));
  next.provenance_hash = request->provenance_hash;
  next.sealing_identity = request->sealing_identity;
  next.observation_tick = timing.after_tick;
  next.physical_snapshot.snapshot_revision += 1;
  next.physical_snapshot.snapshot_evidence_hash = request->evidence_hash;
  next.physical_snapshot.snapshot_provenance_hash = request->provenance_hash;
  next.physical_snapshot.observation_tick = timing.after_tick;
  for (uint32_t i = 0; i < next.entity_count; ++i) {
    next.entities[i].entity_index = i;
    next.entities[i].persisted = 1;
  }
  for (uint32_t i = 0; i < next.relation_count; ++i) {
    next.relations[i].relation_index = i;
    next.relations[i].persisted = 1;
  }
  auto& actor = next.entities[index];
  for (uint32_t i = 0; i < action.channel_count; ++i) {
    const uint32_t component = request->component_indices[i];
    const wm_unified_interval velocity{action.lower_bounds[i], action.values[i],
                                       action.upper_bounds[i]};
    const auto before = actor.position_m[component];
    if (!interval_valid(before)) return invalid;
    const auto after = add_scaled(before, velocity, duration);
    actor.linear_velocity_m_s[component] = velocity;
    actor.position_m[component] = after;
    update_snapshot(next.physical_snapshot, actor.entity_id,
                    WM_STATE_QUANTITY_OBJECT_LINEAR_VELOCITY, component, velocity);
    update_snapshot(next.physical_snapshot, actor.entity_id,
                    WM_STATE_QUANTITY_OBJECT_POSITION, component, after);
    auto& effect = alternative.effects[alternative.effect_count];
    effect.struct_size = sizeof(effect);
    effect.abi_version = 226;
    effect.effect_index = alternative.effect_count;
    effect.effect_kind = WM_UNIFIED_EFFECT_MOVED;
    effect.component_index = component;
    effect.unit = WM_STATE_UNIT_METER;
    effect.resolved = 1;
    effect.subject_entity_id = actor.entity_id;
    effect.action_id = action.action_id;
    effect.provenance_hash = request->provenance_hash;
    effect.before_value = before;
    effect.after_value = after;
    effect.delta = {after.lower - before.upper,
                    after.nominal - before.nominal,
                    after.upper - before.lower};
    struct EffectKey { uint64_t result, actor, action; uint32_t component; } key{};
    key.result = request->result_id;
    key.actor = actor.entity_id;
    key.action = action.action_id;
    key.component = component;
    effect.effect_id = content_id(&key, sizeof(key));
    ++alternative.effect_count;
  }
  next.physical_snapshot_identity =
      content_id(&next.physical_snapshot, sizeof(next.physical_snapshot));
  wm_unified_physical_world_transition_request validation{};
  validation.struct_size = sizeof(validation);
  validation.abi_version = 226;
  validation.proposal_only = 1;
  validation.revision = request->revision;
  validation.reference_model_kind = WM_UNIFIED_REFERENCE_EXTERNAL_RESULT;
  validation.requested_alternative_capacity = 1;
  validation.evidence_hash = request->evidence_hash;
  validation.transition_id = request->result_id;
  validation.provenance_hash = request->provenance_hash;
  validation.expected_input_world_identity = request->memory->output_world_identity;
  validation.expected_action_identity = request->expected_action_identity;
  validation.expected_timing_identity = request->expected_timing_identity;
  validation.expected_provider_result_identity = content_id(&provider, sizeof(provider));
  validation.provider_id = request->provider_id;
  validation.input_world = &request->memory->world;
  validation.action = request->action;
  validation.timing = request->timing;
  validation.provider_result = &provider;
  auto validated =
      std::unique_ptr<wm_unified_physical_world_transition_certificate>(
          new (std::nothrow) wm_unified_physical_world_transition_certificate{});
  auto validated_summary =
      std::unique_ptr<wm_unified_physical_world_transition_summary>(
          new (std::nothrow) wm_unified_physical_world_transition_summary{});
  if (!validated || !validated_summary ||
      wm_predict_unified_physical_world_transition(
          &validation, validated.get(), validated_summary.get()))
    return invalid;
  c.provider_result_identity = content_id(&provider, sizeof(provider));
  struct InputKey { uint64_t memory, action, timing, actor, result; } input{
      c.memory_identity, c.action_identity, c.timing_identity, c.actor_entity_id,
      c.result_id};
  c.input_content_identity = content_id(&input, sizeof(input));
  wm_kinematic_self_motion_provider_summary staged_summary{};
  summary(c, staged_summary);
  std::memcpy(output, &c, sizeof(c));
  std::memcpy(output_summary, &staged_summary, sizeof(staged_summary));
  return 0;
}
