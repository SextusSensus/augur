#include "worldmodel_live_proposal_state_revalidation.h"

#include <cmath>
#include <cstring>
#include <iostream>
#include <limits>

namespace {
template <class T> uint64_t id(const T &value) {
  return wm_certificate_content_id(&value, sizeof(value));
}
struct Fixture {
  wm_live_embodiment_action_certificate materialization{};
  wm_authenticated_live_provider_inference_certificate inference{};
  wm_canonical_provider_state_tensor_certificate tensor{};
  wm_structured_observation_ingress_certificate source{};
  wm_structured_observation_ingress_certificate current{};
  wm_live_proposal_state_validity_policy policy{};
  wm_live_proposal_state_revalidation_request request{};
};
void set_channel(wm_structured_observation_ingress_certificate &ingress,
                 uint32_t index, uint64_t entity_id, uint32_t quantity,
                 uint32_t unit, double nominal, double lower, double upper,
                 uint32_t status = WM_WORLD_STATE_CHANNEL_OBSERVED) {
  auto &channel = ingress.snapshot.channels[index];
  channel.entity_id = entity_id;
  channel.entity_kind = WM_STATE_ENTITY_ROBOT_JOINT;
  channel.quantity_kind = quantity;
  channel.component_index = 0;
  channel.unit = unit;
  channel.nominal_value = nominal;
  channel.lower_bound = lower;
  channel.upper_bound = upper;
  auto &receipt = ingress.receipts[index];
  receipt.entity_id = entity_id;
  receipt.entity_kind = channel.entity_kind;
  receipt.quantity_kind = quantity;
  receipt.component_index = 0;
  receipt.unit = unit;
  receipt.status = status;
  receipt.contributing_source_count = status == WM_WORLD_STATE_CHANNEL_OBSERVED;
  receipt.used_prior = status == WM_WORLD_STATE_CHANNEL_PERSISTED;
  receipt.lower_bound = lower;
  receipt.upper_bound = upper;
}
void refresh_ingress(wm_structured_observation_ingress_certificate &ingress) {
  ingress.observed_count = 0;
  ingress.persisted_count = 0;
  for (uint32_t i = 0; i < ingress.channel_count; ++i) {
    ingress.observed_count +=
        ingress.receipts[i].status == WM_WORLD_STATE_CHANNEL_OBSERVED;
    ingress.persisted_count +=
        ingress.receipts[i].status == WM_WORLD_STATE_CHANNEL_PERSISTED;
  }
  ingress.snapshot_identity = id(ingress.snapshot);
}
void refresh(Fixture &fixture) {
  fixture.request.materialization = &fixture.materialization;
  fixture.request.inference = &fixture.inference;
  fixture.request.tensor = &fixture.tensor;
  fixture.request.source_ingress = &fixture.source;
  fixture.request.current_ingress = &fixture.current;
  fixture.request.policy = &fixture.policy;
  refresh_ingress(fixture.source);
  refresh_ingress(fixture.current);
  fixture.tensor.ingress_identity = id(fixture.source);
  fixture.inference.tensor_identity = id(fixture.tensor);
  fixture.materialization.inference_identity = id(fixture.inference);
  fixture.request.expected_materialization_identity = id(fixture.materialization);
  fixture.request.expected_inference_identity = id(fixture.inference);
  fixture.request.expected_tensor_identity = id(fixture.tensor);
  fixture.request.expected_source_ingress_identity = id(fixture.source);
  fixture.request.expected_current_ingress_identity = id(fixture.current);
  fixture.request.expected_policy_identity = id(fixture.policy);
}
Fixture make(uint32_t target) {
  Fixture fixture{};
  fixture.materialization.struct_size = sizeof(fixture.materialization);
  fixture.materialization.abi_version = 199;
  fixture.materialization.accepted = 1;
  fixture.materialization.status = WM_LIVE_EMBODIMENT_ACTION_MATERIALIZED;
  fixture.materialization.materialized = 1;
  fixture.materialization.revision = 1;
  fixture.materialization.target_class = target;
  fixture.materialization.action_dimension = 2;
  fixture.materialization.adapter_conformant = 1;
  fixture.materialization.mapping_bijective = 1;
  fixture.materialization.finite_values = 1;
  fixture.materialization.bounds_respected = 1;
  fixture.materialization.proposal_only = 1;
  fixture.materialization.materialization_id = 537001 + target;
  fixture.materialization.embodiment_id = 537010 + target;
  fixture.materialization.action_space_id = 537020 + target;

  fixture.inference.struct_size = sizeof(fixture.inference);
  fixture.inference.abi_version = 198;
  fixture.inference.accepted = 1;
  fixture.inference.status = WM_LIVE_INFERENCE_COMPLETE;
  fixture.inference.complete = 1;
  fixture.inference.revision = 1;
  fixture.inference.target_class = target;
  fixture.inference.proposal_only = 1;
  fixture.inference.inference_id = 537030 + target;

  fixture.tensor.struct_size = sizeof(fixture.tensor);
  fixture.tensor.abi_version = 197;
  fixture.tensor.accepted = 1;
  fixture.tensor.status = WM_PROVIDER_STATE_TENSOR_MATERIALIZED;
  fixture.tensor.materialized = 1;
  fixture.tensor.revision = 1;
  fixture.tensor.state_dimension = 2;
  fixture.tensor.mapped_feature_count = 2;
  fixture.tensor.exact_channel_identity = 1;
  fixture.tensor.affine_transform_verified = 1;
  fixture.tensor.finite_output = 1;
  fixture.tensor.canonical_tensor_order = 1;
  fixture.tensor.materialization_id = 537040 + target;

  for (auto *ingress : {&fixture.source, &fixture.current}) {
    ingress->struct_size = sizeof(*ingress);
    ingress->abi_version = 196;
    ingress->accepted = 1;
    ingress->status = WM_WORLD_STATE_INGRESS_COMPLETE;
    ingress->complete = 1;
    ingress->revision = 1;
    ingress->source_count = 1;
    ingress->observation_count = 2;
    ingress->channel_count = 2;
    ingress->canonical_order = 1;
    ingress->interval_consistent = 1;
    ingress->prior_lineage_valid = 1;
    ingress->permutation_invariant = 1;
    ingress->evidence_hash = 537050;
    ingress->provenance_hash = 537051;
    ingress->input_content_identity = 537052;
    ingress->snapshot.struct_size = sizeof(ingress->snapshot);
    ingress->snapshot.abi_version = 127;
    ingress->snapshot.proposal_only = 1;
    ingress->snapshot.snapshot_revision = 1;
    ingress->snapshot.channel_count = 2;
    ingress->snapshot.snapshot_evidence_hash = 537053;
    ingress->snapshot.snapshot_provenance_hash = 537054;
    ingress->snapshot.embodiment_id = fixture.materialization.embodiment_id;
    ingress->snapshot.action_space_id = fixture.materialization.action_space_id;
    ingress->snapshot.clock_domain_id = 537055;
  }
  fixture.source.ingress_id = 537060 + target;
  fixture.source.snapshot.snapshot_id = 537061 + target;
  fixture.source.snapshot.live_state_identity = 537062 + target;
  fixture.source.snapshot.observation_tick = 100;
  set_channel(fixture.source, 0, 11, WM_STATE_QUANTITY_JOINT_POSITION,
              WM_STATE_UNIT_RADIAN, 1.0, .75, 1.25);
  set_channel(fixture.source, 1, 12, WM_STATE_QUANTITY_JOINT_VELOCITY,
              WM_STATE_UNIT_RADIAN_PER_SECOND, 2.0, 1.5, 2.5);
  fixture.current.ingress_id = 537070 + target;
  fixture.current.snapshot.snapshot_id = 537071 + target;
  fixture.current.snapshot.live_state_identity = 537072 + target;
  fixture.current.snapshot.observation_tick = 105;
  set_channel(fixture.current, 0, 11, WM_STATE_QUANTITY_JOINT_POSITION,
              WM_STATE_UNIT_RADIAN, 1.125, .875, 1.375);
  set_channel(fixture.current, 1, 12, WM_STATE_QUANTITY_JOINT_VELOCITY,
              WM_STATE_UNIT_RADIAN_PER_SECOND, 2.125, 1.75, 2.75);

  fixture.policy.struct_size = sizeof(fixture.policy);
  fixture.policy.abi_version = 200;
  fixture.policy.proposal_only = 1;
  fixture.policy.revision = 1;
  fixture.policy.critical_channel_count = 2;
  fixture.policy.require_direct_observation = 1;
  fixture.policy.evidence_hash = 537080;
  fixture.policy.policy_id = 537081 + target;
  fixture.policy.provenance_hash = 537082;
  fixture.policy.sealing_identity = 537083;
  fixture.policy.maximum_age_ticks = 10;
  for (uint32_t i = 0; i < 2; ++i) {
    auto &declared = fixture.policy.channels[i];
    const auto &source = fixture.source.snapshot.channels[i];
    declared.struct_size = sizeof(declared);
    declared.abi_version = 200;
    declared.entity_kind = source.entity_kind;
    declared.quantity_kind = source.quantity_kind;
    declared.component_index = source.component_index;
    declared.unit = source.unit;
    declared.entity_id = source.entity_id;
    declared.maximum_endpoint_drift = .25;
  }
  fixture.request.struct_size = sizeof(fixture.request);
  fixture.request.abi_version = 200;
  fixture.request.proposal_only = 1;
  fixture.request.revision = 1;
  fixture.request.evidence_hash = 537090;
  fixture.request.revalidation_id = 537091 + target;
  fixture.request.provenance_hash = 537092;
  refresh(fixture);
  return fixture;
}
bool positive(uint32_t target) {
  auto fixture = make(target);
  refresh(fixture);
  wm_live_proposal_state_revalidation_certificate certificate{}, repeated{};
  wm_live_proposal_state_revalidation_summary summary{}, repeated_summary{};
  const bool calls =
      wm_revalidate_live_proposal_state(&fixture.request, &certificate, &summary) == 0 &&
      wm_revalidate_live_proposal_state(&fixture.request, &repeated,
                                        &repeated_summary) == 0;
  const bool pass = calls && certificate.current && summary.current &&
         certificate.lineage_valid && certificate.clock_valid &&
         certificate.age_valid && certificate.state_drift_valid &&
         certificate.direct_observation_valid && certificate.age_ticks == 5 &&
         certificate.maximum_observed_endpoint_drift == .25 &&
         !std::memcmp(&certificate, &repeated, sizeof(certificate)) &&
         !std::memcmp(&summary, &repeated_summary, sizeof(summary)) &&
         !certificate.runtime_active && !certificate.controller_authorized &&
         !certificate.policy_authorized && !certificate.hardware_approved &&
         !certificate.safety_authorized && !certificate.deployment_authorized &&
         !certificate.execution_authorized;
  if (!pass)
    std::cerr << "positive target=" << target << " calls=" << calls
              << " status=" << certificate.status
              << " reason=" << certificate.abstention_reason
              << " current=" << certificate.current
              << " lineage=" << certificate.lineage_valid
              << " clock=" << certificate.clock_valid
              << " age_valid=" << certificate.age_valid
              << " drift_valid=" << certificate.state_drift_valid
              << " direct=" << certificate.direct_observation_valid
              << " age=" << certificate.age_ticks
              << " max_drift=" << certificate.maximum_observed_endpoint_drift
              << " cert_same="
              << !std::memcmp(&certificate, &repeated, sizeof(certificate))
              << " summary_same="
              << !std::memcmp(&summary, &repeated_summary, sizeof(summary)) << "\n";
  return pass;
}
} // namespace

int main() {
  const bool robot = positive(WM_ADAPTER_TARGET_ROBOT);
  const bool virtual_target = positive(WM_ADAPTER_TARGET_VIRTUAL);
  const auto abstains = [](Fixture &fixture, uint32_t reason) {
    wm_live_proposal_state_revalidation_certificate certificate{};
    wm_live_proposal_state_revalidation_summary summary{};
    return wm_revalidate_live_proposal_state(&fixture.request, &certificate,
                                              &summary) == 0 &&
           certificate.abstained && summary.abstained &&
           certificate.abstention_reason == reason;
  };
  const auto rejects = [](Fixture &fixture) {
    wm_live_proposal_state_revalidation_certificate certificate{};
    wm_live_proposal_state_revalidation_summary summary{};
    std::memset(&certificate, 0xA5, sizeof(certificate));
    std::memset(&summary, 0x5A, sizeof(summary));
    const auto before = certificate;
    const auto before_summary = summary;
    return wm_revalidate_live_proposal_state(&fixture.request, &certificate,
                                              &summary) != 0 &&
           !std::memcmp(&certificate, &before, sizeof(before)) &&
           !std::memcmp(&summary, &before_summary, sizeof(before_summary));
  };
  auto stale = make(WM_ADAPTER_TARGET_ROBOT);
  stale.current.snapshot.observation_tick = 111;
  refresh(stale);
  const bool stale_ok = abstains(stale, WM_LIVE_PROPOSAL_STATE_ABSTAIN_STALE);
  auto drift = make(WM_ADAPTER_TARGET_ROBOT);
  drift.current.snapshot.channels[0].upper_bound = 1.625;
  drift.current.snapshot.channels[0].nominal_value = 1.25;
  drift.current.receipts[0].upper_bound = 1.625;
  refresh(drift);
  const bool drift_ok = abstains(drift, WM_LIVE_PROPOSAL_STATE_ABSTAIN_DRIFT);
  auto persisted = make(WM_ADAPTER_TARGET_ROBOT);
  persisted.current.receipts[0].status = WM_WORLD_STATE_CHANNEL_PERSISTED;
  persisted.current.receipts[0].contributing_source_count = 0;
  persisted.current.receipts[0].used_prior = 1;
  refresh(persisted);
  const bool persisted_ok =
      abstains(persisted, WM_LIVE_PROPOSAL_STATE_ABSTAIN_PERSISTED);
  auto missing = make(WM_ADAPTER_TARGET_ROBOT);
  missing.policy.channels[0].entity_id = 999;
  refresh(missing);
  const bool missing_ok = abstains(missing, WM_LIVE_PROPOSAL_STATE_ABSTAIN_MISSING);
  auto lineage = make(WM_ADAPTER_TARGET_ROBOT);
  lineage.current.snapshot.embodiment_id += 1;
  refresh(lineage);
  const bool lineage_ok = abstains(lineage, WM_LIVE_PROPOSAL_STATE_ABSTAIN_LINEAGE);
  auto clock_lineage = make(WM_ADAPTER_TARGET_ROBOT);
  clock_lineage.current.snapshot.clock_domain_id += 1;
  refresh(clock_lineage);
  const bool clock_lineage_ok =
      abstains(clock_lineage, WM_LIVE_PROPOSAL_STATE_ABSTAIN_LINEAGE);
  auto zero_age = make(WM_ADAPTER_TARGET_ROBOT);
  zero_age.current.snapshot.observation_tick =
      zero_age.source.snapshot.observation_tick;
  refresh(zero_age);
  wm_live_proposal_state_revalidation_certificate zero_age_certificate{};
  wm_live_proposal_state_revalidation_summary zero_age_summary{};
  const bool zero_age_ok =
      wm_revalidate_live_proposal_state(&zero_age.request, &zero_age_certificate,
                                        &zero_age_summary) == 0 &&
      zero_age_certificate.current && zero_age_certificate.age_ticks == 0;
  auto persistence_allowed = make(WM_ADAPTER_TARGET_ROBOT);
  persistence_allowed.policy.require_direct_observation = 0;
  persistence_allowed.current.receipts[0].status =
      WM_WORLD_STATE_CHANNEL_PERSISTED;
  persistence_allowed.current.receipts[0].contributing_source_count = 0;
  persistence_allowed.current.receipts[0].used_prior = 1;
  refresh(persistence_allowed);
  wm_live_proposal_state_revalidation_certificate persistence_certificate{};
  wm_live_proposal_state_revalidation_summary persistence_summary{};
  const bool persistence_allowed_ok =
      wm_revalidate_live_proposal_state(
          &persistence_allowed.request, &persistence_certificate,
          &persistence_summary) == 0 &&
      persistence_certificate.current;
  auto permuted = make(WM_ADAPTER_TARGET_ROBOT);
  const auto first = permuted.policy.channels[0];
  permuted.policy.channels[0] = permuted.policy.channels[1];
  permuted.policy.channels[1] = first;
  refresh(permuted);
  wm_live_proposal_state_revalidation_certificate pc{};
  wm_live_proposal_state_revalidation_summary ps{};
  const bool permuted_current =
      wm_revalidate_live_proposal_state(&permuted.request, &pc, &ps) == 0 && pc.current;
  auto reverse = make(WM_ADAPTER_TARGET_ROBOT);
  reverse.current.snapshot.observation_tick = 99;
  refresh(reverse);
  const bool reverse_rejected = rejects(reverse);
  auto duplicate = make(WM_ADAPTER_TARGET_ROBOT);
  duplicate.policy.channels[1] = duplicate.policy.channels[0];
  refresh(duplicate);
  const bool duplicate_rejected = rejects(duplicate);
  auto nonfinite = make(WM_ADAPTER_TARGET_ROBOT);
  nonfinite.policy.channels[0].maximum_endpoint_drift =
      std::numeric_limits<double>::quiet_NaN();
  refresh(nonfinite);
  const bool nonfinite_rejected = rejects(nonfinite);
  auto trailing = make(WM_ADAPTER_TARGET_ROBOT);
  trailing.policy.channels[7].reserved0 = 1;
  refresh(trailing);
  const bool trailing_rejected = rejects(trailing);
  auto capacity = make(WM_ADAPTER_TARGET_ROBOT);
  capacity.policy.critical_channel_count = WM_MAX_PHYSICAL_STATE_CHANNELS + 1;
  refresh(capacity);
  const bool capacity_rejected = rejects(capacity);
  auto units = make(WM_ADAPTER_TARGET_ROBOT);
  units.current.snapshot.channels[0].unit = WM_STATE_UNIT_METER;
  units.current.receipts[0].unit = WM_STATE_UNIT_METER;
  refresh(units);
  const bool unit_rejected = rejects(units);
  auto substitution = make(WM_ADAPTER_TARGET_ROBOT);
  auto foreign = make(WM_ADAPTER_TARGET_ROBOT);
  foreign.inference.inference_id += 1;
  substitution.request.inference = &foreign.inference;
  const bool substitution_rejected = rejects(substitution);
  auto tensor_substitution = make(WM_ADAPTER_TARGET_ROBOT);
  auto foreign_tensor = make(WM_ADAPTER_TARGET_ROBOT);
  foreign_tensor.tensor.materialization_id += 1;
  tensor_substitution.request.tensor = &foreign_tensor.tensor;
  const bool tensor_substitution_rejected = rejects(tensor_substitution);
  auto source_substitution = make(WM_ADAPTER_TARGET_ROBOT);
  auto foreign_source = make(WM_ADAPTER_TARGET_ROBOT);
  foreign_source.source.ingress_id += 1;
  refresh_ingress(foreign_source.source);
  source_substitution.request.source_ingress = &foreign_source.source;
  const bool source_substitution_rejected = rejects(source_substitution);
  auto current_substitution = make(WM_ADAPTER_TARGET_ROBOT);
  auto foreign_current = make(WM_ADAPTER_TARGET_ROBOT);
  foreign_current.current.ingress_id += 1;
  refresh_ingress(foreign_current.current);
  current_substitution.request.current_ingress = &foreign_current.current;
  const bool current_substitution_rejected = rejects(current_substitution);
  alignas(wm_live_proposal_state_revalidation_certificate)
      unsigned char buffer[sizeof(wm_live_proposal_state_revalidation_certificate)]{};
  auto alias_fixture = make(WM_ADAPTER_TARGET_ROBOT);
  const bool alias_rejected =
      wm_revalidate_live_proposal_state(
          &alias_fixture.request,
          reinterpret_cast<wm_live_proposal_state_revalidation_certificate *>(buffer),
          reinterpret_cast<wm_live_proposal_state_revalidation_summary *>(buffer)) == 7;
  const bool pass = robot && virtual_target && stale_ok && drift_ok && persisted_ok &&
                    missing_ok && lineage_ok && clock_lineage_ok && zero_age_ok &&
                    persistence_allowed_ok && permuted_current &&
                    reverse_rejected && duplicate_rejected && nonfinite_rejected &&
                    trailing_rejected && capacity_rejected && unit_rejected &&
                    substitution_rejected && tensor_substitution_rejected &&
                    source_substitution_rejected && current_substitution_rejected &&
                    alias_rejected;
  std::cout << "{\"round\":537,\"result\":\"" << (pass ? "PASS" : "FAIL")
            << "\",\"robot\":" << robot << ",\"virtual\":" << virtual_target
            << ",\"stale\":" << stale_ok << ",\"drift\":" << drift_ok
            << ",\"persisted\":" << persisted_ok << ",\"missing\":" << missing_ok
            << ",\"lineage\":" << (lineage_ok && clock_lineage_ok)
            << ",\"zero_age\":" << zero_age_ok << ",\"adversarial\":"
            << (reverse_rejected && duplicate_rejected && nonfinite_rejected &&
                trailing_rejected && capacity_rejected && unit_rejected &&
                substitution_rejected && tensor_substitution_rejected &&
                source_substitution_rejected && current_substitution_rejected &&
                alias_rejected)
            << "}\n";
  return pass ? 0 : 1;
}
