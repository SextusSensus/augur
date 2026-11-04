#include "worldmodel_kinematic_grasp_carry_place_provider.h"

#include <cmath>
#include <cstdint>
#include <cstring>
#include <memory>
#include <new>

namespace {
constexpr uint32_t invalid = 1, alias = 7;
uint64_t cid(const void* v, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char*>(v), n);
}
bool overlaps(const void* a, size_t an, const void* b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool exact(const wm_unified_interval& v) {
  return std::isfinite(v.nominal) && v.lower == v.nominal && v.nominal == v.upper;
}
wm_unified_interval point(double v) { return {v, v, v}; }
bool memory_valid(const wm_persistent_world_memory_certificate& m) {
  return m.struct_size == sizeof(m) && m.abi_version == 227 && m.accepted == 1 &&
         m.complete == 1 && m.abstained == 0 &&
         m.status == WM_PERSISTENT_WORLD_MEMORY_COMPLETE &&
         m.prior_lineage_valid == 1 && m.ingress_lineage_valid == 1 &&
         m.endpoint_integrity == 1 && m.permutation_invariant == 1 &&
         m.atomic_update == 1 && m.explicit_association_only == 1 &&
         m.perception_performed == 0 && m.association_inferred == 0 &&
         m.environment_complete == 0 && m.causality_proven == 0 &&
         m.planning_performed == 0 && m.policy_authorized == 0 &&
         m.controller_authorized == 0 && m.collision_free == 0 &&
         m.safety_authorized == 0 && m.hardware_approved == 0 &&
         m.deployment_authorized == 0 && m.runtime_active == 0 &&
         m.execution_authorized == 0 && m.output_world_identity ==
             cid(&m.world, sizeof(m.world));
}
int entity_index(const wm_unified_physical_world_state& w, uint64_t id) {
  int result = -1;
  for (uint32_t i = 0; i < w.entity_count; ++i)
    if (w.entities[i].entity_id == id) {
      if (result >= 0) return -2;
      result = static_cast<int>(i);
    }
  return result;
}
int relation_index(const wm_unified_physical_world_state& w, uint64_t id) {
  int result = -1;
  for (uint32_t i = 0; i < w.relation_count; ++i)
    if (w.relations[i].relation_id == id) {
      if (result >= 0) return -2;
      result = static_cast<int>(i);
    }
  return result;
}
bool relation_is(const wm_unified_world_relation& r, uint32_t kind,
                 uint32_t state, uint64_t subject, uint64_t object) {
  return r.struct_size == sizeof(r) && r.abi_version == 226 &&
         r.relation_kind == kind && r.relation_state == state &&
         r.subject_entity_id == subject && r.object_entity_id == object &&
         exact(r.probability) && exact(r.signed_gap_m) &&
         exact(r.normal_force_n);
}
double distance(const wm_unified_world_entity& a,
                const wm_unified_world_entity& b) {
  double sum = 0;
  for (uint32_t i = 0; i < 3; ++i) {
    if (!exact(a.position_m[i]) || !exact(b.position_m[i])) return INFINITY;
    const double d = a.position_m[i].nominal - b.position_m[i].nominal;
    sum += d * d;
  }
  return std::sqrt(sum);
}
void effect(wm_unified_world_transition_alternative& a, uint32_t kind,
            uint64_t result, uint64_t subject, uint64_t object,
            uint64_t relation, uint64_t action, uint64_t provenance,
            wm_unified_interval before, wm_unified_interval after,
            uint32_t component = 0, uint32_t unit = WM_STATE_UNIT_DIMENSIONLESS) {
  auto& e = a.effects[a.effect_count];
  e.struct_size = sizeof(e); e.abi_version = 226;
  e.effect_index = a.effect_count; e.effect_kind = kind;
  e.component_index = component; e.unit = unit; e.resolved = 1;
  e.subject_entity_id = subject; e.object_entity_id = object;
  e.relation_id = relation; e.action_id = action; e.provenance_hash = provenance;
  e.before_value = before; e.after_value = after;
  e.delta = {after.lower - before.upper, after.nominal - before.nominal,
             after.upper - before.lower};
  struct Key { uint64_t result, subject, object, relation, action; uint32_t index; }
      key{result, subject, object, relation, action, a.effect_count};
  e.effect_id = cid(&key, sizeof(key));
  ++a.effect_count;
}
void update_snapshot(wm_physical_state_snapshot& s, uint64_t entity,
                     uint32_t quantity, uint32_t component,
                     const wm_unified_interval& value) {
  for (uint32_t i = 0; i < s.channel_count; ++i) {
    auto& c = s.channels[i];
    if (c.entity_id == entity && c.quantity_kind == quantity &&
        c.component_index == component) {
      c.lower_bound = value.lower; c.nominal_value = value.nominal;
      c.upper_bound = value.upper;
    }
  }
}
void summarize(const wm_kinematic_grasp_carry_place_provider_certificate& c,
               wm_kinematic_grasp_carry_place_provider_summary& s) {
  std::memset(&s, 0, sizeof(s)); s.struct_size = sizeof(s); s.abi_version = 235;
  s.status = c.status; s.accepted = c.accepted; s.complete = c.complete;
  s.abstained = c.abstained; s.operation = c.operation;
  s.action_dimension = c.action_dimension; s.support_removed = c.support_removed;
  s.attachment_created = c.attachment_created;
  s.attachment_preserved = c.attachment_preserved;
  s.attachment_removed = c.attachment_removed;
  s.target_support_created = c.target_support_created;
  s.execution_authorized = c.execution_authorized; s.result_id = c.result_id;
  s.provider_id = c.provider_id; s.robot_entity_id = c.robot_entity_id;
  s.object_entity_id = c.object_entity_id;
  s.attachment_relation_id = c.attachment_relation_id;
  s.provider_result_identity = c.provider_result_identity;
}
} // namespace

extern "C" uint32_t wm_build_kinematic_grasp_carry_place_provider(
    const wm_kinematic_grasp_carry_place_provider_request* r,
    wm_kinematic_grasp_carry_place_provider_certificate* output,
    wm_kinematic_grasp_carry_place_provider_summary* output_summary) {
  if (!r || !output || !output_summary || !r->memory || !r->action ||
      !r->timing || !r->specification) return invalid;
  if (r->struct_size != sizeof(*r) || r->abi_version != 235 ||
      r->proposal_only != 1 || !r->revision || r->reserved0 || r->reserved1 ||
      r->reserved2 || r->reserved3 || !r->evidence_hash || !r->result_id ||
      !r->provenance_hash || !r->sealing_identity || !r->provider_id ||
      r->expected_memory_identity != cid(r->memory, sizeof(*r->memory)) ||
      r->expected_action_identity != cid(r->action, sizeof(*r->action)) ||
      r->expected_timing_identity != cid(r->timing, sizeof(*r->timing)) ||
      r->expected_specification_identity !=
          cid(r->specification, sizeof(*r->specification))) return invalid;
  if (overlaps(output, sizeof(*output), output_summary, sizeof(*output_summary)) ||
      overlaps(output, sizeof(*output), r, sizeof(*r)) ||
      overlaps(output_summary, sizeof(*output_summary), r, sizeof(*r)) ||
      overlaps(output, sizeof(*output), r->memory, sizeof(*r->memory)) ||
      overlaps(output_summary, sizeof(*output_summary), r->memory,
               sizeof(*r->memory)) ||
      overlaps(output, sizeof(*output), r->action, sizeof(*r->action)) ||
      overlaps(output_summary, sizeof(*output_summary), r->action,
               sizeof(*r->action)) ||
      overlaps(output, sizeof(*output), r->timing, sizeof(*r->timing)) ||
      overlaps(output_summary, sizeof(*output_summary), r->timing,
               sizeof(*r->timing)) ||
      overlaps(output, sizeof(*output), r->specification,
               sizeof(*r->specification)) ||
      overlaps(output_summary, sizeof(*output_summary), r->specification,
               sizeof(*r->specification))) return alias;
  if (!memory_valid(*r->memory)) return invalid;
  const auto& w = r->memory->world; const auto& a = *r->action;
  const auto& t = *r->timing; const auto& s = *r->specification;
  if (s.struct_size != sizeof(s) || s.abi_version != 235 ||
      s.proposal_only != 1 || !s.revision || s.reserved0 ||
      s.operation < WM_GRASP_OPERATION_CLOSE ||
      s.operation > WM_GRASP_OPERATION_OPEN_PLACE || !s.evidence_hash ||
      !s.specification_id || !s.provenance_hash || !s.robot_entity_id ||
      !s.object_entity_id || !s.source_surface_entity_id ||
      !s.target_surface_entity_id || !s.source_support_relation_id ||
      !s.attachment_relation_id || !s.target_support_relation_id ||
      !(s.source_support_relation_id < s.attachment_relation_id &&
        s.attachment_relation_id < s.target_support_relation_id) ||
      !s.gripper_axis_id || !std::isfinite(s.grasp_distance_m) ||
      s.grasp_distance_m < 0 || !std::isfinite(s.placement_tolerance_m) ||
      s.placement_tolerance_m < 0) return invalid;
  for (double p : s.placement_position_m) if (!std::isfinite(p)) return invalid;
  const int ri = entity_index(w, s.robot_entity_id);
  const int oi = entity_index(w, s.object_entity_id);
  const int si = entity_index(w, s.source_surface_entity_id);
  const int ti = entity_index(w, s.target_surface_entity_id);
  if (ri < 0 || oi < 0 || si < 0 || ti < 0 ||
      w.entities[ri].entity_kind != WM_UNIFIED_ENTITY_ROBOT ||
      w.entities[oi].entity_kind != WM_UNIFIED_ENTITY_RIGID_OBJECT ||
      w.entities[si].entity_kind != WM_UNIFIED_ENTITY_SURFACE ||
      w.entities[ti].entity_kind != WM_UNIFIED_ENTITY_SURFACE) return invalid;
  const int source_rel = relation_index(w, s.source_support_relation_id);
  const int attach_rel = relation_index(w, s.attachment_relation_id);
  const int target_rel = relation_index(w, s.target_support_relation_id);
  if (a.struct_size != sizeof(a) || a.abi_version != 128 || a.proposal_only != 1 ||
      !a.action_revision || a.source_kind != WM_TRANSITION_ACTION_COMMANDED ||
      a.embodiment_id != w.embodiment_id || a.action_space_id != w.action_space_id ||
      a.clock_domain_id != w.clock_domain_id ||
      a.interval_start_tick != w.observation_tick ||
      t.struct_size != sizeof(t) || t.abi_version != 128 || t.proposal_only != 1 ||
      !t.timing_revision || t.clock_domain_id != w.clock_domain_id ||
      t.before_tick != w.observation_tick || t.after_tick != a.interval_end_tick ||
      t.after_tick <= t.before_tick || !t.elapsed_seconds_numerator ||
      !t.elapsed_seconds_denominator) return invalid;
  const double duration = static_cast<double>(t.elapsed_seconds_numerator) /
                          static_cast<double>(t.elapsed_seconds_denominator);
  if (!std::isfinite(duration) || !(duration > 0)) return invalid;
  if (s.operation == WM_GRASP_OPERATION_CARRY) {
    if (!s.action_dimension || s.action_dimension > 3 ||
        a.channel_count != s.action_dimension || attach_rel < 0 ||
        !relation_is(w.relations[attach_rel], WM_UNIFIED_RELATION_ATTACHMENT,
                     WM_UNIFIED_RELATION_ACTIVE, s.object_entity_id,
                     s.robot_entity_id)) return invalid;
    uint32_t mask = 0;
    for (uint32_t i = 0; i < a.channel_count; ++i) {
      const uint32_t component = s.component_indices[i];
      if (component > 2 || (mask & (1u << component)) || !a.axis_ids[i] ||
          a.axis_units[i] != WM_STATE_UNIT_METER_PER_SECOND ||
          !std::isfinite(a.values[i]) || a.lower_bounds[i] != a.values[i] ||
          a.values[i] != a.upper_bounds[i]) return invalid;
      mask |= 1u << component;
    }
  } else {
    if (s.action_dimension != 1 || a.channel_count != 1 ||
        a.axis_ids[0] != s.gripper_axis_id ||
        a.axis_units[0] != WM_STATE_UNIT_DIMENSIONLESS ||
        a.lower_bounds[0] != a.values[0] || a.values[0] != a.upper_bounds[0] ||
        a.values[0] != (s.operation == WM_GRASP_OPERATION_CLOSE ? 1.0 : -1.0))
      return invalid;
  }
  if (s.operation != WM_GRASP_OPERATION_CARRY)
    for (uint32_t i = 0; i < 3; ++i)
      if (!exact(w.entities[ri].linear_velocity_m_s[i]) ||
          !exact(w.entities[oi].linear_velocity_m_s[i]) ||
          w.entities[ri].linear_velocity_m_s[i].nominal != 0 ||
          w.entities[oi].linear_velocity_m_s[i].nominal != 0)
        return invalid;
  if (s.operation == WM_GRASP_OPERATION_CLOSE &&
      (source_rel < 0 || attach_rel >= 0 ||
       !relation_is(w.relations[source_rel], WM_UNIFIED_RELATION_SUPPORT,
                    WM_UNIFIED_RELATION_ACTIVE, s.object_entity_id,
                    s.source_surface_entity_id) ||
       distance(w.entities[ri], w.entities[oi]) > s.grasp_distance_m ||
       w.relation_count >= WM_UNIFIED_WORLD_MAX_RELATIONS)) return invalid;
  if (s.operation == WM_GRASP_OPERATION_OPEN_PLACE) {
    if (attach_rel < 0 || target_rel >= 0 ||
        !relation_is(w.relations[attach_rel], WM_UNIFIED_RELATION_ATTACHMENT,
                     WM_UNIFIED_RELATION_ACTIVE, s.object_entity_id,
                     s.robot_entity_id) || w.relation_count >= WM_UNIFIED_WORLD_MAX_RELATIONS)
      return invalid;
    for (uint32_t i = 0; i < 3; ++i)
      if (!exact(w.entities[oi].position_m[i]) ||
          std::abs(w.entities[oi].position_m[i].nominal -
                   s.placement_position_m[i]) > s.placement_tolerance_m)
        return invalid;
  }
  auto staged = std::unique_ptr<wm_kinematic_grasp_carry_place_provider_certificate>(
      new (std::nothrow) wm_kinematic_grasp_carry_place_provider_certificate{});
  if (!staged) return invalid;
  auto& c = *staged; c.struct_size = sizeof(c); c.abi_version = 235;
  c.accepted = c.complete = 1; c.status = WM_GRASP_PROVIDER_COMPLETE;
  c.revision = r->revision; c.operation = s.operation;
  c.action_dimension = a.channel_count; c.robot_found = c.object_found = 1;
  c.source_surface_found = c.target_surface_found = c.preconditions_valid = 1;
  c.exact_reference_domain = c.memory_lineage_valid = c.action_lineage_valid = 1;
  c.timing_lineage_valid = c.specification_lineage_valid = 1;
  c.memory_input_immutable = c.prediction_hypotheses_only = 1;
  c.evidence_hash = r->evidence_hash; c.result_id = r->result_id;
  c.provenance_hash = r->provenance_hash; c.provider_id = r->provider_id;
  c.memory_identity = r->expected_memory_identity;
  c.memory_world_identity = r->memory->output_world_identity;
  c.action_identity = r->expected_action_identity; c.action_id = a.action_id;
  c.timing_identity = r->expected_timing_identity; c.timing_id = t.timing_id;
  c.specification_identity = r->expected_specification_identity;
  c.robot_entity_id = s.robot_entity_id; c.object_entity_id = s.object_entity_id;
  c.attachment_relation_id = s.attachment_relation_id;
  auto& p = c.provider_result; p.struct_size = sizeof(p); p.abi_version = 226;
  p.proposal_only = 1; p.revision = r->revision;
  p.provider_kind = WM_UNIFIED_PROVIDER_ANALYTIC; p.alternative_count = 1;
  p.canonical_order = 1; p.evidence_hash = r->evidence_hash;
  p.result_id = r->result_id; p.provenance_hash = r->provenance_hash;
  p.provider_id = r->provider_id; p.input_world_identity = r->memory->output_world_identity;
  p.action_identity = r->expected_action_identity; p.timing_identity = r->expected_timing_identity;
  auto& alt = p.alternatives[0]; alt.struct_size = sizeof(alt); alt.abi_version = 226;
  alt.provider_kind = WM_UNIFIED_PROVIDER_ANALYTIC; alt.complete_next_world = 1;
  alt.causal_attribution_proven = 1; alt.alternative_id = r->result_id;
  alt.provider_id = r->provider_id; alt.provider_result_id = r->result_id;
  alt.provenance_hash = r->provenance_hash; alt.probability = {1,1,1};
  alt.epistemic_uncertainty = {0,0,0}; alt.aleatoric_uncertainty = {0,0,0};
  alt.next_world = w; auto& n = alt.next_world; n.revision += 1;
  n.evidence_hash = r->evidence_hash; n.provenance_hash = r->provenance_hash;
  n.sealing_identity = r->sealing_identity; n.observation_tick = t.after_tick;
  struct WKey { uint64_t memory, action, timing, spec, result; } wk{
      r->expected_memory_identity, r->expected_action_identity,
      r->expected_timing_identity, r->expected_specification_identity, r->result_id};
  n.world_state_id = cid(&wk, sizeof(wk));
  n.physical_snapshot.snapshot_revision += 1;
  n.physical_snapshot.snapshot_evidence_hash = r->evidence_hash;
  n.physical_snapshot.snapshot_provenance_hash = r->provenance_hash;
  n.physical_snapshot.observation_tick = t.after_tick;
  for (uint32_t i = 0; i < n.entity_count; ++i) { n.entities[i].entity_index = i; n.entities[i].persisted = 1; }
  for (uint32_t i = 0; i < n.relation_count; ++i) { n.relations[i].relation_index = i; n.relations[i].persisted = 1; }
  if (s.operation == WM_GRASP_OPERATION_CLOSE) {
    auto& support = n.relations[source_rel]; support.relation_state = WM_UNIFIED_RELATION_INACTIVE;
    support.probability = {0,0,0}; c.support_removed = 1;
    effect(alt, WM_UNIFIED_EFFECT_RELATION_REMOVED, r->result_id,
           s.object_entity_id, s.source_surface_entity_id,
           s.source_support_relation_id, a.action_id, r->provenance_hash,
           {1,1,1}, {0,0,0});
    auto& attachment = n.relations[n.relation_count++];
    attachment.struct_size = sizeof(attachment); attachment.abi_version = 226;
    attachment.relation_index = n.relation_count - 1;
    attachment.relation_kind = WM_UNIFIED_RELATION_ATTACHMENT;
    attachment.relation_state = WM_UNIFIED_RELATION_ACTIVE; attachment.persisted = 1;
    attachment.relation_id = s.attachment_relation_id;
    attachment.subject_entity_id = s.object_entity_id;
    attachment.object_entity_id = s.robot_entity_id;
    attachment.relation_frame_id = w.canonical_frame_id;
    attachment.provenance_hash = r->provenance_hash;
    attachment.probability = {1,1,1}; attachment.signed_gap_m = {0,0,0};
    attachment.normal_force_n = {0,0,0}; c.attachment_created = 1;
    effect(alt, WM_UNIFIED_EFFECT_RELATION_CREATED, r->result_id,
           s.object_entity_id, s.robot_entity_id, s.attachment_relation_id,
           a.action_id, r->provenance_hash, {0,0,0}, {1,1,1});
  } else if (s.operation == WM_GRASP_OPERATION_CARRY) {
    c.attachment_preserved = c.relative_pose_preserved = 1;
    auto& robot = n.entities[ri]; auto& object = n.entities[oi];
    for (uint32_t i = 0; i < a.channel_count; ++i) {
      const uint32_t component = s.component_indices[i];
      const double delta = a.values[i] * duration;
      const auto rb = robot.position_m[component], ob = object.position_m[component];
      robot.position_m[component] = point(rb.nominal + delta);
      object.position_m[component] = point(ob.nominal + delta);
      robot.linear_velocity_m_s[component] =
          object.linear_velocity_m_s[component] = point(a.values[i]);
      update_snapshot(n.physical_snapshot, robot.entity_id,
                      WM_STATE_QUANTITY_OBJECT_POSITION, component,
                      robot.position_m[component]);
      update_snapshot(n.physical_snapshot, object.entity_id,
                      WM_STATE_QUANTITY_OBJECT_POSITION, component,
                      object.position_m[component]);
      effect(alt, WM_UNIFIED_EFFECT_MOVED, r->result_id, robot.entity_id, 0, 0,
             a.action_id, r->provenance_hash, rb, robot.position_m[component],
             component, WM_STATE_UNIT_METER);
      effect(alt, WM_UNIFIED_EFFECT_MOVED, r->result_id, object.entity_id, 0, 0,
             a.action_id, r->provenance_hash, ob, object.position_m[component],
             component, WM_STATE_UNIT_METER);
    }
  } else {
    auto& attachment = n.relations[attach_rel];
    attachment.relation_state = WM_UNIFIED_RELATION_INACTIVE;
    attachment.probability = {0,0,0}; c.attachment_removed = 1;
    effect(alt, WM_UNIFIED_EFFECT_RELATION_REMOVED, r->result_id,
           s.object_entity_id, s.robot_entity_id, s.attachment_relation_id,
           a.action_id, r->provenance_hash, {1,1,1}, {0,0,0});
    auto& support = n.relations[n.relation_count++];
    support.struct_size = sizeof(support); support.abi_version = 226;
    support.relation_index = n.relation_count - 1;
    support.relation_kind = WM_UNIFIED_RELATION_SUPPORT;
    support.relation_state = WM_UNIFIED_RELATION_ACTIVE; support.persisted = 1;
    support.relation_id = s.target_support_relation_id;
    support.subject_entity_id = s.object_entity_id;
    support.object_entity_id = s.target_surface_entity_id;
    support.relation_frame_id = w.canonical_frame_id;
    support.provenance_hash = r->provenance_hash; support.probability = {1,1,1};
    support.signed_gap_m = {0,0,0}; support.normal_force_n = {0,0,0};
    c.target_support_created = 1;
    effect(alt, WM_UNIFIED_EFFECT_RELATION_CREATED, r->result_id,
           s.object_entity_id, s.target_surface_entity_id,
           s.target_support_relation_id, a.action_id, r->provenance_hash,
           {0,0,0}, {1,1,1});
  }
  n.physical_snapshot_identity = cid(&n.physical_snapshot, sizeof(n.physical_snapshot));
  wm_unified_physical_world_transition_request vr{};
  vr.struct_size = sizeof(vr); vr.abi_version = 226; vr.proposal_only = 1;
  vr.revision = r->revision; vr.reference_model_kind = WM_UNIFIED_REFERENCE_EXTERNAL_RESULT;
  vr.requested_alternative_capacity = 1; vr.causal_intervention = 1;
  vr.evidence_hash = r->evidence_hash; vr.transition_id = r->result_id;
  vr.provenance_hash = r->provenance_hash;
  vr.expected_input_world_identity = r->memory->output_world_identity;
  vr.expected_action_identity = r->expected_action_identity;
  vr.expected_timing_identity = r->expected_timing_identity;
  vr.expected_provider_result_identity = cid(&p, sizeof(p));
  vr.intervention_actor_entity_id = s.robot_entity_id;
  vr.intervention_target_entity_id = s.object_entity_id;
  vr.provider_id = r->provider_id; vr.input_world = &w; vr.action = &a;
  vr.timing = &t; vr.provider_result = &p;
  auto vc = std::make_unique<wm_unified_physical_world_transition_certificate>();
  auto vs = std::make_unique<wm_unified_physical_world_transition_summary>();
  if (wm_predict_unified_physical_world_transition(&vr, vc.get(), vs.get())) return invalid;
  c.provider_result_valid = 1; c.provider_result_identity = cid(&p, sizeof(p));
  struct IKey { uint64_t memory, action, timing, spec, result; } ik{
      c.memory_identity, c.action_identity, c.timing_identity,
      c.specification_identity, c.result_id};
  c.input_content_identity = cid(&ik, sizeof(ik));
  wm_kinematic_grasp_carry_place_provider_summary summary{};
  summarize(c, summary); std::memcpy(output, &c, sizeof(c));
  std::memcpy(output_summary, &summary, sizeof(summary)); return 0;
}
