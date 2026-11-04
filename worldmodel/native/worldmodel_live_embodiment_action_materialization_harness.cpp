#include "worldmodel_live_embodiment_action_materialization.h"

#include <cmath>
#include <cstring>
#include <iostream>
#include <limits>

namespace {
template <class T> uint64_t id(const T &v) {
  return wm_certificate_content_id(&v, sizeof(v));
}
struct Fixture {
  wm_canonical_live_action_schema schema{};
  wm_authenticated_live_provider_inference_certificate inference{};
  wm_presealed_embodiment_adapter_manifest manifest{};
  wm_embodiment_adapter_conformance_certificate conformance{};
  wm_live_embodiment_action_interface interface{};
  wm_live_embodiment_action_request request{};
};
void refresh(Fixture &f) {
  f.request.inference = &f.inference;
  f.request.action_schema = &f.schema;
  f.request.adapter_manifest = &f.manifest;
  f.request.adapter_conformance = &f.conformance;
  f.request.interface_descriptor = &f.interface;
  f.inference.action_schema_identity = id(f.schema);
  f.manifest.canonical_action_schema_identity = f.schema.schema_id;
  f.conformance.adapter_manifest_identity = id(f.manifest);
  f.conformance.adapter_manifest_id = f.manifest.manifest_id;
  f.conformance.target_action_schema_identity =
      f.manifest.target_action_schema_identity;
  f.interface.adapter_manifest_identity = id(f.manifest);
  f.interface.adapter_conformance_identity = id(f.conformance);
  f.interface.canonical_action_schema_identity = id(f.schema);
  f.interface.registered_canonical_action_schema_identity = f.schema.schema_id;
  f.interface.target_action_schema_identity =
      f.manifest.target_action_schema_identity;
  f.request.expected_inference_identity = id(f.inference);
  f.request.expected_action_schema_identity = id(f.schema);
  f.request.expected_adapter_manifest_identity = id(f.manifest);
  f.request.expected_adapter_conformance_identity = id(f.conformance);
  f.request.expected_interface_identity = id(f.interface);
}
Fixture make(uint32_t target) {
  Fixture f{};
  f.schema.struct_size = sizeof(f.schema);
  f.schema.abi_version = 198;
  f.schema.proposal_only = 1;
  f.schema.revision = 1;
  f.schema.action_dimension = 4;
  f.schema.numerical_mode = WM_OFFLINE_INFERENCE_NUMERICAL_BINARY64;
  f.schema.tensor_layout = WM_OFFLINE_INFERENCE_LAYOUT_DENSE_ROW_MAJOR;
  f.schema.evidence_hash = 536001;
  f.schema.schema_id = 536002 + target;
  f.schema.provenance_hash = 536003;
  f.schema.sealing_identity = 536004;
  for (uint32_t i = 0; i < 4; ++i) {
    auto &c = f.schema.coordinates[i];
    c.struct_size = sizeof(c);
    c.abi_version = 198;
    c.action_index = i;
    c.action_kind = target == WM_ADAPTER_TARGET_ROBOT
                        ? WM_LIVE_ACTION_KIND_VELOCITY
                        : WM_LIVE_ACTION_KIND_VIRTUAL_CONTROL;
    c.entity_kind = 1;
    c.component_index = i;
    c.unit = 3;
    c.entity_id = 536010 + i;
    c.coordinate_id = 536020 + i;
    c.lower_bound = -100;
    c.upper_bound = 100;
  }
  f.inference.struct_size = sizeof(f.inference);
  f.inference.abi_version = 198;
  f.inference.accepted = 1;
  f.inference.status = WM_LIVE_INFERENCE_COMPLETE;
  f.inference.complete = 1;
  f.inference.revision = 1;
  f.inference.target_class = target;
  f.inference.proposal_only = 1;
  f.inference.inference_id = 536030 + target;
  f.inference.result_identity = 536031 + target;
  f.inference.proposal.struct_size = sizeof(f.inference.proposal);
  f.inference.dimensions_valid = 1;
  f.inference.finite_result = 1;
  f.inference.canonical_unused_zero = 1;
  f.inference.proposal.action_dimension = 4;
  f.inference.proposal.memory_dimension = 2;
  const double values[4] = {1.5, -2.0, .25, 4.0};
  std::memcpy(f.inference.proposal.canonical_action, values, sizeof(values));
  f.manifest.struct_size = sizeof(f.manifest);
  f.manifest.abi_version = 186;
  f.manifest.proposal_only = 1;
  f.manifest.revision = 1;
  f.manifest.adapter_available = 1;
  f.manifest.immutable_content_addressed = 1;
  f.manifest.target_class = target;
  f.manifest.action_dimension = 4;
  f.manifest.action_mode_mask = WM_ADAPTER_ACTION_KNOWN_MASK;
  f.manifest.manifest_id = 536040 + target;
  f.manifest.target_action_schema_identity = 536041 + target;
  const uint32_t permutation[4] = {2, 0, 3, 1};
  const int32_t signs[4] = {1, -1, 1, -1};
  const double scales[4] = {2, .5, 4, .25};
  for (uint32_t i = 0; i < 4; ++i) {
    f.manifest.action_target_axis[i] = permutation[i];
    f.manifest.action_sign[i] = signs[i];
    f.manifest.action_target_scale[i] = scales[i];
    f.manifest.action_lower_limit[i] = -20;
    f.manifest.action_upper_limit[i] = 20;
  }
  f.conformance.struct_size = sizeof(f.conformance);
  f.conformance.abi_version = 186;
  f.conformance.accepted = 1;
  f.conformance.status = WM_ADAPTER_CONFORMANCE_COMPLETE;
  f.conformance.complete = 1;
  f.conformance.target_class = target;
  f.conformance.adapter_conformant = 1;
  f.conformance.valid_positive_conformance = 1;
  f.conformance.identity_consistent = 1;
  f.conformance.schema_consistent = 1;
  f.conformance.dimension_consistent = 1;
  f.conformance.unit_scale_conformant = 1;
  f.conformance.frame_conformant = 1;
  f.conformance.axis_order_conformant = 1;
  f.conformance.sign_conformant = 1;
  f.conformance.action_modes_conformant = 1;
  f.conformance.policies_conformant = 1;
  f.conformance.timing_declaration_valid = 1;
  f.interface.struct_size = sizeof(f.interface);
  f.interface.abi_version = 199;
  f.interface.proposal_only = 1;
  f.interface.revision = 1;
  f.interface.available = 1;
  f.interface.target_class = target;
  f.interface.action_dimension = 4;
  f.interface.evidence_hash = 536050;
  f.interface.interface_id = 536051 + target;
  f.interface.provenance_hash = 536052;
  f.interface.sealing_identity = 536053;
  f.interface.embodiment_id = 536054 + target;
  f.interface.action_space_id = 536055 + target;
  for (uint32_t i = 0; i < 4; ++i) {
    auto &a = f.interface.axes[i];
    a.struct_size = sizeof(a);
    a.abi_version = 199;
    a.target_index = i;
    a.action_kind = target == WM_ADAPTER_TARGET_ROBOT
                        ? WM_LIVE_ACTION_KIND_VELOCITY
                        : WM_LIVE_ACTION_KIND_VIRTUAL_CONTROL;
    a.target_unit = target == WM_ADAPTER_TARGET_ROBOT ? 3 : 6;
    a.channel_id = 536060 + target * 10 + i;
  }
  f.request.struct_size = sizeof(f.request);
  f.request.abi_version = 199;
  f.request.proposal_only = 1;
  f.request.revision = 1;
  f.request.evidence_hash = 536070;
  f.request.materialization_id = 536071 + target;
  f.request.provenance_hash = 536072;
  f.request.inference = &f.inference;
  f.request.action_schema = &f.schema;
  f.request.adapter_manifest = &f.manifest;
  f.request.adapter_conformance = &f.conformance;
  f.request.interface_descriptor = &f.interface;
  refresh(f);
  return f;
}
bool positive(uint32_t target) {
  auto f = make(target);
  wm_live_embodiment_action_certificate c{}, repeat{};
  wm_live_embodiment_action_summary s{}, repeat_summary{};
  const bool calls = wm_materialize_live_embodiment_action(&f.request, &c, &s) == 0 &&
                     wm_materialize_live_embodiment_action(
                         &f.request, &repeat, &repeat_summary) == 0;
  const double expected[4] = {1.0, -1.0, 3.0, 1.0};
  bool values = true;
  for (uint32_t i = 0; i < 4; ++i)
    values = values && std::fabs(c.values[i] - expected[i]) < 1e-12;
  return calls && c.materialized && s.materialized && c.mapping_bijective &&
         c.finite_values && c.bounds_respected && values &&
         !std::memcmp(&c, &repeat, sizeof(c)) &&
         !std::memcmp(&s, &repeat_summary, sizeof(s)) &&
         !c.runtime_active && !c.controller_authorized &&
         !c.policy_authorized && !c.hardware_approved &&
         !c.safety_authorized && !c.deployment_authorized &&
         !c.execution_authorized;
}
} // namespace

int main() {
  const bool robot = positive(WM_ADAPTER_TARGET_ROBOT);
  const bool virtual_target = positive(WM_ADAPTER_TARGET_VIRTUAL);
  auto bounds = make(WM_ADAPTER_TARGET_ROBOT);
  bounds.inference.proposal.canonical_action[0] = 11;
  refresh(bounds);
  wm_live_embodiment_action_certificate bc{};
  wm_live_embodiment_action_summary bs{};
  const uint32_t bounds_rc = wm_materialize_live_embodiment_action(
      &bounds.request, &bc, &bs);
  const bool bounded = bounds_rc == 0 &&
                       bc.abstained &&
                       bc.abstention_reason ==
                           WM_LIVE_EMBODIMENT_ACTION_ABSTAIN_BOUNDS &&
                       !bc.bounds_respected;
  bool cleared = true;
  for (double value : bc.values)
    cleared = cleared && value == 0;
  auto unavailable = make(WM_ADAPTER_TARGET_ROBOT);
  unavailable.interface.available = 0;
  refresh(unavailable);
  wm_live_embodiment_action_certificate uc{};
  wm_live_embodiment_action_summary us{};
  const uint32_t unavailable_rc = wm_materialize_live_embodiment_action(
      &unavailable.request, &uc, &us);
  bool unavailable_cleared = true;
  for (double value : uc.values)
    unavailable_cleared = unavailable_cleared && value == 0;
  const bool absent = unavailable_rc == 0 &&
                      uc.abstained &&
                      uc.abstention_reason ==
                          WM_LIVE_EMBODIMENT_ACTION_ABSTAIN_UNAVAILABLE &&
                      unavailable_cleared;
  auto malformed = make(WM_ADAPTER_TARGET_ROBOT);
  malformed.request.reserved0 = 1;
  wm_live_embodiment_action_certificate untouched{};
  wm_live_embodiment_action_summary untouched_summary{};
  std::memset(&untouched, 0xA5, sizeof(untouched));
  std::memset(&untouched_summary, 0x5A, sizeof(untouched_summary));
  const auto before = untouched;
  const auto before_summary = untouched_summary;
  const bool atomic = wm_materialize_live_embodiment_action(
                          &malformed.request, &untouched,
                          &untouched_summary) != 0 &&
                      !std::memcmp(&untouched, &before, sizeof(before)) &&
                      !std::memcmp(&untouched_summary, &before_summary,
                                   sizeof(before_summary));
  auto duplicate = make(WM_ADAPTER_TARGET_ROBOT);
  duplicate.manifest.action_target_axis[1] =
      duplicate.manifest.action_target_axis[0];
  refresh(duplicate);
  wm_live_embodiment_action_certificate dc{};
  wm_live_embodiment_action_summary ds{};
  const bool duplicate_rejected = wm_materialize_live_embodiment_action(
                                      &duplicate.request, &dc, &ds) != 0;
  alignas(wm_live_embodiment_action_certificate)
      unsigned char alias_buffer[sizeof(wm_live_embodiment_action_certificate)]{};
  auto alias_fixture = make(WM_ADAPTER_TARGET_ROBOT);
  const bool alias_rejected =
      wm_materialize_live_embodiment_action(
          &alias_fixture.request,
          reinterpret_cast<wm_live_embodiment_action_certificate *>(alias_buffer),
          reinterpret_cast<wm_live_embodiment_action_summary *>(alias_buffer)) == 7;
  const auto rejects_atomically = [](Fixture &f) {
    wm_live_embodiment_action_certificate certificate{};
    wm_live_embodiment_action_summary summary{};
    std::memset(&certificate, 0xA5, sizeof(certificate));
    std::memset(&summary, 0x5A, sizeof(summary));
    const auto before_certificate = certificate;
    const auto before_summary = summary;
    return wm_materialize_live_embodiment_action(&f.request, &certificate,
                                                 &summary) != 0 &&
           !std::memcmp(&certificate, &before_certificate, sizeof(certificate)) &&
           !std::memcmp(&summary, &before_summary, sizeof(summary));
  };
  auto substituted = make(WM_ADAPTER_TARGET_ROBOT);
  auto foreign_schema = make(WM_ADAPTER_TARGET_ROBOT);
  foreign_schema.schema.schema_id += 1000;
  substituted.request.action_schema = &foreign_schema.schema;
  const bool substitution_rejected = rejects_atomically(substituted);
  auto target_mismatch = make(WM_ADAPTER_TARGET_ROBOT);
  target_mismatch.inference.target_class = WM_ADAPTER_TARGET_VIRTUAL;
  refresh(target_mismatch);
  const bool target_mismatch_rejected = rejects_atomically(target_mismatch);
  auto provider_substitution = make(WM_ADAPTER_TARGET_ROBOT);
  auto foreign_inference = make(WM_ADAPTER_TARGET_ROBOT);
  foreign_inference.inference.result_identity += 1000;
  provider_substitution.request.inference = &foreign_inference.inference;
  const bool provider_substitution_rejected =
      rejects_atomically(provider_substitution);
  auto trailing = make(WM_ADAPTER_TARGET_ROBOT);
  trailing.schema.coordinates[7].reserved0 = 1;
  refresh(trailing);
  const bool trailing_rejected = rejects_atomically(trailing);
  auto unused = make(WM_ADAPTER_TARGET_ROBOT);
  unused.inference.proposal.canonical_action[7] = 1;
  refresh(unused);
  const bool unused_rejected = rejects_atomically(unused);
  auto unused_adapter = make(WM_ADAPTER_TARGET_ROBOT);
  unused_adapter.manifest.action_target_scale[7] = 1;
  refresh(unused_adapter);
  const bool unused_adapter_rejected = rejects_atomically(unused_adapter);
  auto capacity = make(WM_ADAPTER_TARGET_ROBOT);
  capacity.schema.action_dimension = WM_OFFLINE_INFERENCE_MAX_VALUES + 1;
  refresh(capacity);
  const bool capacity_rejected = rejects_atomically(capacity);
  auto duplicate_channel = make(WM_ADAPTER_TARGET_ROBOT);
  duplicate_channel.interface.axes[1].channel_id =
      duplicate_channel.interface.axes[0].channel_id;
  refresh(duplicate_channel);
  const bool duplicate_channel_rejected = rejects_atomically(duplicate_channel);
  auto false_conformance = make(WM_ADAPTER_TARGET_ROBOT);
  false_conformance.conformance.dimension_consistent = 0;
  refresh(false_conformance);
  const bool false_conformance_rejected = rejects_atomically(false_conformance);
  auto overflow = make(WM_ADAPTER_TARGET_ROBOT);
  overflow.schema.coordinates[0].upper_bound =
      std::numeric_limits<double>::max();
  overflow.inference.proposal.canonical_action[0] =
      std::numeric_limits<double>::max();
  overflow.manifest.action_target_scale[0] = 2;
  overflow.manifest.action_upper_limit[2] =
      std::numeric_limits<double>::max();
  refresh(overflow);
  wm_live_embodiment_action_certificate overflow_certificate{};
  wm_live_embodiment_action_summary overflow_summary{};
  const bool overflow_abstained =
      wm_materialize_live_embodiment_action(
          &overflow.request, &overflow_certificate, &overflow_summary) == 0 &&
      overflow_certificate.abstained && !overflow_certificate.finite_values &&
      overflow_certificate.abstention_reason ==
          WM_LIVE_EMBODIMENT_ACTION_ABSTAIN_BOUNDS;
  const bool pass = robot && virtual_target && bounded && cleared && absent &&
                    atomic && duplicate_rejected && alias_rejected &&
                    substitution_rejected && target_mismatch_rejected &&
                    provider_substitution_rejected && trailing_rejected &&
                    unused_rejected && unused_adapter_rejected && capacity_rejected &&
                    duplicate_channel_rejected && false_conformance_rejected &&
                    overflow_abstained;
  std::cout << "{\"round\":536,\"result\":\""
            << (pass ? "PASS" : "FAIL")
            << "\",\"robot\":" << robot << ",\"virtual\":"
            << virtual_target << ",\"bounds_abstain\":" << bounded
            << ",\"bounds_rc\":" << bounds_rc
            << ",\"bounds_status\":" << bc.status
            << ",\"bounds_reason\":" << bc.abstention_reason
            << ",\"unavailable_rc\":" << unavailable_rc
            << ",\"adversarial\":"
            << (substitution_rejected && target_mismatch_rejected &&
                provider_substitution_rejected && trailing_rejected &&
                unused_rejected && unused_adapter_rejected && capacity_rejected &&
                duplicate_channel_rejected && false_conformance_rejected &&
                overflow_abstained)
            << ",\"atomic\":" << atomic << "}\n";
  return pass ? 0 : 1;
}
