#include "worldmodel_axis_aligned_obstacle_detour_subgoal.h"

#include <cmath>
#include <cstdio>
#include <cstring>

namespace {
uint64_t id(const void* value, size_t size) {
  return wm_certificate_content_id(
      static_cast<const unsigned char*>(value), size);
}
wm_unified_interval exact(double value) { return {value, value, value}; }
void fill_entity(wm_unified_world_entity& e, uint32_t index, uint64_t entity_id,
                 uint32_t kind, double x, double y, double ex, double ey) {
  std::memset(&e, 0, sizeof(e));
  e.struct_size = sizeof(e); e.abi_version = 226; e.entity_index = index;
  e.entity_kind = kind; e.lifecycle = WM_UNIFIED_ENTITY_ACTIVE;
  e.geometry_kind = kind == WM_UNIFIED_ENTITY_ROBOT
                        ? WM_UNIFIED_GEOMETRY_SPHERE : WM_UNIFIED_GEOMETRY_BOX;
  e.observed = 1; e.entity_id = entity_id; e.canonical_frame_id = 19;
  e.observation_source_id = 70; e.last_observed_tick = 10;
  e.provenance_hash = 80 + entity_id;
  e.position_m[0] = exact(x); e.position_m[1] = exact(y);
  e.position_m[2] = exact(0);
  for (auto& v : e.orientation_xyzw) v = exact(0);
  e.orientation_xyzw[3] = exact(1);
  for (auto& v : e.linear_velocity_m_s) v = exact(0);
  for (auto& v : e.angular_velocity_rad_s) v = exact(0);
  e.extent_m[0] = exact(ex); e.extent_m[1] = exact(ey);
  e.extent_m[2] = exact(0.2); e.mass_kg = exact(1);
  e.friction_coefficient = exact(0.5); e.restitution_coefficient = exact(0);
}
void memory(wm_persistent_world_memory_certificate& m, double x, double y) {
  std::memset(&m, 0, sizeof(m));
  m.struct_size = sizeof(m); m.abi_version = 227; m.accepted = m.complete = 1;
  m.status = WM_PERSISTENT_WORLD_MEMORY_COMPLETE; m.revision = 1;
  m.prior_lineage_valid = m.ingress_lineage_valid = 1;
  m.endpoint_integrity = m.permutation_invariant = 1;
  m.atomic_update = m.explicit_association_only = 1;
  m.evidence_hash = 1; m.update_id = 2; m.provenance_hash = 3;
  m.prior_world_identity = 4; m.ingress_identity = 5;
  auto& w = m.world;
  w.struct_size = sizeof(w); w.abi_version = 226; w.proposal_only = 1;
  w.revision = 1; w.entity_count = 2; w.canonical_order = 1;
  w.evidence_hash = 11; w.world_state_id = 12; w.provenance_hash = 13;
  w.sealing_identity = 14; w.live_state_identity = 15; w.model_id = 16;
  w.embodiment_id = 17; w.action_space_id = 18; w.canonical_frame_id = 19;
  w.clock_domain_id = 20; w.observation_tick = 10;
  auto& snapshot = w.physical_snapshot;
  snapshot.struct_size = sizeof(snapshot); snapshot.abi_version = 127;
  snapshot.proposal_only = 1; snapshot.snapshot_revision = 1;
  snapshot.snapshot_evidence_hash = 21; snapshot.snapshot_id = 22;
  snapshot.snapshot_provenance_hash = 23; snapshot.live_state_identity = 15;
  snapshot.embodiment_id = 17; snapshot.action_space_id = 18;
  snapshot.clock_domain_id = 20; snapshot.observation_tick = 10;
  w.physical_snapshot_identity = id(&snapshot, sizeof(snapshot));
  fill_entity(w.entities[0], 0, 100, WM_UNIFIED_ENTITY_ROBOT, x, y, 0.1, 0.1);
  fill_entity(w.entities[1], 1, 300, WM_UNIFIED_ENTITY_RIGID_OBJECT,
              2.5, 0, 0.5, 0.5);
  m.output_world_identity = id(&w, sizeof(w));
}
void goal(wm_physical_goal_specification& g) {
  std::memset(&g, 0, sizeof(g));
  g.struct_size = sizeof(g); g.abi_version = 229; g.proposal_only = 1;
  g.revision = 1; g.goal_kind = WM_GOAL_KIND_ENTITY_POSITION;
  g.active_component_mask = 3; g.evidence_hash = 31; g.goal_id = 32;
  g.provenance_hash = 33; g.target_entity_id = 100;
  g.canonical_frame_id = 19; g.cost_semantics_id = 34;
  g.target_position_m[0] = exact(5); g.target_position_m[1] = exact(0);
  g.target_position_m[2] = exact(0); g.component_weights[0] = 1;
  g.component_weights[1] = 1; g.tolerance_m = 0.05;
}
void spec(wm_axis_aligned_detour_specification& s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s); s.abi_version = 234; s.proposal_only = 1;
  s.revision = 1; s.component_indices[0] = 0; s.component_indices[1] = 1;
  s.evidence_hash = 41; s.specification_id = 42; s.provenance_hash = 43;
  s.actor_entity_id = 100; s.obstacle_entity_id = 300;
  s.robot_radius_m = 0.1; s.safety_margin_m = 0.05;
  s.detour_clearance_m = 0.25; s.waypoint_tolerance_m = 0.05;
}
void request(wm_axis_aligned_obstacle_detour_subgoal_request& r,
             const wm_persistent_world_memory_certificate& m,
             const wm_physical_goal_specification& g,
             const wm_axis_aligned_detour_specification& s) {
  std::memset(&r, 0, sizeof(r));
  r.struct_size = sizeof(r); r.abi_version = 234; r.proposal_only = 1;
  r.revision = 1; r.evidence_hash = 51; r.planner_id = 52;
  r.provenance_hash = 53; r.sealing_identity = 54;
  r.memory = &m; r.final_goal = &g; r.specification = &s;
  r.expected_memory_identity = id(&m, sizeof(m));
  r.expected_goal_identity = id(&g, sizeof(g));
  r.expected_specification_identity = id(&s, sizeof(s));
}
bool derive(const wm_persistent_world_memory_certificate& m,
            const wm_physical_goal_specification& g,
            const wm_axis_aligned_detour_specification& s,
            wm_axis_aligned_obstacle_detour_subgoal_certificate& c) {
  wm_axis_aligned_obstacle_detour_subgoal_request r{}; request(r, m, g, s);
  wm_axis_aligned_obstacle_detour_subgoal_summary summary{};
  return wm_derive_axis_aligned_obstacle_detour_subgoal(&r, &c, &summary) == 0;
}
} // namespace

int main() {
  wm_persistent_world_memory_certificate m{}; wm_physical_goal_specification g{};
  wm_axis_aligned_detour_specification s{};
  wm_axis_aligned_obstacle_detour_subgoal_certificate first{}, replay{};
  memory(m, 0, 0); goal(g); spec(s);
  const auto m_before = m; const auto g_before = g; const auto s_before = s;
  if (!derive(m, g, s, first) || !derive(m, g, s, replay)) return 1;
  if (first.route_kind != WM_DETOUR_ROUTE_UPPER ||
      first.route_phase != WM_DETOUR_PHASE_ENTRY ||
      !first.direct_segment_blocked || !first.upper_tie_break ||
      std::abs(first.subgoal.target_position_m[0].nominal - 1.6) > 1e-12 ||
      std::abs(first.subgoal.target_position_m[1].nominal - 0.9) > 1e-12 ||
      first.collision_free || first.safety_authorized ||
      first.execution_authorized ||
      std::memcmp(&first, &replay, sizeof(first)) ||
      std::memcmp(&m, &m_before, sizeof(m)) ||
      std::memcmp(&g, &g_before, sizeof(g)) ||
      std::memcmp(&s, &s_before, sizeof(s))) return 2;
  memory(m, 1.6, 0.9);
  wm_axis_aligned_obstacle_detour_subgoal_certificate exit{};
  if (!derive(m, g, s, exit) || exit.route_phase != WM_DETOUR_PHASE_EXIT ||
      std::abs(exit.subgoal.target_position_m[0].nominal - 3.4) > 1e-12 ||
      std::abs(exit.subgoal.target_position_m[1].nominal - 0.9) > 1e-12)
    return 3;
  memory(m, 3.4, 0.9);
  wm_axis_aligned_obstacle_detour_subgoal_certificate final{};
  if (!derive(m, g, s, final) ||
      final.route_kind != WM_DETOUR_ROUTE_DIRECT ||
      final.route_phase != WM_DETOUR_PHASE_FINAL ||
      final.direct_segment_blocked ||
      final.subgoal_identity != id(&final.subgoal, sizeof(final.subgoal))) return 4;
  memory(m, 0, -0.2);
  wm_axis_aligned_obstacle_detour_subgoal_certificate lower{};
  if (!derive(m, g, s, lower) || lower.route_kind != WM_DETOUR_ROUTE_LOWER ||
      lower.route_phase != WM_DETOUR_PHASE_ENTRY) return 5;
  memory(m, 0, 0); s.detour_clearance_m = 0;
  wm_axis_aligned_obstacle_detour_subgoal_request bad{}; request(bad, m, g, s);
  wm_axis_aligned_obstacle_detour_subgoal_certificate untouched{};
  wm_axis_aligned_obstacle_detour_subgoal_summary untouched_summary{};
  std::memset(&untouched, 0xA5, sizeof(untouched));
  std::memset(&untouched_summary, 0x5A, sizeof(untouched_summary));
  const auto before = untouched; const auto before_summary = untouched_summary;
  if (!wm_derive_axis_aligned_obstacle_detour_subgoal(
          &bad, &untouched, &untouched_summary) ||
      std::memcmp(&untouched, &before, sizeof(untouched)) ||
      std::memcmp(&untouched_summary, &before_summary, sizeof(untouched_summary)))
    return 6;
  spec(s); request(bad, m, g, s);
  auto atomic_failure = [&](wm_axis_aligned_obstacle_detour_subgoal_request query) {
    wm_axis_aligned_obstacle_detour_subgoal_certificate out{};
    wm_axis_aligned_obstacle_detour_subgoal_summary sum{};
    std::memset(&out, 0xA5, sizeof(out)); std::memset(&sum, 0x5A, sizeof(sum));
    const auto out_before = out; const auto sum_before = sum;
    return wm_derive_axis_aligned_obstacle_detour_subgoal(&query, &out, &sum) != 0 &&
           std::memcmp(&out, &out_before, sizeof(out)) == 0 &&
           std::memcmp(&sum, &sum_before, sizeof(sum)) == 0;
  };
  auto stale = bad; ++stale.expected_memory_identity;
  if (!atomic_failure(stale)) return 7;
  auto moving_memory = m;
  moving_memory.world.entities[1].linear_velocity_m_s[0] = exact(0.1);
  moving_memory.output_world_identity = id(&moving_memory.world,
                                            sizeof(moving_memory.world));
  auto moving = bad; moving.memory = &moving_memory;
  moving.expected_memory_identity = id(&moving_memory, sizeof(moving_memory));
  if (!atomic_failure(moving)) return 8;
  auto rotated_memory = m;
  rotated_memory.world.entities[1].orientation_xyzw[2] = exact(0.1);
  rotated_memory.world.entities[1].orientation_xyzw[3] = exact(std::sqrt(0.99));
  rotated_memory.output_world_identity = id(&rotated_memory.world,
                                             sizeof(rotated_memory.world));
  auto rotated = bad; rotated.memory = &rotated_memory;
  rotated.expected_memory_identity = id(&rotated_memory, sizeof(rotated_memory));
  if (!atomic_failure(rotated)) return 9;
  alignas(wm_axis_aligned_obstacle_detour_subgoal_certificate)
      unsigned char alias_buffer[
          sizeof(wm_axis_aligned_obstacle_detour_subgoal_certificate)]{};
  if (wm_derive_axis_aligned_obstacle_detour_subgoal(
          &bad,
          reinterpret_cast<wm_axis_aligned_obstacle_detour_subgoal_certificate*>(
              alias_buffer),
          reinterpret_cast<wm_axis_aligned_obstacle_detour_subgoal_summary*>(
              alias_buffer)) == 0) return 10;
  std::puts("ABI234 axis-aligned obstacle detour subgoal: valid");
  return 0;
}
