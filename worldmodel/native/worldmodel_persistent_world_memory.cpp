#include "worldmodel_persistent_world_memory.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <memory>
#include <new>

namespace {
constexpr uint32_t invalid = 1, alias = 7;

uint64_t content_id(const void* data, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char*>(data), size);
}

bool overlaps(const void* a, size_t an, const void* b, size_t bn) {
  if (!a || !b || !an || !bn) return false;
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  return x < y ? y - x < an : x - y < bn;
}

bool interval_valid(const wm_unified_interval& value) {
  return std::isfinite(value.lower) && std::isfinite(value.nominal) &&
      std::isfinite(value.upper) && value.lower <= value.nominal &&
      value.nominal <= value.upper;
}

bool entity_payload_valid(const wm_unified_world_entity& entity,
                          uint64_t expected_id) {
  if (entity.struct_size != sizeof(entity) || entity.abi_version != 226 ||
      entity.entity_id != expected_id || !entity.entity_id ||
      entity.entity_kind < WM_UNIFIED_ENTITY_ROBOT ||
      entity.entity_kind > WM_UNIFIED_ENTITY_VIRTUAL ||
      entity.lifecycle < WM_UNIFIED_ENTITY_ACTIVE ||
      entity.lifecycle > WM_UNIFIED_ENTITY_HYPOTHESIZED ||
      entity.geometry_kind < WM_UNIFIED_GEOMETRY_UNKNOWN ||
      entity.geometry_kind > WM_UNIFIED_GEOMETRY_ARTICULATED ||
      entity.observed > 1 || entity.persisted > 1 ||
      entity.physical_properties_known > 1 || !entity.canonical_frame_id ||
      !entity.provenance_hash || entity.reserved0 || entity.reserved1 ||
      entity.reserved2)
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
  return interval_valid(entity.mass_kg) && entity.mass_kg.lower >= 0 &&
      interval_valid(entity.friction_coefficient) &&
      entity.friction_coefficient.lower >= 0 &&
      interval_valid(entity.restitution_coefficient) &&
      entity.restitution_coefficient.lower >= 0 &&
      entity.restitution_coefficient.upper <= 1;
}

int entity_index(const wm_unified_physical_world_state& world, uint64_t id) {
  for (uint32_t i = 0; i < world.entity_count; ++i)
    if (world.entities[i].entity_id == id) return static_cast<int>(i);
  return -1;
}

int relation_index(const wm_unified_physical_world_state& world, uint64_t id) {
  for (uint32_t i = 0; i < world.relation_count; ++i)
    if (world.relations[i].relation_id == id) return static_cast<int>(i);
  return -1;
}

bool relation_payload_valid(const wm_unified_world_relation& relation,
                            uint64_t expected_id) {
  return relation.struct_size == sizeof(relation) &&
      relation.abi_version == 226 && relation.relation_id == expected_id &&
      relation.subject_entity_id && relation.object_entity_id &&
      relation.subject_entity_id != relation.object_entity_id &&
      relation.relation_kind >= WM_UNIFIED_RELATION_SUPPORT &&
      relation.relation_kind <= WM_UNIFIED_RELATION_OWNERSHIP &&
      relation.relation_state >= WM_UNIFIED_RELATION_ACTIVE &&
      relation.relation_state <= WM_UNIFIED_RELATION_HYPOTHESIZED &&
      relation.observed <= 1 && relation.persisted <= 1 &&
      !relation.reserved0 && relation.relation_frame_id &&
      relation.provenance_hash && interval_valid(relation.probability) &&
      relation.probability.lower >= 0 && relation.probability.upper <= 1 &&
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
  for (uint32_t i = 0; i < snapshot.channel_count; ++i) {
    const auto& channel = snapshot.channels[i];
    if (!channel.entity_id || channel.reserved0 || channel.reserved1 ||
        !std::isfinite(channel.lower_bound) ||
        !std::isfinite(channel.nominal_value) ||
        !std::isfinite(channel.upper_bound) ||
        channel.lower_bound > channel.nominal_value ||
        channel.nominal_value > channel.upper_bound)
      return false;
    if (i) {
      const auto& prior = snapshot.channels[i - 1];
      if (channel.entity_id < prior.entity_id ||
          (channel.entity_id == prior.entity_id &&
           (channel.quantity_kind < prior.quantity_kind ||
            (channel.quantity_kind == prior.quantity_kind &&
             channel.component_index <= prior.component_index))))
        return false;
    }
  }
  return true;
}

bool prior_world_valid(const wm_unified_physical_world_state& world) {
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
          content_id(&world.physical_snapshot, sizeof(world.physical_snapshot)))
    return false;
  uint64_t previous = 0;
  for (uint32_t i = 0; i < world.entity_count; ++i) {
    const auto& entity = world.entities[i];
    if (entity.entity_index != i || entity.entity_id <= previous ||
        !entity_payload_valid(entity, entity.entity_id) ||
        entity.last_observed_tick > world.observation_tick)
      return false;
    previous = entity.entity_id;
  }
  previous = 0;
  for (uint32_t i = 0; i < world.relation_count; ++i) {
    const auto& relation = world.relations[i];
    if (relation.relation_index != i || relation.relation_id <= previous ||
        !relation_payload_valid(relation, relation.relation_id) ||
        relation.last_observed_tick > world.observation_tick ||
        entity_index(world, relation.subject_entity_id) < 0 ||
        entity_index(world, relation.object_entity_id) < 0)
      return false;
    previous = relation.relation_id;
  }
  return world.physical_snapshot.embodiment_id == world.embodiment_id &&
      world.physical_snapshot.action_space_id == world.action_space_id &&
      world.physical_snapshot.clock_domain_id == world.clock_domain_id &&
      world.physical_snapshot.observation_tick == world.observation_tick;
}

bool ingress_valid(const wm_structured_observation_ingress_certificate& ingress,
                   const wm_persistent_world_memory_request& request) {
  return ingress.struct_size == sizeof(ingress) && ingress.abi_version == 196 &&
      ingress.accepted == 1 && ingress.status == WM_WORLD_STATE_INGRESS_COMPLETE &&
      ingress.complete == 1 && !ingress.abstained && !ingress.abstention_reason &&
      ingress.canonical_order == 1 && ingress.interval_consistent == 1 &&
      ingress.evidence_hash && ingress.ingress_id && ingress.provenance_hash &&
      ingress.input_content_identity && ingress.snapshot_identity &&
      !ingress.missing_count && !ingress.conflicting_count &&
      !ingress.perception_correctness_proven && !ingress.environment_complete &&
      !ingress.causality_proven && !ingress.controller_authorized &&
      !ingress.runtime_active && !ingress.hardware_approved &&
      !ingress.safety_authorized && !ingress.execution_authorized &&
      !ingress.image_processing_used && !ingress.video_processing_used &&
      !ingress.world_generation_used && !ingress.reserved0 &&
      ingress.snapshot_identity ==
          content_id(&ingress.snapshot, sizeof(ingress.snapshot)) &&
      snapshot_valid(ingress.snapshot) &&
      ingress.snapshot.embodiment_id == request.embodiment_id &&
      ingress.snapshot.action_space_id == request.action_space_id &&
      ingress.snapshot.clock_domain_id == request.clock_domain_id &&
      ingress.snapshot.observation_tick == request.current_tick;
}

bool zero_entity(const wm_unified_world_entity& value) {
  const wm_unified_world_entity zero{};
  return std::memcmp(&value, &zero, sizeof(value)) == 0;
}

bool zero_relation(const wm_unified_world_relation& value) {
  const wm_unified_world_relation zero{};
  return std::memcmp(&value, &zero, sizeof(value)) == 0;
}

bool evidence_common(uint32_t status, uint32_t association, uint64_t source,
                     uint64_t tick, uint64_t evidence, uint64_t provenance,
                     uint64_t sealing, uint64_t current_tick) {
  return status >= WM_MEMORY_EVIDENCE_OBSERVED &&
      status <= WM_MEMORY_EVIDENCE_DELETE &&
      association >= WM_MEMORY_ASSOCIATION_EXPLICIT_ID &&
      association <= WM_MEMORY_ASSOCIATION_EXTERNAL_TRACK && source &&
      tick <= current_tick && evidence && provenance && sealing;
}

bool entity_evidence_valid(const wm_persistent_entity_evidence& evidence,
                           const wm_persistent_world_memory_request& request) {
  if (evidence.struct_size != sizeof(evidence) || evidence.abi_version != 227 ||
      evidence.reserved0 || evidence.reserved1 || evidence.reserved2 ||
      evidence.reserved3 || !evidence.entity_id ||
      !evidence_common(evidence.evidence_status, evidence.association_kind,
                       evidence.source_id, evidence.observation_tick,
                       evidence.evidence_hash, evidence.provenance_hash,
                       evidence.sealing_identity, request.current_tick) ||
      (evidence.association_kind == WM_MEMORY_ASSOCIATION_EXTERNAL_TRACK &&
       !evidence.external_track_id))
    return false;
  const int prior = entity_index(*request.prior_world, evidence.entity_id);
  if (evidence.evidence_status == WM_MEMORY_EVIDENCE_NEW)
    return prior < 0 && !evidence.prior_entity_id &&
        evidence.observation_tick == request.current_tick &&
        entity_payload_valid(evidence.entity, evidence.entity_id) &&
        evidence.entity.entity_kind != WM_UNIFIED_ENTITY_ROBOT &&
        evidence.entity.canonical_frame_id == request.canonical_frame_id;
  if (prior < 0 || evidence.prior_entity_id != evidence.entity_id) return false;
  if (request.prior_world->entities[prior].entity_kind ==
          WM_UNIFIED_ENTITY_ROBOT &&
      evidence.evidence_status == WM_MEMORY_EVIDENCE_DELETE)
    return false;
  if (evidence.evidence_status == WM_MEMORY_EVIDENCE_OBSERVED)
    return evidence.observation_tick == request.current_tick &&
        entity_payload_valid(evidence.entity, evidence.entity_id) &&
        evidence.entity.canonical_frame_id == request.canonical_frame_id;
  return zero_entity(evidence.entity);
}

bool relation_evidence_valid(const wm_persistent_relation_evidence& evidence,
                             const wm_persistent_world_memory_request& request) {
  if (evidence.struct_size != sizeof(evidence) || evidence.abi_version != 227 ||
      evidence.reserved0 || evidence.reserved1 || evidence.reserved2 ||
      evidence.reserved3 || !evidence.relation_id ||
      !evidence_common(evidence.evidence_status, evidence.association_kind,
                       evidence.source_id, evidence.observation_tick,
                       evidence.evidence_hash, evidence.provenance_hash,
                       evidence.sealing_identity, request.current_tick) ||
      (evidence.association_kind == WM_MEMORY_ASSOCIATION_EXTERNAL_TRACK &&
       !evidence.external_track_id))
    return false;
  const int prior = relation_index(*request.prior_world, evidence.relation_id);
  if (evidence.evidence_status == WM_MEMORY_EVIDENCE_NEW)
    return prior < 0 && !evidence.prior_relation_id &&
        evidence.observation_tick == request.current_tick &&
        relation_payload_valid(evidence.relation, evidence.relation_id) &&
        evidence.relation.relation_frame_id == request.canonical_frame_id;
  if (prior < 0 || evidence.prior_relation_id != evidence.relation_id)
    return false;
  if (evidence.evidence_status == WM_MEMORY_EVIDENCE_OBSERVED)
    return evidence.observation_tick == request.current_tick &&
        relation_payload_valid(evidence.relation, evidence.relation_id) &&
        evidence.relation.relation_frame_id == request.canonical_frame_id;
  return zero_relation(evidence.relation);
}

const wm_persistent_entity_evidence* find_entity_evidence(
    const wm_persistent_world_memory_request& request, uint64_t id) {
  for (uint32_t i = 0; i < request.entity_evidence_count; ++i)
    if (request.entity_evidence[i].entity_id == id)
      return &request.entity_evidence[i];
  return nullptr;
}

const wm_persistent_relation_evidence* find_relation_evidence(
    const wm_persistent_world_memory_request& request, uint64_t id) {
  for (uint32_t i = 0; i < request.relation_evidence_count; ++i)
    if (request.relation_evidence[i].relation_id == id)
      return &request.relation_evidence[i];
  return nullptr;
}

bool add_receipt(wm_persistent_world_memory_certificate& certificate,
                 uint32_t kind, uint32_t status, uint32_t prior_index,
                 uint64_t id, uint64_t prior_id, uint64_t source,
                 uint64_t tick, uint64_t age, uint64_t evidence,
                 uint64_t provenance, uint32_t lifecycle, uint32_t observed,
                 uint32_t persisted) {
  if (certificate.receipt_count >= WM_PERSISTENT_WORLD_MEMORY_MAX_RECEIPTS)
    return false;
  auto& receipt = certificate.receipts[certificate.receipt_count++];
  receipt.record_kind = kind;
  receipt.receipt_status = status;
  receipt.prior_index = prior_index;
  receipt.output_index = UINT32_MAX;
  receipt.lifecycle = lifecycle;
  receipt.observed = observed;
  receipt.persisted = persisted;
  receipt.record_id = id;
  receipt.prior_record_id = prior_id;
  receipt.source_id = source;
  receipt.observation_tick = tick;
  receipt.age_ticks = age;
  receipt.evidence_hash = evidence;
  receipt.provenance_hash = provenance;
  return true;
}

void apply_snapshot(wm_unified_physical_world_state& world) {
  for (uint32_t i = 0; i < world.physical_snapshot.channel_count; ++i) {
    const auto& channel = world.physical_snapshot.channels[i];
    if (channel.entity_kind != WM_STATE_ENTITY_OBJECT) continue;
    const int index = entity_index(world, channel.entity_id);
    if (index < 0) continue;
    auto& entity = world.entities[index];
    const wm_unified_interval value{channel.lower_bound, channel.nominal_value,
                                    channel.upper_bound};
    if (channel.quantity_kind == WM_STATE_QUANTITY_OBJECT_POSITION &&
        channel.component_index < 3)
      entity.position_m[channel.component_index] = value;
    else if (channel.quantity_kind == WM_STATE_QUANTITY_OBJECT_ORIENTATION &&
             channel.component_index < 4)
      entity.orientation_xyzw[channel.component_index] = value;
    else if (channel.quantity_kind ==
                 WM_STATE_QUANTITY_OBJECT_LINEAR_VELOCITY &&
             channel.component_index < 3)
      entity.linear_velocity_m_s[channel.component_index] = value;
    else if (channel.quantity_kind ==
                 WM_STATE_QUANTITY_OBJECT_ANGULAR_VELOCITY &&
             channel.component_index < 3)
      entity.angular_velocity_rad_s[channel.component_index] = value;
  }
}

void finalize_receipts(wm_persistent_world_memory_certificate& certificate) {
  for (uint32_t i = 0; i < certificate.receipt_count; ++i) {
    auto& receipt = certificate.receipts[i];
    const int index = receipt.record_kind == WM_MEMORY_RECORD_ENTITY
        ? entity_index(certificate.world, receipt.record_id)
        : relation_index(certificate.world, receipt.record_id);
    if (index >= 0) receipt.output_index = static_cast<uint32_t>(index);
  }
  std::sort(certificate.receipts,
            certificate.receipts + certificate.receipt_count,
            [](const wm_persistent_memory_receipt& left,
               const wm_persistent_memory_receipt& right) {
              if (left.record_kind != right.record_kind)
                return left.record_kind < right.record_kind;
              return left.record_id < right.record_id;
            });
}

void summarize(const wm_persistent_world_memory_certificate& certificate,
               wm_persistent_world_memory_summary& summary) {
  std::memset(&summary, 0, sizeof(summary));
  summary.struct_size = sizeof(summary);
  summary.abi_version = 227;
  summary.status = certificate.status;
  summary.accepted = certificate.accepted;
  summary.complete = certificate.complete;
  summary.abstained = certificate.abstained;
  summary.abstention_reason = certificate.abstention_reason;
  summary.proposal_only = 1;
  summary.entity_count = certificate.world.entity_count;
  summary.relation_count = certificate.world.relation_count;
  summary.observed_entity_count = certificate.observed_entity_count;
  summary.occluded_entity_count = certificate.occluded_entity_count;
  summary.hypothesized_entity_count = certificate.hypothesized_entity_count;
  summary.retired_entity_count = certificate.retired_entity_count;
  summary.receipt_count = certificate.receipt_count;
  summary.update_id = certificate.update_id;
  summary.world_state_id = certificate.world.world_state_id;
  summary.observation_tick = certificate.world.observation_tick;
  summary.output_world_identity = certificate.output_world_identity;
}
}

extern "C" uint32_t wm_update_persistent_world_memory(
    const wm_persistent_world_memory_request* request,
    wm_persistent_world_memory_certificate* output,
    wm_persistent_world_memory_summary* output_summary) {
  if (!request || !output || !output_summary || !request->prior_world ||
      !request->ingress ||
      (request->entity_evidence_count && !request->entity_evidence) ||
      (request->relation_evidence_count && !request->relation_evidence))
    return invalid;
  if (request->struct_size != sizeof(*request) || request->abi_version != 227 ||
      request->proposal_only != 1 || !request->revision || request->reserved0 ||
      request->reserved1 || !request->evidence_hash || !request->update_id ||
      !request->provenance_hash || !request->sealing_identity ||
      !request->expected_prior_world_identity || !request->expected_ingress_identity ||
      !request->model_id || !request->embodiment_id || !request->action_space_id ||
      !request->canonical_frame_id || !request->clock_domain_id ||
      request->entity_evidence_count > WM_UNIFIED_WORLD_MAX_ENTITIES ||
      request->relation_evidence_count > WM_UNIFIED_WORLD_MAX_RELATIONS ||
      request->occlusion_horizon_ticks > request->retirement_horizon_ticks ||
      request->expected_prior_world_identity !=
          content_id(request->prior_world, sizeof(*request->prior_world)) ||
      request->expected_ingress_identity !=
          content_id(request->ingress, sizeof(*request->ingress)))
    return invalid;
  const size_t entity_bytes = request->entity_evidence_count *
      sizeof(*request->entity_evidence);
  const size_t relation_bytes = request->relation_evidence_count *
      sizeof(*request->relation_evidence);
  if (overlaps(output, sizeof(*output), output_summary, sizeof(*output_summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(output_summary, sizeof(*output_summary), request, sizeof(*request)) ||
      overlaps(output, sizeof(*output), request->prior_world,
               sizeof(*request->prior_world)) ||
      overlaps(output_summary, sizeof(*output_summary), request->prior_world,
               sizeof(*request->prior_world)) ||
      overlaps(output, sizeof(*output), request->ingress,
               sizeof(*request->ingress)) ||
      overlaps(output_summary, sizeof(*output_summary), request->ingress,
               sizeof(*request->ingress)) ||
      overlaps(output, sizeof(*output), request->entity_evidence, entity_bytes) ||
      overlaps(output_summary, sizeof(*output_summary), request->entity_evidence,
               entity_bytes) ||
      overlaps(output, sizeof(*output), request->relation_evidence, relation_bytes) ||
      overlaps(output_summary, sizeof(*output_summary), request->relation_evidence,
               relation_bytes))
    return alias;
  if (!prior_world_valid(*request->prior_world) ||
      request->prior_world->model_id != request->model_id ||
      request->prior_world->embodiment_id != request->embodiment_id ||
      request->prior_world->action_space_id != request->action_space_id ||
      request->prior_world->canonical_frame_id != request->canonical_frame_id ||
      request->prior_world->clock_domain_id != request->clock_domain_id ||
      request->current_tick <= request->prior_world->observation_tick ||
      !ingress_valid(*request->ingress, *request))
    return invalid;
  for (uint32_t i = 0; i < request->entity_evidence_count; ++i) {
    if (!entity_evidence_valid(request->entity_evidence[i], *request))
      return invalid;
    for (uint32_t j = 0; j < i; ++j)
      if (request->entity_evidence[j].entity_id ==
              request->entity_evidence[i].entity_id ||
          (request->entity_evidence[i].external_track_id &&
           request->entity_evidence[j].source_id ==
               request->entity_evidence[i].source_id &&
           request->entity_evidence[j].external_track_id ==
               request->entity_evidence[i].external_track_id))
        return invalid;
  }
  for (uint32_t i = 0; i < request->relation_evidence_count; ++i) {
    if (!relation_evidence_valid(request->relation_evidence[i], *request))
      return invalid;
    for (uint32_t j = 0; j < i; ++j)
      if (request->relation_evidence[j].relation_id ==
              request->relation_evidence[i].relation_id ||
          (request->relation_evidence[i].external_track_id &&
           request->relation_evidence[j].source_id ==
               request->relation_evidence[i].source_id &&
           request->relation_evidence[j].external_track_id ==
               request->relation_evidence[i].external_track_id))
        return invalid;
  }

  auto staged = std::unique_ptr<wm_persistent_world_memory_certificate>(
      new (std::nothrow) wm_persistent_world_memory_certificate{});
  if (!staged) return invalid;
  auto& certificate = *staged;
  certificate.struct_size = sizeof(certificate);
  certificate.abi_version = 227;
  certificate.accepted = certificate.complete = 1;
  certificate.status = WM_PERSISTENT_WORLD_MEMORY_COMPLETE;
  certificate.revision = request->revision;
  certificate.canonical_order = certificate.prior_lineage_valid = 1;
  certificate.ingress_lineage_valid = certificate.endpoint_integrity = 1;
  certificate.permutation_invariant = certificate.atomic_update = 1;
  certificate.explicit_association_only = 1;
  certificate.evidence_hash = request->evidence_hash;
  certificate.update_id = request->update_id;
  certificate.provenance_hash = request->provenance_hash;
  certificate.prior_world_identity = request->expected_prior_world_identity;
  certificate.ingress_identity = request->expected_ingress_identity;
  certificate.world = *request->prior_world;
  auto& world = certificate.world;
  world.entity_count = 0;
  world.relation_count = 0;
  std::memset(world.entities, 0, sizeof(world.entities));
  std::memset(world.relations, 0, sizeof(world.relations));

  for (uint32_t i = 0; i < request->prior_world->entity_count; ++i) {
    const auto& prior = request->prior_world->entities[i];
    const auto* evidence = find_entity_evidence(*request, prior.entity_id);
    const uint64_t age = request->current_tick - prior.last_observed_tick;
    const bool environment_track =
        prior.entity_kind != WM_UNIFIED_ENTITY_ROBOT;
    if (evidence && evidence->evidence_status == WM_MEMORY_EVIDENCE_DELETE) {
      ++certificate.retired_entity_count;
      if (!add_receipt(certificate, WM_MEMORY_RECORD_ENTITY,
                       WM_MEMORY_RECEIPT_RETIRED, i, prior.entity_id,
                       prior.entity_id, evidence->source_id,
                       evidence->observation_tick, age, evidence->evidence_hash,
                       evidence->provenance_hash, prior.lifecycle, 0, 0))
        return invalid;
      continue;
    }
    if (environment_track &&
        (!evidence || evidence->evidence_status == WM_MEMORY_EVIDENCE_UNSEEN) &&
        age > request->retirement_horizon_ticks) {
      ++certificate.retired_entity_count;
      if (!add_receipt(certificate, WM_MEMORY_RECORD_ENTITY,
                       WM_MEMORY_RECEIPT_RETIRED, i, prior.entity_id,
                       prior.entity_id, evidence ? evidence->source_id : 0,
                       request->current_tick, age,
                       evidence ? evidence->evidence_hash : request->evidence_hash,
                       evidence ? evidence->provenance_hash : request->provenance_hash,
                       prior.lifecycle, 0, 0))
        return invalid;
      continue;
    }
    if (world.entity_count >= WM_UNIFIED_WORLD_MAX_ENTITIES) return invalid;
    auto next = prior;
    uint32_t receipt_status = WM_MEMORY_RECEIPT_PERSISTED;
    uint64_t source = 0, tick = prior.last_observed_tick;
    uint64_t evidence_hash = request->evidence_hash;
    uint64_t provenance = request->provenance_hash;
    if (evidence && evidence->evidence_status == WM_MEMORY_EVIDENCE_OBSERVED) {
      next = evidence->entity;
      next.lifecycle = WM_UNIFIED_ENTITY_ACTIVE;
      next.observed = next.persisted = 1;
      next.last_observed_tick = request->current_tick;
      receipt_status = WM_MEMORY_RECEIPT_OBSERVED;
      source = evidence->source_id;
      tick = evidence->observation_tick;
      evidence_hash = evidence->evidence_hash;
      provenance = evidence->provenance_hash;
      ++certificate.observed_entity_count;
    } else if (!environment_track) {
      next.lifecycle = WM_UNIFIED_ENTITY_ACTIVE;
      next.observed = 0;
      next.persisted = 1;
      receipt_status = WM_MEMORY_RECEIPT_PERSISTED;
    } else if (age <= request->occlusion_horizon_ticks) {
      next.lifecycle = WM_UNIFIED_ENTITY_OCCLUDED;
      next.observed = 0;
      next.persisted = 1;
      receipt_status = WM_MEMORY_RECEIPT_OCCLUDED;
      ++certificate.occluded_entity_count;
    } else {
      next.lifecycle = WM_UNIFIED_ENTITY_HYPOTHESIZED;
      next.observed = 0;
      next.persisted = 1;
      receipt_status = WM_MEMORY_RECEIPT_HYPOTHESIZED;
      ++certificate.hypothesized_entity_count;
    }
    next.entity_index = world.entity_count;
    world.entities[world.entity_count++] = next;
    ++certificate.persisted_entity_count;
    if (!add_receipt(certificate, WM_MEMORY_RECORD_ENTITY, receipt_status, i,
                     next.entity_id, prior.entity_id, source, tick, age,
                     evidence_hash, provenance, next.lifecycle, next.observed,
                     next.persisted))
      return invalid;
  }

  for (uint32_t i = 0; i < request->entity_evidence_count; ++i) {
    const auto& evidence = request->entity_evidence[i];
    if (evidence.evidence_status != WM_MEMORY_EVIDENCE_NEW) continue;
    if (world.entity_count >= WM_UNIFIED_WORLD_MAX_ENTITIES) return invalid;
    auto entity = evidence.entity;
    entity.lifecycle = WM_UNIFIED_ENTITY_ACTIVE;
    entity.observed = 1;
    entity.persisted = 0;
    entity.last_observed_tick = request->current_tick;
    entity.entity_index = world.entity_count;
    world.entities[world.entity_count++] = entity;
    ++certificate.created_entity_count;
    ++certificate.observed_entity_count;
    if (!add_receipt(certificate, WM_MEMORY_RECORD_ENTITY,
                     WM_MEMORY_RECEIPT_CREATED, UINT32_MAX, entity.entity_id, 0,
                     evidence.source_id, evidence.observation_tick, 0,
                     evidence.evidence_hash, evidence.provenance_hash,
                     entity.lifecycle, 1, 0))
      return invalid;
  }
  std::sort(world.entities, world.entities + world.entity_count,
            [](const wm_unified_world_entity& left,
               const wm_unified_world_entity& right) {
              return left.entity_id < right.entity_id;
            });
  for (uint32_t i = 0; i < world.entity_count; ++i)
    world.entities[i].entity_index = i;

  for (uint32_t i = 0; i < request->prior_world->relation_count; ++i) {
    const auto& prior = request->prior_world->relations[i];
    const auto* evidence = find_relation_evidence(*request, prior.relation_id);
    const uint64_t age = request->current_tick - prior.last_observed_tick;
    const bool endpoint_missing = entity_index(world, prior.subject_entity_id) < 0 ||
        entity_index(world, prior.object_entity_id) < 0;
    const bool retire = endpoint_missing ||
        (evidence && evidence->evidence_status == WM_MEMORY_EVIDENCE_DELETE) ||
        ((!evidence || evidence->evidence_status == WM_MEMORY_EVIDENCE_UNSEEN) &&
         age > request->retirement_horizon_ticks);
    if (retire) {
      ++certificate.retired_relation_count;
      if (!add_receipt(certificate, WM_MEMORY_RECORD_RELATION,
                       endpoint_missing ? WM_MEMORY_RECEIPT_REMOVED
                                        : WM_MEMORY_RECEIPT_RETIRED,
                       i, prior.relation_id, prior.relation_id,
                       evidence ? evidence->source_id : 0, request->current_tick,
                       age, evidence ? evidence->evidence_hash
                                     : request->evidence_hash,
                       evidence ? evidence->provenance_hash
                                : request->provenance_hash,
                       prior.relation_state, 0, 0))
        return invalid;
      continue;
    }
    if (world.relation_count >= WM_UNIFIED_WORLD_MAX_RELATIONS) return invalid;
    auto next = prior;
    uint32_t receipt_status = WM_MEMORY_RECEIPT_PERSISTED;
    uint64_t source = 0, tick = prior.last_observed_tick;
    uint64_t evidence_hash = request->evidence_hash;
    uint64_t provenance = request->provenance_hash;
    if (evidence && evidence->evidence_status == WM_MEMORY_EVIDENCE_OBSERVED) {
      next = evidence->relation;
      next.relation_state = WM_UNIFIED_RELATION_ACTIVE;
      next.observed = next.persisted = 1;
      next.last_observed_tick = request->current_tick;
      receipt_status = WM_MEMORY_RECEIPT_OBSERVED;
      source = evidence->source_id;
      tick = evidence->observation_tick;
      evidence_hash = evidence->evidence_hash;
      provenance = evidence->provenance_hash;
      ++certificate.observed_relation_count;
    } else if (age <= request->occlusion_horizon_ticks) {
      next.relation_state = WM_UNIFIED_RELATION_INACTIVE;
      next.observed = 0;
      next.persisted = 1;
      receipt_status = WM_MEMORY_RECEIPT_OCCLUDED;
      ++certificate.persisted_relation_count;
    } else {
      next.relation_state = WM_UNIFIED_RELATION_HYPOTHESIZED;
      next.observed = 0;
      next.persisted = 1;
      receipt_status = WM_MEMORY_RECEIPT_HYPOTHESIZED;
      ++certificate.hypothesized_relation_count;
    }
    next.relation_index = world.relation_count;
    world.relations[world.relation_count++] = next;
    if (!add_receipt(certificate, WM_MEMORY_RECORD_RELATION, receipt_status, i,
                     next.relation_id, prior.relation_id, source, tick, age,
                     evidence_hash, provenance, next.relation_state,
                     next.observed, next.persisted))
      return invalid;
  }

  for (uint32_t i = 0; i < request->relation_evidence_count; ++i) {
    const auto& evidence = request->relation_evidence[i];
    if (evidence.evidence_status != WM_MEMORY_EVIDENCE_NEW) continue;
    if (entity_index(world, evidence.relation.subject_entity_id) < 0 ||
        entity_index(world, evidence.relation.object_entity_id) < 0)
      return invalid;
    if (world.relation_count >= WM_UNIFIED_WORLD_MAX_RELATIONS) return invalid;
    auto relation = evidence.relation;
    relation.relation_state = WM_UNIFIED_RELATION_ACTIVE;
    relation.observed = 1;
    relation.persisted = 0;
    relation.last_observed_tick = request->current_tick;
    relation.relation_index = world.relation_count;
    world.relations[world.relation_count++] = relation;
    ++certificate.created_relation_count;
    ++certificate.observed_relation_count;
    if (!add_receipt(certificate, WM_MEMORY_RECORD_RELATION,
                     WM_MEMORY_RECEIPT_CREATED, UINT32_MAX,
                     relation.relation_id, 0, evidence.source_id,
                     evidence.observation_tick, 0, evidence.evidence_hash,
                     evidence.provenance_hash, relation.relation_state, 1, 0))
      return invalid;
  }
  std::sort(world.relations, world.relations + world.relation_count,
            [](const wm_unified_world_relation& left,
               const wm_unified_world_relation& right) {
              return left.relation_id < right.relation_id;
            });
  for (uint32_t i = 0; i < world.relation_count; ++i) {
    world.relations[i].relation_index = i;
    if (entity_index(world, world.relations[i].subject_entity_id) < 0 ||
        entity_index(world, world.relations[i].object_entity_id) < 0)
      return invalid;
  }

  world.revision += 1;
  world.evidence_hash = request->evidence_hash;
  world.provenance_hash = request->provenance_hash;
  world.sealing_identity = request->sealing_identity;
  world.observation_tick = request->current_tick;
  world.physical_snapshot = request->ingress->snapshot;
  world.physical_snapshot_identity = content_id(
      &world.physical_snapshot, sizeof(world.physical_snapshot));
  apply_snapshot(world);
  world.world_state_id = 0;
  world.world_state_id = content_id(&world, sizeof(world));
  certificate.output_world_identity = content_id(&world, sizeof(world));
  finalize_receipts(certificate);
  certificate.input_content_identity = content_id(
      certificate.receipts,
      certificate.receipt_count * sizeof(certificate.receipts[0]));
  wm_persistent_world_memory_summary summary{};
  summarize(certificate, summary);
  std::memcpy(output, &certificate, sizeof(certificate));
  std::memcpy(output_summary, &summary, sizeof(summary));
  return 0;
}
