#include "worldmodel_unified_physical_world_transition.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <memory>
#include <new>
#include <numeric>
#include <limits>

namespace {
constexpr uint32_t invalid = 1, alias = 7;

uint64_t content_id(const void* data, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char*>(data), size);
}
bool overlaps(const void* a, size_t an, const void* b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  if (!an || !bn) return false;
  return x < y ? y - x < an : x - y < bn;
}
bool interval_valid(const wm_unified_interval& value) {
  return std::isfinite(value.lower) && std::isfinite(value.nominal) &&
      std::isfinite(value.upper) && value.lower <= value.nominal &&
      value.nominal <= value.upper;
}
bool probability_valid(const wm_unified_interval& value) {
  return interval_valid(value) && value.lower >= 0 && value.upper <= 1;
}
wm_unified_interval add_scaled(const wm_unified_interval& position,
                               const wm_unified_interval& velocity,
                               double duration) {
  wm_unified_interval result{};
  result.lower = position.lower + velocity.lower * duration;
  result.nominal = position.nominal + velocity.nominal * duration;
  result.upper = position.upper + velocity.upper * duration;
  return result;
}
int entity_index(const wm_unified_physical_world_state& world,
                 uint64_t entity_id) {
  int found = -1;
  for (uint32_t i = 0; i < world.entity_count; ++i)
    if (world.entities[i].entity_id == entity_id) {
      if (found >= 0) return -2;
      found = static_cast<int>(i);
    }
  return found;
}
bool entity_valid(const wm_unified_world_entity& entity, uint32_t index,
                  uint64_t previous_id) {
  if (entity.struct_size != sizeof(entity) || entity.abi_version != 226 ||
      entity.entity_index != index || !entity.entity_id ||
      entity.entity_id <= previous_id || !entity.canonical_frame_id ||
      !entity.provenance_hash || entity.reserved0 || entity.reserved1 ||
      entity.reserved2 || entity.entity_kind < WM_UNIFIED_ENTITY_ROBOT ||
      entity.entity_kind > WM_UNIFIED_ENTITY_VIRTUAL ||
      entity.lifecycle < WM_UNIFIED_ENTITY_ACTIVE ||
      entity.lifecycle > WM_UNIFIED_ENTITY_HYPOTHESIZED ||
      entity.geometry_kind < WM_UNIFIED_GEOMETRY_UNKNOWN ||
      entity.geometry_kind > WM_UNIFIED_GEOMETRY_ARTICULATED ||
      entity.observed > 1 || entity.persisted > 1 ||
      entity.physical_properties_known > 1)
    return false;
  for (const auto& value : entity.position_m)
    if (!interval_valid(value)) return false;
  for (const auto& value : entity.orientation_xyzw)
    if (!interval_valid(value)) return false;
  for (const auto& value : entity.linear_velocity_m_s)
    if (!interval_valid(value)) return false;
  for (const auto& value : entity.angular_velocity_rad_s)
    if (!interval_valid(value)) return false;
  for (const auto& value : entity.extent_m)
    if (!interval_valid(value) || value.lower < 0) return false;
  if (!interval_valid(entity.mass_kg) || entity.mass_kg.lower < 0 ||
      !interval_valid(entity.friction_coefficient) ||
      entity.friction_coefficient.lower < 0 ||
      !interval_valid(entity.restitution_coefficient) ||
      entity.restitution_coefficient.lower < 0 ||
      entity.restitution_coefficient.upper > 1)
    return false;
  return true;
}
bool relation_valid(const wm_unified_world_relation& relation, uint32_t index,
                    uint64_t previous_id,
                    const wm_unified_physical_world_state& world) {
  return relation.struct_size == sizeof(relation) &&
      relation.abi_version == 226 && relation.relation_index == index &&
      relation.relation_id && relation.relation_id > previous_id &&
      relation.subject_entity_id && relation.object_entity_id &&
      relation.subject_entity_id != relation.object_entity_id &&
      entity_index(world, relation.subject_entity_id) >= 0 &&
      entity_index(world, relation.object_entity_id) >= 0 &&
      relation.relation_kind >= WM_UNIFIED_RELATION_SUPPORT &&
      relation.relation_kind <= WM_UNIFIED_RELATION_OWNERSHIP &&
      relation.relation_state >= WM_UNIFIED_RELATION_ACTIVE &&
      relation.relation_state <= WM_UNIFIED_RELATION_HYPOTHESIZED &&
      relation.observed <= 1 && relation.persisted <= 1 &&
      !relation.reserved0 && relation.relation_frame_id &&
      relation.provenance_hash && probability_valid(relation.probability) &&
      interval_valid(relation.signed_gap_m) &&
      interval_valid(relation.normal_force_n) &&
      relation.normal_force_n.lower >= 0;
}
bool snapshot_valid(const wm_physical_state_snapshot& snapshot) {
  if (snapshot.struct_size != sizeof(snapshot) || snapshot.abi_version != 127 ||
      snapshot.proposal_only != 1 || !snapshot.snapshot_revision ||
      snapshot.channel_count > WM_MAX_PHYSICAL_STATE_CHANNELS ||
      snapshot.reserved0 || snapshot.reserved1 || snapshot.reserved2 ||
      !snapshot.snapshot_evidence_hash || !snapshot.snapshot_id ||
      !snapshot.snapshot_provenance_hash || !snapshot.live_state_identity ||
      !snapshot.embodiment_id || !snapshot.action_space_id ||
      !snapshot.clock_domain_id)
    return false;
  uint64_t previous_entity = 0;
  uint32_t previous_quantity = 0, previous_component = 0;
  for (uint32_t i = 0; i < snapshot.channel_count; ++i) {
    const auto& channel = snapshot.channels[i];
    if (!channel.entity_id || channel.reserved0 || channel.reserved1 ||
        !std::isfinite(channel.lower_bound) ||
        !std::isfinite(channel.nominal_value) ||
        !std::isfinite(channel.upper_bound) ||
        channel.lower_bound > channel.nominal_value ||
        channel.nominal_value > channel.upper_bound)
      return false;
    if (i && (channel.entity_id < previous_entity ||
              (channel.entity_id == previous_entity &&
               (channel.quantity_kind < previous_quantity ||
                (channel.quantity_kind == previous_quantity &&
                 channel.component_index <= previous_component)))))
      return false;
    previous_entity = channel.entity_id;
    previous_quantity = channel.quantity_kind;
    previous_component = channel.component_index;
  }
  return true;
}
bool world_valid(const wm_unified_physical_world_state& world) {
  if (world.struct_size != sizeof(world) || world.abi_version != 226 ||
      world.proposal_only != 1 || !world.revision ||
      world.entity_count > WM_UNIFIED_WORLD_MAX_ENTITIES ||
      world.relation_count > WM_UNIFIED_WORLD_MAX_RELATIONS ||
      world.canonical_order != 1 || world.reserved0 || !world.evidence_hash ||
      !world.world_state_id || !world.provenance_hash || !world.sealing_identity ||
      !world.live_state_identity || !world.model_id || !world.embodiment_id ||
      !world.action_space_id || !world.canonical_frame_id ||
      !world.clock_domain_id || !world.physical_snapshot_identity ||
      !snapshot_valid(world.physical_snapshot) ||
      world.physical_snapshot_identity !=
          content_id(&world.physical_snapshot, sizeof(world.physical_snapshot)) ||
      world.physical_snapshot.embodiment_id != world.embodiment_id ||
      world.physical_snapshot.action_space_id != world.action_space_id ||
      world.physical_snapshot.clock_domain_id != world.clock_domain_id ||
      world.physical_snapshot.observation_tick != world.observation_tick)
    return false;
  uint64_t previous = 0;
  for (uint32_t i = 0; i < world.entity_count; ++i) {
    if (!entity_valid(world.entities[i], i, previous)) return false;
    previous = world.entities[i].entity_id;
  }
  previous = 0;
  for (uint32_t i = 0; i < world.relation_count; ++i) {
    if (!relation_valid(world.relations[i], i, previous, world)) return false;
    previous = world.relations[i].relation_id;
  }
  return true;
}
bool action_valid(const wm_observed_transition_action& action,
                  const wm_unified_physical_world_state& world) {
  if (action.struct_size != sizeof(action) || action.abi_version != 128 ||
      action.proposal_only != 1 || !action.action_revision ||
      action.source_kind < WM_TRANSITION_ACTION_COMMANDED ||
      action.source_kind > WM_TRANSITION_ACTION_VIRTUAL ||
      !action.action_evidence_hash || !action.action_id ||
      !action.action_provenance_hash ||
      action.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS ||
      action.reserved0 || action.reserved1 ||
      action.embodiment_id != world.embodiment_id ||
      action.action_space_id != world.action_space_id ||
      action.clock_domain_id != world.clock_domain_id ||
      action.interval_start_tick != world.observation_tick ||
      action.interval_end_tick < action.interval_start_tick)
    return false;
  uint64_t previous = 0;
  for (uint32_t i = 0; i < action.channel_count; ++i) {
    if (!action.axis_ids[i] || action.axis_ids[i] <= previous ||
        !std::isfinite(action.values[i]) ||
        !std::isfinite(action.lower_bounds[i]) ||
        !std::isfinite(action.upper_bounds[i]) ||
        action.lower_bounds[i] > action.values[i] ||
        action.values[i] > action.upper_bounds[i])
      return false;
    previous = action.axis_ids[i];
  }
  return true;
}
bool fraction_equal(uint64_t a, uint64_t b, uint64_t c, uint64_t d) {
  if (!b || !d) return false;
  const uint64_t g0 = std::gcd(a, b);
  const uint64_t g1 = std::gcd(c, d);
  return a / g0 == c / g1 && b / g0 == d / g1;
}
bool timing_valid(const wm_exact_transition_timing& timing,
                  const wm_unified_physical_world_state& world,
                  const wm_observed_transition_action& action) {
  return timing.struct_size == sizeof(timing) && timing.abi_version == 128 &&
      timing.proposal_only == 1 && timing.timing_revision &&
      !timing.reserved0 && !timing.reserved1 && timing.timing_evidence_hash &&
      timing.timing_id && timing.timing_provenance_hash &&
      timing.clock_domain_id == world.clock_domain_id &&
      timing.before_tick == world.observation_tick &&
      timing.after_tick == action.interval_end_tick &&
      timing.after_tick > timing.before_tick && timing.seconds_numerator &&
      timing.ticks_denominator && timing.elapsed_seconds_numerator &&
      timing.elapsed_seconds_denominator && [&timing]() {
        uint64_t ticks = timing.after_tick - timing.before_tick;
        uint64_t scale_numerator = timing.seconds_numerator;
        uint64_t scale_denominator = timing.ticks_denominator;
        const uint64_t g0 = std::gcd(ticks, scale_denominator);
        ticks /= g0;
        scale_denominator /= g0;
        const uint64_t g1 = std::gcd(scale_numerator, scale_denominator);
        scale_numerator /= g1;
        scale_denominator /= g1;
        if (scale_numerator && ticks >
                std::numeric_limits<uint64_t>::max() / scale_numerator)
          return false;
        return fraction_equal(ticks * scale_numerator, scale_denominator,
                              timing.elapsed_seconds_numerator,
                              timing.elapsed_seconds_denominator);
      }();
}
void update_snapshot_channel(wm_physical_state_snapshot& snapshot,
                             uint64_t entity_id, uint32_t quantity,
                             uint32_t component,
                             const wm_unified_interval& value) {
  for (uint32_t i = 0; i < snapshot.channel_count; ++i) {
    auto& channel = snapshot.channels[i];
    if (channel.entity_id == entity_id && channel.quantity_kind == quantity &&
        channel.component_index == component) {
      channel.lower_bound = value.lower;
      channel.nominal_value = value.nominal;
      channel.upper_bound = value.upper;
    }
  }
}
bool add_effect(wm_unified_world_transition_alternative& alternative,
                uint32_t kind, uint64_t subject, uint64_t object,
                uint64_t relation, uint64_t action_id, uint32_t component,
                uint32_t unit, const wm_unified_interval& before,
                const wm_unified_interval& after, uint64_t provenance) {
  if (alternative.effect_count >= WM_UNIFIED_WORLD_MAX_EFFECTS) return false;
  auto& effect = alternative.effects[alternative.effect_count];
  effect.struct_size = sizeof(effect);
  effect.abi_version = 226;
  effect.effect_index = alternative.effect_count;
  effect.effect_kind = kind;
  effect.component_index = component;
  effect.unit = unit;
  effect.resolved = kind != WM_UNIFIED_EFFECT_UNRESOLVED;
  effect.subject_entity_id = subject;
  effect.object_entity_id = object;
  effect.relation_id = relation;
  effect.action_id = action_id;
  effect.provenance_hash = provenance;
  effect.before_value = before;
  effect.after_value = after;
  effect.delta = {after.lower - before.upper,
                  after.nominal - before.nominal,
                  after.upper - before.lower};
  struct EffectIdentity {
    uint32_t kind, component;
    uint64_t subject, object, relation, action, provenance;
  } identity{kind, component, subject, object, relation, action_id, provenance};
  effect.effect_id = content_id(&identity, sizeof(identity));
  ++alternative.effect_count;
  return true;
}
bool effect_valid(const wm_unified_causal_effect& effect, uint32_t index) {
  return effect.struct_size == sizeof(effect) && effect.abi_version == 226 &&
      effect.effect_index == index && effect.effect_kind >=
          WM_UNIFIED_EFFECT_PERSISTED &&
      effect.effect_kind <= WM_UNIFIED_EFFECT_UNRESOLVED &&
      effect.resolved <= 1 && !effect.reserved0 && effect.effect_id &&
      effect.subject_entity_id && effect.provenance_hash &&
      interval_valid(effect.before_value) && interval_valid(effect.after_value) &&
      interval_valid(effect.delta);
}
bool alternative_valid(const wm_unified_world_transition_alternative& alternative,
                       uint32_t index, uint32_t expected_provider_kind) {
  if (alternative.struct_size != sizeof(alternative) ||
      alternative.abi_version != 226 || alternative.alternative_index != index ||
      alternative.provider_kind != expected_provider_kind ||
      alternative.effect_count > WM_UNIFIED_WORLD_MAX_EFFECTS ||
      alternative.complete_next_world != 1 ||
      alternative.causal_attribution_proven > 1 ||
      alternative.calibrated_probability_proven > 1 ||
      !alternative.alternative_id || !alternative.provider_id ||
      !alternative.provider_result_id || !alternative.provenance_hash ||
      !probability_valid(alternative.probability) ||
      !interval_valid(alternative.epistemic_uncertainty) ||
      alternative.epistemic_uncertainty.lower < 0 ||
      !interval_valid(alternative.aleatoric_uncertainty) ||
      alternative.aleatoric_uncertainty.lower < 0 ||
      !world_valid(alternative.next_world))
    return false;
  for (uint32_t i = 0; i < alternative.effect_count; ++i)
    if (!effect_valid(alternative.effects[i], i)) return false;
  return true;
}
bool probability_envelope_valid(
    const wm_unified_world_transition_alternative* alternatives, uint32_t count) {
  if (!count) return false;
  double lower = 0, nominal = 0, upper = 0;
  for (uint32_t i = 0; i < count; ++i) {
    lower += alternatives[i].probability.lower;
    nominal += alternatives[i].probability.nominal;
    upper += alternatives[i].probability.upper;
  }
  return lower <= 1 && upper >= 1 && std::abs(nominal - 1.0) <= 1e-12;
}
void summarize(const wm_unified_physical_world_transition_certificate& c,
               wm_unified_physical_world_transition_summary& s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 226;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.abstention_reason = c.abstention_reason;
  s.proposal_only = 1;
  s.reference_model_kind = c.reference_model_kind;
  s.provider_kind = c.provider_kind;
  s.alternative_count = c.alternative_count;
  s.probability_envelope_valid = c.probability_envelope_valid;
  s.execution_authorized = c.execution_authorized;
  s.transition_id = c.transition_id;
  s.input_world_id = c.input_world_id;
  s.action_id = c.action_id;
  s.timing_id = c.timing_id;
  s.output_content_identity = c.output_content_identity;
}
}

extern "C" uint32_t wm_predict_unified_physical_world_transition(
    const wm_unified_physical_world_transition_request* request,
    wm_unified_physical_world_transition_certificate* output,
    wm_unified_physical_world_transition_summary* output_summary) {
  if (!request || !output || !output_summary || !request->input_world ||
      !request->action || !request->timing)
    return invalid;
  if (request->struct_size != sizeof(*request) || request->abi_version != 226 ||
      request->proposal_only != 1 || !request->revision || request->reserved0 ||
      !request->evidence_hash || !request->transition_id ||
      !request->provenance_hash || !request->expected_input_world_identity ||
      !request->expected_action_identity || !request->expected_timing_identity ||
      !request->provider_id || !request->requested_alternative_capacity ||
      request->requested_alternative_capacity >
          WM_UNIFIED_WORLD_MAX_ALTERNATIVES ||
      request->reference_model_kind < WM_UNIFIED_REFERENCE_CONSTANT_VELOCITY ||
      request->reference_model_kind > WM_UNIFIED_REFERENCE_EXTERNAL_RESULT ||
      request->causal_intervention > 1 ||
      request->expected_input_world_identity !=
          content_id(request->input_world, sizeof(*request->input_world)) ||
      request->expected_action_identity !=
          content_id(request->action, sizeof(*request->action)) ||
      request->expected_timing_identity !=
          content_id(request->timing, sizeof(*request->timing)))
    return invalid;
  const bool external = request->reference_model_kind ==
      WM_UNIFIED_REFERENCE_EXTERNAL_RESULT;
  if (external != (request->provider_result != nullptr) ||
      external != (request->expected_provider_result_identity != 0))
    return invalid;
  if (external && request->expected_provider_result_identity !=
          content_id(request->provider_result, sizeof(*request->provider_result)))
    return invalid;
  if (overlaps(output, sizeof(*output), output_summary, sizeof(*output_summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(output_summary, sizeof(*output_summary), request, sizeof(*request)) ||
      overlaps(output, sizeof(*output), request->input_world,
               sizeof(*request->input_world)) ||
      overlaps(output_summary, sizeof(*output_summary), request->input_world,
               sizeof(*request->input_world)) ||
      overlaps(output, sizeof(*output), request->action, sizeof(*request->action)) ||
      overlaps(output_summary, sizeof(*output_summary), request->action,
               sizeof(*request->action)) ||
      overlaps(output, sizeof(*output), request->timing, sizeof(*request->timing)) ||
      overlaps(output_summary, sizeof(*output_summary), request->timing,
               sizeof(*request->timing)) ||
      (external &&
       (overlaps(output, sizeof(*output), request->provider_result,
                 sizeof(*request->provider_result)) ||
        overlaps(output_summary, sizeof(*output_summary), request->provider_result,
                 sizeof(*request->provider_result)))))
    return alias;
  if (!world_valid(*request->input_world) ||
      !action_valid(*request->action, *request->input_world) ||
      !timing_valid(*request->timing, *request->input_world, *request->action))
    return invalid;

  auto staged = std::unique_ptr<wm_unified_physical_world_transition_certificate>(
      new (std::nothrow) wm_unified_physical_world_transition_certificate{});
  if (!staged) return invalid;
  auto& c = *staged;
  c.struct_size = sizeof(c);
  c.abi_version = 226;
  c.accepted = c.complete = 1;
  c.status = WM_UNIFIED_TRANSITION_COMPLETE;
  c.revision = request->revision;
  c.reference_model_kind = request->reference_model_kind;
  c.input_world_valid = c.action_valid = c.timing_valid = 1;
  c.canonical_order = c.entity_persistence_explicit = 1;
  c.relation_persistence_explicit = c.uncertainty_explicit = 1;
  c.evidence_hash = request->evidence_hash;
  c.transition_id = request->transition_id;
  c.provenance_hash = request->provenance_hash;
  c.input_world_identity = request->expected_input_world_identity;
  c.input_world_id = request->input_world->world_state_id;
  c.action_identity = request->expected_action_identity;
  c.action_id = request->action->action_id;
  c.timing_identity = request->expected_timing_identity;
  c.timing_id = request->timing->timing_id;
  c.provider_id = request->provider_id;

  if (external) {
    const auto& provider = *request->provider_result;
    if (provider.struct_size != sizeof(provider) || provider.abi_version != 226 ||
        provider.proposal_only != 1 || !provider.revision ||
        provider.provider_kind < WM_UNIFIED_PROVIDER_ANALYTIC ||
        provider.provider_kind > WM_UNIFIED_PROVIDER_HYBRID ||
        !provider.alternative_count ||
        provider.alternative_count > request->requested_alternative_capacity ||
        provider.canonical_order != 1 || provider.reserved0 ||
        !provider.evidence_hash || !provider.result_id ||
        !provider.provenance_hash || provider.provider_id != request->provider_id ||
        provider.input_world_identity != request->expected_input_world_identity ||
        provider.action_identity != request->expected_action_identity ||
        provider.timing_identity != request->expected_timing_identity)
      return invalid;
    for (uint32_t i = 0; i < provider.alternative_count; ++i)
      if (!alternative_valid(provider.alternatives[i], i,
                             provider.provider_kind))
        return invalid;
    if (!probability_envelope_valid(provider.alternatives,
                                    provider.alternative_count))
      return invalid;
    c.provider_kind = provider.provider_kind;
    c.provider_result_valid = 1;
    c.provider_result_identity = request->expected_provider_result_identity;
    c.alternative_count = provider.alternative_count;
    std::memcpy(c.alternatives, provider.alternatives, sizeof(c.alternatives));
    for (uint32_t i = 0; i < c.alternative_count; ++i)
      c.calibrated_probability_proven =
          c.calibrated_probability_proven &&
          c.alternatives[i].calibrated_probability_proven;
  } else {
    c.provider_kind = WM_UNIFIED_PROVIDER_ANALYTIC;
    c.alternative_count = 1;
    auto& alternative = c.alternatives[0];
    alternative.struct_size = sizeof(alternative);
    alternative.abi_version = 226;
    alternative.provider_kind = WM_UNIFIED_PROVIDER_ANALYTIC;
    alternative.complete_next_world = 1;
    alternative.provider_id = request->provider_id;
    alternative.provider_result_id = request->transition_id;
    alternative.provenance_hash = request->provenance_hash;
    alternative.probability = {1, 1, 1};
    alternative.epistemic_uncertainty = {0, 0, 0};
    alternative.aleatoric_uncertainty = {0, 0, 0};
    alternative.next_world = *request->input_world;
    auto& next = alternative.next_world;
    next.revision += 1;
    next.evidence_hash = request->evidence_hash;
    next.provenance_hash = request->provenance_hash;
    next.observation_tick = request->timing->after_tick;
    next.physical_snapshot.snapshot_revision += 1;
    next.physical_snapshot.snapshot_evidence_hash = request->evidence_hash;
    next.physical_snapshot.snapshot_provenance_hash = request->provenance_hash;
    next.physical_snapshot.observation_tick = request->timing->after_tick;
    for (uint32_t i = 0; i < next.entity_count; ++i) {
      next.entities[i].entity_index = i;
      next.entities[i].persisted = 1;
    }
    for (uint32_t i = 0; i < next.relation_count; ++i) {
      next.relations[i].relation_index = i;
      next.relations[i].persisted = 1;
    }
    const double duration =
        static_cast<double>(request->timing->elapsed_seconds_numerator) /
        static_cast<double>(request->timing->elapsed_seconds_denominator);
    if (!std::isfinite(duration) || !(duration > 0)) return invalid;

    if (request->reference_model_kind ==
        WM_UNIFIED_REFERENCE_CONSTANT_VELOCITY) {
      for (uint32_t i = 0; i < next.entity_count; ++i)
        for (uint32_t component = 0; component < 3; ++component) {
          const auto before = next.entities[i].position_m[component];
          const auto after = add_scaled(
              before, next.entities[i].linear_velocity_m_s[component], duration);
          next.entities[i].position_m[component] = after;
          update_snapshot_channel(next.physical_snapshot,
                                  next.entities[i].entity_id,
                                  WM_STATE_QUANTITY_OBJECT_POSITION,
                                  component, after);
          if ((before.lower != after.lower || before.nominal != after.nominal ||
               before.upper != after.upper) &&
              !add_effect(alternative, WM_UNIFIED_EFFECT_MOVED,
                          next.entities[i].entity_id, 0, 0,
                          request->action->action_id, component,
                          WM_STATE_UNIT_METER, before, after,
                          request->provenance_hash))
            return invalid;
        }
    } else if (request->reference_model_kind ==
               WM_UNIFIED_REFERENCE_KINEMATIC_PUSH) {
      if (!request->causal_intervention ||
          !request->intervention_actor_entity_id ||
          !request->intervention_target_entity_id ||
          request->intervention_actor_entity_id ==
              request->intervention_target_entity_id ||
          entity_index(next, request->intervention_actor_entity_id) < 0 ||
          entity_index(next, request->intervention_target_entity_id) < 0 ||
          !request->action->channel_count || request->action->channel_count > 3)
        return invalid;
      auto& target = next.entities[entity_index(
          next, request->intervention_target_entity_id)];
      for (uint32_t component = 0; component < request->action->channel_count;
           ++component) {
        if (request->action->axis_units[component] !=
            WM_STATE_UNIT_METER_PER_SECOND)
          return invalid;
        const wm_unified_interval commanded{
            request->action->lower_bounds[component],
            request->action->values[component],
            request->action->upper_bounds[component]};
        target.linear_velocity_m_s[component] = commanded;
        update_snapshot_channel(next.physical_snapshot, target.entity_id,
                                WM_STATE_QUANTITY_OBJECT_LINEAR_VELOCITY,
                                component, commanded);
        const auto before = target.position_m[component];
        const auto after = add_scaled(before, commanded, duration);
        target.position_m[component] = after;
        update_snapshot_channel(next.physical_snapshot, target.entity_id,
                                WM_STATE_QUANTITY_OBJECT_POSITION,
                                component, after);
        if (!add_effect(alternative, WM_UNIFIED_EFFECT_MOVED, target.entity_id,
                        request->intervention_actor_entity_id, 0,
                        request->action->action_id, component,
                        WM_STATE_UNIT_METER, before, after,
                        request->provenance_hash))
          return invalid;
      }
      bool contact_exists = false;
      for (uint32_t i = 0; i < next.relation_count; ++i)
        contact_exists = contact_exists ||
            (next.relations[i].relation_kind == WM_UNIFIED_RELATION_CONTACT &&
             next.relations[i].subject_entity_id ==
                 request->intervention_actor_entity_id &&
             next.relations[i].object_entity_id ==
                 request->intervention_target_entity_id);
      if (!contact_exists) {
        if (next.relation_count >= WM_UNIFIED_WORLD_MAX_RELATIONS) return invalid;
        struct RelationIdentity {
          uint64_t transition, actor, target;
          uint32_t kind;
        } identity{request->transition_id,
                   request->intervention_actor_entity_id,
                   request->intervention_target_entity_id,
                   WM_UNIFIED_RELATION_CONTACT};
        auto& relation = next.relations[next.relation_count];
        relation.struct_size = sizeof(relation);
        relation.abi_version = 226;
        relation.relation_index = next.relation_count;
        relation.relation_kind = WM_UNIFIED_RELATION_CONTACT;
        relation.relation_state = WM_UNIFIED_RELATION_ACTIVE;
        relation.persisted = 0;
        relation.relation_id = content_id(&identity, sizeof(identity));
        relation.subject_entity_id = request->intervention_actor_entity_id;
        relation.object_entity_id = request->intervention_target_entity_id;
        relation.relation_frame_id = next.canonical_frame_id;
        relation.last_observed_tick = next.observation_tick;
        relation.provenance_hash = request->provenance_hash;
        relation.probability = {1, 1, 1};
        relation.signed_gap_m = {0, 0, 0};
        relation.normal_force_n = {0, 0, 0};
        const wm_unified_interval zero{0, 0, 0};
        if (!add_effect(alternative, WM_UNIFIED_EFFECT_RELATION_CREATED,
                        relation.subject_entity_id, relation.object_entity_id,
                        relation.relation_id, request->action->action_id, 0,
                        WM_STATE_UNIT_BINARY, zero, {1, 1, 1},
                        request->provenance_hash))
          return invalid;
        ++next.relation_count;
        std::sort(next.relations, next.relations + next.relation_count,
                  [](const wm_unified_world_relation& left,
                     const wm_unified_world_relation& right) {
                    return left.relation_id < right.relation_id;
                  });
        for (uint32_t i = 0; i < next.relation_count; ++i)
          next.relations[i].relation_index = i;
      }
    }
    struct SnapshotIdentity {
      uint64_t transition, previous_snapshot, after_tick;
    } snapshot_identity{request->transition_id,
                        request->input_world->physical_snapshot.snapshot_id,
                        request->timing->after_tick};
    next.physical_snapshot.snapshot_id =
        content_id(&snapshot_identity, sizeof(snapshot_identity));
    next.physical_snapshot_identity = content_id(
        &next.physical_snapshot, sizeof(next.physical_snapshot));
    next.world_state_id = 0;
    next.world_state_id = content_id(&next, sizeof(next));
    struct AlternativeIdentity {
      uint64_t transition, next_world, provider;
    } identity{request->transition_id, next.world_state_id,
               request->provider_id};
    alternative.alternative_id = content_id(&identity, sizeof(identity));
    if (!world_valid(next)) return invalid;
  }
  c.probability_envelope_valid = probability_envelope_valid(
      c.alternatives, c.alternative_count);
  if (!c.probability_envelope_valid) return invalid;
  c.output_content_identity = content_id(c.alternatives, sizeof(c.alternatives));
  wm_unified_physical_world_transition_summary summary{};
  summarize(c, summary);
  std::memcpy(output, &c, sizeof(c));
  std::memcpy(output_summary, &summary, sizeof(summary));
  return 0;
}
