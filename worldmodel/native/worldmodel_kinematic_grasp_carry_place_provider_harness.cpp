#include "worldmodel_kinematic_grasp_carry_place_provider.h"

#include <cmath>
#include <cstdio>
#include <cstring>
#include <memory>

namespace {
uint64_t id(const void* v, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char*>(v), n);
}
wm_unified_interval exact(double v) { return {v,v,v}; }
void entity(wm_unified_world_entity& e, uint32_t index, uint32_t kind,
            uint64_t eid, double x) {
  std::memset(&e, 0, sizeof(e)); e.struct_size = sizeof(e); e.abi_version = 226;
  e.entity_index = index; e.entity_kind = kind; e.lifecycle = WM_UNIFIED_ENTITY_ACTIVE;
  e.geometry_kind = kind == WM_UNIFIED_ENTITY_SURFACE ? WM_UNIFIED_GEOMETRY_PLANE
                                                       : WM_UNIFIED_GEOMETRY_BOX;
  e.observed = 1; e.entity_id = eid; e.canonical_frame_id = 19;
  e.observation_source_id = 70; e.last_observed_tick = 10;
  e.provenance_hash = 100 + eid; e.position_m[0] = exact(x);
  e.position_m[1] = e.position_m[2] = exact(0);
  for (auto& v : e.orientation_xyzw) v = exact(0);
  e.orientation_xyzw[3] = exact(1);
  for (auto& v : e.linear_velocity_m_s) v = exact(0);
  for (auto& v : e.angular_velocity_rad_s) v = exact(0);
  for (auto& v : e.extent_m) v = exact(0.1);
  e.mass_kg = exact(1); e.friction_coefficient = exact(0.5);
  e.restitution_coefficient = exact(0);
}
void relation(wm_unified_world_relation& r, uint32_t index, uint32_t kind,
              uint32_t state, uint64_t rid, uint64_t subject, uint64_t object) {
  std::memset(&r, 0, sizeof(r)); r.struct_size = sizeof(r); r.abi_version = 226;
  r.relation_index = index; r.relation_kind = kind; r.relation_state = state;
  r.observed = 1; r.relation_id = rid; r.subject_entity_id = subject;
  r.object_entity_id = object; r.relation_frame_id = 19;
  r.observation_source_id = 70; r.last_observed_tick = 10;
  r.provenance_hash = 200 + rid; r.probability = exact(state == 1 ? 1 : 0);
  r.signed_gap_m = exact(0); r.normal_force_n = exact(0);
}
void memory(wm_persistent_world_memory_certificate& m) {
  std::memset(&m, 0, sizeof(m)); m.struct_size = sizeof(m); m.abi_version = 227;
  m.accepted = m.complete = 1; m.status = WM_PERSISTENT_WORLD_MEMORY_COMPLETE;
  m.revision = 1; m.prior_lineage_valid = m.ingress_lineage_valid = 1;
  m.endpoint_integrity = m.permutation_invariant = 1;
  m.atomic_update = m.explicit_association_only = 1;
  m.evidence_hash = 1; m.update_id = 2; m.provenance_hash = 3;
  m.prior_world_identity = 4; m.ingress_identity = 5;
  auto& w = m.world; w.struct_size = sizeof(w); w.abi_version = 226;
  w.proposal_only = 1; w.revision = 1; w.entity_count = 4; w.relation_count = 1;
  w.canonical_order = 1; w.evidence_hash = 11; w.world_state_id = 12;
  w.provenance_hash = 13; w.sealing_identity = 14; w.live_state_identity = 15;
  w.model_id = 16; w.embodiment_id = 17; w.action_space_id = 18;
  w.canonical_frame_id = 19; w.clock_domain_id = 20; w.observation_tick = 10;
  auto& p = w.physical_snapshot; p.struct_size = sizeof(p); p.abi_version = 127;
  p.proposal_only = 1; p.snapshot_revision = 1; p.snapshot_evidence_hash = 21;
  p.snapshot_id = 22; p.snapshot_provenance_hash = 23;
  p.live_state_identity = 15; p.embodiment_id = 17; p.action_space_id = 18;
  p.clock_domain_id = 20; p.observation_tick = 10;
  w.physical_snapshot_identity = id(&p, sizeof(p));
  entity(w.entities[0], 0, WM_UNIFIED_ENTITY_ROBOT, 100, 1);
  entity(w.entities[1], 1, WM_UNIFIED_ENTITY_RIGID_OBJECT, 200, 1);
  entity(w.entities[2], 2, WM_UNIFIED_ENTITY_SURFACE, 300, 1);
  entity(w.entities[3], 3, WM_UNIFIED_ENTITY_SURFACE, 400, 4);
  relation(w.relations[0], 0, WM_UNIFIED_RELATION_SUPPORT,
           WM_UNIFIED_RELATION_ACTIVE, 500, 200, 300);
  m.output_world_identity = id(&w, sizeof(w));
}
void observed(const wm_unified_physical_world_state& world,
              wm_persistent_world_memory_certificate& m) {
  std::memset(&m, 0, sizeof(m)); m.struct_size = sizeof(m); m.abi_version = 227;
  m.accepted = m.complete = 1; m.status = WM_PERSISTENT_WORLD_MEMORY_COMPLETE;
  m.revision = world.revision; m.prior_lineage_valid = m.ingress_lineage_valid = 1;
  m.endpoint_integrity = m.permutation_invariant = 1;
  m.atomic_update = m.explicit_association_only = 1;
  m.evidence_hash = 1000 + world.revision; m.update_id = 1100 + world.revision;
  m.provenance_hash = 1200 + world.revision; m.prior_world_identity = 1300;
  m.ingress_identity = 1400; m.world = world;
  for (uint32_t i = 0; i < m.world.entity_count; ++i) {
    m.world.entities[i].observed = 1; m.world.entities[i].persisted = 0;
  }
  for (uint32_t i = 0; i < m.world.relation_count; ++i) {
    m.world.relations[i].observed = 1; m.world.relations[i].persisted = 0;
  }
  m.output_world_identity = id(&m.world, sizeof(m.world));
}
void timing(const wm_persistent_world_memory_certificate& m,
            wm_exact_transition_timing& t) {
  std::memset(&t, 0, sizeof(t)); t.struct_size = sizeof(t); t.abi_version = 128;
  t.proposal_only = 1; t.timing_revision = 1; t.timing_evidence_hash = 31;
  t.timing_id = 32; t.timing_provenance_hash = 33;
  t.clock_domain_id = m.world.clock_domain_id;
  t.before_tick = m.world.observation_tick; t.after_tick = t.before_tick + 10;
  t.seconds_numerator = 1; t.ticks_denominator = 10;
  t.elapsed_seconds_numerator = t.elapsed_seconds_denominator = 1;
}
void action(const wm_persistent_world_memory_certificate& m, uint32_t op,
            wm_observed_transition_action& a) {
  std::memset(&a, 0, sizeof(a)); a.struct_size = sizeof(a); a.abi_version = 128;
  a.proposal_only = 1; a.action_revision = 1;
  a.source_kind = WM_TRANSITION_ACTION_COMMANDED; a.channel_count = 1;
  a.action_evidence_hash = 41; a.action_id = 42 + op;
  a.action_provenance_hash = 43; a.candidate_id = 44;
  a.embodiment_id = m.world.embodiment_id; a.action_space_id = m.world.action_space_id;
  a.clock_domain_id = m.world.clock_domain_id;
  a.interval_start_tick = m.world.observation_tick;
  a.interval_end_tick = a.interval_start_tick + 10;
  a.axis_ids[0] = op == WM_GRASP_OPERATION_CARRY ? 10 : 99;
  a.axis_units[0] = op == WM_GRASP_OPERATION_CARRY
                        ? WM_STATE_UNIT_METER_PER_SECOND : WM_STATE_UNIT_DIMENSIONLESS;
  a.values[0] = op == WM_GRASP_OPERATION_CLOSE ? 1 :
                op == WM_GRASP_OPERATION_OPEN_PLACE ? -1 : 3;
  a.lower_bounds[0] = a.upper_bounds[0] = a.values[0];
}
void spec(uint32_t op, wm_kinematic_grasp_place_specification& s) {
  std::memset(&s, 0, sizeof(s)); s.struct_size = sizeof(s); s.abi_version = 235;
  s.proposal_only = 1; s.revision = 1; s.operation = op; s.action_dimension = 1;
  s.component_indices[0] = 0; s.evidence_hash = 51; s.specification_id = 52 + op;
  s.provenance_hash = 53; s.robot_entity_id = 100; s.object_entity_id = 200;
  s.source_surface_entity_id = 300; s.target_surface_entity_id = 400;
  s.source_support_relation_id = 500; s.attachment_relation_id = 600;
  s.target_support_relation_id = 700; s.gripper_axis_id = 99;
  s.grasp_distance_m = 0.05; s.placement_tolerance_m = 0.05;
  s.placement_position_m[0] = 4;
}
void request(const wm_persistent_world_memory_certificate& m,
             const wm_observed_transition_action& a,
             const wm_exact_transition_timing& t,
             const wm_kinematic_grasp_place_specification& s,
             wm_kinematic_grasp_carry_place_provider_request& r) {
  std::memset(&r, 0, sizeof(r)); r.struct_size = sizeof(r); r.abi_version = 235;
  r.proposal_only = 1; r.revision = 1; r.evidence_hash = 61;
  r.result_id = 62 + s.operation; r.provenance_hash = 63;
  r.sealing_identity = 64; r.provider_id = 65;
  r.memory = &m; r.action = &a; r.timing = &t; r.specification = &s;
  r.expected_memory_identity = id(&m, sizeof(m));
  r.expected_action_identity = id(&a, sizeof(a));
  r.expected_timing_identity = id(&t, sizeof(t));
  r.expected_specification_identity = id(&s, sizeof(s));
}
bool build(const wm_persistent_world_memory_certificate& m, uint32_t op,
           wm_kinematic_grasp_carry_place_provider_certificate& c) {
  wm_observed_transition_action a{}; wm_exact_transition_timing t{};
  wm_kinematic_grasp_place_specification s{};
  action(m, op, a); timing(m, t); spec(op, s);
  wm_kinematic_grasp_carry_place_provider_request r{}; request(m, a, t, s, r);
  wm_kinematic_grasp_carry_place_provider_summary summary{};
  if (wm_build_kinematic_grasp_carry_place_provider(&r, &c, &summary)) return false;
  wm_memory_conditioned_transition_request mr{};
  mr.struct_size = sizeof(mr); mr.abi_version = 228; mr.proposal_only = 1;
  mr.revision = 1; mr.reference_model_kind = WM_UNIFIED_REFERENCE_EXTERNAL_RESULT;
  mr.requested_alternative_capacity = 1; mr.causal_intervention = 1;
  mr.evidence_hash = 71; mr.cycle_id = 72 + op; mr.provenance_hash = 73;
  mr.sealing_identity = 74; mr.intervention_actor_entity_id = 100;
  mr.intervention_target_entity_id = 200; mr.provider_id = c.provider_id;
  mr.memory_certificate = &m; mr.action = &a; mr.timing = &t;
  mr.provider_result = &c.provider_result;
  mr.expected_memory_certificate_identity = id(&m, sizeof(m));
  mr.expected_action_identity = id(&a, sizeof(a));
  mr.expected_timing_identity = id(&t, sizeof(t));
  mr.expected_provider_result_identity = c.provider_result_identity;
  auto mc = std::make_unique<wm_memory_conditioned_transition_certificate>();
  wm_memory_conditioned_transition_summary ms{};
  return wm_predict_from_persistent_world_memory(&mr, mc.get(), &ms) == 0 &&
         mc->complete && mc->prediction_committed_to_memory == 0;
}
} // namespace

int main() {
  auto m = std::make_unique<wm_persistent_world_memory_certificate>(); memory(*m);
  auto original = std::make_unique<wm_persistent_world_memory_certificate>(*m);
  auto close = std::make_unique<wm_kinematic_grasp_carry_place_provider_certificate>();
  auto close_replay = std::make_unique<wm_kinematic_grasp_carry_place_provider_certificate>();
  if (!build(*m, WM_GRASP_OPERATION_CLOSE, *close) ||
      !build(*m, WM_GRASP_OPERATION_CLOSE, *close_replay) ||
      !close->support_removed || !close->attachment_created ||
      close->force_closure_proven || close->execution_authorized ||
      std::memcmp(close.get(), close_replay.get(), sizeof(*close)) ||
      std::memcmp(m.get(), original.get(), sizeof(*m))) return 1;
  const auto& cw = close->provider_result.alternatives[0].next_world;
  if (cw.relation_count != 2 ||
      cw.relations[0].relation_state != WM_UNIFIED_RELATION_INACTIVE ||
      cw.relations[1].relation_kind != WM_UNIFIED_RELATION_ATTACHMENT ||
      cw.relations[1].relation_state != WM_UNIFIED_RELATION_ACTIVE) return 2;
  observed(cw, *m);
  auto carry = std::make_unique<wm_kinematic_grasp_carry_place_provider_certificate>();
  if (!build(*m, WM_GRASP_OPERATION_CARRY, *carry) ||
      !carry->attachment_preserved || !carry->relative_pose_preserved) return 3;
  const auto& tw = carry->provider_result.alternatives[0].next_world;
  if (std::abs(tw.entities[0].position_m[0].nominal - 4) > 1e-12 ||
      std::abs(tw.entities[1].position_m[0].nominal - 4) > 1e-12 ||
      tw.relations[1].relation_state != WM_UNIFIED_RELATION_ACTIVE) return 4;
  observed(tw, *m);
  for (uint32_t i = 0; i < 3; ++i) {
    m->world.entities[0].linear_velocity_m_s[i] = exact(0);
    m->world.entities[1].linear_velocity_m_s[i] = exact(0);
  }
  m->output_world_identity = id(&m->world, sizeof(m->world));
  auto open = std::make_unique<wm_kinematic_grasp_carry_place_provider_certificate>();
  if (!build(*m, WM_GRASP_OPERATION_OPEN_PLACE, *open) ||
      !open->attachment_removed || !open->target_support_created) return 5;
  const auto& pw = open->provider_result.alternatives[0].next_world;
  if (pw.relation_count != 3 ||
      pw.relations[1].relation_state != WM_UNIFIED_RELATION_INACTIVE ||
      pw.relations[2].relation_kind != WM_UNIFIED_RELATION_SUPPORT ||
      pw.relations[2].object_entity_id != 400) return 6;
  wm_observed_transition_action a{}; wm_exact_transition_timing t{};
  wm_kinematic_grasp_place_specification s{};
  memory(*m); action(*m, WM_GRASP_OPERATION_CLOSE, a); timing(*m, t);
  spec(WM_GRASP_OPERATION_CLOSE, s); s.grasp_distance_m = 0;
  m->world.entities[0].position_m[0] = exact(0);
  m->output_world_identity = id(&m->world, sizeof(m->world));
  wm_kinematic_grasp_carry_place_provider_request r{}; request(*m, a, t, s, r);
  auto untouched = std::make_unique<wm_kinematic_grasp_carry_place_provider_certificate>();
  wm_kinematic_grasp_carry_place_provider_summary untouched_summary{};
  std::memset(untouched.get(), 0xA5, sizeof(*untouched));
  std::memset(&untouched_summary, 0x5A, sizeof(untouched_summary));
  auto ub = std::make_unique<wm_kinematic_grasp_carry_place_provider_certificate>(*untouched);
  const auto usb = untouched_summary;
  if (!wm_build_kinematic_grasp_carry_place_provider(&r, untouched.get(),
                                                      &untouched_summary) ||
      std::memcmp(untouched.get(), ub.get(), sizeof(*untouched)) ||
      std::memcmp(&untouched_summary, &usb, sizeof(usb))) return 7;
  auto atomic_failure = [](wm_kinematic_grasp_carry_place_provider_request query) {
    auto out = std::make_unique<wm_kinematic_grasp_carry_place_provider_certificate>();
    wm_kinematic_grasp_carry_place_provider_summary sum{};
    std::memset(out.get(), 0xA5, sizeof(*out)); std::memset(&sum, 0x5A, sizeof(sum));
    auto out_before = std::make_unique<wm_kinematic_grasp_carry_place_provider_certificate>(*out);
    const auto sum_before = sum;
    return wm_build_kinematic_grasp_carry_place_provider(&query, out.get(), &sum) != 0 &&
           std::memcmp(out.get(), out_before.get(), sizeof(*out)) == 0 &&
           std::memcmp(&sum, &sum_before, sizeof(sum)) == 0;
  };
  auto stale = r; ++stale.expected_memory_identity;
  if (!atomic_failure(stale)) return 8;
  memory(*m); action(*m, WM_GRASP_OPERATION_CLOSE, a); timing(*m, t);
  spec(WM_GRASP_OPERATION_CLOSE, s); a.axis_units[0] = WM_STATE_UNIT_METER;
  request(*m, a, t, s, r);
  if (!atomic_failure(r)) return 9;
  action(*m, WM_GRASP_OPERATION_CARRY, a); spec(WM_GRASP_OPERATION_CARRY, s);
  request(*m, a, t, s, r);
  if (!atomic_failure(r)) return 10;
  observed(cw, *m);
  action(*m, WM_GRASP_OPERATION_OPEN_PLACE, a); timing(*m, t);
  spec(WM_GRASP_OPERATION_OPEN_PLACE, s); request(*m, a, t, s, r);
  if (!atomic_failure(r)) return 11;
  observed(tw, *m);
  action(*m, WM_GRASP_OPERATION_OPEN_PLACE, a); timing(*m, t);
  spec(WM_GRASP_OPERATION_OPEN_PLACE, s); request(*m, a, t, s, r);
  if (!atomic_failure(r)) return 12;
  memory(*m); action(*m, WM_GRASP_OPERATION_CLOSE, a); timing(*m, t);
  spec(WM_GRASP_OPERATION_CLOSE, s); request(*m, a, t, s, r);
  alignas(wm_kinematic_grasp_carry_place_provider_certificate)
      unsigned char alias_buffer[
          sizeof(wm_kinematic_grasp_carry_place_provider_certificate)]{};
  if (wm_build_kinematic_grasp_carry_place_provider(
          &r,
          reinterpret_cast<wm_kinematic_grasp_carry_place_provider_certificate*>(
              alias_buffer),
          reinterpret_cast<wm_kinematic_grasp_carry_place_provider_summary*>(
              alias_buffer)) == 0) return 13;
  std::puts("ABI235 kinematic grasp/carry/place provider: valid");
  return 0;
}
