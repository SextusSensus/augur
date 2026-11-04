#include "worldmodel_canonical_provider_state_tensor.h"

#include <algorithm>
#include <cmath>
#include <cstring>
#include <iostream>

namespace {
uint64_t identity(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}

wm_observation_source_manifest source() {
  wm_observation_source_manifest s{};
  s.struct_size = sizeof(s);
  s.abi_version = 196;
  s.proposal_only = 1;
  s.revision = 1;
  s.source_kind = 1;
  s.source_id = 53401;
  s.adapter_id = 53402;
  s.schema_id = 53403;
  s.canonical_frame_id = 53404;
  s.clock_domain_id = 53405;
  s.calibration_id = 53406;
  s.provenance_hash = 53407;
  s.sealing_identity = 53408;
  s.minimum_sequence = 1;
  s.maximum_age_ticks = 2;
  return s;
}

wm_required_world_state_channel required(uint64_t id, uint32_t entity,
                                         uint32_t quantity, uint32_t component,
                                         uint32_t unit) {
  wm_required_world_state_channel q{};
  q.struct_size = sizeof(q);
  q.abi_version = 196;
  q.entity_kind = entity;
  q.quantity_kind = quantity;
  q.component_index = component;
  q.unit = unit;
  q.required = 1;
  q.entity_id = id;
  q.maximum_drift_per_tick = .01;
  return q;
}

wm_structured_observation_sample observation(
    const wm_required_world_state_channel &q, double lo, double hi) {
  wm_structured_observation_sample o{};
  o.struct_size = sizeof(o);
  o.abi_version = 196;
  o.value_status = WM_OBSERVATION_VALUE_OBSERVED;
  o.entity_kind = q.entity_kind;
  o.quantity_kind = q.quantity_kind;
  o.component_index = q.component_index;
  o.unit = q.unit;
  o.source_id = 53401;
  o.sequence = 1;
  o.observation_tick = 10;
  o.entity_id = q.entity_id;
  o.nominal_value = lo + (hi - lo) * .5;
  o.lower_bound = lo;
  o.upper_bound = hi;
  return o;
}

wm_structured_observation_ingress_request ingress_request(
    uint64_t embodiment, wm_observation_source_manifest *s,
    wm_structured_observation_sample *o, uint32_t observation_count,
    wm_required_world_state_channel *q) {
  wm_structured_observation_ingress_request r{};
  r.struct_size = sizeof(r);
  r.abi_version = 196;
  r.proposal_only = 1;
  r.revision = 1;
  r.source_count = 1;
  r.observation_count = observation_count;
  r.required_channel_count = 2;
  r.evidence_hash = 53410;
  r.ingress_id = 53411 + embodiment;
  r.provenance_hash = 53412;
  r.sealing_identity = 53413;
  r.snapshot_id = 53414 + embodiment;
  r.live_state_identity = 53415 + embodiment;
  r.embodiment_id = embodiment;
  r.action_space_id = 53416;
  r.canonical_frame_id = 53404;
  r.clock_domain_id = 53405;
  r.current_tick = 10;
  r.sources = s;
  r.observations = o;
  r.required_channels = q;
  return r;
}

wm_provider_state_feature_mapping feature(
    uint32_t index, uint32_t statistic,
    const wm_required_world_state_channel &q, double offset, double scale) {
  wm_provider_state_feature_mapping f{};
  f.struct_size = sizeof(f);
  f.abi_version = 197;
  f.tensor_index = index;
  f.statistic = statistic;
  f.entity_kind = q.entity_kind;
  f.quantity_kind = q.quantity_kind;
  f.component_index = q.component_index;
  f.unit = q.unit;
  f.entity_id = q.entity_id;
  f.offset = offset;
  f.scale = scale;
  return f;
}

wm_provider_state_tensor_schema schema_for(
    const wm_required_world_state_channel &q) {
  wm_provider_state_tensor_schema s{};
  s.struct_size = sizeof(s);
  s.abi_version = 197;
  s.proposal_only = 1;
  s.revision = 1;
  s.state_dimension = 4;
  s.memory_dimension = 2;
  s.numerical_mode = WM_OFFLINE_INFERENCE_NUMERICAL_BINARY64;
  s.tensor_layout = WM_OFFLINE_INFERENCE_LAYOUT_DENSE_ROW_MAJOR;
  s.missing_data_policy = WM_ADAPTER_MISSING_REJECT;
  s.evidence_hash = 53420;
  s.schema_id = 53421;
  s.provenance_hash = 53422;
  s.sealing_identity = 53423;
  s.features[0] = feature(0, WM_PROVIDER_STATE_STATISTIC_NOMINAL, q, 1, 2);
  s.features[1] = feature(1, WM_PROVIDER_STATE_STATISTIC_LOWER, q, 0, 1);
  s.features[2] = feature(2, WM_PROVIDER_STATE_STATISTIC_UPPER, q, 0, 1);
  s.features[3] = feature(3, WM_PROVIDER_STATE_STATISTIC_WIDTH, q, 0, 10);
  return s;
}

wm_canonical_provider_state_tensor_request tensor_request(
    const wm_structured_observation_ingress_certificate *ingress,
    const wm_provider_state_tensor_schema *schema) {
  wm_canonical_provider_state_tensor_request q{};
  q.struct_size = sizeof(q);
  q.abi_version = 197;
  q.proposal_only = 1;
  q.revision = 1;
  q.step_index = 3;
  q.evidence_hash = 53430;
  q.materialization_id = 53431;
  q.provenance_hash = 53432;
  q.expected_ingress_identity = identity(ingress, sizeof(*ingress));
  q.expected_schema_identity = identity(schema, sizeof(*schema));
  q.ingress = ingress;
  q.schema = schema;
  q.memory_in[0] = .25;
  q.memory_in[1] = -.5;
  return q;
}

bool unchanged_invalid(wm_canonical_provider_state_tensor_request q) {
  wm_canonical_provider_state_tensor_certificate c;
  wm_canonical_provider_state_tensor_summary s;
  std::memset(&c, 0xA5, sizeof(c));
  std::memset(&s, 0x5A, sizeof(s));
  const auto before_c = c;
  const auto before_s = s;
  return wm_materialize_canonical_provider_state_tensor(&q, &c, &s) != 0 &&
         std::memcmp(&c, &before_c, sizeof(c)) == 0 &&
         std::memcmp(&s, &before_s, sizeof(s)) == 0;
}
} // namespace

int main() {
  auto src = source();
  wm_required_world_state_channel channels[2]{
      required(900, WM_STATE_ENTITY_ROBOT_JOINT,
               WM_STATE_QUANTITY_JOINT_POSITION, 0, WM_STATE_UNIT_RADIAN),
      required(100, WM_STATE_ENTITY_OBJECT, WM_STATE_QUANTITY_OBJECT_POSITION,
               0, WM_STATE_UNIT_METER)};
  wm_structured_observation_sample observations[2]{
      observation(channels[0], .9, 1.1),
      observation(channels[1], 2.0, 2.2)};
  auto robot_request = ingress_request(1, &src, observations, 2, channels);
  wm_structured_observation_ingress_certificate robot{};
  wm_structured_observation_ingress_summary robot_summary{};
  const bool ingress_ok =
      wm_ingest_structured_observations(&robot_request, &robot,
                                        &robot_summary) == 0 &&
      robot.complete;
  auto schema = schema_for(channels[0]);
  auto request = tensor_request(&robot, &schema);
  wm_canonical_provider_state_tensor_certificate tensor{};
  wm_canonical_provider_state_tensor_summary tensor_summary{};
  const bool robot_ok =
      ingress_ok &&
      wm_materialize_canonical_provider_state_tensor(
          &request, &tensor, &tensor_summary) == 0 &&
      tensor.materialized && tensor.mapped_feature_count == 4 &&
      tensor.provider_input.state_dimension == 4 &&
      tensor.provider_input.canonical_state[0] == 0 &&
      tensor.provider_input.canonical_state[1] == .9 &&
      tensor.provider_input.canonical_state[2] == 1.1 &&
      std::fabs(tensor.provider_input.canonical_state[3] - 2.0) < 1e-12 &&
      tensor.provider_input.memory_in[0] == .25 &&
      !tensor.feature_sufficiency_proven && !tensor.controller_authorized;

  std::reverse(std::begin(observations), std::end(observations));
  auto permuted_request = ingress_request(1, &src, observations, 2, channels);
  wm_structured_observation_ingress_certificate permuted{};
  wm_structured_observation_ingress_summary permuted_summary{};
  wm_ingest_structured_observations(&permuted_request, &permuted,
                                    &permuted_summary);
  auto permuted_tensor_request = tensor_request(&permuted, &schema);
  wm_canonical_provider_state_tensor_certificate permuted_tensor{};
  wm_canonical_provider_state_tensor_summary permuted_tensor_summary{};
  const bool permutation_ok =
      wm_materialize_canonical_provider_state_tensor(
          &permuted_tensor_request, &permuted_tensor,
          &permuted_tensor_summary) == 0 &&
      std::memcmp(&tensor.provider_input, &permuted_tensor.provider_input,
                  sizeof(tensor.provider_input)) == 0;

  auto virtual_ingress_request = permuted_request;
  virtual_ingress_request.embodiment_id = 2;
  virtual_ingress_request.ingress_id += 100;
  virtual_ingress_request.snapshot_id += 100;
  virtual_ingress_request.live_state_identity += 100;
  wm_structured_observation_ingress_certificate virtual_ingress{};
  wm_structured_observation_ingress_summary virtual_ingress_summary{};
  wm_ingest_structured_observations(&virtual_ingress_request, &virtual_ingress,
                                    &virtual_ingress_summary);
  auto virtual_request = tensor_request(&virtual_ingress, &schema);
  wm_canonical_provider_state_tensor_certificate virtual_tensor{};
  wm_canonical_provider_state_tensor_summary virtual_summary{};
  const bool virtual_ok =
      wm_materialize_canonical_provider_state_tensor(
          &virtual_request, &virtual_tensor, &virtual_summary) == 0 &&
      virtual_tensor.materialized &&
      std::memcmp(&tensor.provider_input, &virtual_tensor.provider_input,
                  sizeof(tensor.provider_input)) == 0;

  auto missing_schema = schema;
  missing_schema.features[0].entity_id = 999;
  auto missing_request = tensor_request(&robot, &missing_schema);
  wm_canonical_provider_state_tensor_certificate missing{};
  wm_canonical_provider_state_tensor_summary missing_summary{};
  const bool missing_ok =
      wm_materialize_canonical_provider_state_tensor(
          &missing_request, &missing, &missing_summary) == 0 &&
      missing.abstained &&
      missing.abstention_reason == WM_PROVIDER_STATE_TENSOR_ABSTAIN_CHANNEL;

  auto incomplete_ingress_request =
      ingress_request(1, &src, observations, 1, channels);
  wm_structured_observation_ingress_certificate incomplete{};
  wm_structured_observation_ingress_summary incomplete_summary{};
  wm_ingest_structured_observations(&incomplete_ingress_request, &incomplete,
                                    &incomplete_summary);
  auto incomplete_request = tensor_request(&incomplete, &schema);
  wm_canonical_provider_state_tensor_certificate incomplete_tensor{};
  wm_canonical_provider_state_tensor_summary incomplete_tensor_summary{};
  const bool incomplete_ok =
      wm_materialize_canonical_provider_state_tensor(
          &incomplete_request, &incomplete_tensor,
          &incomplete_tensor_summary) == 0 &&
      incomplete_tensor.abstained &&
      incomplete_tensor.abstention_reason ==
          WM_PROVIDER_STATE_TENSOR_ABSTAIN_INGRESS;

  auto duplicate_schema = schema;
  duplicate_schema.features[1] = duplicate_schema.features[0];
  duplicate_schema.features[1].tensor_index = 1;
  auto invalid_request = tensor_request(&robot, &duplicate_schema);
  const bool invalid_ok = unchanged_invalid(invalid_request);

  auto zero_scale_schema = schema;
  zero_scale_schema.features[0].scale = 0;
  const bool zero_scale_ok =
      unchanged_invalid(tensor_request(&robot, &zero_scale_schema));

  auto unused_schema = schema;
  unused_schema.features[7].entity_id = 1;
  const bool unused_field_ok =
      unchanged_invalid(tensor_request(&robot, &unused_schema));

  auto capacity_schema = schema;
  capacity_schema.state_dimension = WM_OFFLINE_INFERENCE_MAX_VALUES + 1;
  const bool capacity_ok =
      unchanged_invalid(tensor_request(&robot, &capacity_schema));

  auto identity_request = request;
  identity_request.expected_schema_identity += 1;
  const bool identity_ok = unchanged_invalid(identity_request);

  auto memory_request = request;
  memory_request.memory_in[7] = 1;
  const bool memory_ok = unchanged_invalid(memory_request);

  wm_canonical_provider_state_tensor_certificate alias_certificate;
  std::memset(&alias_certificate, 0xA5, sizeof(alias_certificate));
  const auto alias_before = alias_certificate;
  const bool alias_ok =
      wm_materialize_canonical_provider_state_tensor(
          &request, &alias_certificate,
          reinterpret_cast<wm_canonical_provider_state_tensor_summary *>(
              &alias_certificate)) != 0 &&
      std::memcmp(&alias_certificate, &alias_before,
                  sizeof(alias_certificate)) == 0;

  const bool pass = robot_ok && permutation_ok && virtual_ok && missing_ok &&
                    incomplete_ok && invalid_ok && zero_scale_ok &&
                    unused_field_ok && capacity_ok && identity_ok && memory_ok &&
                    alias_ok;
  std::cout << "{\"result\":\"" << (pass ? "PASS" : "FAIL")
            << "\",\"robot_materialized\":" << robot_ok
            << ",\"virtual_materialized\":" << virtual_ok
            << ",\"permutation_invariant\":" << permutation_ok
            << ",\"missing_channel_abstained\":" << missing_ok
            << ",\"incomplete_ingress_abstained\":" << incomplete_ok
            << ",\"invalid_output_unchanged\":" << invalid_ok
            << ",\"zero_scale_rejected\":" << zero_scale_ok
            << ",\"unused_field_rejected\":" << unused_field_ok
            << ",\"capacity_rejected\":" << capacity_ok
            << ",\"identity_mismatch_rejected\":" << identity_ok
            << ",\"unused_memory_rejected\":" << memory_ok
            << ",\"alias_rejected\":" << alias_ok << "}\n";
  return pass ? 0 : 1;
}
