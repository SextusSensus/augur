#include "worldmodel_live_proposal_state_revalidation.h"

#include <cmath>
#include <cstdint>
#include <cstring>

namespace {
constexpr uint32_t invalid = 1, alias = 7;
thread_local wm_live_proposal_state_revalidation_certificate scratch;

uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  if (!an || !bn)
    return false;
  return x < y ? y - x < an : x - y < bn;
}
bool zero(const void *p, size_t n) {
  const auto *bytes = static_cast<const unsigned char *>(p);
  for (size_t i = 0; i < n; ++i)
    if (bytes[i])
      return false;
  return true;
}
bool same_channel(const wm_physical_state_channel &state,
                  const wm_live_state_validity_channel &policy) {
  return state.entity_id == policy.entity_id &&
         state.entity_kind == policy.entity_kind &&
         state.quantity_kind == policy.quantity_kind &&
         state.component_index == policy.component_index &&
         state.unit == policy.unit;
}
bool channel_semantics(uint32_t entity, uint32_t quantity, uint32_t component,
                       uint32_t unit) {
  switch (quantity) {
  case WM_STATE_QUANTITY_JOINT_POSITION:
    return entity == WM_STATE_ENTITY_ROBOT_JOINT && component == 0 &&
           (unit == WM_STATE_UNIT_RADIAN || unit == WM_STATE_UNIT_METER);
  case WM_STATE_QUANTITY_JOINT_VELOCITY:
    return entity == WM_STATE_ENTITY_ROBOT_JOINT && component == 0 &&
           (unit == WM_STATE_UNIT_RADIAN_PER_SECOND ||
            unit == WM_STATE_UNIT_METER_PER_SECOND);
  case WM_STATE_QUANTITY_OBJECT_POSITION:
    return entity == WM_STATE_ENTITY_OBJECT && component < 3 &&
           unit == WM_STATE_UNIT_METER;
  case WM_STATE_QUANTITY_OBJECT_ORIENTATION:
    return entity == WM_STATE_ENTITY_OBJECT && component < 4 &&
           unit == WM_STATE_UNIT_DIMENSIONLESS;
  case WM_STATE_QUANTITY_OBJECT_LINEAR_VELOCITY:
    return entity == WM_STATE_ENTITY_OBJECT && component < 3 &&
           unit == WM_STATE_UNIT_METER_PER_SECOND;
  case WM_STATE_QUANTITY_OBJECT_ANGULAR_VELOCITY:
    return entity == WM_STATE_ENTITY_OBJECT && component < 3 &&
           unit == WM_STATE_UNIT_RADIAN_PER_SECOND;
  case WM_STATE_QUANTITY_CONTACT_GAP:
    return entity == WM_STATE_ENTITY_CONTACT && component == 0 &&
           unit == WM_STATE_UNIT_METER;
  case WM_STATE_QUANTITY_CONTACT_NORMAL_FORCE:
    return entity == WM_STATE_ENTITY_CONTACT && component == 0 &&
           unit == WM_STATE_UNIT_NEWTON;
  case WM_STATE_QUANTITY_CONTACT_ACTIVE:
    return entity == WM_STATE_ENTITY_CONTACT && component == 0 &&
           unit == WM_STATE_UNIT_BINARY;
  default:
    return false;
  }
}
template <class T> bool channel_less(const T &a, const T &b) {
  if (a.entity_kind != b.entity_kind)
    return a.entity_kind < b.entity_kind;
  if (a.entity_id != b.entity_id)
    return a.entity_id < b.entity_id;
  if (a.quantity_kind != b.quantity_kind)
    return a.quantity_kind < b.quantity_kind;
  if (a.component_index != b.component_index)
    return a.component_index < b.component_index;
  return a.unit < b.unit;
}
bool valid_state_channel(const wm_physical_state_channel &channel) {
  return channel.entity_id &&
         channel_semantics(channel.entity_kind, channel.quantity_kind,
                           channel.component_index, channel.unit) &&
         !channel.reserved0 && !channel.reserved1 &&
         std::isfinite(channel.nominal_value) &&
         std::isfinite(channel.lower_bound) &&
         std::isfinite(channel.upper_bound) &&
         channel.lower_bound <= channel.nominal_value &&
         channel.nominal_value <= channel.upper_bound;
}
bool valid_ingress(const wm_structured_observation_ingress_certificate &ingress) {
  if (ingress.struct_size != sizeof(ingress) || ingress.abi_version != 196 ||
      ingress.accepted != 1 || ingress.status != WM_WORLD_STATE_INGRESS_COMPLETE ||
      ingress.complete != 1 || ingress.abstained || !ingress.revision ||
      !ingress.source_count || ingress.source_count > WM_MAX_OBSERVATION_SOURCES ||
      ingress.observation_count > WM_MAX_STRUCTURED_OBSERVATIONS ||
      !ingress.channel_count ||
      ingress.channel_count > WM_MAX_PHYSICAL_STATE_CHANNELS ||
      ingress.canonical_order != 1 || ingress.interval_consistent != 1 ||
      ingress.permutation_invariant != 1 || ingress.missing_count ||
      ingress.conflicting_count || ingress.perception_correctness_proven ||
      ingress.environment_complete || ingress.causality_proven ||
      ingress.controller_authorized || ingress.runtime_active ||
      ingress.hardware_approved || ingress.safety_authorized ||
      ingress.execution_authorized || ingress.image_processing_used ||
      ingress.video_processing_used || ingress.world_generation_used ||
      ingress.reserved0 || !ingress.evidence_hash ||
      !ingress.ingress_id || !ingress.provenance_hash ||
      !ingress.input_content_identity || !ingress.snapshot_identity ||
      ingress.snapshot_identity != cid(&ingress.snapshot, sizeof(ingress.snapshot)))
    return false;
  const auto &snapshot = ingress.snapshot;
  if (snapshot.struct_size != sizeof(snapshot) || snapshot.abi_version != 127 ||
      snapshot.proposal_only != 1 || !snapshot.snapshot_revision ||
      snapshot.channel_count != ingress.channel_count || snapshot.reserved0 ||
      snapshot.reserved1 || snapshot.reserved2 || !snapshot.snapshot_evidence_hash ||
      !snapshot.snapshot_id || !snapshot.snapshot_provenance_hash ||
      !snapshot.live_state_identity || !snapshot.embodiment_id ||
      !snapshot.action_space_id || !snapshot.clock_domain_id)
    return false;
  uint32_t observed = 0, persisted = 0;
  for (uint32_t i = 0; i < WM_MAX_PHYSICAL_STATE_CHANNELS; ++i) {
    if (i >= snapshot.channel_count) {
      if (!zero(&snapshot.channels[i], sizeof(snapshot.channels[i])) ||
          !zero(&ingress.receipts[i], sizeof(ingress.receipts[i])))
        return false;
      continue;
    }
    const auto &channel = snapshot.channels[i];
    const auto &receipt = ingress.receipts[i];
    if (!valid_state_channel(channel) ||
        (i && !channel_less(snapshot.channels[i - 1], channel)) ||
        receipt.entity_id != channel.entity_id ||
        receipt.entity_kind != channel.entity_kind ||
        receipt.quantity_kind != channel.quantity_kind ||
        receipt.component_index != channel.component_index ||
        receipt.unit != channel.unit || receipt.reserved0 ||
        (receipt.status != WM_WORLD_STATE_CHANNEL_OBSERVED &&
         receipt.status != WM_WORLD_STATE_CHANNEL_PERSISTED) ||
        receipt.lower_bound != channel.lower_bound ||
        receipt.upper_bound != channel.upper_bound)
      return false;
    observed += receipt.status == WM_WORLD_STATE_CHANNEL_OBSERVED;
    persisted += receipt.status == WM_WORLD_STATE_CHANNEL_PERSISTED;
  }
  return observed == ingress.observed_count && persisted == ingress.persisted_count &&
         observed + persisted == ingress.channel_count;
}
bool valid_policy(const wm_live_proposal_state_validity_policy &policy) {
  if (policy.struct_size != sizeof(policy) || policy.abi_version != 200 ||
      policy.proposal_only != 1 || !policy.revision ||
      !policy.critical_channel_count ||
      policy.critical_channel_count > WM_MAX_PHYSICAL_STATE_CHANNELS ||
      policy.require_direct_observation > 1 || policy.reserved0 || policy.reserved1 ||
      !policy.evidence_hash || !policy.policy_id || !policy.provenance_hash ||
      !policy.sealing_identity)
    return false;
  for (uint32_t i = 0; i < WM_MAX_PHYSICAL_STATE_CHANNELS; ++i) {
    const auto &channel = policy.channels[i];
    if (i >= policy.critical_channel_count) {
      if (!zero(&channel, sizeof(channel)))
        return false;
      continue;
    }
    if (channel.struct_size != sizeof(channel) || channel.abi_version != 200 ||
        !channel.entity_id ||
        !channel_semantics(channel.entity_kind, channel.quantity_kind,
                           channel.component_index, channel.unit) ||
        channel.reserved0 || channel.reserved1 ||
        !std::isfinite(channel.maximum_endpoint_drift) ||
        channel.maximum_endpoint_drift < 0)
      return false;
    for (uint32_t prior = 0; prior < i; ++prior)
      if (policy.channels[prior].entity_id == channel.entity_id &&
          policy.channels[prior].entity_kind == channel.entity_kind &&
          policy.channels[prior].quantity_kind == channel.quantity_kind &&
          policy.channels[prior].component_index == channel.component_index &&
          policy.channels[prior].unit == channel.unit)
        return false;
  }
  return true;
}
int find_channel(const wm_physical_state_snapshot &snapshot,
                 const wm_live_state_validity_channel &policy) {
  for (uint32_t i = 0; i < snapshot.channel_count; ++i)
    if (same_channel(snapshot.channels[i], policy))
      return static_cast<int>(i);
  return -1;
}
bool has_channel_with_other_unit(
    const wm_physical_state_snapshot &snapshot,
    const wm_live_state_validity_channel &policy) {
  for (uint32_t i = 0; i < snapshot.channel_count; ++i) {
    const auto &state = snapshot.channels[i];
    if (state.entity_id == policy.entity_id &&
        state.entity_kind == policy.entity_kind &&
        state.quantity_kind == policy.quantity_kind &&
        state.component_index == policy.component_index && state.unit != policy.unit)
      return true;
  }
  return false;
}
void summarize(const wm_live_proposal_state_revalidation_certificate &c,
               wm_live_proposal_state_revalidation_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 200;
  s.status = c.status;
  s.accepted = c.accepted;
  s.revalidated = c.revalidated;
  s.current = c.current;
  s.abstained = c.abstained;
  s.abstention_reason = c.abstention_reason;
  s.proposal_only = 1;
  s.target_class = c.target_class;
  s.critical_channel_count = c.critical_channel_count;
  s.lineage_valid = c.lineage_valid;
  s.clock_valid = c.clock_valid;
  s.age_valid = c.age_valid;
  s.state_drift_valid = c.state_drift_valid;
  s.direct_observation_valid = c.direct_observation_valid;
  s.revalidation_id = c.revalidation_id;
  s.materialization_id = c.materialization_id;
  s.inference_id = c.inference_id;
  s.source_snapshot_id = c.source_snapshot_id;
  s.current_snapshot_id = c.current_snapshot_id;
  s.policy_id = c.policy_id;
  s.embodiment_id = c.embodiment_id;
  s.action_space_id = c.action_space_id;
  s.current_tick = c.current_tick;
  s.age_ticks = c.age_ticks;
}
} // namespace

extern "C" uint32_t wm_revalidate_live_proposal_state(
    const wm_live_proposal_state_revalidation_request *request,
    wm_live_proposal_state_revalidation_certificate *out,
    wm_live_proposal_state_revalidation_summary *summary) {
  if (!request || !out || !summary || !request->materialization ||
      !request->inference || !request->tensor || !request->source_ingress ||
      !request->current_ingress || !request->policy)
    return invalid;
  const void *inputs[] = {request, request->materialization, request->inference,
                          request->tensor, request->source_ingress,
                          request->current_ingress, request->policy};
  const size_t sizes[] = {sizeof(*request), sizeof(*request->materialization),
                          sizeof(*request->inference), sizeof(*request->tensor),
                          sizeof(*request->source_ingress),
                          sizeof(*request->current_ingress), sizeof(*request->policy)};
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)))
    return alias;
  for (size_t i = 0; i < 7; ++i)
    if (overlap(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlap(summary, sizeof(*summary), inputs[i], sizes[i]))
      return alias;
  if (request->struct_size != sizeof(*request) || request->abi_version != 200 ||
      request->proposal_only != 1 || !request->revision || request->reserved0 ||
      request->reserved1 || request->reserved2 || request->reserved3 ||
      !request->evidence_hash || !request->revalidation_id ||
      !request->provenance_hash || !request->expected_materialization_identity ||
      !request->expected_inference_identity || !request->expected_tensor_identity ||
      !request->expected_source_ingress_identity ||
      !request->expected_current_ingress_identity ||
      !request->expected_policy_identity ||
      cid(request->materialization, sizeof(*request->materialization)) !=
          request->expected_materialization_identity ||
      cid(request->inference, sizeof(*request->inference)) !=
          request->expected_inference_identity ||
      cid(request->tensor, sizeof(*request->tensor)) !=
          request->expected_tensor_identity ||
      cid(request->source_ingress, sizeof(*request->source_ingress)) !=
          request->expected_source_ingress_identity ||
      cid(request->current_ingress, sizeof(*request->current_ingress)) !=
          request->expected_current_ingress_identity ||
      cid(request->policy, sizeof(*request->policy)) !=
          request->expected_policy_identity)
    return invalid;
  const auto &materialization = *request->materialization;
  const auto &inference = *request->inference;
  const auto &tensor = *request->tensor;
  const auto &source = *request->source_ingress;
  const auto &current = *request->current_ingress;
  const auto &policy = *request->policy;
  if (materialization.struct_size != sizeof(materialization) ||
      materialization.abi_version != 199 || !materialization.accepted ||
      materialization.status != WM_LIVE_EMBODIMENT_ACTION_MATERIALIZED ||
      !materialization.materialized || materialization.abstained ||
      !materialization.action_dimension || !materialization.adapter_conformant ||
      !materialization.mapping_bijective || !materialization.finite_values ||
      !materialization.bounds_respected || !materialization.embodiment_id ||
      !materialization.action_space_id || !materialization.proposal_only ||
      materialization.runtime_active ||
      materialization.controller_authorized || materialization.policy_authorized ||
      materialization.hardware_approved || materialization.safety_authorized ||
      materialization.deployment_authorized ||
      materialization.execution_authorized ||
      materialization.inference_identity != request->expected_inference_identity ||
      inference.struct_size != sizeof(inference) || inference.abi_version != 198 ||
      !inference.accepted || inference.status != WM_LIVE_INFERENCE_COMPLETE ||
      !inference.complete || inference.abstained || !inference.proposal_only ||
      inference.target_class != materialization.target_class ||
      inference.tensor_identity != request->expected_tensor_identity ||
      tensor.struct_size != sizeof(tensor) || tensor.abi_version != 197 ||
      !tensor.accepted || tensor.status != WM_PROVIDER_STATE_TENSOR_MATERIALIZED ||
      !tensor.materialized || tensor.abstained || !tensor.finite_output ||
      !tensor.canonical_tensor_order ||
      tensor.ingress_identity != request->expected_source_ingress_identity ||
      !valid_ingress(source) || !valid_ingress(current) || !valid_policy(policy))
    return invalid;
  if (source.snapshot.clock_domain_id == current.snapshot.clock_domain_id &&
      source.snapshot.observation_tick > current.snapshot.observation_tick)
    return invalid;

  auto &certificate = scratch;
  std::memset(&certificate, 0, sizeof(certificate));
  certificate.struct_size = sizeof(certificate);
  certificate.abi_version = 200;
  certificate.accepted = 1;
  certificate.revalidated = 1;
  certificate.revision = request->revision;
  certificate.target_class = materialization.target_class;
  certificate.critical_channel_count = policy.critical_channel_count;
  certificate.proposal_only = 1;
  certificate.evidence_hash = request->evidence_hash;
  certificate.revalidation_id = request->revalidation_id;
  certificate.provenance_hash = request->provenance_hash;
  certificate.materialization_identity = request->expected_materialization_identity;
  certificate.materialization_id = materialization.materialization_id;
  certificate.inference_identity = request->expected_inference_identity;
  certificate.inference_id = inference.inference_id;
  certificate.tensor_identity = request->expected_tensor_identity;
  certificate.tensor_materialization_id = tensor.materialization_id;
  certificate.source_ingress_identity = request->expected_source_ingress_identity;
  certificate.source_ingress_id = source.ingress_id;
  certificate.source_snapshot_identity = source.snapshot_identity;
  certificate.source_snapshot_id = source.snapshot.snapshot_id;
  certificate.current_ingress_identity = request->expected_current_ingress_identity;
  certificate.current_ingress_id = current.ingress_id;
  certificate.current_snapshot_identity = current.snapshot_identity;
  certificate.current_snapshot_id = current.snapshot.snapshot_id;
  certificate.policy_identity = request->expected_policy_identity;
  certificate.policy_id = policy.policy_id;
  certificate.embodiment_id = materialization.embodiment_id;
  certificate.action_space_id = materialization.action_space_id;
  certificate.live_state_identity = current.snapshot.live_state_identity;
  certificate.clock_domain_id = current.snapshot.clock_domain_id;
  certificate.source_tick = source.snapshot.observation_tick;
  certificate.current_tick = current.snapshot.observation_tick;
  certificate.age_ticks = certificate.current_tick >= certificate.source_tick
                              ? certificate.current_tick - certificate.source_tick
                              : 0;

  const bool lineage = source.snapshot.embodiment_id == materialization.embodiment_id &&
                       current.snapshot.embodiment_id == materialization.embodiment_id &&
                       source.snapshot.action_space_id == materialization.action_space_id &&
                       current.snapshot.action_space_id == materialization.action_space_id;
  const bool clock = source.snapshot.clock_domain_id == current.snapshot.clock_domain_id;
  const bool age = clock && certificate.age_ticks <= policy.maximum_age_ticks;
  bool drift = true, direct = true, missing = false;
  double maximum_drift = 0;
  for (uint32_t i = 0; i < policy.critical_channel_count; ++i) {
    const auto &declared = policy.channels[i];
    const int source_index = find_channel(source.snapshot, declared);
    const int current_index = find_channel(current.snapshot, declared);
    if (source_index < 0 || current_index < 0) {
      if (has_channel_with_other_unit(source.snapshot, declared) ||
          has_channel_with_other_unit(current.snapshot, declared))
        return invalid;
      missing = true;
      drift = false;
      direct = false;
      continue;
    }
    const auto &before = source.snapshot.channels[source_index];
    const auto &now = current.snapshot.channels[current_index];
    const double endpoint_drift =
        std::fmax(std::fabs(now.lower_bound - before.lower_bound),
                  std::fabs(now.upper_bound - before.upper_bound));
    ++certificate.evaluated_channel_count;
    if (endpoint_drift > maximum_drift) {
      maximum_drift = endpoint_drift;
      certificate.limiting_entity_id = declared.entity_id;
      certificate.limiting_entity_kind = declared.entity_kind;
      certificate.limiting_quantity_kind = declared.quantity_kind;
      certificate.limiting_component_index = declared.component_index;
      certificate.limiting_unit = declared.unit;
      certificate.limiting_allowed_endpoint_drift =
          declared.maximum_endpoint_drift;
    }
    drift = drift && endpoint_drift <= declared.maximum_endpoint_drift;
    direct = direct &&
             current.receipts[current_index].status == WM_WORLD_STATE_CHANNEL_OBSERVED;
  }
  certificate.maximum_observed_endpoint_drift = maximum_drift;
  certificate.lineage_valid = lineage;
  certificate.clock_valid = clock;
  certificate.age_valid = age;
  certificate.state_drift_valid = drift && !missing;
  certificate.direct_observation_valid = !policy.require_direct_observation || direct;
  if (!lineage || !clock) {
    certificate.abstention_reason = WM_LIVE_PROPOSAL_STATE_ABSTAIN_LINEAGE;
  } else if (!age) {
    certificate.abstention_reason = WM_LIVE_PROPOSAL_STATE_ABSTAIN_STALE;
  } else if (missing) {
    certificate.abstention_reason = WM_LIVE_PROPOSAL_STATE_ABSTAIN_MISSING;
  } else if (policy.require_direct_observation && !direct) {
    certificate.abstention_reason = WM_LIVE_PROPOSAL_STATE_ABSTAIN_PERSISTED;
  } else if (!drift) {
    certificate.abstention_reason = WM_LIVE_PROPOSAL_STATE_ABSTAIN_DRIFT;
  } else {
    certificate.status = WM_LIVE_PROPOSAL_STATE_CURRENT;
    certificate.current = 1;
  }
  if (!certificate.current) {
    certificate.status = WM_LIVE_PROPOSAL_STATE_ABSTAINED;
    certificate.abstained = 1;
  }
  wm_live_proposal_state_revalidation_summary compact{};
  summarize(certificate, compact);
  *out = certificate;
  *summary = compact;
  return 0;
}
