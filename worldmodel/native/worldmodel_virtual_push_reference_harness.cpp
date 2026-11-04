#include "worldmodel_goal_directed_velocity_candidates.h"
#include "worldmodel_kinematic_self_motion_provider.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <memory>

namespace {
constexpr uint64_t kRobot = 100;
constexpr uint64_t kObject = 200;
constexpr uint64_t kFrame = 19;
constexpr uint64_t kAxis = 1;
constexpr double kGoal = 5.0;
constexpr double kTolerance = 0.05;

uint64_t identity(const void* value, size_t size) {
  return wm_certificate_content_id(
      static_cast<const unsigned char*>(value), size);
}
wm_unified_interval exact(double value) { return {value, value, value}; }

struct cycle_trace {
  uint64_t prior_tick, next_tick, selected_action_id, selected_candidate_id;
  uint64_t target_entity_id;
  uint32_t candidate_count, feedback_decision, replan_required;
  uint32_t reference_model_kind;
  double prior_position, remaining_distance, predicted_position;
  double effect_scale, observed_position;
};
struct trial_trace {
  uint32_t struct_size, scenario, cycle_budget, cycles_used;
  uint32_t success, termination_reason, replay_stable, reserved0;
  double final_position, final_error, final_robot_position, final_object_position;
  cycle_trace cycles[8];
  uint64_t content_identity;
};
enum : uint32_t {
  kPushNominal = 1, kPushDisturbed = 2, kPushBudgetLimited = 3,
  kReachNominal = 11, kReachDisturbed = 12, kReachBudgetLimited = 13
};
enum : uint32_t { kReached = 1, kBudgetExhausted = 2, kContractFailure = 3 };

void fill_entity(wm_unified_world_entity& entity, uint32_t index,
                 uint64_t entity_id, uint64_t tick, double position) {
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
  entity.canonical_frame_id = kFrame;
  entity.observation_source_id = 70;
  entity.last_observed_tick = tick;
  entity.provenance_hash = 1000 + entity_id + tick;
  for (auto& value : entity.position_m) value = exact(0);
  entity.position_m[0] = exact(position);
  for (auto& value : entity.orientation_xyzw) value = exact(0);
  entity.orientation_xyzw[3] = exact(1);
  for (auto& value : entity.linear_velocity_m_s) value = exact(0);
  for (auto& value : entity.angular_velocity_rad_s) value = exact(0);
  for (auto& value : entity.extent_m) value = exact(0.1);
  entity.mass_kg = exact(1);
  entity.friction_coefficient = exact(0.5);
  entity.restitution_coefficient = exact(0);
}

void seed_world(wm_unified_physical_world_state& world) {
  std::memset(&world, 0, sizeof(world));
  world.struct_size = sizeof(world);
  world.abi_version = 226;
  world.proposal_only = 1;
  world.revision = 1;
  world.entity_count = 2;
  world.canonical_order = 1;
  world.evidence_hash = 101;
  world.world_state_id = 102;
  world.provenance_hash = 103;
  world.sealing_identity = 104;
  world.live_state_identity = 15;
  world.model_id = 16;
  world.embodiment_id = 17;
  world.action_space_id = 18;
  world.canonical_frame_id = kFrame;
  world.clock_domain_id = 20;
  world.observation_tick = 0;
  auto& snapshot = world.physical_snapshot;
  snapshot.struct_size = sizeof(snapshot);
  snapshot.abi_version = 127;
  snapshot.proposal_only = 1;
  snapshot.snapshot_revision = 1;
  snapshot.snapshot_evidence_hash = 105;
  snapshot.snapshot_id = 106;
  snapshot.snapshot_provenance_hash = 107;
  snapshot.live_state_identity = world.live_state_identity;
  snapshot.embodiment_id = world.embodiment_id;
  snapshot.action_space_id = world.action_space_id;
  snapshot.clock_domain_id = world.clock_domain_id;
  snapshot.observation_tick = 0;
  world.physical_snapshot_identity = identity(&snapshot, sizeof(snapshot));
  fill_entity(world.entities[0], 0, kRobot, 0, 0);
  fill_entity(world.entities[1], 1, kObject, 0, 0);
}

bool observe_and_update(const wm_unified_physical_world_state& prior,
                        uint64_t tick, uint64_t observed_entity_id,
                        uint32_t observed_entity_index, double position,
                        wm_persistent_world_memory_certificate& output) {
  wm_observation_source_manifest source{};
  source.struct_size = sizeof(source);
  source.abi_version = 196;
  source.proposal_only = 1;
  source.revision = 1;
  source.source_kind = 1;
  source.source_id = 70;
  source.adapter_id = 701;
  source.schema_id = 702;
  source.canonical_frame_id = kFrame;
  source.clock_domain_id = prior.clock_domain_id;
  source.calibration_id = 703;
  source.provenance_hash = 704;
  source.sealing_identity = 705;
  source.minimum_sequence = 1;
  source.maximum_age_ticks = 1;

  wm_required_world_state_channel channel{};
  channel.struct_size = sizeof(channel);
  channel.abi_version = 196;
  channel.entity_kind = WM_STATE_ENTITY_OBJECT;
  channel.quantity_kind = WM_STATE_QUANTITY_OBJECT_POSITION;
  channel.unit = WM_STATE_UNIT_METER;
  channel.required = 1;
  channel.entity_id = observed_entity_id;

  wm_structured_observation_sample sample{};
  sample.struct_size = sizeof(sample);
  sample.abi_version = 196;
  sample.value_status = WM_OBSERVATION_VALUE_OBSERVED;
  sample.entity_kind = channel.entity_kind;
  sample.quantity_kind = channel.quantity_kind;
  sample.unit = channel.unit;
  sample.source_id = source.source_id;
  sample.sequence = tick;
  sample.observation_tick = tick;
  sample.entity_id = observed_entity_id;
  sample.nominal_value = sample.lower_bound = sample.upper_bound = position;

  wm_structured_observation_ingress_request ingress_request{};
  ingress_request.struct_size = sizeof(ingress_request);
  ingress_request.abi_version = 196;
  ingress_request.proposal_only = 1;
  ingress_request.revision = static_cast<uint32_t>(tick);
  ingress_request.source_count = 1;
  ingress_request.observation_count = 1;
  ingress_request.required_channel_count = 1;
  ingress_request.evidence_hash = 800 + tick;
  ingress_request.ingress_id = 900 + tick;
  ingress_request.provenance_hash = 1000 + tick;
  ingress_request.sealing_identity = 1100 + tick;
  ingress_request.snapshot_id = 1200 + tick;
  ingress_request.live_state_identity = prior.live_state_identity;
  ingress_request.embodiment_id = prior.embodiment_id;
  ingress_request.action_space_id = prior.action_space_id;
  ingress_request.canonical_frame_id = prior.canonical_frame_id;
  ingress_request.clock_domain_id = prior.clock_domain_id;
  ingress_request.current_tick = tick;
  ingress_request.sources = &source;
  ingress_request.observations = &sample;
  ingress_request.required_channels = &channel;
  wm_structured_observation_ingress_certificate ingress{};
  wm_structured_observation_ingress_summary ingress_summary{};
  if (wm_ingest_structured_observations(&ingress_request, &ingress,
                                        &ingress_summary) || !ingress.complete)
    return false;

  wm_persistent_entity_evidence evidence{};
  evidence.struct_size = sizeof(evidence);
  evidence.abi_version = 227;
  evidence.evidence_status = WM_MEMORY_EVIDENCE_OBSERVED;
  evidence.association_kind = WM_MEMORY_ASSOCIATION_EXPLICIT_ID;
  evidence.entity_id = observed_entity_id;
  evidence.prior_entity_id = observed_entity_id;
  evidence.source_id = source.source_id;
  evidence.observation_tick = tick;
  evidence.evidence_hash = 1300 + tick;
  evidence.provenance_hash = 1400 + tick;
  evidence.sealing_identity = 1500 + tick;
  evidence.entity = prior.entities[observed_entity_index];
  evidence.entity.observed = 1;
  evidence.entity.persisted = 0;
  evidence.entity.lifecycle = WM_UNIFIED_ENTITY_ACTIVE;
  evidence.entity.observation_source_id = source.source_id;
  evidence.entity.last_observed_tick = tick;
  evidence.entity.position_m[0] = exact(position);

  wm_persistent_world_memory_request request{};
  request.struct_size = sizeof(request);
  request.abi_version = 227;
  request.proposal_only = 1;
  request.revision = static_cast<uint32_t>(tick);
  request.entity_evidence_count = 1;
  request.evidence_hash = 1600 + tick;
  request.update_id = 1700 + tick;
  request.provenance_hash = 1800 + tick;
  request.sealing_identity = 1900 + tick;
  request.model_id = prior.model_id;
  request.embodiment_id = prior.embodiment_id;
  request.action_space_id = prior.action_space_id;
  request.canonical_frame_id = prior.canonical_frame_id;
  request.clock_domain_id = prior.clock_domain_id;
  request.current_tick = tick;
  request.occlusion_horizon_ticks = 20;
  request.retirement_horizon_ticks = 40;
  request.prior_world = &prior;
  request.ingress = &ingress;
  request.entity_evidence = &evidence;
  request.expected_prior_world_identity = identity(&prior, sizeof(prior));
  request.expected_ingress_identity = identity(&ingress, sizeof(ingress));
  wm_persistent_world_memory_summary summary{};
  return wm_update_persistent_world_memory(&request, &output, &summary) == 0 &&
         output.complete && output.observed_entity_count == 1;
}

void fill_goal(wm_physical_goal_specification& goal, uint64_t target_entity_id) {
  std::memset(&goal, 0, sizeof(goal));
  goal.struct_size = sizeof(goal);
  goal.abi_version = 229;
  goal.proposal_only = 1;
  goal.revision = 1;
  goal.goal_kind = WM_GOAL_KIND_ENTITY_POSITION;
  goal.active_component_mask = 1;
  goal.evidence_hash = 2001;
  goal.goal_id = 2002;
  goal.provenance_hash = 2003;
  goal.target_entity_id = target_entity_id;
  goal.canonical_frame_id = kFrame;
  goal.cost_semantics_id = 2004;
  goal.target_position_m[0] = exact(kGoal);
  goal.target_position_m[1] = goal.target_position_m[2] = exact(0);
  goal.component_weights[0] = 1;
  goal.tolerance_m = kTolerance;
}

bool run_trial(uint32_t scenario, uint32_t budget, trial_trace& trace) {
  std::memset(&trace, 0, sizeof(trace));
  trace.struct_size = sizeof(trace);
  trace.scenario = scenario;
  trace.cycle_budget = budget;
  auto prior_world = std::make_unique<wm_unified_physical_world_state>();
  seed_world(*prior_world);
  const bool reach = scenario >= kReachNominal;
  const uint64_t target_entity_id = reach ? kRobot : kObject;
  const uint32_t target_entity_index = reach ? 0u : 1u;
  auto memory = std::make_unique<wm_persistent_world_memory_certificate>();
  if (!observe_and_update(*prior_world, 1, target_entity_id,
                          target_entity_index, 0, *memory)) {
    trace.termination_reason = kContractFailure;
    return false;
  }
  wm_physical_goal_specification goal{};
  fill_goal(goal, target_entity_id);
  double position = 0;

  for (uint32_t cycle = 0; cycle < budget; ++cycle) {
    const uint64_t next_tick = memory->world.observation_tick + 10;
    const double remaining = kGoal - position;
    wm_goal_velocity_candidate_specification specification{};
    specification.struct_size = sizeof(specification);
    specification.abi_version = 231;
    specification.proposal_only = 1;
    specification.revision = cycle + 1;
    specification.include_hold = 1;
    specification.include_axis_probes = 1;
    specification.include_goal_direction = 1;
    specification.evidence_hash = 2100 + cycle;
    specification.specification_id = 2200 + cycle;
    specification.provenance_hash = 2300 + cycle;
    specification.actor_entity_id = kRobot;
    specification.horizon_ticks = 10;
    specification.axis_ids[0] = kAxis;
    specification.speed_m_s = std::min(2.0, std::abs(remaining));

    wm_goal_directed_velocity_candidates_request generator_request{};
    generator_request.struct_size = sizeof(generator_request);
    generator_request.abi_version = 231;
    generator_request.proposal_only = 1;
    generator_request.revision = cycle + 1;
    generator_request.evidence_hash = 2400 + cycle;
    generator_request.generator_id = 2500 + cycle;
    generator_request.provenance_hash = 2600 + cycle;
    generator_request.sealing_identity = 2700 + cycle;
    generator_request.memory = memory.get();
    generator_request.goal = &goal;
    generator_request.specification = &specification;
    generator_request.expected_memory_identity = identity(memory.get(), sizeof(*memory));
    generator_request.expected_goal_identity = identity(&goal, sizeof(goal));
    generator_request.expected_specification_identity =
        identity(&specification, sizeof(specification));
    auto generated = std::make_unique<wm_goal_directed_velocity_candidates_certificate>();
    wm_goal_directed_velocity_candidates_summary generated_summary{};
    if (wm_generate_goal_directed_velocity_candidates(
            &generator_request, generated.get(), &generated_summary)) {
      trace.termination_reason = kContractFailure;
      return false;
    }

    wm_exact_transition_timing timing{};
    timing.struct_size = sizeof(timing);
    timing.abi_version = 128;
    timing.proposal_only = 1;
    timing.timing_revision = cycle + 1;
    timing.timing_evidence_hash = 2800 + cycle;
    timing.timing_id = 2900 + cycle;
    timing.timing_provenance_hash = 3000 + cycle;
    timing.clock_domain_id = memory->world.clock_domain_id;
    timing.before_tick = memory->world.observation_tick;
    timing.after_tick = next_tick;
    timing.seconds_numerator = 1;
    timing.ticks_denominator = 10;
    timing.elapsed_seconds_numerator = 1;
    timing.elapsed_seconds_denominator = 1;

    auto predictions = std::make_unique<wm_memory_conditioned_transition_certificate[]>(generated->candidate_count);
    auto prediction_summaries = std::make_unique<wm_memory_conditioned_transition_summary[]>(generated->candidate_count);
    auto prediction_requests = std::make_unique<wm_memory_conditioned_transition_request[]>(generated->candidate_count);
    auto self_motion =
        std::make_unique<wm_kinematic_self_motion_provider_certificate[]>(
            generated->candidate_count);
    auto self_motion_summaries =
        std::make_unique<wm_kinematic_self_motion_provider_summary[]>(
            generated->candidate_count);
    auto self_motion_requests =
        std::make_unique<wm_kinematic_self_motion_provider_request[]>(
            generated->candidate_count);
    bool prediction_failed = false;
    for (uint32_t i = 0; i < generated->candidate_count; ++i) {
      auto& request = prediction_requests[i];
      request.struct_size = sizeof(request);
      request.abi_version = 228;
      request.proposal_only = 1;
      request.revision = cycle + 1;
      request.reference_model_kind = reach
          ? WM_UNIFIED_REFERENCE_EXTERNAL_RESULT
          : WM_UNIFIED_REFERENCE_KINEMATIC_PUSH;
      request.requested_alternative_capacity = 1;
      request.causal_intervention = reach ? 0u : 1u;
      request.evidence_hash = 3100 + cycle * 20 + i;
      request.cycle_id = 3200 + cycle * 20 + i;
      request.provenance_hash = 3300 + cycle * 20 + i;
      request.sealing_identity = 3400 + cycle * 20 + i;
      request.intervention_actor_entity_id = reach ? 0 : kRobot;
      request.intervention_target_entity_id = reach ? 0 : kObject;
      request.provider_id = 3500;
      request.memory_certificate = memory.get();
      request.action = &generated->actions[i];
      request.timing = &timing;
      request.expected_memory_certificate_identity = identity(memory.get(), sizeof(*memory));
      request.expected_action_identity = identity(&generated->actions[i], sizeof(generated->actions[i]));
      request.expected_timing_identity = identity(&timing, sizeof(timing));
      if (reach) {
        auto& provider_request = self_motion_requests[i];
        provider_request.struct_size = sizeof(provider_request);
        provider_request.abi_version = 232;
        provider_request.proposal_only = 1;
        provider_request.revision = cycle + 1;
        provider_request.component_indices[0] = 0;
        provider_request.evidence_hash = 5000 + cycle * 20 + i;
        provider_request.result_id = 5100 + cycle * 20 + i;
        provider_request.provenance_hash = 5200 + cycle * 20 + i;
        provider_request.sealing_identity = 5300 + cycle * 20 + i;
        provider_request.provider_id = request.provider_id;
        provider_request.actor_entity_id = kRobot;
        provider_request.memory = memory.get();
        provider_request.action = &generated->actions[i];
        provider_request.timing = &timing;
        provider_request.expected_memory_identity =
            identity(memory.get(), sizeof(*memory));
        provider_request.expected_action_identity =
            identity(&generated->actions[i], sizeof(generated->actions[i]));
        provider_request.expected_timing_identity = identity(&timing, sizeof(timing));
        if (wm_build_kinematic_self_motion_provider(
                &provider_request, &self_motion[i], &self_motion_summaries[i])) {
          prediction_failed = true;
          continue;
        }
        request.provider_result = &self_motion[i].provider_result;
        request.expected_provider_result_identity =
            identity(request.provider_result, sizeof(*request.provider_result));
      }
      if (wm_predict_from_persistent_world_memory(&request, &predictions[i],
                                                  &prediction_summaries[i]))
        prediction_failed = true;
    }
    if (prediction_failed) {
      trace.termination_reason = kContractFailure;
      return false;
    }

    wm_goal_conditioned_minimax_action_request proposal_request{};
    proposal_request.struct_size = sizeof(proposal_request);
    proposal_request.abi_version = 229;
    proposal_request.proposal_only = 1;
    proposal_request.revision = cycle + 1;
    proposal_request.candidate_count = generated->candidate_count;
    proposal_request.evidence_hash = 3600 + cycle;
    proposal_request.proposal_id = 3700 + cycle;
    proposal_request.provenance_hash = 3800 + cycle;
    proposal_request.sealing_identity = 3900 + cycle;
    proposal_request.goal = &goal;
    proposal_request.expected_goal_identity = identity(&goal, sizeof(goal));
    for (uint32_t i = 0; i < generated->candidate_count; ++i) {
      proposal_request.candidates[i] = &predictions[i];
      proposal_request.actions[i] = &generated->actions[i];
      proposal_request.expected_candidate_identities[i] = identity(&predictions[i], sizeof(predictions[i]));
      proposal_request.expected_action_identities[i] = identity(&generated->actions[i], sizeof(generated->actions[i]));
    }
    auto proposal = std::make_unique<wm_goal_conditioned_minimax_action_certificate>();
    wm_goal_conditioned_minimax_action_summary proposal_summary{};
    if (wm_propose_goal_conditioned_minimax_action(
            &proposal_request, proposal.get(), &proposal_summary) ||
        !proposal->proposed) {
      trace.termination_reason = kContractFailure;
      return false;
    }

    const bool disturbed = scenario == kPushDisturbed ||
                           scenario == kReachDisturbed;
    const double scale = disturbed && cycle == 1 ? 0.5 : 1.0;
    position += proposal->selected_action.values[0] * scale;
    auto next_memory = std::make_unique<wm_persistent_world_memory_certificate>();
    if (!observe_and_update(memory->world, next_tick, target_entity_id,
                            target_entity_index, position, *next_memory)) {
      trace.termination_reason = kContractFailure;
      return false;
    }

    wm_observed_transition_action observed_action = proposal->selected_action;
    observed_action.source_kind = WM_TRANSITION_ACTION_VIRTUAL;
    observed_action.action_evidence_hash = 4000 + cycle;
    observed_action.action_id = 4100 + cycle;
    observed_action.action_provenance_hash = 4200 + cycle;
    wm_receding_horizon_action_outcome_evidence outcome{};
    outcome.struct_size = sizeof(outcome);
    outcome.abi_version = 230;
    outcome.proposal_only = 1;
    outcome.revision = cycle + 1;
    outcome.source_kind = WM_TRANSITION_ACTION_VIRTUAL;
    outcome.attempted = outcome.measured = outcome.completed = 1;
    outcome.evidence_hash = 4300 + cycle;
    outcome.outcome_id = 4400 + cycle;
    outcome.provenance_hash = 4500 + cycle;
    outcome.proposed_action_identity = proposal->selected_action_identity;
    outcome.observed_action_identity = identity(&observed_action, sizeof(observed_action));
    outcome.interval_start_tick = observed_action.interval_start_tick;
    outcome.interval_end_tick = observed_action.interval_end_tick;
    outcome.observed_action = &observed_action;

    wm_observed_receding_horizon_feedback_request feedback_request{};
    feedback_request.struct_size = sizeof(feedback_request);
    feedback_request.abi_version = 230;
    feedback_request.proposal_only = 1;
    feedback_request.revision = cycle + 1;
    feedback_request.evidence_hash = 4600 + cycle;
    feedback_request.feedback_id = 4700 + cycle;
    feedback_request.provenance_hash = 4800 + cycle;
    feedback_request.sealing_identity = 4900 + cycle;
    feedback_request.minimum_progress_m = 0.01;
    feedback_request.goal = &goal;
    feedback_request.proposal = proposal.get();
    feedback_request.prior_memory = memory.get();
    feedback_request.next_memory = next_memory.get();
    feedback_request.outcome = &outcome;
    feedback_request.expected_goal_identity = identity(&goal, sizeof(goal));
    feedback_request.expected_proposal_identity = identity(proposal.get(), sizeof(*proposal));
    feedback_request.expected_prior_memory_identity = identity(memory.get(), sizeof(*memory));
    feedback_request.expected_next_memory_identity = identity(next_memory.get(), sizeof(*next_memory));
    feedback_request.expected_outcome_identity = identity(&outcome, sizeof(outcome));
    wm_observed_receding_horizon_feedback_certificate feedback{};
    wm_observed_receding_horizon_feedback_summary feedback_summary{};
    if (wm_evaluate_observed_receding_horizon_feedback(
            &feedback_request, &feedback, &feedback_summary)) {
      trace.termination_reason = kContractFailure;
      return false;
    }

    auto& record = trace.cycles[cycle];
    record.prior_tick = memory->world.observation_tick;
    record.next_tick = next_tick;
    record.selected_action_id = proposal->selected_action_id;
    record.selected_candidate_id = proposal->selected_action.candidate_id;
    record.target_entity_id = target_entity_id;
    record.candidate_count = generated->candidate_count;
    record.feedback_decision = feedback.decision;
    record.replan_required = feedback.replan_required;
    record.reference_model_kind = reach
        ? WM_UNIFIED_REFERENCE_EXTERNAL_RESULT
        : WM_UNIFIED_REFERENCE_KINEMATIC_PUSH;
    record.prior_position = position - proposal->selected_action.values[0] * scale;
    record.remaining_distance = remaining;
    record.predicted_position =
        predictions[proposal->selected_candidate_index]
            .transition.alternatives[0].next_world.entities[target_entity_index]
            .position_m[0].nominal;
    record.effect_scale = scale;
    record.observed_position = position;
    trace.cycles_used = cycle + 1;
    *memory = *next_memory;
    if (feedback.decision == WM_FEEDBACK_DECISION_GOAL_REACHED) {
      trace.success = 1;
      trace.termination_reason = kReached;
      break;
    }
  }
  if (!trace.termination_reason) trace.termination_reason = kBudgetExhausted;
  trace.final_position = position;
  trace.final_error = std::abs(kGoal - position);
  trace.final_robot_position = memory->world.entities[0].position_m[0].nominal;
  trace.final_object_position = memory->world.entities[1].position_m[0].nominal;
  trace.content_identity = 0;
  trace.content_identity = identity(&trace, sizeof(trace));
  return trace.termination_reason != kContractFailure;
}
} // namespace

int main() {
  trial_trace nominal{}, nominal_replay{}, disturbed{}, disturbed_replay{};
  trial_trace limited{}, limited_replay{};
  if (!run_trial(kPushNominal, 4, nominal) ||
      !run_trial(kPushNominal, 4, nominal_replay) ||
      !run_trial(kPushDisturbed, 5, disturbed) ||
      !run_trial(kPushDisturbed, 5, disturbed_replay) ||
      !run_trial(kPushBudgetLimited, 2, limited) ||
      !run_trial(kPushBudgetLimited, 2, limited_replay))
    return 1;
  if (!nominal.success || nominal.cycles_used > 4 ||
      nominal.termination_reason != kReached || nominal.final_error > kTolerance)
    return 2;
  bool nominal_replanned = false;
  for (uint32_t i = 0; i < nominal.cycles_used; ++i)
    nominal_replanned = nominal_replanned || nominal.cycles[i].replan_required;
  if (!nominal_replanned) return 3;
  if (!disturbed.success || disturbed.cycles_used > 5 ||
      disturbed.cycles[1].effect_scale != 0.5 ||
      disturbed.final_error > kTolerance)
    return 4;
  if (limited.success || limited.termination_reason != kBudgetExhausted ||
      limited.cycles_used != 2)
    return 5;
  if (std::memcmp(&nominal, &nominal_replay, sizeof(nominal)) ||
      std::memcmp(&disturbed, &disturbed_replay, sizeof(disturbed)) ||
      std::memcmp(&limited, &limited_replay, sizeof(limited)))
    return 6;
  trial_trace reach{}, reach_replay{}, reach_disturbed{};
  trial_trace reach_disturbed_replay{}, reach_limited{}, reach_limited_replay{};
  if (!run_trial(kReachNominal, 4, reach) ||
      !run_trial(kReachNominal, 4, reach_replay) ||
      !run_trial(kReachDisturbed, 5, reach_disturbed) ||
      !run_trial(kReachDisturbed, 5, reach_disturbed_replay) ||
      !run_trial(kReachBudgetLimited, 2, reach_limited) ||
      !run_trial(kReachBudgetLimited, 2, reach_limited_replay))
    return 7;
  if (!reach.success || reach.cycles_used > 4 ||
      reach.termination_reason != kReached || reach.final_error > kTolerance)
    return 8;
  bool reach_replanned = false;
  for (uint32_t i = 0; i < reach.cycles_used; ++i) {
    reach_replanned = reach_replanned || reach.cycles[i].replan_required;
    if (reach.cycles[i].target_entity_id != kRobot ||
        reach.cycles[i].reference_model_kind !=
            WM_UNIFIED_REFERENCE_EXTERNAL_RESULT)
      return 9;
  }
  if (!reach_replanned || nominal.cycles[0].target_entity_id != kObject ||
      nominal.cycles[0].reference_model_kind !=
          WM_UNIFIED_REFERENCE_KINEMATIC_PUSH ||
      std::abs(reach.final_object_position) > 1e-12 ||
      std::abs(nominal.final_robot_position) > 1e-12)
    return 10;
  if (!reach_disturbed.success || reach_disturbed.cycles_used > 5 ||
      reach_disturbed.cycles[1].effect_scale != 0.5 ||
      reach_disturbed.final_error > kTolerance)
    return 11;
  if (reach_limited.success ||
      reach_limited.termination_reason != kBudgetExhausted ||
      reach_limited.cycles_used != 2)
    return 12;
  if (std::memcmp(&reach, &reach_replay, sizeof(reach)) ||
      std::memcmp(&reach_disturbed, &reach_disturbed_replay,
                  sizeof(reach_disturbed)) ||
      std::memcmp(&reach_limited, &reach_limited_replay,
                  sizeof(reach_limited)))
    return 13;
  std::puts("Round571 virtual push and reach closed-loop references: valid");
  return 0;
}
