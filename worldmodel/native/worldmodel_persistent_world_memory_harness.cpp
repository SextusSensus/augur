#include "worldmodel_persistent_world_memory.h"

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
            uint64_t frame, uint64_t tick, double x) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 226;
  value.entity_index = index;
  value.entity_kind = index ? WM_UNIFIED_ENTITY_RIGID_OBJECT
                            : WM_UNIFIED_ENTITY_ROBOT;
  value.lifecycle = WM_UNIFIED_ENTITY_ACTIVE;
  value.geometry_kind = WM_UNIFIED_GEOMETRY_BOX;
  value.observed = 1;
  value.entity_id = entity_id;
  value.canonical_frame_id = frame;
  value.observation_source_id = 70;
  value.last_observed_tick = tick;
  value.provenance_hash = 71 + index;
  for (auto& item : value.position_m) item = exact(0);
  value.position_m[0] = exact(x);
  for (auto& item : value.orientation_xyzw) item = exact(0);
  value.orientation_xyzw[3] = exact(1);
  for (auto& item : value.linear_velocity_m_s) item = exact(0);
  for (auto& item : value.angular_velocity_rad_s) item = exact(0);
  for (auto& item : value.extent_m) item = exact(0.1);
  value.mass_kg = exact(1);
  value.friction_coefficient = exact(0.5);
  value.restitution_coefficient = exact(0);
}

void snapshot(wm_physical_state_snapshot& value, uint64_t tick,
              bool position_channel, double x) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 127;
  value.proposal_only = 1;
  value.snapshot_revision = static_cast<uint32_t>(tick);
  value.snapshot_evidence_hash = 80 + tick;
  value.snapshot_id = 90 + tick;
  value.snapshot_provenance_hash = 100 + tick;
  value.live_state_identity = 15;
  value.embodiment_id = 17;
  value.action_space_id = 18;
  value.clock_domain_id = 20;
  value.observation_tick = tick;
  if (position_channel) {
    value.channel_count = 1;
    auto& channel = value.channels[0];
    channel.entity_id = 200;
    channel.entity_kind = WM_STATE_ENTITY_OBJECT;
    channel.quantity_kind = WM_STATE_QUANTITY_OBJECT_POSITION;
    channel.unit = WM_STATE_UNIT_METER;
    channel.nominal_value = channel.lower_bound = channel.upper_bound = x;
  }
}

void world(wm_unified_physical_world_state& value) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 226;
  value.proposal_only = 1;
  value.revision = 1;
  value.entity_count = 2;
  value.relation_count = 1;
  value.canonical_order = 1;
  value.evidence_hash = 11;
  value.world_state_id = 12;
  value.provenance_hash = 13;
  value.sealing_identity = 14;
  value.live_state_identity = 15;
  value.model_id = 16;
  value.embodiment_id = 17;
  value.action_space_id = 18;
  value.canonical_frame_id = 19;
  value.clock_domain_id = 20;
  value.observation_tick = 10;
  snapshot(value.physical_snapshot, 10, false, 0);
  value.physical_snapshot_identity =
      id(&value.physical_snapshot, sizeof(value.physical_snapshot));
  entity(value.entities[0], 0, 100, 19, 10, 0);
  entity(value.entities[1], 1, 200, 19, 10, 1);
  auto& relation = value.relations[0];
  relation.struct_size = sizeof(relation);
  relation.abi_version = 226;
  relation.relation_kind = WM_UNIFIED_RELATION_SUPPORT;
  relation.relation_state = WM_UNIFIED_RELATION_ACTIVE;
  relation.observed = 1;
  relation.relation_id = 300;
  relation.subject_entity_id = 200;
  relation.object_entity_id = 100;
  relation.relation_frame_id = 19;
  relation.observation_source_id = 70;
  relation.last_observed_tick = 10;
  relation.provenance_hash = 73;
  relation.probability = exact(1);
  relation.signed_gap_m = exact(0);
  relation.normal_force_n = exact(9.81);
}

void ingress(wm_structured_observation_ingress_certificate& value,
             uint64_t tick, bool position_channel, double x) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 196;
  value.accepted = 1;
  value.status = WM_WORLD_STATE_INGRESS_COMPLETE;
  value.complete = 1;
  value.revision = static_cast<uint32_t>(tick);
  value.canonical_order = 1;
  value.interval_consistent = 1;
  value.prior_lineage_valid = 1;
  value.permutation_invariant = 1;
  value.evidence_hash = 120 + tick;
  value.ingress_id = 130 + tick;
  value.provenance_hash = 140 + tick;
  value.input_content_identity = 150 + tick;
  snapshot(value.snapshot, tick, position_channel, x);
  value.channel_count = value.snapshot.channel_count;
  value.observed_count = value.snapshot.channel_count;
  value.snapshot_identity = id(&value.snapshot, sizeof(value.snapshot));
}

void observed(wm_persistent_entity_evidence& evidence,
              const wm_unified_world_entity& prior, uint64_t tick) {
  std::memset(&evidence, 0, sizeof(evidence));
  evidence.struct_size = sizeof(evidence);
  evidence.abi_version = 227;
  evidence.evidence_status = WM_MEMORY_EVIDENCE_OBSERVED;
  evidence.association_kind = WM_MEMORY_ASSOCIATION_EXPLICIT_ID;
  evidence.entity_id = prior.entity_id;
  evidence.prior_entity_id = prior.entity_id;
  evidence.source_id = 70;
  evidence.observation_tick = tick;
  evidence.evidence_hash = 150 + tick;
  evidence.provenance_hash = 160 + tick;
  evidence.sealing_identity = 170 + tick;
  evidence.entity = prior;
  evidence.entity.observation_source_id = evidence.source_id;
  evidence.entity.last_observed_tick = tick;
}

void request(wm_persistent_world_memory_request& value,
             const wm_unified_physical_world_state& prior,
             const wm_structured_observation_ingress_certificate& observation,
             uint64_t tick, const wm_persistent_entity_evidence* entities,
             uint32_t entity_count) {
  std::memset(&value, 0, sizeof(value));
  value.struct_size = sizeof(value);
  value.abi_version = 227;
  value.proposal_only = 1;
  value.revision = static_cast<uint32_t>(tick);
  value.entity_evidence_count = entity_count;
  value.evidence_hash = 180 + tick;
  value.update_id = 190 + tick;
  value.provenance_hash = 200 + tick;
  value.sealing_identity = 210 + tick;
  value.model_id = prior.model_id;
  value.embodiment_id = prior.embodiment_id;
  value.action_space_id = prior.action_space_id;
  value.canonical_frame_id = prior.canonical_frame_id;
  value.clock_domain_id = prior.clock_domain_id;
  value.current_tick = tick;
  value.occlusion_horizon_ticks = 2;
  value.retirement_horizon_ticks = 5;
  value.prior_world = &prior;
  value.ingress = &observation;
  value.entity_evidence = entities;
  value.expected_prior_world_identity = id(&prior, sizeof(prior));
  value.expected_ingress_identity = id(&observation, sizeof(observation));
}
}

int main() {
  auto prior = std::make_unique<wm_unified_physical_world_state>();
  auto observation =
      std::make_unique<wm_structured_observation_ingress_certificate>();
  auto evidence = std::make_unique<wm_persistent_entity_evidence>();
  auto relation_evidence = std::make_unique<wm_persistent_relation_evidence>();
  auto query = std::make_unique<wm_persistent_world_memory_request>();
  auto result = std::make_unique<wm_persistent_world_memory_certificate>();
  auto replay = std::make_unique<wm_persistent_world_memory_certificate>();
  auto summary = std::make_unique<wm_persistent_world_memory_summary>();
  auto replay_summary = std::make_unique<wm_persistent_world_memory_summary>();

  world(*prior);
  ingress(*observation, 11, true, 2.5);
  observed(*evidence, prior->entities[1], 11);
  request(*query, *prior, *observation, 11, evidence.get(), 1);
  if (wm_update_persistent_world_memory(query.get(), result.get(), summary.get()) ||
      result->world.entity_count != 2 || result->world.relation_count != 1 ||
      result->world.entities[1].entity_id != 200 ||
      std::abs(result->world.entities[1].position_m[0].nominal - 2.5) > 1e-12 ||
      result->observed_entity_count != 1 || result->perception_performed ||
      result->association_inferred || result->environment_complete ||
      result->execution_authorized)
    return 1;
  if (wm_update_persistent_world_memory(query.get(), replay.get(),
                                        replay_summary.get()) ||
      std::memcmp(result.get(), replay.get(), sizeof(*result)) ||
      std::memcmp(summary.get(), replay_summary.get(), sizeof(*summary)))
    return 2;

  *prior = result->world;
  ingress(*observation, 12, false, 0);
  request(*query, *prior, *observation, 12, nullptr, 0);
  if (wm_update_persistent_world_memory(query.get(), result.get(), summary.get()) ||
      result->world.entities[1].lifecycle != WM_UNIFIED_ENTITY_OCCLUDED ||
      result->world.entities[1].observed || !result->occluded_entity_count ||
      result->world.relations[0].relation_state != WM_UNIFIED_RELATION_INACTIVE)
    return 3;

  *prior = result->world;
  ingress(*observation, 13, true, 3.0);
  observed(*evidence, prior->entities[1], 13);
  request(*query, *prior, *observation, 13, evidence.get(), 1);
  relation_evidence->struct_size = sizeof(*relation_evidence);
  relation_evidence->abi_version = 227;
  relation_evidence->evidence_status = WM_MEMORY_EVIDENCE_OBSERVED;
  relation_evidence->association_kind = WM_MEMORY_ASSOCIATION_EXPLICIT_ID;
  relation_evidence->relation_id = prior->relations[0].relation_id;
  relation_evidence->prior_relation_id = prior->relations[0].relation_id;
  relation_evidence->source_id = 70;
  relation_evidence->observation_tick = 13;
  relation_evidence->evidence_hash = 163;
  relation_evidence->provenance_hash = 173;
  relation_evidence->sealing_identity = 183;
  relation_evidence->relation = prior->relations[0];
  relation_evidence->relation.last_observed_tick = 13;
  query->relation_evidence_count = 1;
  query->relation_evidence = relation_evidence.get();
  if (wm_update_persistent_world_memory(query.get(), result.get(), summary.get()) ||
      result->world.entities[1].entity_id != 200 ||
      result->world.entities[1].lifecycle != WM_UNIFIED_ENTITY_ACTIVE ||
      std::abs(result->world.entities[1].position_m[0].nominal - 3.0) > 1e-12)
    return 4;

  *prior = result->world;
  ingress(*observation, 16, false, 0);
  request(*query, *prior, *observation, 16, nullptr, 0);
  if (wm_update_persistent_world_memory(query.get(), result.get(), summary.get()) ||
      result->world.entities[1].lifecycle != WM_UNIFIED_ENTITY_HYPOTHESIZED ||
      !result->hypothesized_entity_count ||
      result->world.relations[0].relation_state !=
          WM_UNIFIED_RELATION_HYPOTHESIZED)
    return 5;

  *prior = result->world;
  ingress(*observation, 19, false, 0);
  request(*query, *prior, *observation, 19, nullptr, 0);
  if (wm_update_persistent_world_memory(query.get(), result.get(), summary.get()) ||
      result->world.entity_count != 1 || result->world.relation_count != 0 ||
      result->retired_entity_count != 1 || result->retired_relation_count != 1)
    return 6;

  const auto result_before = *result;
  const auto summary_before = *summary;
  query->current_tick = prior->observation_tick;
  if (!wm_update_persistent_world_memory(query.get(), result.get(), summary.get()) ||
      std::memcmp(result.get(), &result_before, sizeof(*result)) ||
      std::memcmp(summary.get(), &summary_before, sizeof(*summary)))
    return 7;

  world(*prior);
  ingress(*observation, 11, false, 0);
  auto additions = std::make_unique<wm_persistent_entity_evidence[]>(2);
  const uint64_t addition_ids[2] = {250, 150};
  for (uint32_t i = 0; i < 2; ++i) {
    auto& addition = additions[i];
    addition.struct_size = sizeof(addition);
    addition.abi_version = 227;
    addition.evidence_status = WM_MEMORY_EVIDENCE_NEW;
    addition.association_kind = WM_MEMORY_ASSOCIATION_EXPLICIT_ID;
    addition.entity_id = addition_ids[i];
    addition.source_id = 70;
    addition.observation_tick = 11;
    addition.evidence_hash = 300 + i;
    addition.provenance_hash = 310 + i;
    addition.sealing_identity = 320 + i;
    entity(addition.entity, 1, addition.entity_id, 19, 11,
           static_cast<double>(i + 4));
  }
  auto new_relation = std::make_unique<wm_persistent_relation_evidence>();
  new_relation->struct_size = sizeof(*new_relation);
  new_relation->abi_version = 227;
  new_relation->evidence_status = WM_MEMORY_EVIDENCE_NEW;
  new_relation->association_kind = WM_MEMORY_ASSOCIATION_EXPLICIT_ID;
  new_relation->relation_id = 250;
  new_relation->source_id = 70;
  new_relation->observation_tick = 11;
  new_relation->evidence_hash = 330;
  new_relation->provenance_hash = 331;
  new_relation->sealing_identity = 332;
  new_relation->relation.struct_size = sizeof(new_relation->relation);
  new_relation->relation.abi_version = 226;
  new_relation->relation.relation_kind = WM_UNIFIED_RELATION_PROXIMITY;
  new_relation->relation.relation_state = WM_UNIFIED_RELATION_ACTIVE;
  new_relation->relation.observed = 1;
  new_relation->relation.relation_id = 250;
  new_relation->relation.subject_entity_id = 150;
  new_relation->relation.object_entity_id = 100;
  new_relation->relation.relation_frame_id = 19;
  new_relation->relation.observation_source_id = 70;
  new_relation->relation.last_observed_tick = 11;
  new_relation->relation.provenance_hash = 333;
  new_relation->relation.probability = exact(1);
  new_relation->relation.signed_gap_m = exact(1);
  new_relation->relation.normal_force_n = exact(0);
  request(*query, *prior, *observation, 11, additions.get(), 2);
  query->relation_evidence_count = 1;
  query->relation_evidence = new_relation.get();
  if (wm_update_persistent_world_memory(query.get(), result.get(), summary.get()) ||
      result->world.entity_count != 4 || result->world.relation_count != 2 ||
      result->created_entity_count != 2 || result->created_relation_count != 1 ||
      result->world.entities[1].entity_id != 150 ||
      result->world.relations[0].relation_id != 250)
    return 8;
  std::swap(additions[0], additions[1]);
  if (wm_update_persistent_world_memory(query.get(), replay.get(),
                                        replay_summary.get()) ||
      std::memcmp(result.get(), replay.get(), sizeof(*result)) ||
      std::memcmp(summary.get(), replay_summary.get(), sizeof(*summary)))
    return 9;
  const auto creation_before = *result;
  const auto creation_summary_before = *summary;
  observation->conflicting_count = 1;
  query->expected_ingress_identity = id(observation.get(), sizeof(*observation));
  if (!wm_update_persistent_world_memory(query.get(), result.get(), summary.get()) ||
      std::memcmp(result.get(), &creation_before, sizeof(*result)) ||
      std::memcmp(summary.get(), &creation_summary_before,
                  sizeof(*summary)))
    return 10;
  observation->conflicting_count = 0;
  query->expected_ingress_identity = id(observation.get(), sizeof(*observation));

  additions[1] = additions[0];
  if (!wm_update_persistent_world_memory(query.get(), result.get(), summary.get()) ||
      std::memcmp(result.get(), &creation_before, sizeof(*result)) ||
      std::memcmp(summary.get(), &creation_summary_before,
                  sizeof(*summary)))
    return 11;
  additions[1].entity_id = 150;
  additions[1].entity.entity_id = 150;
  additions[1].evidence_hash = 301;
  additions[1].provenance_hash = 311;
  additions[1].sealing_identity = 321;

  const uint64_t saved_prior_identity = query->expected_prior_world_identity;
  query->expected_prior_world_identity ^= UINT64_C(1);
  if (!wm_update_persistent_world_memory(query.get(), result.get(), summary.get()) ||
      std::memcmp(result.get(), &creation_before, sizeof(*result)) ||
      std::memcmp(summary.get(), &creation_summary_before,
                  sizeof(*summary)))
    return 12;
  query->expected_prior_world_identity = saved_prior_identity;

  const uint64_t saved_endpoint =
      new_relation->relation.subject_entity_id;
  new_relation->relation.subject_entity_id = 999;
  if (!wm_update_persistent_world_memory(query.get(), result.get(), summary.get()) ||
      std::memcmp(result.get(), &creation_before, sizeof(*result)) ||
      std::memcmp(summary.get(), &creation_summary_before,
                  sizeof(*summary)))
    return 13;
  new_relation->relation.subject_entity_id = saved_endpoint;

  query->entity_evidence_count = WM_UNIFIED_WORLD_MAX_ENTITIES + 1;
  if (!wm_update_persistent_world_memory(query.get(), result.get(), summary.get()) ||
      std::memcmp(result.get(), &creation_before, sizeof(*result)) ||
      std::memcmp(summary.get(), &creation_summary_before,
                  sizeof(*summary)))
    return 14;
  query->entity_evidence_count = 2;

  ++query->canonical_frame_id;
  if (!wm_update_persistent_world_memory(query.get(), result.get(), summary.get()) ||
      std::memcmp(result.get(), &creation_before, sizeof(*result)) ||
      std::memcmp(summary.get(), &creation_summary_before,
                  sizeof(*summary)))
    return 15;
  --query->canonical_frame_id;

  if (wm_update_persistent_world_memory(
          query.get(), result.get(),
          reinterpret_cast<wm_persistent_world_memory_summary*>(result.get())) != 7 ||
      std::memcmp(result.get(), &creation_before, sizeof(*result)))
    return 16;

  std::puts("ABI227 persistent world memory lifecycle: valid");
  return 0;
}
