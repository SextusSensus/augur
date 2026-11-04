#include "worldmodel_axis_aligned_obstacle_detour_subgoal.h"
#include "worldmodel_kinematic_self_motion_provider.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <memory>

namespace {
constexpr uint64_t kRobot = 100, kObstacle = 300, kFrame = 19;
constexpr double kGoalX = 5, kGoalY = 0, kTolerance = 0.05;
enum : uint32_t { kNominal = 1, kDisturbed = 2, kLimited = 3, kAllBlocked = 4 };
enum : uint32_t { kReached = 1, kBudget = 2, kBlocked = 3, kFailure = 4 };
uint64_t id(const void* value, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char*>(value), size);
}
wm_unified_interval exact(double value) { return {value, value, value}; }
struct cycle_trace {
  uint64_t prior_tick, next_tick, selected_action_id, blocker_id;
  uint64_t final_goal_identity, subgoal_identity;
  uint32_t generated_count, admissible_count, blocked_count;
  uint32_t route_kind, route_phase, feedback_decision, replan_required;
  uint32_t independent_segment_clear, reserved0;
  double prior_x, prior_y, subgoal_x, subgoal_y;
  double action_x, action_y, effect_scale, observed_x, observed_y;
  double selected_filter_margin, final_distance;
};
struct trial_trace {
  uint32_t struct_size, scenario, cycle_budget, cycles_used;
  uint32_t success, termination_reason, direct_block_seen, lateral_used;
  uint32_t collision_free_trace, all_blocked_seen, replay_stable, reserved0;
  double final_x, final_y, final_error;
  cycle_trace cycles[12];
  uint64_t content_identity;
};
void fill_entity(wm_unified_world_entity& e, uint32_t index, uint64_t entity_id,
                 uint32_t kind, double x, double y, double ex, double ey) {
  std::memset(&e, 0, sizeof(e));
  e.struct_size = sizeof(e); e.abi_version = 226; e.entity_index = index;
  e.entity_kind = kind; e.lifecycle = WM_UNIFIED_ENTITY_ACTIVE;
  e.geometry_kind = kind == WM_UNIFIED_ENTITY_ROBOT
                        ? WM_UNIFIED_GEOMETRY_SPHERE : WM_UNIFIED_GEOMETRY_BOX;
  e.observed = 1; e.entity_id = entity_id; e.canonical_frame_id = kFrame;
  e.observation_source_id = 70; e.provenance_hash = 1000 + entity_id;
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
void seed(wm_unified_physical_world_state& w, bool enclosing) {
  std::memset(&w, 0, sizeof(w));
  w.struct_size = sizeof(w); w.abi_version = 226; w.proposal_only = 1;
  w.revision = 1; w.entity_count = 2; w.canonical_order = 1;
  w.evidence_hash = 101; w.world_state_id = 102; w.provenance_hash = 103;
  w.sealing_identity = 104; w.live_state_identity = 15; w.model_id = 16;
  w.embodiment_id = 17; w.action_space_id = 18; w.canonical_frame_id = kFrame;
  w.clock_domain_id = 20;
  auto& s = w.physical_snapshot;
  s.struct_size = sizeof(s); s.abi_version = 127; s.proposal_only = 1;
  s.snapshot_revision = 1; s.snapshot_evidence_hash = 105;
  s.snapshot_id = 106; s.snapshot_provenance_hash = 107;
  s.live_state_identity = 15; s.embodiment_id = 17; s.action_space_id = 18;
  s.clock_domain_id = 20;
  w.physical_snapshot_identity = id(&s, sizeof(s));
  fill_entity(w.entities[0], 0, kRobot, WM_UNIFIED_ENTITY_ROBOT,
              0, 0, 0.1, 0.1);
  fill_entity(w.entities[1], 1, kObstacle, WM_UNIFIED_ENTITY_RIGID_OBJECT,
              enclosing ? 0 : 2.5, 0, enclosing ? 10 : 0.5,
              enclosing ? 10 : 0.5);
}
bool observe(const wm_unified_physical_world_state& prior, uint64_t tick,
             double x, double y,
             wm_persistent_world_memory_certificate& output) {
  wm_observation_source_manifest source{};
  source.struct_size = sizeof(source); source.abi_version = 196;
  source.proposal_only = 1; source.revision = 1; source.source_kind = 1;
  source.source_id = 70; source.adapter_id = 701; source.schema_id = 702;
  source.canonical_frame_id = kFrame; source.clock_domain_id = prior.clock_domain_id;
  source.calibration_id = 703; source.provenance_hash = 704;
  source.sealing_identity = 705; source.minimum_sequence = 1;
  source.maximum_age_ticks = 1;
  wm_required_world_state_channel channels[4]{};
  wm_structured_observation_sample samples[4]{};
  for (uint32_t i = 0; i < 4; ++i) {
    const uint32_t component = i % 2;
    const bool obstacle = i >= 2;
    channels[i].struct_size = sizeof(channels[i]); channels[i].abi_version = 196;
    channels[i].entity_kind = WM_STATE_ENTITY_OBJECT;
    channels[i].quantity_kind = WM_STATE_QUANTITY_OBJECT_POSITION;
    channels[i].unit = WM_STATE_UNIT_METER; channels[i].required = 1;
    channels[i].entity_id = obstacle ? kObstacle : kRobot;
    channels[i].component_index = component;
    samples[i].struct_size = sizeof(samples[i]); samples[i].abi_version = 196;
    samples[i].value_status = WM_OBSERVATION_VALUE_OBSERVED;
    samples[i].entity_kind = channels[i].entity_kind;
    samples[i].quantity_kind = channels[i].quantity_kind;
    samples[i].unit = channels[i].unit; samples[i].component_index = component;
    samples[i].source_id = source.source_id; samples[i].sequence = tick;
    samples[i].observation_tick = tick; samples[i].entity_id = channels[i].entity_id;
    const double value = obstacle
        ? prior.entities[1].position_m[component].nominal
        : (component ? y : x);
    samples[i].nominal_value = samples[i].lower_bound = samples[i].upper_bound = value;
  }
  wm_structured_observation_ingress_request ir{};
  ir.struct_size = sizeof(ir); ir.abi_version = 196; ir.proposal_only = 1;
  ir.revision = static_cast<uint32_t>(tick); ir.source_count = 1;
  ir.observation_count = 4; ir.required_channel_count = 4;
  ir.evidence_hash = 800 + tick; ir.ingress_id = 900 + tick;
  ir.provenance_hash = 1000 + tick; ir.sealing_identity = 1100 + tick;
  ir.snapshot_id = 1200 + tick; ir.live_state_identity = prior.live_state_identity;
  ir.embodiment_id = prior.embodiment_id; ir.action_space_id = prior.action_space_id;
  ir.canonical_frame_id = prior.canonical_frame_id;
  ir.clock_domain_id = prior.clock_domain_id; ir.current_tick = tick;
  ir.sources = &source; ir.observations = samples; ir.required_channels = channels;
  wm_structured_observation_ingress_certificate ingress{};
  wm_structured_observation_ingress_summary ingress_summary{};
  if (wm_ingest_structured_observations(&ir, &ingress, &ingress_summary) ||
      !ingress.complete) { std::printf("fail ingress\n"); return false; }
  wm_persistent_entity_evidence evidence[2]{};
  for (uint32_t i = 0; i < 2; ++i) {
    evidence[i].struct_size = sizeof(evidence[i]); evidence[i].abi_version = 227;
    evidence[i].evidence_status = WM_MEMORY_EVIDENCE_OBSERVED;
    evidence[i].association_kind = WM_MEMORY_ASSOCIATION_EXPLICIT_ID;
    evidence[i].entity_id = evidence[i].prior_entity_id =
        i ? kObstacle : kRobot;
    evidence[i].source_id = source.source_id; evidence[i].observation_tick = tick;
    evidence[i].evidence_hash = 1300 + tick + i;
    evidence[i].provenance_hash = 1400 + tick + i;
    evidence[i].sealing_identity = 1500 + tick + i;
    evidence[i].entity = prior.entities[i]; evidence[i].entity.observed = 1;
    evidence[i].entity.persisted = 0; evidence[i].entity.lifecycle = WM_UNIFIED_ENTITY_ACTIVE;
    evidence[i].entity.last_observed_tick = tick;
  }
  evidence[0].entity.position_m[0] = exact(x);
  evidence[0].entity.position_m[1] = exact(y);
  wm_persistent_world_memory_request mr{};
  mr.struct_size = sizeof(mr); mr.abi_version = 227; mr.proposal_only = 1;
  mr.revision = static_cast<uint32_t>(tick); mr.entity_evidence_count = 2;
  mr.evidence_hash = 1600 + tick; mr.update_id = 1700 + tick;
  mr.provenance_hash = 1800 + tick; mr.sealing_identity = 1900 + tick;
  mr.model_id = prior.model_id; mr.embodiment_id = prior.embodiment_id;
  mr.action_space_id = prior.action_space_id; mr.canonical_frame_id = kFrame;
  mr.clock_domain_id = prior.clock_domain_id; mr.current_tick = tick;
  mr.occlusion_horizon_ticks = 100; mr.retirement_horizon_ticks = 200;
  mr.prior_world = &prior; mr.ingress = &ingress; mr.entity_evidence = evidence;
  mr.expected_prior_world_identity = id(&prior, sizeof(prior));
  mr.expected_ingress_identity = id(&ingress, sizeof(ingress));
  wm_persistent_world_memory_summary summary{};
  const uint32_t status = wm_update_persistent_world_memory(&mr, &output, &summary);
  if (status || !output.complete || output.observed_entity_count != 2 ||
      output.world.entities[1].entity_id != kObstacle) {
    std::printf("fail memory %u %u %u\n", status, output.complete,
                output.observed_entity_count);
    return false;
  }
  return true;
}
void final_goal(wm_physical_goal_specification& g) {
  std::memset(&g, 0, sizeof(g)); g.struct_size = sizeof(g); g.abi_version = 229;
  g.proposal_only = 1; g.revision = 1; g.goal_kind = WM_GOAL_KIND_ENTITY_POSITION;
  g.active_component_mask = 3; g.evidence_hash = 2001; g.goal_id = 2002;
  g.provenance_hash = 2003; g.target_entity_id = kRobot;
  g.canonical_frame_id = kFrame; g.cost_semantics_id = 2004;
  g.target_position_m[0] = exact(kGoalX); g.target_position_m[1] = exact(kGoalY);
  g.target_position_m[2] = exact(0); g.component_weights[0] = 1;
  g.component_weights[1] = 1; g.tolerance_m = kTolerance;
}
bool segment_clear(double ax, double ay, double bx, double by, bool enclosing) {
  const double cx = enclosing ? 0 : 2.5, ex = enclosing ? 10 : 0.5;
  const double ey = enclosing ? 10 : 0.5, expansion = 0.15 + 1e-6;
  const double lo[2]{cx - ex - expansion, -ey - expansion};
  const double hi[2]{cx + ex + expansion, ey + expansion};
  double enter = 0, leave = 1;
  const double p[2]{ax, ay}, d[2]{bx - ax, by - ay};
  for (uint32_t i = 0; i < 2; ++i) {
    if (d[i] == 0) {
      if (p[i] >= lo[i] && p[i] <= hi[i]) continue;
      return true;
    }
    double a = (lo[i] - p[i]) / d[i], b = (hi[i] - p[i]) / d[i];
    if (a > b) std::swap(a, b);
    enter = std::max(enter, a);
    leave = std::min(leave, b);
    if (enter > leave) return true;
  }
  return !(leave >= 0 && enter <= 1);
}
bool run(uint32_t scenario, uint32_t budget, trial_trace& trace) {
  std::memset(&trace, 0, sizeof(trace)); trace.struct_size = sizeof(trace);
  trace.scenario = scenario; trace.cycle_budget = budget; trace.collision_free_trace = 1;
  const bool enclosing = scenario == kAllBlocked;
  wm_unified_physical_world_state initial{}; seed(initial, enclosing);
  auto memory = std::make_unique<wm_persistent_world_memory_certificate>();
  if (!observe(initial, 1, 0, 0, *memory)) { std::printf("fail initial\n"); return false; }
  wm_physical_goal_specification goal{}; final_goal(goal);
  const uint64_t final_goal_identity = id(&goal, sizeof(goal));
  double x = 0, y = 0;
  for (uint32_t cycle = 0; cycle < budget; ++cycle) {
    wm_axis_aligned_detour_specification ds{};
    ds.struct_size = sizeof(ds); ds.abi_version = 234; ds.proposal_only = 1;
    ds.revision = cycle + 1; ds.component_indices[0] = 0; ds.component_indices[1] = 1;
    ds.evidence_hash = 2100 + cycle; ds.specification_id = 2200 + cycle;
    ds.provenance_hash = 2300 + cycle; ds.actor_entity_id = kRobot;
    ds.obstacle_entity_id = kObstacle; ds.robot_radius_m = 0.1;
    ds.safety_margin_m = 0.05; ds.detour_clearance_m = 0.25;
    ds.waypoint_tolerance_m = kTolerance;
    wm_axis_aligned_obstacle_detour_subgoal_request dr{};
    dr.struct_size = sizeof(dr); dr.abi_version = 234; dr.proposal_only = 1;
    dr.revision = cycle + 1; dr.evidence_hash = 2400 + cycle;
    dr.planner_id = 2500 + cycle; dr.provenance_hash = 2600 + cycle;
    dr.sealing_identity = 2700 + cycle; dr.memory = memory.get();
    dr.final_goal = &goal; dr.specification = &ds;
    dr.expected_memory_identity = id(memory.get(), sizeof(*memory));
    dr.expected_goal_identity = final_goal_identity;
    dr.expected_specification_identity = id(&ds, sizeof(ds));
    wm_axis_aligned_obstacle_detour_subgoal_certificate detour{};
    wm_axis_aligned_obstacle_detour_subgoal_summary detour_summary{};
    const uint32_t detour_status = wm_derive_axis_aligned_obstacle_detour_subgoal(
        &dr, &detour, &detour_summary);
    if (detour_status) {
      const auto& oe = memory->world.entities[1];
      std::printf("fail detour %u status %u lifecycle %u geom %u pos %.3f ext %.3f orient %.3f memid %llu/%llu goalid %llu/%llu specid %llu/%llu\n",
                  cycle, detour_status, oe.lifecycle, oe.geometry_kind,
                  oe.position_m[0].nominal, oe.extent_m[0].nominal,
                  oe.orientation_xyzw[3].nominal,
                  static_cast<unsigned long long>(dr.expected_memory_identity),
                  static_cast<unsigned long long>(id(memory.get(), sizeof(*memory))),
                  static_cast<unsigned long long>(dr.expected_goal_identity),
                  static_cast<unsigned long long>(id(&goal, sizeof(goal))),
                  static_cast<unsigned long long>(dr.expected_specification_identity),
                  static_cast<unsigned long long>(id(&ds, sizeof(ds))));
      return false;
    }
    const double dx = detour.subgoal.target_position_m[0].nominal - x;
    const double dy = detour.subgoal.target_position_m[1].nominal - y;
    wm_goal_velocity_candidate_specification gs{};
    gs.struct_size = sizeof(gs); gs.abi_version = 231; gs.proposal_only = 1;
    gs.revision = cycle + 1; gs.include_hold = gs.include_axis_probes = 1;
    gs.include_goal_direction = 1; gs.evidence_hash = 2800 + cycle;
    gs.specification_id = 2900 + cycle; gs.provenance_hash = 3000 + cycle;
    gs.actor_entity_id = kRobot; gs.horizon_ticks = 10;
    gs.axis_ids[0] = 1; gs.axis_ids[1] = 2;
    gs.speed_m_s = std::min(2.0, std::hypot(dx, dy));
    wm_goal_directed_velocity_candidates_request gr{};
    gr.struct_size = sizeof(gr); gr.abi_version = 231; gr.proposal_only = 1;
    gr.revision = cycle + 1; gr.evidence_hash = 3100 + cycle;
    gr.generator_id = 3200 + cycle; gr.provenance_hash = 3300 + cycle;
    gr.sealing_identity = 3400 + cycle; gr.memory = memory.get();
    gr.goal = &detour.subgoal; gr.specification = &gs;
    gr.expected_memory_identity = id(memory.get(), sizeof(*memory));
    gr.expected_goal_identity = detour.subgoal_identity;
    gr.expected_specification_identity = id(&gs, sizeof(gs));
    wm_goal_directed_velocity_candidates_certificate generated{};
    wm_goal_directed_velocity_candidates_summary generated_summary{};
    if (wm_generate_goal_directed_velocity_candidates(
            &gr, &generated, &generated_summary)) { std::printf("fail generate %u\n", cycle); return false; }
    wm_memory_obstacle_filter_specification fs{};
    fs.struct_size = sizeof(fs); fs.abi_version = 233; fs.proposal_only = 1;
    fs.revision = cycle + 1; fs.obstacle_count = 1; fs.slices = 32;
    fs.component_indices[0] = 0; fs.component_indices[1] = 1;
    fs.evidence_hash = 3500 + cycle; fs.specification_id = 3600 + cycle;
    fs.provenance_hash = 3700 + cycle; fs.actor_entity_id = kRobot;
    fs.obstacle_entity_ids[0] = kObstacle; fs.duration_seconds = 1;
    fs.robot_radius_m = 0.1; fs.safety_margin_m = 0.05;
    fs.strict_clearance_epsilon_m = 1e-6;
    wm_memory_candidate_obstacle_admissibility_request fr{};
    fr.struct_size = sizeof(fr); fr.abi_version = 233; fr.proposal_only = 1;
    fr.revision = cycle + 1; fr.evidence_hash = 3800 + cycle;
    fr.filter_id = 3900 + cycle; fr.provenance_hash = 4000 + cycle;
    fr.sealing_identity = 4100 + cycle; fr.memory = memory.get();
    fr.candidates = &generated; fr.specification = &fs;
    fr.expected_memory_identity = id(memory.get(), sizeof(*memory));
    fr.expected_candidates_identity = id(&generated, sizeof(generated));
    fr.expected_specification_identity = id(&fs, sizeof(fs));
    wm_memory_candidate_obstacle_admissibility_certificate filtered{};
    wm_memory_candidate_obstacle_admissibility_summary filtered_summary{};
    if (wm_filter_memory_candidates_against_obstacles(
            &fr, &filtered, &filtered_summary)) { std::printf("fail filter %u\n", cycle); return false; }
    if (cycle == 0 && !enclosing) {
      wm_goal_directed_velocity_candidates_request final_gr = gr;
      final_gr.goal = &goal;
      final_gr.expected_goal_identity = final_goal_identity;
      final_gr.generator_id += 10000;
      final_gr.evidence_hash += 10000;
      final_gr.provenance_hash += 10000;
      final_gr.sealing_identity += 10000;
      wm_goal_velocity_candidate_specification final_gs = gs;
      final_gs.evidence_hash += 10000;
      final_gs.specification_id += 10000;
      final_gs.provenance_hash += 10000;
      final_gs.speed_m_s = 2;
      final_gr.specification = &final_gs;
      final_gr.expected_specification_identity = id(&final_gs, sizeof(final_gs));
      wm_goal_directed_velocity_candidates_certificate final_candidates{};
      wm_goal_directed_velocity_candidates_summary final_candidates_summary{};
      if (wm_generate_goal_directed_velocity_candidates(
              &final_gr, &final_candidates, &final_candidates_summary)) return false;
      wm_memory_candidate_obstacle_admissibility_request final_fr = fr;
      final_fr.candidates = &final_candidates;
      final_fr.expected_candidates_identity = id(&final_candidates,
                                                  sizeof(final_candidates));
      final_fr.filter_id += 10000; final_fr.evidence_hash += 10000;
      final_fr.provenance_hash += 10000; final_fr.sealing_identity += 10000;
      wm_memory_candidate_obstacle_admissibility_certificate final_filtered{};
      wm_memory_candidate_obstacle_admissibility_summary final_filtered_summary{};
      if (wm_filter_memory_candidates_against_obstacles(
              &final_fr, &final_filtered, &final_filtered_summary)) return false;
      for (uint32_t i = 0; i < final_candidates.candidate_count; ++i)
        if (!final_filtered.receipts[i].safe &&
            final_filtered.receipts[i].blocking_obstacle_entity_id == kObstacle &&
            final_candidates.actions[i].values[0] > 0) {
          trace.direct_block_seen = 1;
          break;
        }
    }
    uint64_t blocker = 0; double minimum_margin = 0;
    for (uint32_t i = 0; i < generated.candidate_count; ++i)
      if (!filtered.receipts[i].safe) {
        blocker = filtered.receipts[i].blocking_obstacle_entity_id;
        minimum_margin = filtered.receipts[i].minimum_quadratic_margin;
        if (blocker == kObstacle && generated.actions[i].values[0] > 0)
          trace.direct_block_seen = 1;
      }
    if (!filtered.admissible_count) {
      trace.all_blocked_seen = 1; trace.termination_reason = kBlocked;
      trace.cycles_used = cycle + 1; break;
    }
    wm_exact_transition_timing timing{};
    timing.struct_size = sizeof(timing); timing.abi_version = 128;
    timing.proposal_only = 1; timing.timing_revision = cycle + 1;
    timing.timing_evidence_hash = 4200 + cycle; timing.timing_id = 4300 + cycle;
    timing.timing_provenance_hash = 4400 + cycle;
    timing.clock_domain_id = memory->world.clock_domain_id;
    timing.before_tick = memory->world.observation_tick;
    timing.after_tick = timing.before_tick + 10;
    timing.seconds_numerator = 1; timing.ticks_denominator = 10;
    timing.elapsed_seconds_numerator = timing.elapsed_seconds_denominator = 1;
    auto predictions = std::make_unique<wm_memory_conditioned_transition_certificate[]>(filtered.admissible_count);
    auto ps = std::make_unique<wm_memory_conditioned_transition_summary[]>(filtered.admissible_count);
    auto sm = std::make_unique<wm_kinematic_self_motion_provider_certificate[]>(filtered.admissible_count);
    auto sms = std::make_unique<wm_kinematic_self_motion_provider_summary[]>(filtered.admissible_count);
    for (uint32_t i = 0; i < filtered.admissible_count; ++i) {
      wm_kinematic_self_motion_provider_request sr{};
      sr.struct_size = sizeof(sr); sr.abi_version = 232; sr.proposal_only = 1;
      sr.revision = cycle + 1; sr.component_indices[0] = 0; sr.component_indices[1] = 1;
      sr.evidence_hash = 4500 + cycle * 20 + i; sr.result_id = 4600 + cycle * 20 + i;
      sr.provenance_hash = 4700 + cycle * 20 + i;
      sr.sealing_identity = 4800 + cycle * 20 + i; sr.provider_id = 4900;
      sr.actor_entity_id = kRobot; sr.memory = memory.get();
      sr.action = &filtered.actions[i]; sr.timing = &timing;
      sr.expected_memory_identity = id(memory.get(), sizeof(*memory));
      sr.expected_action_identity = id(sr.action, sizeof(*sr.action));
      sr.expected_timing_identity = id(&timing, sizeof(timing));
      if (wm_build_kinematic_self_motion_provider(&sr, &sm[i], &sms[i])) { std::printf("fail self %u %u\n", cycle, i); return false; }
      wm_memory_conditioned_transition_request pr{};
      pr.struct_size = sizeof(pr); pr.abi_version = 228; pr.proposal_only = 1;
      pr.revision = cycle + 1; pr.reference_model_kind = WM_UNIFIED_REFERENCE_EXTERNAL_RESULT;
      pr.requested_alternative_capacity = 1; pr.evidence_hash = 5000 + cycle * 20 + i;
      pr.cycle_id = 5100 + cycle * 20 + i; pr.provenance_hash = 5200 + cycle * 20 + i;
      pr.sealing_identity = 5300 + cycle * 20 + i; pr.provider_id = sr.provider_id;
      pr.memory_certificate = memory.get(); pr.action = &filtered.actions[i];
      pr.timing = &timing; pr.provider_result = &sm[i].provider_result;
      pr.expected_memory_certificate_identity = id(memory.get(), sizeof(*memory));
      pr.expected_action_identity = id(pr.action, sizeof(*pr.action));
      pr.expected_timing_identity = id(&timing, sizeof(timing));
      pr.expected_provider_result_identity = id(pr.provider_result, sizeof(*pr.provider_result));
      if (wm_predict_from_persistent_world_memory(&pr, &predictions[i], &ps[i])) { std::printf("fail predict %u %u\n", cycle, i); return false; }
    }
    wm_goal_conditioned_minimax_action_request qr{};
    qr.struct_size = sizeof(qr); qr.abi_version = 229; qr.proposal_only = 1;
    qr.revision = cycle + 1; qr.candidate_count = filtered.admissible_count;
    qr.evidence_hash = 5400 + cycle; qr.proposal_id = 5500 + cycle;
    qr.provenance_hash = 5600 + cycle; qr.sealing_identity = 5700 + cycle;
    qr.goal = &detour.subgoal; qr.expected_goal_identity = detour.subgoal_identity;
    for (uint32_t i = 0; i < filtered.admissible_count; ++i) {
      qr.candidates[i] = &predictions[i]; qr.actions[i] = &filtered.actions[i];
      qr.expected_candidate_identities[i] = id(&predictions[i], sizeof(predictions[i]));
      qr.expected_action_identities[i] = id(&filtered.actions[i], sizeof(filtered.actions[i]));
    }
    wm_goal_conditioned_minimax_action_certificate proposal{};
    wm_goal_conditioned_minimax_action_summary proposal_summary{};
    if (wm_propose_goal_conditioned_minimax_action(&qr, &proposal, &proposal_summary) ||
        !proposal.proposed) { std::printf("fail proposal %u %u\n", cycle, proposal.abstention_reason); return false; }
    const double scale = scenario == kDisturbed && cycle == 1 ? 0.5 : 1;
    const double nx = x + proposal.selected_action.values[0] * scale;
    const double ny = y + proposal.selected_action.values[1] * scale;
    const bool clear = segment_clear(x, y, nx, ny, enclosing);
    if (!clear) { trace.collision_free_trace = 0; trace.termination_reason = kFailure; break; }
    auto next = std::make_unique<wm_persistent_world_memory_certificate>();
    if (!observe(memory->world, timing.after_tick, nx, ny, *next)) { std::printf("fail observe %u\n", cycle); return false; }
    wm_observed_transition_action observed_action = proposal.selected_action;
    observed_action.source_kind = WM_TRANSITION_ACTION_VIRTUAL;
    observed_action.action_evidence_hash = 5800 + cycle;
    observed_action.action_id = 5900 + cycle;
    observed_action.action_provenance_hash = 6000 + cycle;
    wm_receding_horizon_action_outcome_evidence outcome{};
    outcome.struct_size = sizeof(outcome); outcome.abi_version = 230;
    outcome.proposal_only = 1; outcome.revision = cycle + 1;
    outcome.source_kind = WM_TRANSITION_ACTION_VIRTUAL;
    outcome.attempted = outcome.measured = outcome.completed = 1;
    outcome.evidence_hash = 6100 + cycle; outcome.outcome_id = 6200 + cycle;
    outcome.provenance_hash = 6300 + cycle;
    outcome.proposed_action_identity = proposal.selected_action_identity;
    outcome.observed_action_identity = id(&observed_action, sizeof(observed_action));
    outcome.interval_start_tick = observed_action.interval_start_tick;
    outcome.interval_end_tick = observed_action.interval_end_tick;
    outcome.observed_action = &observed_action;
    wm_observed_receding_horizon_feedback_request rr{};
    rr.struct_size = sizeof(rr); rr.abi_version = 230; rr.proposal_only = 1;
    rr.revision = cycle + 1; rr.evidence_hash = 6400 + cycle;
    rr.feedback_id = 6500 + cycle; rr.provenance_hash = 6600 + cycle;
    rr.sealing_identity = 6700 + cycle; rr.minimum_progress_m = 0.01;
    rr.goal = &detour.subgoal; rr.proposal = &proposal;
    rr.prior_memory = memory.get(); rr.next_memory = next.get(); rr.outcome = &outcome;
    rr.expected_goal_identity = detour.subgoal_identity;
    rr.expected_proposal_identity = id(&proposal, sizeof(proposal));
    rr.expected_prior_memory_identity = id(memory.get(), sizeof(*memory));
    rr.expected_next_memory_identity = id(next.get(), sizeof(*next));
    rr.expected_outcome_identity = id(&outcome, sizeof(outcome));
    wm_observed_receding_horizon_feedback_certificate feedback{};
    wm_observed_receding_horizon_feedback_summary feedback_summary{};
    if (wm_evaluate_observed_receding_horizon_feedback(
            &rr, &feedback, &feedback_summary)) { std::printf("fail feedback %u\n", cycle); return false; }
    auto& c = trace.cycles[cycle]; c.prior_tick = memory->world.observation_tick;
    c.next_tick = timing.after_tick; c.selected_action_id = proposal.selected_action_id;
    c.blocker_id = blocker; c.final_goal_identity = final_goal_identity;
    c.subgoal_identity = detour.subgoal_identity;
    c.generated_count = generated.candidate_count;
    c.admissible_count = filtered.admissible_count; c.blocked_count = filtered.blocked_count;
    c.route_kind = detour.route_kind; c.route_phase = detour.route_phase;
    c.feedback_decision = feedback.decision;
    c.independent_segment_clear = clear; c.prior_x = x; c.prior_y = y;
    c.subgoal_x = detour.subgoal.target_position_m[0].nominal;
    c.subgoal_y = detour.subgoal.target_position_m[1].nominal;
    c.action_x = proposal.selected_action.values[0]; c.action_y = proposal.selected_action.values[1];
    c.effect_scale = scale; c.observed_x = nx; c.observed_y = ny;
    c.selected_filter_margin = minimum_margin;
    c.final_distance = std::hypot(kGoalX - nx, kGoalY - ny);
    c.replan_required = feedback.replan_required ||
        (feedback.decision == WM_FEEDBACK_DECISION_GOAL_REACHED &&
         c.final_distance > kTolerance);
    if (std::abs(c.action_y) > 1e-12) trace.lateral_used = 1;
    trace.cycles_used = cycle + 1; x = nx; y = ny; *memory = *next;
    if (c.final_distance <= kTolerance) {
      trace.success = 1; trace.termination_reason = kReached; break;
    }
  }
  if (!trace.termination_reason) trace.termination_reason = kBudget;
  trace.final_x = x; trace.final_y = y;
  trace.final_error = std::hypot(kGoalX - x, kGoalY - y);
  trace.content_identity = 0; trace.content_identity = id(&trace, sizeof(trace));
  return trace.termination_reason != kFailure;
}
} // namespace

int main() {
  trial_trace nominal{}, nominal_replay{}, disturbed{}, disturbed_replay{};
  trial_trace limited{}, limited_replay{}, blocked{}, blocked_replay{};
  if (!run(kNominal, 8, nominal) || !run(kNominal, 8, nominal_replay) ||
      !run(kDisturbed, 10, disturbed) || !run(kDisturbed, 10, disturbed_replay) ||
      !run(kLimited, 2, limited) || !run(kLimited, 2, limited_replay) ||
      !run(kAllBlocked, 1, blocked) || !run(kAllBlocked, 1, blocked_replay)) return 1;
  if (!nominal.success || nominal.cycles_used > 8 || !nominal.direct_block_seen ||
      !nominal.lateral_used || !nominal.collision_free_trace ||
      nominal.final_error > kTolerance) {
    std::printf("nominal gate success=%u cycles=%u direct=%u lateral=%u clear=%u error=%.6f term=%u\n",
                nominal.success, nominal.cycles_used, nominal.direct_block_seen,
                nominal.lateral_used, nominal.collision_free_trace,
                nominal.final_error, nominal.termination_reason);
    for (uint32_t i = 0; i < nominal.cycles_used; ++i)
      std::printf("cycle %u phase=%u route=%u p=(%.3f,%.3f) sg=(%.3f,%.3f) a=(%.3f,%.3f) obs=(%.3f,%.3f) gen=%u adm=%u block=%u\n",
                  i, nominal.cycles[i].route_phase, nominal.cycles[i].route_kind,
                  nominal.cycles[i].prior_x, nominal.cycles[i].prior_y,
                  nominal.cycles[i].subgoal_x, nominal.cycles[i].subgoal_y,
                  nominal.cycles[i].action_x, nominal.cycles[i].action_y,
                  nominal.cycles[i].observed_x, nominal.cycles[i].observed_y,
                  nominal.cycles[i].generated_count,
                  nominal.cycles[i].admissible_count,
                  nominal.cycles[i].blocked_count);
    return 2;
  }
  bool replanned = false;
  for (uint32_t i = 0; i + 1 < nominal.cycles_used; ++i)
    replanned = replanned || nominal.cycles[i].replan_required;
  if (!replanned || !disturbed.success || disturbed.cycles_used > 10 ||
      disturbed.cycles[1].effect_scale != 0.5 ||
      !disturbed.collision_free_trace || disturbed.final_error > kTolerance) return 3;
  if (limited.success || limited.termination_reason != kBudget ||
      limited.cycles_used != 2 || !limited.collision_free_trace) return 4;
  if (blocked.success || blocked.termination_reason != kBlocked ||
      !blocked.all_blocked_seen || blocked.cycles_used != 1) return 5;
  if (std::memcmp(&nominal, &nominal_replay, sizeof(nominal)) ||
      std::memcmp(&disturbed, &disturbed_replay, sizeof(disturbed)) ||
      std::memcmp(&limited, &limited_replay, sizeof(limited)) ||
      std::memcmp(&blocked, &blocked_replay, sizeof(blocked))) return 6;
  std::puts("Round573 virtual obstacle detour closed loop: valid");
  return 0;
}
