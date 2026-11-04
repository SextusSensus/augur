#include "worldmodel_live_action_dimensional_semantics.h"

#include <cstdio>
#include <cstdlib>
#include <cstring>

#define CHECK(x) do { if (!(x)) { std::fprintf(stderr, "CHECK failed at line %d: %s\n", __LINE__, #x); std::abort(); } } while (false)

namespace {
uint64_t id(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}

struct Fixture {
  wm_live_action_state_semantic_binding_certificate binding{};
  wm_live_embodiment_action_certificate materialization{};
  wm_canonical_live_action_schema schema{};
  wm_presealed_embodiment_adapter_manifest manifest{};
  wm_live_embodiment_action_interface interface_descriptor{};
  wm_live_action_dimension_registry registry{};
  wm_live_action_dimensional_semantics_request request{};
  uint32_t dimension;

  explicit Fixture(uint32_t target = WM_ADAPTER_TARGET_ROBOT)
      : dimension(target == WM_ADAPTER_TARGET_VIRTUAL ? 8u : 7u) {
    const uint32_t kinds[8] = {
        WM_LIVE_ACTION_KIND_POSITION, WM_LIVE_ACTION_KIND_POSITION,
        WM_LIVE_ACTION_KIND_VELOCITY, WM_LIVE_ACTION_KIND_VELOCITY,
        WM_LIVE_ACTION_KIND_EFFORT, WM_LIVE_ACTION_KIND_EFFORT,
        WM_LIVE_ACTION_KIND_GRIPPER, WM_LIVE_ACTION_KIND_VIRTUAL_CONTROL};
    const uint32_t units[8] = {
        WM_LIVE_ACTION_SI_UNIT_RADIAN, WM_LIVE_ACTION_SI_UNIT_METER,
        WM_LIVE_ACTION_SI_UNIT_RADIAN_PER_SECOND,
        WM_LIVE_ACTION_SI_UNIT_METER_PER_SECOND,
        WM_LIVE_ACTION_SI_UNIT_NEWTON_METER, WM_LIVE_ACTION_SI_UNIT_NEWTON,
        WM_LIVE_ACTION_SI_UNIT_NORMALIZED, 91u};
    const uint32_t dimensions[8] = {
        WM_LIVE_ACTION_DIMENSION_ANGULAR_POSITION,
        WM_LIVE_ACTION_DIMENSION_LINEAR_POSITION,
        WM_LIVE_ACTION_DIMENSION_ANGULAR_VELOCITY,
        WM_LIVE_ACTION_DIMENSION_LINEAR_VELOCITY,
        WM_LIVE_ACTION_DIMENSION_TORQUE, WM_LIVE_ACTION_DIMENSION_FORCE,
        WM_LIVE_ACTION_DIMENSION_NORMALIZED,
        WM_LIVE_ACTION_DIMENSION_VIRTUAL_OPAQUE};

    schema.struct_size = sizeof(schema); schema.abi_version = 198;
    schema.proposal_only = 1; schema.revision = 1; schema.action_dimension = dimension;
    schema.numerical_mode = 1; schema.tensor_layout = 1; schema.evidence_hash = 1;
    schema.schema_id = 2; schema.provenance_hash = 3; schema.sealing_identity = 4;
    manifest.struct_size = sizeof(manifest); manifest.abi_version = 186;
    manifest.proposal_only = 1; manifest.revision = 1; manifest.adapter_available = 1;
    manifest.immutable_content_addressed = 1; manifest.target_class = target;
    manifest.right_handed_frame = 1; manifest.action_dimension = dimension;
    manifest.action_mode_mask = WM_ADAPTER_ACTION_KNOWN_MASK;
    manifest.missing_data_policy = 1; manifest.saturation_policy = 1;
    manifest.evidence_hash = 10; manifest.manifest_id = 11;
    manifest.provenance_hash = 12; manifest.sealing_identity = 13;
    manifest.canonical_action_schema_identity = schema.schema_id;
    manifest.target_action_schema_identity = 14;
    interface_descriptor.struct_size = sizeof(interface_descriptor);
    interface_descriptor.abi_version = 199; interface_descriptor.proposal_only = 1;
    interface_descriptor.revision = 1; interface_descriptor.available = 1;
    interface_descriptor.target_class = target; interface_descriptor.action_dimension = dimension;
    interface_descriptor.evidence_hash = 20; interface_descriptor.interface_id = 21;
    interface_descriptor.provenance_hash = 22; interface_descriptor.sealing_identity = 23;
    interface_descriptor.registered_canonical_action_schema_identity = schema.schema_id;
    interface_descriptor.target_action_schema_identity = 14;
    interface_descriptor.embodiment_id = 24; interface_descriptor.action_space_id = 25;
    materialization.struct_size = sizeof(materialization); materialization.abi_version = 199;
    materialization.accepted = 1; materialization.status = WM_LIVE_EMBODIMENT_ACTION_MATERIALIZED;
    materialization.materialized = 1; materialization.revision = 1;
    materialization.target_class = target; materialization.action_dimension = dimension;
    materialization.adapter_conformant = 1; materialization.mapping_bijective = 1;
    materialization.finite_values = 1; materialization.bounds_respected = 1;
    materialization.proposal_only = 1; materialization.evidence_hash = 30;
    materialization.materialization_id = 31; materialization.provenance_hash = 32;
    materialization.embodiment_id = 24; materialization.action_space_id = 25;
    materialization.target_action_schema_identity = 14;
    binding.struct_size = sizeof(binding); binding.abi_version = 202; binding.accepted = 1;
    binding.status = WM_LIVE_ACTION_STATE_SEMANTICS_BOUND; binding.bound = 1;
    binding.revision = 1; binding.target_class = target; binding.action_dimension = dimension;
    binding.direct_relation_count = 4; binding.no_standard_analog_count = dimension - 4;
    binding.lineage_valid = 1; binding.mapping_valid = 1; binding.state_semantics_valid = 1;
    binding.finite_transform = 1; binding.proposal_only = 1; binding.evidence_hash = 40;
    binding.binding_id = 41; binding.provenance_hash = 42;
    binding.materialization_id = 31; binding.embodiment_id = 24; binding.action_space_id = 25;
    registry.struct_size = sizeof(registry); registry.abi_version = 204;
    registry.proposal_only = 1; registry.revision = 1; registry.descriptor_count = dimension;
    registry.evidence_hash = 50; registry.registry_id = 51;
    registry.provenance_hash = 52; registry.sealing_identity = 53;

    for (uint32_t source = 0; source < dimension; ++source) {
      const uint32_t target_index = (source + 3u) % dimension;
      auto &coordinate = schema.coordinates[source];
      coordinate.struct_size = sizeof(coordinate); coordinate.abi_version = 198;
      coordinate.action_index = source; coordinate.action_kind = kinds[source];
      coordinate.entity_kind = WM_STATE_ENTITY_ROBOT_JOINT; coordinate.component_index = source;
      coordinate.unit = units[source]; coordinate.entity_id = 100 + source;
      coordinate.coordinate_id = 200 + source; coordinate.lower_bound = -10;
      coordinate.upper_bound = 10;
      manifest.action_target_axis[source] = target_index; manifest.action_sign[source] = source == 1 ? -1 : 1;
      manifest.action_target_scale[source] = source + 1.0;
      manifest.action_lower_limit[target_index] = -100; manifest.action_upper_limit[target_index] = 100;
      auto &axis = interface_descriptor.axes[target_index];
      axis.struct_size = sizeof(axis); axis.abi_version = 199; axis.target_index = target_index;
      axis.action_kind = kinds[source]; axis.target_unit = 300 + source; axis.channel_id = 400 + target_index;
      materialization.source_coordinate_ids[target_index] = coordinate.coordinate_id;
      materialization.channel_ids[target_index] = axis.channel_id;
      materialization.action_kinds[target_index] = kinds[source];
      materialization.target_units[target_index] = axis.target_unit;
      materialization.values[target_index] = source; materialization.lower_bounds[target_index] = -100;
      materialization.upper_bounds[target_index] = 100;
      auto &relation = binding.relations[target_index];
      relation.struct_size = sizeof(relation); relation.abi_version = 202;
      relation.target_index = target_index; relation.action_kind = kinds[source];
      relation.relation_kind = source < 4 ? WM_LIVE_ACTION_STATE_RELATION_DIRECT : WM_LIVE_ACTION_STATE_RELATION_NO_STANDARD_ANALOG;
      relation.entity_kind = WM_STATE_ENTITY_ROBOT_JOINT; relation.component_index = source;
      relation.quantity_kind = source == 0 || source == 1 ? WM_STATE_QUANTITY_JOINT_POSITION : WM_STATE_QUANTITY_JOINT_VELOCITY;
      relation.canonical_unit = units[source]; relation.target_unit = axis.target_unit;
      relation.source_coordinate_id = coordinate.coordinate_id; relation.target_channel_id = axis.channel_id;
      relation.entity_id = coordinate.entity_id;
      /* Deliberately reverse registry order to prove lookup is ID-based. */
      auto &descriptor = registry.descriptors[dimension - 1 - source];
      descriptor.struct_size = sizeof(descriptor); descriptor.abi_version = 204;
      descriptor.action_kind = kinds[source]; descriptor.dimension_kind = dimensions[source];
      descriptor.canonical_unit_code = units[source]; descriptor.target_unit_code = axis.target_unit;
      descriptor.source_coordinate_id = coordinate.coordinate_id; descriptor.target_channel_id = axis.channel_id;
    }
    refresh();
  }

  void refresh() {
    interface_descriptor.adapter_manifest_identity = id(&manifest, sizeof(manifest));
    interface_descriptor.canonical_action_schema_identity = id(&schema, sizeof(schema));
    materialization.action_schema_identity = id(&schema, sizeof(schema));
    materialization.adapter_manifest_identity = id(&manifest, sizeof(manifest));
    materialization.interface_identity = id(&interface_descriptor, sizeof(interface_descriptor));
    materialization.interface_id = interface_descriptor.interface_id;
    binding.materialization_identity = id(&materialization, sizeof(materialization));
    binding.action_schema_identity = id(&schema, sizeof(schema));
    binding.adapter_manifest_identity = id(&manifest, sizeof(manifest));
    binding.interface_identity = id(&interface_descriptor, sizeof(interface_descriptor));
    request = {}; request.struct_size = sizeof(request); request.abi_version = 204;
    request.proposal_only = 1; request.revision = 1; request.evidence_hash = 60;
    request.semantics_id = 61; request.provenance_hash = 62;
    request.expected_binding_identity = id(&binding, sizeof(binding));
    request.expected_materialization_identity = id(&materialization, sizeof(materialization));
    request.expected_action_schema_identity = id(&schema, sizeof(schema));
    request.expected_adapter_manifest_identity = id(&manifest, sizeof(manifest));
    request.expected_interface_identity = id(&interface_descriptor, sizeof(interface_descriptor));
    request.expected_registry_identity = id(&registry, sizeof(registry));
    request.binding = &binding; request.materialization = &materialization;
    request.action_schema = &schema; request.adapter_manifest = &manifest;
    request.interface_descriptor = &interface_descriptor; request.registry = &registry;
  }
};

wm_live_action_dimensional_semantics_certificate run(Fixture &fixture, uint32_t expected_return = 0) {
  fixture.refresh();
  wm_live_action_dimensional_semantics_certificate certificate{};
  wm_live_action_dimensional_semantics_summary summary{};
  const uint32_t actual = wm_bind_live_action_dimensional_semantics(&fixture.request, &certificate, &summary);
  if (actual != expected_return) {
    std::fprintf(stderr, "return mismatch actual=%u expected=%u\n", actual, expected_return);
  }
  CHECK(actual == expected_return);
  if (actual == 0) {
    CHECK(certificate.accepted == 1 && certificate.proposal_only == 1);
    CHECK(certificate.unit_conversion_proven == 0 && certificate.calibration_correctness_proven == 0);
    CHECK(certificate.dynamics_proven == 0 && certificate.actuator_feasible == 0);
    CHECK(certificate.controller_authorized == 0 && certificate.hardware_approved == 0);
    CHECK(certificate.safety_authorized == 0 && certificate.execution_authorized == 0);
    CHECK(summary.status == certificate.status && summary.bound == certificate.bound);
  }
  return certificate;
}
}

int main() {
  Fixture robot;
  auto bound = run(robot);
  CHECK(bound.bound == 1 && bound.torque_channel_count == 1 && bound.force_channel_count == 1);
  CHECK(bound.normalized_channel_count == 1 && bound.virtual_opaque_channel_count == 0);
  Fixture virtual_target(WM_ADAPTER_TARGET_VIRTUAL);
  CHECK(run(virtual_target).virtual_opaque_channel_count == 1);
  Fixture numeric_collision;
  numeric_collision.registry.descriptors[1].canonical_unit_code = WM_LIVE_ACTION_SI_UNIT_METER_PER_SECOND;
  CHECK(run(numeric_collision).abstention_reason == WM_LIVE_ACTION_DIMENSIONS_ABSTAIN_MISMATCH);
  Fixture swapped;
  swapped.registry.descriptors[1].dimension_kind = WM_LIVE_ACTION_DIMENSION_TORQUE;
  CHECK(run(swapped).abstention_reason == WM_LIVE_ACTION_DIMENSIONS_ABSTAIN_MISMATCH);
  Fixture missing;
  --missing.registry.descriptor_count;
  std::memset(&missing.registry.descriptors[missing.registry.descriptor_count], 0,
              sizeof(missing.registry.descriptors[0]));
  CHECK(run(missing).abstention_reason == WM_LIVE_ACTION_DIMENSIONS_ABSTAIN_MISSING);
  Fixture duplicate;
  duplicate.registry.descriptors[1].target_channel_id = duplicate.registry.descriptors[0].target_channel_id;
  run(duplicate, 1);
  Fixture relabel;
  relabel.registry.descriptors[0].action_kind = WM_LIVE_ACTION_KIND_POSITION;
  CHECK(run(relabel).abstention_reason == WM_LIVE_ACTION_DIMENSIONS_ABSTAIN_MISMATCH);
  Fixture opaque_physical;
  opaque_physical.registry.descriptors[0].dimension_kind = WM_LIVE_ACTION_DIMENSION_VIRTUAL_OPAQUE;
  CHECK(run(opaque_physical).abstention_reason == WM_LIVE_ACTION_DIMENSIONS_ABSTAIN_MISMATCH);
  Fixture trailing;
  trailing.registry.descriptors[trailing.dimension].target_channel_id = 1;
  run(trailing, 1);
  Fixture substituted;
  substituted.refresh(); substituted.request.expected_registry_identity = 1;
  wm_live_action_dimensional_semantics_certificate output{};
  wm_live_action_dimensional_semantics_summary summary{};
  CHECK(wm_bind_live_action_dimensional_semantics(&substituted.request, &output, &summary) == 1);
  Fixture deterministic;
  const auto first = run(deterministic); const auto second = run(deterministic);
  CHECK(std::memcmp(&first, &second, sizeof(first)) == 0);
  Fixture aliases;
  aliases.refresh();
  CHECK(wm_bind_live_action_dimensional_semantics(
            &aliases.request, &output,
            reinterpret_cast<wm_live_action_dimensional_semantics_summary *>(&output)) == 7);
}
