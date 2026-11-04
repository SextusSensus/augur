#include "worldmodel_structured_observation_world_state_ingress.h"
#include "worldmodel_interval_dynamics_baseline.h"

#include <algorithm>
#include <cmath>
#include <cstring>
#include <iostream>

namespace {
uint64_t identity(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}

wm_observation_source_manifest source(uint64_t id) {
  wm_observation_source_manifest s{};
  s.struct_size = sizeof(s);
  s.abi_version = 196;
  s.proposal_only = 1;
  s.revision = 1;
  s.source_kind = 1;
  s.source_id = id;
  s.adapter_id = 533100 + id;
  s.schema_id = 533200;
  s.canonical_frame_id = 533300;
  s.clock_domain_id = 533400;
  s.calibration_id = 533500 + id;
  s.provenance_hash = 533600 + id;
  s.sealing_identity = 533700 + id;
  s.minimum_sequence = 1;
  s.maximum_age_ticks = 4;
  return s;
}

wm_required_world_state_channel required(uint64_t entity, uint32_t entity_kind,
                                         uint32_t quantity, uint32_t component,
                                         uint32_t unit, double drift) {
  wm_required_world_state_channel q{};
  q.struct_size = sizeof(q);
  q.abi_version = 196;
  q.entity_kind = entity_kind;
  q.quantity_kind = quantity;
  q.component_index = component;
  q.unit = unit;
  q.required = 1;
  q.entity_id = entity;
  q.maximum_drift_per_tick = drift;
  return q;
}

wm_structured_observation_sample observation(
    uint64_t source_id, const wm_required_world_state_channel &q, double lower,
    double upper, uint64_t sequence = 1, uint64_t tick = 10) {
  wm_structured_observation_sample o{};
  o.struct_size = sizeof(o);
  o.abi_version = 196;
  o.value_status = WM_OBSERVATION_VALUE_OBSERVED;
  o.entity_kind = q.entity_kind;
  o.quantity_kind = q.quantity_kind;
  o.component_index = q.component_index;
  o.unit = q.unit;
  o.source_id = source_id;
  o.sequence = sequence;
  o.observation_tick = tick;
  o.entity_id = q.entity_id;
  o.lower_bound = lower;
  o.upper_bound = upper;
  o.nominal_value = lower + (upper - lower) * .5;
  return o;
}

wm_structured_observation_ingress_request request_for(
    uint64_t embodiment, wm_observation_source_manifest *sources,
    uint32_t source_count, wm_structured_observation_sample *observations,
    uint32_t observation_count, wm_required_world_state_channel *channels,
    uint32_t channel_count) {
  wm_structured_observation_ingress_request r{};
  r.struct_size = sizeof(r);
  r.abi_version = 196;
  r.proposal_only = 1;
  r.revision = 1;
  r.source_count = source_count;
  r.observation_count = observation_count;
  r.required_channel_count = channel_count;
  r.evidence_hash = 533801;
  r.ingress_id = 533802 + embodiment;
  r.provenance_hash = 533803;
  r.sealing_identity = 533804;
  r.snapshot_id = 533805 + embodiment;
  r.live_state_identity = 533806 + embodiment;
  r.embodiment_id = embodiment;
  r.action_space_id = 533807;
  r.canonical_frame_id = 533300;
  r.clock_domain_id = 533400;
  r.current_tick = 10;
  r.sources = sources;
  r.observations = observations;
  r.required_channels = channels;
  return r;
}

bool unchanged_invalid(wm_structured_observation_ingress_request request) {
  wm_structured_observation_ingress_certificate c;
  wm_structured_observation_ingress_summary s;
  std::memset(&c, 0xA5, sizeof(c));
  std::memset(&s, 0x5A, sizeof(s));
  const auto before_c = c;
  const auto before_s = s;
  return wm_ingest_structured_observations(&request, &c, &s) != 0 &&
         std::memcmp(&c, &before_c, sizeof(c)) == 0 &&
         std::memcmp(&s, &before_s, sizeof(s)) == 0;
}

wm_exact_current_time_freshness_certificate freshness_for(
    const wm_physical_state_snapshot &snapshot) {
  wm_exact_current_time_freshness_certificate f{};
  f.struct_size = sizeof(f);
  f.abi_version = WM_EXACT_CURRENT_TIME_FRESHNESS_ABI_VERSION;
  f.accepted = 1;
  f.status = WM_EXACT_FRESHNESS_CURRENT;
  f.current = 1;
  f.freshness_revision = 1;
  f.control_mode = 1;
  f.channel_count = 1;
  f.time_unit = WM_TIMESTAMP_REPLAY_TIME_UNIT_SECOND;
  f.clock_match = 1;
  f.exact_age_verified = 1;
  f.threshold_match = 1;
  f.freshness_evidence_hash = 533900;
  f.freshness_id = 533901;
  f.freshness_provenance_hash = 533902;
  f.proposal_identity = 533903;
  f.proposal_join_id = 533904;
  f.observation_identity = 533905;
  f.observation_id = 533906;
  f.policy_identity = 533907;
  f.policy_id = 533908;
  f.candidate_id = 533909;
  f.robust_context_identity = 533910;
  f.embodiment_id = snapshot.embodiment_id;
  f.action_space_id = snapshot.action_space_id;
  f.live_state_identity = snapshot.live_state_identity;
  f.clock_domain_id = snapshot.clock_domain_id;
  f.live_sample_time = snapshot.observation_tick;
  f.current_tick = snapshot.observation_tick;
  f.seconds_numerator = 1;
  f.ticks_denominator = 100;
  f.age_seconds_denominator = 1;
  f.maximum_age_numerator = 1;
  f.maximum_age_denominator = 1;
  f.audit_dataset_id = 533911;
  f.audit_split_id = 533912;
  f.audit_partition_id = 533913;
  f.sensor_id = 533914;
  f.assumption_declaration_id = 533915;
  f.family_delta_numerator = 1;
  f.family_delta_denominator = 100;
  f.threshold_numerator = 1;
  f.threshold_denominator = 10;
  f.limiting_axis_id = 1;
  f.axis_ids[0] = 1;
  f.axis_units[0] = 1;
  f.maximum_slew_rates[0] = 1;
  f.feasible_lower[0] = -1;
  f.feasible_upper[0] = 1;
  return f;
}
} // namespace

int main() {
  wm_observation_source_manifest sources[2]{source(11), source(22)};
  wm_required_world_state_channel channels[4]{
      required(900, WM_STATE_ENTITY_ROBOT_JOINT,
               WM_STATE_QUANTITY_JOINT_POSITION, 0, WM_STATE_UNIT_RADIAN, .01),
      required(100, WM_STATE_ENTITY_OBJECT, WM_STATE_QUANTITY_OBJECT_POSITION,
               0, WM_STATE_UNIT_METER, .02),
      required(50, WM_STATE_ENTITY_CONTACT, WM_STATE_QUANTITY_CONTACT_GAP, 0,
               WM_STATE_UNIT_METER, .005),
      required(100, WM_STATE_ENTITY_OBJECT,
               WM_STATE_QUANTITY_OBJECT_ORIENTATION, 3,
               WM_STATE_UNIT_DIMENSIONLESS, .001)};
  wm_structured_observation_sample observations[8]{
      observation(11, channels[0], .9, 1.1),
      observation(22, channels[0], 1.0, 1.2),
      observation(11, channels[1], 2.0, 2.4),
      observation(22, channels[1], 2.1, 2.3),
      observation(11, channels[2], .01, .03),
      observation(22, channels[2], .015, .025),
      observation(11, channels[3], .98, 1.0),
      observation(22, channels[3], .99, 1.0)};
  auto robot_request = request_for(1, sources, 2, observations, 8, channels, 4);
  wm_structured_observation_ingress_certificate robot{};
  wm_structured_observation_ingress_summary robot_summary{};
  const bool robot_ok =
      wm_ingest_structured_observations(&robot_request, &robot,
                                        &robot_summary) == 0 &&
      robot.complete && robot.observed_count == 4 &&
      robot.snapshot.channels[0].lower_bound == 1.0 &&
      robot.snapshot.channels[0].upper_bound == 1.1 &&
      !robot.controller_authorized && !robot.execution_authorized &&
      !robot.image_processing_used && !robot.video_processing_used &&
      !robot.world_generation_used;

  const auto freshness = freshness_for(robot.snapshot);
  wm_physical_state_snapshot_binding_request binding_request{};
  binding_request.struct_size = sizeof(binding_request);
  binding_request.abi_version =
      WM_PHYSICAL_STATE_SNAPSHOT_BINDING_ABI_VERSION;
  binding_request.proposal_only = 1;
  binding_request.binding_revision = 1;
  binding_request.binding_evidence_hash = 533920;
  binding_request.binding_id = 533921;
  binding_request.binding_provenance_hash = 533922;
  binding_request.expected_freshness_identity =
      identity(&freshness, sizeof(freshness));
  binding_request.expected_snapshot_identity =
      identity(&robot.snapshot, sizeof(robot.snapshot));
  binding_request.freshness = &freshness;
  binding_request.snapshot = &robot.snapshot;
  wm_physical_state_snapshot_binding_certificate bound{};
  wm_physical_state_snapshot_binding_summary bound_summary{};
  const bool downstream_binding_ok =
      wm_bind_physical_state_snapshot(&binding_request, &bound,
                                      &bound_summary) == 0 &&
      bound.current && bound.state_channel_count == robot.channel_count &&
      bound.joint_channel_count == 1 && bound.object_channel_count == 2 &&
      bound.contact_channel_count == 1;

  wm_structured_observation_sample after_observations[8]{};
  std::memcpy(after_observations, observations, sizeof(observations));
  for (auto &sample : after_observations) {
    sample.sequence = 2;
    sample.observation_tick = 20;
  }
  auto after_request =
      request_for(1, sources, 2, after_observations, 8, channels, 4);
  after_request.current_tick = 20;
  after_request.ingress_id += 1000;
  after_request.snapshot_id += 1000;
  after_request.live_state_identity += 1000;
  wm_structured_observation_ingress_certificate after_state{};
  wm_structured_observation_ingress_summary after_summary{};
  const bool after_ingress_ok =
      wm_ingest_structured_observations(&after_request, &after_state,
                                        &after_summary) == 0 &&
      after_state.complete;
  const auto after_freshness = freshness_for(after_state.snapshot);
  auto after_binding_request = binding_request;
  after_binding_request.binding_evidence_hash += 1000;
  after_binding_request.binding_id += 1000;
  after_binding_request.binding_provenance_hash += 1000;
  after_binding_request.expected_freshness_identity =
      identity(&after_freshness, sizeof(after_freshness));
  after_binding_request.expected_snapshot_identity =
      identity(&after_state.snapshot, sizeof(after_state.snapshot));
  after_binding_request.freshness = &after_freshness;
  after_binding_request.snapshot = &after_state.snapshot;
  wm_physical_state_snapshot_binding_certificate after_bound{};
  wm_physical_state_snapshot_binding_summary after_bound_summary{};
  const bool after_binding_ok =
      after_ingress_ok &&
      wm_bind_physical_state_snapshot(&after_binding_request, &after_bound,
                                      &after_bound_summary) == 0 &&
      after_bound.current;

  wm_observed_transition_action action{};
  action.struct_size = sizeof(action);
  action.abi_version = WM_PHYSICAL_TRANSITION_SAMPLE_ABI_VERSION;
  action.proposal_only = 1;
  action.action_revision = 1;
  action.source_kind = WM_TRANSITION_ACTION_COMMANDED;
  action.channel_count = 1;
  action.action_evidence_hash = 533930;
  action.action_id = 533931;
  action.action_provenance_hash = 533932;
  action.candidate_id = bound.candidate_id;
  action.embodiment_id = bound.embodiment_id;
  action.action_space_id = bound.action_space_id;
  action.clock_domain_id = bound.clock_domain_id;
  action.interval_start_tick = bound.observation_tick;
  action.interval_end_tick = after_bound.observation_tick;
  action.axis_ids[0] = bound.action_axis_ids[0];
  action.axis_units[0] = bound.action_axis_units[0];
  action.values[0] = bound.proposed_values[0];
  action.lower_bounds[0] = bound.feasible_lower[0];
  action.upper_bounds[0] = bound.feasible_upper[0];

  wm_exact_transition_timing timing{};
  timing.struct_size = sizeof(timing);
  timing.abi_version = WM_PHYSICAL_TRANSITION_SAMPLE_ABI_VERSION;
  timing.proposal_only = 1;
  timing.timing_revision = 1;
  timing.timing_evidence_hash = 533933;
  timing.timing_id = 533934;
  timing.timing_provenance_hash = 533935;
  timing.clock_domain_id = bound.clock_domain_id;
  timing.before_tick = bound.observation_tick;
  timing.after_tick = after_bound.observation_tick;
  timing.seconds_numerator = 1;
  timing.ticks_denominator = 100;
  timing.elapsed_seconds_numerator = 1;
  timing.elapsed_seconds_denominator = 10;

  wm_physical_transition_sample_request transition_request{};
  transition_request.struct_size = sizeof(transition_request);
  transition_request.abi_version = WM_PHYSICAL_TRANSITION_SAMPLE_ABI_VERSION;
  transition_request.proposal_only = 1;
  transition_request.sample_revision = 1;
  transition_request.sample_evidence_hash = 533936;
  transition_request.sample_id = 533937;
  transition_request.sample_provenance_hash = 533938;
  transition_request.expected_before_identity = identity(&bound, sizeof(bound));
  transition_request.expected_after_identity =
      identity(&after_bound, sizeof(after_bound));
  transition_request.expected_action_identity = identity(&action, sizeof(action));
  transition_request.expected_timing_identity = identity(&timing, sizeof(timing));
  transition_request.before = &bound;
  transition_request.after = &after_bound;
  transition_request.action = &action;
  transition_request.timing = &timing;
  wm_physical_transition_sample_certificate transition{};
  wm_physical_transition_sample_summary transition_summary{};
  const bool downstream_transition_ok =
      after_binding_ok &&
      wm_build_physical_transition_sample(&transition_request, &transition,
                                          &transition_summary) == 0 &&
      transition.valid && transition.state_channel_count == 4 &&
      transition.before_tick == 10 && transition.after_tick == 20;

  wm_exact_prediction_horizon horizon{};
  horizon.struct_size = sizeof(horizon);
  horizon.abi_version = WM_INTERVAL_DYNAMICS_BASELINE_ABI_VERSION;
  horizon.proposal_only = 1;
  horizon.horizon_revision = 1;
  horizon.horizon_evidence_hash = 533940;
  horizon.horizon_id = 533941;
  horizon.horizon_provenance_hash = 533942;
  horizon.seconds_numerator = 1;
  horizon.seconds_denominator = 10;
  wm_interval_dynamics_baseline_request prediction_request{};
  prediction_request.struct_size = sizeof(prediction_request);
  prediction_request.abi_version = WM_INTERVAL_DYNAMICS_BASELINE_ABI_VERSION;
  prediction_request.proposal_only = 1;
  prediction_request.model_revision = 1;
  prediction_request.model_evidence_hash = 533943;
  prediction_request.model_id = 533944;
  prediction_request.model_provenance_hash = 533945;
  prediction_request.expected_transition_identity =
      identity(&transition, sizeof(transition));
  prediction_request.expected_horizon_identity =
      identity(&horizon, sizeof(horizon));
  prediction_request.transition = &transition;
  prediction_request.horizon = &horizon;
  wm_interval_dynamics_baseline_certificate prediction{};
  wm_interval_dynamics_baseline_summary prediction_summary{};
  const bool downstream_prediction_ok =
      downstream_transition_ok &&
      wm_predict_interval_dynamics_baseline(
          &prediction_request, &prediction, &prediction_summary) == 0 &&
      prediction.predicted && prediction.state_channel_count == 4 &&
      prediction.continuous_channel_count == 4 &&
      !prediction.causal_identification_proven &&
      !prediction.multistep_stability_proven;

  std::reverse(std::begin(sources), std::end(sources));
  std::reverse(std::begin(observations), std::end(observations));
  auto permuted_request =
      request_for(1, sources, 2, observations, 8, channels, 4);
  wm_structured_observation_ingress_certificate permuted{};
  wm_structured_observation_ingress_summary permuted_summary{};
  const bool permutation_ok =
      wm_ingest_structured_observations(&permuted_request, &permuted,
                                        &permuted_summary) == 0 &&
      std::memcmp(&robot, &permuted, sizeof(robot)) == 0 &&
      std::memcmp(&robot_summary, &permuted_summary, sizeof(robot_summary)) ==
          0;

  auto virtual_request = permuted_request;
  virtual_request.embodiment_id = 2;
  virtual_request.ingress_id += 100;
  virtual_request.snapshot_id += 100;
  virtual_request.live_state_identity += 100;
  wm_structured_observation_ingress_certificate virtual_state{};
  wm_structured_observation_ingress_summary virtual_summary{};
  const bool virtual_ok =
      wm_ingest_structured_observations(&virtual_request, &virtual_state,
                                        &virtual_summary) == 0 &&
      virtual_state.complete && virtual_state.snapshot.embodiment_id == 2 &&
      virtual_state.snapshot.channel_count == robot.snapshot.channel_count;

  wm_structured_observation_sample conflict_observations[8]{};
  std::memcpy(conflict_observations, observations, sizeof(observations));
  conflict_observations[0].lower_bound = 4.0;
  conflict_observations[0].upper_bound = 4.2;
  conflict_observations[0].nominal_value = 4.1;
  auto conflict_request = request_for(1, sources, 2, conflict_observations, 8,
                                      channels, 4);
  wm_structured_observation_ingress_certificate conflict{};
  wm_structured_observation_ingress_summary conflict_summary{};
  const bool conflict_ok =
      wm_ingest_structured_observations(&conflict_request, &conflict,
                                        &conflict_summary) == 0 &&
      conflict.abstained && conflict.conflicting_count == 1 &&
      conflict.abstention_reason == WM_WORLD_STATE_INGRESS_ABSTAIN_CONFLICT;

  auto persistent_request =
      request_for(1, sources, 2, nullptr, 0, channels, 4);
  persistent_request.current_tick = 12;
  persistent_request.prior_snapshot = &robot.snapshot;
  persistent_request.expected_prior_snapshot_identity =
      identity(&robot.snapshot, sizeof(robot.snapshot));
  persistent_request.maximum_persistence_ticks = 3;
  wm_structured_observation_ingress_certificate persistent{};
  wm_structured_observation_ingress_summary persistent_summary{};
  const bool persistence_ok =
      wm_ingest_structured_observations(&persistent_request, &persistent,
                                        &persistent_summary) == 0 &&
      persistent.complete && persistent.persisted_count == 4 &&
      std::fabs(persistent.snapshot.channels[0].lower_bound - .98) < 1e-12 &&
      std::fabs(persistent.snapshot.channels[0].upper_bound - 1.12) < 1e-12;

  auto missing_request =
      request_for(1, sources, 2, nullptr, 0, channels, 4);
  wm_structured_observation_ingress_certificate missing{};
  wm_structured_observation_ingress_summary missing_summary{};
  const bool missing_ok =
      wm_ingest_structured_observations(&missing_request, &missing,
                                        &missing_summary) == 0 &&
      missing.abstained && missing.missing_count == 4 &&
      missing.abstention_reason == WM_WORLD_STATE_INGRESS_ABSTAIN_MISSING;

  wm_observation_source_manifest duplicate_sources[2]{};
  std::memcpy(duplicate_sources, sources, sizeof(sources));
  duplicate_sources[1].source_id = duplicate_sources[0].source_id;
  auto invalid_request = request_for(1, duplicate_sources, 2, observations, 8,
                                     channels, 4);
  const bool invalid_ok = unchanged_invalid(invalid_request);

  auto stale_sequence_request = permuted_request;
  wm_structured_observation_sample stale_observations[8]{};
  std::memcpy(stale_observations, observations, sizeof(observations));
  stale_observations[0].sequence = 0;
  stale_sequence_request.observations = stale_observations;
  const bool stale_sequence_ok = unchanged_invalid(stale_sequence_request);

  auto wrong_frame_request = permuted_request;
  wm_observation_source_manifest wrong_frame_sources[2]{};
  std::memcpy(wrong_frame_sources, sources, sizeof(sources));
  wrong_frame_sources[0].canonical_frame_id += 1;
  wrong_frame_request.sources = wrong_frame_sources;
  const bool wrong_frame_ok = unchanged_invalid(wrong_frame_request);

  auto wrong_unit_request = permuted_request;
  wm_required_world_state_channel wrong_unit_channels[4]{};
  std::memcpy(wrong_unit_channels, channels, sizeof(channels));
  wrong_unit_channels[0].unit = WM_STATE_UNIT_METER;
  wrong_unit_request.required_channels = wrong_unit_channels;
  const bool wrong_unit_ok = unchanged_invalid(wrong_unit_request);

  auto over_capacity_request = permuted_request;
  over_capacity_request.observation_count = WM_MAX_STRUCTURED_OBSERVATIONS + 1;
  const bool capacity_ok = unchanged_invalid(over_capacity_request);

  auto bad_prior = robot.snapshot;
  bad_prior.channels[0].reserved0 = 1;
  auto bad_prior_request = persistent_request;
  bad_prior_request.prior_snapshot = &bad_prior;
  bad_prior_request.expected_prior_snapshot_identity =
      identity(&bad_prior, sizeof(bad_prior));
  const bool prior_validation_ok = unchanged_invalid(bad_prior_request);

  wm_structured_observation_ingress_certificate alias_certificate;
  std::memset(&alias_certificate, 0xA5, sizeof(alias_certificate));
  const auto alias_before = alias_certificate;
  const bool alias_ok =
      wm_ingest_structured_observations(
          &permuted_request, &alias_certificate,
          reinterpret_cast<wm_structured_observation_ingress_summary *>(
              &alias_certificate)) != 0 &&
      std::memcmp(&alias_certificate, &alias_before,
                  sizeof(alias_certificate)) == 0;

  const bool pass = robot_ok && downstream_binding_ok &&
                    downstream_transition_ok && downstream_prediction_ok &&
                    permutation_ok && virtual_ok && conflict_ok &&
                    persistence_ok && missing_ok && invalid_ok &&
                    stale_sequence_ok && wrong_frame_ok && wrong_unit_ok &&
                    capacity_ok && prior_validation_ok && alias_ok;
  std::cout << "{\"result\":\"" << (pass ? "PASS" : "FAIL")
            << "\",\"robot_complete\":" << robot_ok
            << ",\"downstream_binding\":" << downstream_binding_ok
            << ",\"downstream_transition\":" << downstream_transition_ok
            << ",\"downstream_prediction\":" << downstream_prediction_ok
            << ",\"virtual_complete\":" << virtual_ok
            << ",\"permutation_invariant\":" << permutation_ok
            << ",\"conflict_abstained\":" << conflict_ok
            << ",\"bounded_persistence\":" << persistence_ok
            << ",\"missing_abstained\":" << missing_ok
            << ",\"invalid_output_unchanged\":" << invalid_ok
            << ",\"stale_sequence_rejected\":" << stale_sequence_ok
            << ",\"frame_mismatch_rejected\":" << wrong_frame_ok
            << ",\"unit_mismatch_rejected\":" << wrong_unit_ok
            << ",\"capacity_rejected\":" << capacity_ok
            << ",\"invalid_prior_rejected\":" << prior_validation_ok
            << ",\"alias_rejected\":" << alias_ok << "}\n";
  return pass ? 0 : 1;
}
