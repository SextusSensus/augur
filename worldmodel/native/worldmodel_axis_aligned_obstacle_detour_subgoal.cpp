#include "worldmodel_axis_aligned_obstacle_detour_subgoal.h"

#include <algorithm>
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
bool overlaps(const void* a, size_t an, const void* b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool exact(const wm_unified_interval& value) {
  return std::isfinite(value.nominal) && value.lower == value.nominal &&
         value.nominal == value.upper;
}
const wm_unified_world_entity* entity(const wm_unified_physical_world_state& world,
                                      uint64_t id) {
  const wm_unified_world_entity* result = nullptr;
  for (uint32_t i = 0; i < world.entity_count; ++i)
    if (world.entities[i].entity_id == id) {
      if (result) return nullptr;
      result = &world.entities[i];
    }
  return result;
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
         memory.policy_authorized == 0 && memory.controller_authorized == 0 &&
         memory.collision_free == 0 && memory.safety_authorized == 0 &&
         memory.execution_authorized == 0 && memory.output_world_identity ==
             content_id(&memory.world, sizeof(memory.world));
}
bool goal_valid(const wm_physical_goal_specification& goal,
                const wm_unified_physical_world_state& world,
                uint64_t actor, uint32_t x, uint32_t y) {
  if (goal.struct_size != sizeof(goal) || goal.abi_version != 229 ||
      goal.proposal_only != 1 || !goal.revision ||
      goal.goal_kind != WM_GOAL_KIND_ENTITY_POSITION ||
      goal.target_entity_id != actor || goal.canonical_frame_id !=
          world.canonical_frame_id || !(goal.active_component_mask & (1u << x)) ||
      !(goal.active_component_mask & (1u << y)) || !goal.goal_id ||
      !goal.evidence_hash || !goal.provenance_hash ||
      !std::isfinite(goal.tolerance_m) || goal.tolerance_m < 0)
    return false;
  for (uint32_t i = 0; i < 3; ++i)
    if (!exact(goal.target_position_m[i]) ||
        !std::isfinite(goal.component_weights[i]) ||
        goal.component_weights[i] < 0)
      return false;
  return true;
}
double distance(double ax, double ay, double bx, double by) {
  return std::hypot(ax - bx, ay - by);
}
bool segment_crosses_open_box(double ax, double ay, double bx, double by,
                              const double lo[2], const double hi[2]) {
  double enter = 0, leave = 1;
  const double start[2]{ax, ay}, delta[2]{bx - ax, by - ay};
  for (uint32_t i = 0; i < 2; ++i) {
    if (delta[i] == 0) {
      if (!(start[i] > lo[i] && start[i] < hi[i])) return false;
      continue;
    }
    double a = (lo[i] - start[i]) / delta[i];
    double b = (hi[i] - start[i]) / delta[i];
    if (a > b) std::swap(a, b);
    enter = std::max(enter, a);
    leave = std::min(leave, b);
    if (!(enter < leave)) return false;
  }
  return leave > 0 && enter < 1 && enter < leave;
}
void summarize(const wm_axis_aligned_obstacle_detour_subgoal_certificate& c,
               wm_axis_aligned_obstacle_detour_subgoal_summary& s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s); s.abi_version = 234; s.status = c.status;
  s.accepted = c.accepted; s.complete = c.complete; s.abstained = c.abstained;
  s.route_kind = c.route_kind; s.route_phase = c.route_phase;
  s.direct_segment_blocked = c.direct_segment_blocked;
  s.subgoal_derived = c.subgoal_derived;
  s.execution_authorized = c.execution_authorized;
  s.planner_id = c.planner_id; s.actor_entity_id = c.actor_entity_id;
  s.obstacle_entity_id = c.obstacle_entity_id;
  s.subgoal_identity = c.subgoal_identity;
  s.input_content_identity = c.input_content_identity;
}
} // namespace

extern "C" uint32_t wm_derive_axis_aligned_obstacle_detour_subgoal(
    const wm_axis_aligned_obstacle_detour_subgoal_request* request,
    wm_axis_aligned_obstacle_detour_subgoal_certificate* output,
    wm_axis_aligned_obstacle_detour_subgoal_summary* output_summary) {
  if (!request || !output || !output_summary || !request->memory ||
      !request->final_goal || !request->specification) return invalid;
  if (request->struct_size != sizeof(*request) || request->abi_version != 234 ||
      request->proposal_only != 1 || !request->revision || request->reserved0 ||
      request->reserved1 || request->reserved2 || request->reserved3 ||
      !request->evidence_hash || !request->planner_id ||
      !request->provenance_hash || !request->sealing_identity ||
      request->expected_memory_identity !=
          content_id(request->memory, sizeof(*request->memory)) ||
      request->expected_goal_identity !=
          content_id(request->final_goal, sizeof(*request->final_goal)) ||
      request->expected_specification_identity !=
          content_id(request->specification, sizeof(*request->specification)))
    return invalid;
  if (overlaps(output, sizeof(*output), output_summary, sizeof(*output_summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(output_summary, sizeof(*output_summary), request, sizeof(*request)) ||
      overlaps(output, sizeof(*output), request->memory, sizeof(*request->memory)) ||
      overlaps(output, sizeof(*output), request->final_goal,
               sizeof(*request->final_goal)) ||
      overlaps(output, sizeof(*output), request->specification,
               sizeof(*request->specification)) ||
      overlaps(output_summary, sizeof(*output_summary), request->memory,
               sizeof(*request->memory)) ||
      overlaps(output_summary, sizeof(*output_summary), request->final_goal,
               sizeof(*request->final_goal)) ||
      overlaps(output_summary, sizeof(*output_summary), request->specification,
               sizeof(*request->specification))) return alias;
  if (!memory_valid(*request->memory)) return invalid;
  const auto& spec = *request->specification;
  if (spec.struct_size != sizeof(spec) || spec.abi_version != 234 ||
      spec.proposal_only != 1 || !spec.revision || spec.reserved0 ||
      spec.reserved1 || !spec.evidence_hash || !spec.specification_id ||
      !spec.provenance_hash || !spec.actor_entity_id || !spec.obstacle_entity_id ||
      spec.actor_entity_id == spec.obstacle_entity_id ||
      spec.component_indices[0] > 2 || spec.component_indices[1] > 2 ||
      spec.component_indices[0] == spec.component_indices[1] ||
      !std::isfinite(spec.robot_radius_m) || spec.robot_radius_m < 0 ||
      !std::isfinite(spec.safety_margin_m) || spec.safety_margin_m < 0 ||
      !std::isfinite(spec.detour_clearance_m) ||
      !(spec.detour_clearance_m > 0) ||
      !std::isfinite(spec.waypoint_tolerance_m) ||
      !(spec.waypoint_tolerance_m > 0)) return invalid;
  const auto& world = request->memory->world;
  const auto* actor = entity(world, spec.actor_entity_id);
  const auto* obstacle = entity(world, spec.obstacle_entity_id);
  const uint32_t xi = spec.component_indices[0], yi = spec.component_indices[1];
  if (!actor || !obstacle || actor->lifecycle != WM_UNIFIED_ENTITY_ACTIVE ||
      obstacle->lifecycle != WM_UNIFIED_ENTITY_ACTIVE ||
      actor->canonical_frame_id != world.canonical_frame_id ||
      obstacle->canonical_frame_id != world.canonical_frame_id ||
      obstacle->geometry_kind != WM_UNIFIED_GEOMETRY_BOX ||
      !goal_valid(*request->final_goal, world, spec.actor_entity_id, xi, yi))
    return invalid;
  for (uint32_t i = 0; i < 3; ++i)
    if (!exact(actor->position_m[i]) || !exact(obstacle->position_m[i]) ||
        !exact(obstacle->extent_m[i]) ||
        !(obstacle->extent_m[i].nominal > 0) ||
        !exact(obstacle->linear_velocity_m_s[i]) ||
        obstacle->linear_velocity_m_s[i].nominal != 0 ||
        !exact(obstacle->angular_velocity_rad_s[i]) ||
        obstacle->angular_velocity_rad_s[i].nominal != 0) return invalid;
  for (uint32_t i = 0; i < 4; ++i)
    if (!exact(obstacle->orientation_xyzw[i]) ||
        obstacle->orientation_xyzw[i].nominal != (i == 3 ? 1.0 : 0.0))
      return invalid;
  const double expansion = spec.robot_radius_m + spec.safety_margin_m +
                           spec.detour_clearance_m;
  if (!std::isfinite(expansion)) return invalid;
  const double lo[2]{obstacle->position_m[xi].nominal -
                         obstacle->extent_m[xi].nominal - expansion,
                     obstacle->position_m[yi].nominal -
                         obstacle->extent_m[yi].nominal - expansion};
  const double hi[2]{obstacle->position_m[xi].nominal +
                         obstacle->extent_m[xi].nominal + expansion,
                     obstacle->position_m[yi].nominal +
                         obstacle->extent_m[yi].nominal + expansion};
  const double ax = actor->position_m[xi].nominal;
  const double ay = actor->position_m[yi].nominal;
  const double gx = request->final_goal->target_position_m[xi].nominal;
  const double gy = request->final_goal->target_position_m[yi].nominal;
  const bool blocked = segment_crosses_open_box(ax, ay, gx, gy, lo, hi);
  const double upper = distance(ax, ay, lo[0], hi[1]) + (hi[0] - lo[0]) +
                       distance(hi[0], hi[1], gx, gy);
  const double lower = distance(ax, ay, lo[0], lo[1]) + (hi[0] - lo[0]) +
                       distance(hi[0], lo[1], gx, gy);
  const bool use_upper = upper <= lower;

  auto staged = std::unique_ptr<wm_axis_aligned_obstacle_detour_subgoal_certificate>(
      new (std::nothrow) wm_axis_aligned_obstacle_detour_subgoal_certificate{});
  if (!staged) return invalid;
  auto& c = *staged;
  c.struct_size = sizeof(c); c.abi_version = 234; c.accepted = c.complete = 1;
  c.status = WM_DETOUR_SUBGOAL_COMPLETE; c.revision = request->revision;
  c.direct_segment_blocked = blocked; c.upper_tie_break = upper == lower;
  c.exact_reference_domain = c.memory_lineage_valid = c.goal_lineage_valid = 1;
  c.obstacle_geometry_valid = c.subgoal_derived = c.planning_performed = 1;
  c.evidence_hash = request->evidence_hash; c.planner_id = request->planner_id;
  c.provenance_hash = request->provenance_hash;
  c.memory_identity = request->expected_memory_identity;
  c.memory_world_identity = request->memory->output_world_identity;
  c.final_goal_identity = request->expected_goal_identity;
  c.specification_identity = request->expected_specification_identity;
  c.actor_entity_id = spec.actor_entity_id;
  c.obstacle_entity_id = spec.obstacle_entity_id;
  c.inflated_min_m[0] = lo[0]; c.inflated_min_m[1] = lo[1];
  c.inflated_max_m[0] = hi[0]; c.inflated_max_m[1] = hi[1];
  c.upper_route_length_m = upper; c.lower_route_length_m = lower;
  const double side_y = use_upper ? hi[1] : lo[1];
  c.entry_waypoint_m[0] = lo[0]; c.entry_waypoint_m[1] = side_y;
  c.exit_waypoint_m[0] = hi[0]; c.exit_waypoint_m[1] = side_y;
  c.subgoal = *request->final_goal;
  c.subgoal.revision = request->revision;
  c.subgoal.evidence_hash = request->evidence_hash;
  c.subgoal.goal_id = request->planner_id;
  c.subgoal.provenance_hash = request->provenance_hash;
  if (!blocked) {
    c.route_kind = WM_DETOUR_ROUTE_DIRECT;
    c.route_phase = WM_DETOUR_PHASE_FINAL;
  } else {
    c.route_kind = use_upper ? WM_DETOUR_ROUTE_UPPER : WM_DETOUR_ROUTE_LOWER;
    const bool at_entry = distance(ax, ay, lo[0], side_y) <=
                          spec.waypoint_tolerance_m;
    const bool beyond_entry = ax > lo[0] &&
                              std::abs(ay - side_y) <=
                                  spec.waypoint_tolerance_m;
    c.route_phase = (at_entry || beyond_entry) ? WM_DETOUR_PHASE_EXIT
                                                : WM_DETOUR_PHASE_ENTRY;
    const double* waypoint = c.route_phase == WM_DETOUR_PHASE_ENTRY
                                 ? c.entry_waypoint_m : c.exit_waypoint_m;
    c.subgoal.target_position_m[xi] = {waypoint[0], waypoint[0], waypoint[0]};
    c.subgoal.target_position_m[yi] = {waypoint[1], waypoint[1], waypoint[1]};
  }
  struct Key { uint64_t memory, goal, spec, planner; } key{
      c.memory_identity, c.final_goal_identity, c.specification_identity,
      c.planner_id};
  c.input_content_identity = content_id(&key, sizeof(key));
  c.subgoal_identity = content_id(&c.subgoal, sizeof(c.subgoal));
  wm_axis_aligned_obstacle_detour_subgoal_summary summary{};
  summarize(c, summary);
  std::memcpy(output, &c, sizeof(c));
  std::memcpy(output_summary, &summary, sizeof(summary));
  return 0;
}
