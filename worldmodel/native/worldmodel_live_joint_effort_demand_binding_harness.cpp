#include "worldmodel_live_joint_effort_demand_binding.h"

#include <cstdio>
#include <cstdlib>
#include <cstring>

#define CHECK(x) do { if (!(x)) { std::fprintf(stderr, "CHECK failed at line %d: %s\n", __LINE__, #x); std::abort(); } } while (false)

namespace {
uint64_t id(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}

struct Fixture {
  wm_live_action_dimensional_semantics_certificate dimensions{};
  wm_live_action_state_semantic_binding_certificate binding{};
  wm_live_embodiment_action_certificate materialization{};
  wm_authenticated_live_provider_inference_certificate inference{};
  wm_canonical_live_action_schema schema{};
  wm_structured_observation_ingress_certificate ingress{};
  wm_live_joint_effort_demand_binding_request request{};

  explicit Fixture(uint32_t target_class = WM_ADAPTER_TARGET_ROBOT) {
    const uint32_t source_to_target[2] = {1, 0};
    const uint32_t effort_units[2] = {WM_LIVE_ACTION_SI_UNIT_NEWTON_METER,
                                      WM_LIVE_ACTION_SI_UNIT_NEWTON};
    const uint32_t dimension_kinds[2] = {WM_LIVE_ACTION_DIMENSION_TORQUE,
                                         WM_LIVE_ACTION_DIMENSION_FORCE};
    const uint64_t joints[2] = {100, 101};

    schema.struct_size = sizeof(schema); schema.abi_version = 198;
    schema.proposal_only = 1; schema.revision = 1; schema.action_dimension = 2;
    schema.numerical_mode = 1; schema.tensor_layout = 1; schema.evidence_hash = 1;
    schema.schema_id = 2; schema.provenance_hash = 3; schema.sealing_identity = 4;
    inference.struct_size = sizeof(inference); inference.abi_version = 198;
    inference.accepted = 1; inference.status = WM_LIVE_INFERENCE_COMPLETE;
    inference.complete = 1; inference.revision = 1; inference.target_class = target_class;
    inference.tensor_valid = 1; inference.action_schema_valid = 1; inference.binding_valid = 1;
    inference.exact_worker_used = 1; inference.worker_launched = 1; inference.request_sent = 1;
    inference.response_received = 1; inference.sequence_valid = 1; inference.length_valid = 1;
    inference.digest_valid = 1; inference.canaries_valid = 1; inference.dimensions_valid = 1;
    inference.finite_result = 1; inference.canonical_unused_zero = 1;
    inference.worker_exited = 1; inference.worker_reaped = 1;
    inference.resources_accounted = 1; inference.lock_closed_exactly_once = 1;
    inference.proposal_only = 1; inference.evidence_hash = 10; inference.inference_id = 11;
    inference.provenance_hash = 12;
    inference.proposal.struct_size = sizeof(inference.proposal);
    inference.proposal.action_dimension = 2; inference.proposal.canonical_action[0] = 3.0;
    inference.proposal.canonical_action[1] = 4.0;
    materialization.struct_size = sizeof(materialization); materialization.abi_version = 199;
    materialization.accepted = 1; materialization.status = WM_LIVE_EMBODIMENT_ACTION_MATERIALIZED;
    materialization.materialized = 1; materialization.revision = 1;
    materialization.target_class = target_class; materialization.action_dimension = 2;
    materialization.adapter_conformant = 1; materialization.mapping_bijective = 1;
    materialization.finite_values = 1; materialization.bounds_respected = 1;
    materialization.proposal_only = 1; materialization.evidence_hash = 20;
    materialization.materialization_id = 21; materialization.provenance_hash = 22;
    materialization.embodiment_id = 30; materialization.action_space_id = 31;
    materialization.target_action_schema_identity = 32;
    binding.struct_size = sizeof(binding); binding.abi_version = 202; binding.accepted = 1;
    binding.status = WM_LIVE_ACTION_STATE_SEMANTICS_BOUND; binding.bound = 1;
    binding.revision = 1; binding.target_class = target_class; binding.action_dimension = 2;
    binding.no_standard_analog_count = 2; binding.lineage_valid = 1;
    binding.mapping_valid = 1; binding.state_semantics_valid = 1; binding.finite_transform = 1;
    binding.proposal_only = 1; binding.evidence_hash = 40; binding.binding_id = 41;
    binding.provenance_hash = 42; binding.materialization_id = 21;
    binding.embodiment_id = 30; binding.action_space_id = 31;
    dimensions.struct_size = sizeof(dimensions); dimensions.abi_version = 204;
    dimensions.accepted = 1; dimensions.status = WM_LIVE_ACTION_DIMENSIONS_BOUND;
    dimensions.bound = 1; dimensions.revision = 1; dimensions.target_class = target_class;
    dimensions.action_dimension = 2; dimensions.descriptor_count = 2;
    dimensions.lineage_valid = 1; dimensions.registry_valid = 1;
    dimensions.action_dimension_valid = 1; dimensions.state_dimension_valid = 1;
    dimensions.proposal_only = 1; dimensions.evidence_hash = 50;
    dimensions.semantics_id = 51; dimensions.provenance_hash = 52;
    dimensions.embodiment_id = 30; dimensions.action_space_id = 31;
    ingress.struct_size = sizeof(ingress); ingress.abi_version = 196; ingress.accepted = 1;
    ingress.status = WM_WORLD_STATE_INGRESS_COMPLETE; ingress.complete = 1;
    ingress.revision = 1; ingress.source_count = 1; ingress.observation_count = 2;
    ingress.channel_count = 2; ingress.observed_count = 2; ingress.canonical_order = 1;
    ingress.interval_consistent = 1; ingress.permutation_invariant = 1;
    ingress.evidence_hash = 60; ingress.ingress_id = 61; ingress.provenance_hash = 62;
    auto &snapshot = ingress.snapshot;
    snapshot.struct_size = sizeof(snapshot); snapshot.abi_version = 127;
    snapshot.proposal_only = 1; snapshot.snapshot_revision = 1; snapshot.channel_count = 2;
    snapshot.snapshot_evidence_hash = 63; snapshot.snapshot_id = 64;
    snapshot.snapshot_provenance_hash = 65; snapshot.live_state_identity = 66;
    snapshot.embodiment_id = 30; snapshot.action_space_id = 31;
    snapshot.clock_domain_id = 67; snapshot.observation_tick = 100;

    for (uint32_t source = 0; source < 2; ++source) {
      const uint32_t target = source_to_target[source];
      auto &coordinate = schema.coordinates[source];
      coordinate.struct_size = sizeof(coordinate); coordinate.abi_version = 198;
      coordinate.action_index = source; coordinate.action_kind = WM_LIVE_ACTION_KIND_EFFORT;
      coordinate.entity_kind = WM_STATE_ENTITY_ROBOT_JOINT; coordinate.component_index = 0;
      coordinate.unit = effort_units[source]; coordinate.entity_id = joints[source];
      coordinate.coordinate_id = 200 + source; coordinate.lower_bound = -20;
      coordinate.upper_bound = 20;
      materialization.source_coordinate_ids[target] = coordinate.coordinate_id;
      materialization.channel_ids[target] = 300 + target;
      materialization.action_kinds[target] = WM_LIVE_ACTION_KIND_EFFORT;
      materialization.target_units[target] = 400 + source;
      materialization.values[target] = source == 0 ? -30.0 : 40.0;
      materialization.lower_bounds[target] = -100; materialization.upper_bounds[target] = 100;
      auto &relation = binding.relations[target];
      relation.struct_size = sizeof(relation); relation.abi_version = 202;
      relation.target_index = target; relation.action_kind = WM_LIVE_ACTION_KIND_EFFORT;
      relation.relation_kind = WM_LIVE_ACTION_STATE_RELATION_NO_STANDARD_ANALOG;
      relation.entity_kind = WM_STATE_ENTITY_ROBOT_JOINT;
      relation.component_index = 0; relation.canonical_unit = effort_units[source];
      relation.target_unit = 400 + source; relation.source_coordinate_id = coordinate.coordinate_id;
      relation.target_channel_id = 300 + target; relation.entity_id = joints[source];
      relation.action_sign = source == 0 ? -1.0 : 1.0; relation.action_scale = 10.0;
      auto &descriptor = dimensions.descriptors[target];
      descriptor.struct_size = sizeof(descriptor); descriptor.abi_version = 204;
      descriptor.action_kind = WM_LIVE_ACTION_KIND_EFFORT;
      descriptor.dimension_kind = dimension_kinds[source];
      descriptor.canonical_unit_code = effort_units[source];
      descriptor.target_unit_code = 400 + source;
      descriptor.source_coordinate_id = coordinate.coordinate_id;
      descriptor.target_channel_id = 300 + target;
      /* Snapshot order is force velocity first, torque velocity second. */
      const uint32_t state_index = 1 - source;
      auto &state = snapshot.channels[state_index];
      state.entity_id = joints[source]; state.entity_kind = WM_STATE_ENTITY_ROBOT_JOINT;
      state.quantity_kind = WM_STATE_QUANTITY_JOINT_VELOCITY; state.component_index = 0;
      state.unit = source == 0 ? WM_STATE_UNIT_RADIAN_PER_SECOND : WM_STATE_UNIT_METER_PER_SECOND;
      state.nominal_value = source == 0 ? 1.5 : -2.0;
      state.lower_bound = state.nominal_value - 0.25; state.upper_bound = state.nominal_value + 0.5;
    }
    refresh();
  }

  void refresh() {
    inference.action_schema_identity = id(&schema, sizeof(schema));
    materialization.inference_identity = id(&inference, sizeof(inference));
    materialization.inference_id = inference.inference_id;
    materialization.action_schema_identity = id(&schema, sizeof(schema));
    ingress.snapshot_identity = id(&ingress.snapshot, sizeof(ingress.snapshot));
    binding.materialization_identity = id(&materialization, sizeof(materialization));
    binding.action_schema_identity = id(&schema, sizeof(schema));
    binding.current_ingress_identity = id(&ingress, sizeof(ingress));
    binding.current_ingress_id = ingress.ingress_id;
    binding.current_snapshot_identity = ingress.snapshot_identity;
    binding.current_snapshot_id = ingress.snapshot.snapshot_id;
    dimensions.binding_identity = id(&binding, sizeof(binding));
    dimensions.binding_id = binding.binding_id;
    dimensions.materialization_identity = id(&materialization, sizeof(materialization));
    dimensions.materialization_id = materialization.materialization_id;
    dimensions.action_schema_identity = id(&schema, sizeof(schema));
    request = {}; request.struct_size = sizeof(request); request.abi_version = 205;
    request.proposal_only = 1; request.revision = 1; request.evidence_hash = 70;
    request.demand_binding_id = 71; request.provenance_hash = 72;
    request.expected_dimensional_semantics_identity = id(&dimensions, sizeof(dimensions));
    request.expected_semantic_binding_identity = id(&binding, sizeof(binding));
    request.expected_materialization_identity = id(&materialization, sizeof(materialization));
    request.expected_inference_identity = id(&inference, sizeof(inference));
    request.expected_action_schema_identity = id(&schema, sizeof(schema));
    request.expected_current_ingress_identity = id(&ingress, sizeof(ingress));
    request.dimensional_semantics = &dimensions; request.semantic_binding = &binding;
    request.materialization = &materialization; request.inference = &inference;
    request.action_schema = &schema; request.current_ingress = &ingress;
  }
};

wm_live_joint_effort_demand_binding_certificate run(Fixture &f, uint32_t expected = 0) {
  f.refresh(); wm_live_joint_effort_demand_binding_certificate c{};
  wm_live_joint_effort_demand_binding_summary s{};
  const auto actual = wm_bind_live_joint_effort_demands(&f.request, &c, &s);
  if (actual != expected) std::fprintf(stderr, "return mismatch actual=%u expected=%u\n", actual, expected);
  CHECK(actual == expected);
  if (!actual) {
    CHECK(c.accepted == 1 && c.proposal_only == 1 && s.status == c.status);
    CHECK(!c.inverse_dynamics_proven && !c.actuator_feasible);
    CHECK(!c.transmission_correctness_proven && !c.calibration_correctness_proven);
    CHECK(!c.collision_free && !c.runtime_active && !c.controller_authorized);
    CHECK(!c.hardware_approved && !c.safety_authorized && !c.execution_authorized);
  }
  return c;
}
}

int main() {
  Fixture nominal; const auto c = run(nominal);
  CHECK(c.bound && c.effort_demand_count == 2 && c.torque_demand_count == 1 && c.force_demand_count == 1);
  CHECK(c.demands[0].dimension_kind == WM_LIVE_ACTION_DIMENSION_FORCE);
  CHECK(c.demands[0].canonical_effort == 4.0 && c.demands[0].velocity_nominal == -2.0);
  CHECK(c.demands[1].dimension_kind == WM_LIVE_ACTION_DIMENSION_TORQUE);
  CHECK(c.demands[1].canonical_effort == 3.0 && c.demands[1].velocity_lower == 1.25);
  CHECK(nominal.materialization.values[1] == -30.0 && c.demands[1].canonical_effort == 3.0);
  Fixture virtual_target(WM_ADAPTER_TARGET_VIRTUAL);
  CHECK(run(virtual_target).abstention_reason == WM_LIVE_JOINT_EFFORT_ABSTAIN_UNSUPPORTED_TARGET);
  Fixture missing; missing.ingress.snapshot.channel_count = 1;
  CHECK(run(missing).abstention_reason == WM_LIVE_JOINT_EFFORT_ABSTAIN_VELOCITY_MISSING);
  Fixture duplicate; duplicate.ingress.snapshot.channel_count = 3;
  duplicate.ingress.snapshot.channels[2] = duplicate.ingress.snapshot.channels[0];
  CHECK(run(duplicate).abstention_reason == WM_LIVE_JOINT_EFFORT_ABSTAIN_VELOCITY_AMBIGUOUS);
  Fixture wrong_unit; wrong_unit.ingress.snapshot.channels[0].unit = WM_STATE_UNIT_RADIAN_PER_SECOND;
  CHECK(run(wrong_unit).abstention_reason == WM_LIVE_JOINT_EFFORT_ABSTAIN_DIMENSION_MISMATCH);
  Fixture relabel; relabel.dimensions.descriptors[0].action_kind = WM_LIVE_ACTION_KIND_POSITION;
  CHECK(run(relabel).abstention_reason == WM_LIVE_JOINT_EFFORT_ABSTAIN_DIMENSION_MISMATCH);
  Fixture collision; collision.dimensions.descriptors[0].canonical_unit_code = WM_LIVE_ACTION_SI_UNIT_METER_PER_SECOND;
  CHECK(run(collision).abstention_reason == WM_LIVE_JOINT_EFFORT_ABSTAIN_DIMENSION_MISMATCH);
  Fixture malformed; malformed.ingress.snapshot.channels[0].lower_bound = 5;
  run(malformed, 1);
  Fixture trailing; trailing.dimensions.descriptors[2].target_channel_id = 1;
  run(trailing, 1);
  Fixture substitution; substitution.refresh(); substitution.request.expected_inference_identity = 1;
  wm_live_joint_effort_demand_binding_certificate output{};
  wm_live_joint_effort_demand_binding_summary summary{};
  CHECK(wm_bind_live_joint_effort_demands(&substitution.request, &output, &summary) == 1);
  Fixture deterministic; const auto first = run(deterministic); const auto second = run(deterministic);
  CHECK(std::memcmp(&first, &second, sizeof(first)) == 0);
  Fixture aliases; aliases.refresh();
  CHECK(wm_bind_live_joint_effort_demands(
            &aliases.request, &output,
            reinterpret_cast<wm_live_joint_effort_demand_binding_summary *>(&output)) == 7);
}
