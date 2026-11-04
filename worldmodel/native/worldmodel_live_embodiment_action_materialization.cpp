#include "worldmodel_live_embodiment_action_materialization.h"

#include <cmath>
#include <cstdint>
#include <cstring>

namespace {
constexpr uint32_t invalid = 1, alias = 7;
thread_local wm_live_embodiment_action_certificate scratch;

uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool zero(const void *p, size_t n) {
  const auto *b = static_cast<const unsigned char *>(p);
  for (size_t i = 0; i < n; ++i)
    if (b[i])
      return false;
  return true;
}
uint32_t mode_bit(uint32_t kind) {
  switch (kind) {
  case WM_LIVE_ACTION_KIND_POSITION:
    return WM_ADAPTER_ACTION_POSITION;
  case WM_LIVE_ACTION_KIND_VELOCITY:
    return WM_ADAPTER_ACTION_VELOCITY;
  case WM_LIVE_ACTION_KIND_EFFORT:
    return WM_ADAPTER_ACTION_TORQUE;
  case WM_LIVE_ACTION_KIND_GRIPPER:
    return WM_ADAPTER_ACTION_GRIPPER;
  case WM_LIVE_ACTION_KIND_VIRTUAL_CONTROL:
    return WM_ADAPTER_ACTION_KNOWN_MASK;
  default:
    return 0;
  }
}
bool action_schema_valid(const wm_canonical_live_action_schema &s) {
  if (s.struct_size != sizeof(s) || s.abi_version != 198 ||
      s.proposal_only != 1 || !s.revision || !s.action_dimension ||
      s.action_dimension > WM_OFFLINE_INFERENCE_MAX_VALUES ||
      s.numerical_mode != WM_OFFLINE_INFERENCE_NUMERICAL_BINARY64 ||
      s.tensor_layout != WM_OFFLINE_INFERENCE_LAYOUT_DENSE_ROW_MAJOR ||
      s.reserved0 || !s.evidence_hash || !s.schema_id || !s.provenance_hash ||
      !s.sealing_identity)
    return false;
  for (uint32_t i = 0; i < WM_OFFLINE_INFERENCE_MAX_VALUES; ++i) {
    const auto &coordinate = s.coordinates[i];
    if (i >= s.action_dimension) {
      if (!zero(&coordinate, sizeof(coordinate)))
        return false;
      continue;
    }
    if (coordinate.struct_size != sizeof(coordinate) ||
        coordinate.abi_version != 198 || coordinate.action_index != i ||
        !mode_bit(coordinate.action_kind) || !coordinate.entity_kind ||
        !coordinate.unit || coordinate.reserved0 || !coordinate.entity_id ||
        !coordinate.coordinate_id || !std::isfinite(coordinate.lower_bound) ||
        !std::isfinite(coordinate.upper_bound) ||
        coordinate.lower_bound > coordinate.upper_bound)
      return false;
    for (uint32_t prior = 0; prior < i; ++prior)
      if (s.coordinates[prior].coordinate_id == coordinate.coordinate_id)
        return false;
  }
  return true;
}
bool proposal_valid(
    const wm_authenticated_live_provider_inference_certificate &inference,
    const wm_canonical_live_action_schema &schema) {
  const auto &proposal = inference.proposal;
  if (proposal.struct_size != sizeof(proposal) || proposal.status ||
      proposal.action_dimension != schema.action_dimension ||
      proposal.action_dimension > WM_OFFLINE_INFERENCE_MAX_VALUES ||
      proposal.memory_dimension > WM_OFFLINE_INFERENCE_MAX_VALUES ||
      proposal.reserved0 || proposal.reserved1 || proposal.reserved2 ||
      proposal.reserved3 || !inference.dimensions_valid ||
      !inference.finite_result || !inference.canonical_unused_zero)
    return false;
  for (uint32_t i = 0; i < WM_OFFLINE_INFERENCE_MAX_VALUES; ++i) {
    if (i < proposal.action_dimension) {
      if (!std::isfinite(proposal.canonical_action[i]) ||
          proposal.canonical_action[i] < schema.coordinates[i].lower_bound ||
          proposal.canonical_action[i] > schema.coordinates[i].upper_bound)
        return false;
    } else if (proposal.canonical_action[i] != 0) {
      return false;
    }
    if (i < proposal.memory_dimension) {
      if (!std::isfinite(proposal.memory_out[i]))
        return false;
    } else if (proposal.memory_out[i] != 0) {
      return false;
    }
  }
  return true;
}
void summarize(const wm_live_embodiment_action_certificate &c,
               wm_live_embodiment_action_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 199;
  s.status = c.status;
  s.accepted = c.accepted;
  s.materialized = c.materialized;
  s.abstained = c.abstained;
  s.abstention_reason = c.abstention_reason;
  s.proposal_only = 1;
  s.target_class = c.target_class;
  s.action_dimension = c.action_dimension;
  s.adapter_conformant = c.adapter_conformant;
  s.bounds_respected = c.bounds_respected;
  s.materialization_id = c.materialization_id;
  s.inference_id = c.inference_id;
  s.interface_id = c.interface_id;
  s.embodiment_id = c.embodiment_id;
  s.action_space_id = c.action_space_id;
  s.target_action_schema_identity = c.target_action_schema_identity;
}
} // namespace

extern "C" uint32_t wm_materialize_live_embodiment_action(
    const wm_live_embodiment_action_request *r,
    wm_live_embodiment_action_certificate *out,
    wm_live_embodiment_action_summary *sum) {
  if (!r || !out || !sum || !r->inference || !r->action_schema ||
      !r->adapter_manifest || !r->adapter_conformance ||
      !r->interface_descriptor)
    return invalid;
  const void *inputs[] = {r, r->inference, r->action_schema,
                          r->adapter_manifest, r->adapter_conformance,
                          r->interface_descriptor};
  const size_t sizes[] = {sizeof(*r), sizeof(*r->inference),
                          sizeof(*r->action_schema),
                          sizeof(*r->adapter_manifest),
                          sizeof(*r->adapter_conformance),
                          sizeof(*r->interface_descriptor)};
  if (overlap(out, sizeof(*out), sum, sizeof(*sum)))
    return alias;
  for (size_t i = 0; i < 6; ++i)
    if (overlap(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlap(sum, sizeof(*sum), inputs[i], sizes[i]))
      return alias;
  if (r->struct_size != sizeof(*r) || r->abi_version != 199 ||
      r->proposal_only != 1 || !r->revision || r->reserved0 || r->reserved1 ||
      r->reserved2 || r->reserved3 || !r->evidence_hash ||
      !r->materialization_id || !r->provenance_hash ||
      !r->expected_inference_identity || !r->expected_action_schema_identity ||
      !r->expected_adapter_manifest_identity ||
      !r->expected_adapter_conformance_identity ||
      !r->expected_interface_identity ||
      cid(r->inference, sizeof(*r->inference)) !=
          r->expected_inference_identity ||
      cid(r->action_schema, sizeof(*r->action_schema)) !=
          r->expected_action_schema_identity ||
      cid(r->adapter_manifest, sizeof(*r->adapter_manifest)) !=
          r->expected_adapter_manifest_identity ||
      cid(r->adapter_conformance, sizeof(*r->adapter_conformance)) !=
          r->expected_adapter_conformance_identity ||
      cid(r->interface_descriptor, sizeof(*r->interface_descriptor)) !=
          r->expected_interface_identity)
    return invalid;
  const auto &inference = *r->inference;
  const auto &schema = *r->action_schema;
  const auto &manifest = *r->adapter_manifest;
  const auto &conformance = *r->adapter_conformance;
  const auto &interface = *r->interface_descriptor;
  if (inference.struct_size != sizeof(inference) ||
      inference.abi_version != 198 || !inference.accepted ||
      inference.status != WM_LIVE_INFERENCE_COMPLETE || !inference.complete ||
      inference.abstained || !inference.proposal_only ||
      inference.target_class != manifest.target_class ||
      inference.action_schema_identity != r->expected_action_schema_identity ||
      !action_schema_valid(schema) || !proposal_valid(inference, schema) ||
      schema.action_dimension != inference.proposal.action_dimension ||
      manifest.struct_size != sizeof(manifest) || manifest.abi_version != 186 ||
      manifest.proposal_only != 1 || !manifest.adapter_available ||
      manifest.immutable_content_addressed != 1 ||
      manifest.action_dimension != schema.action_dimension ||
      manifest.canonical_action_schema_identity !=
          schema.schema_id ||
      conformance.struct_size != sizeof(conformance) ||
      conformance.abi_version != 186 || !conformance.accepted ||
      conformance.status != WM_ADAPTER_CONFORMANCE_COMPLETE ||
      !conformance.complete || conformance.abstained ||
      !conformance.adapter_conformant ||
      !conformance.valid_positive_conformance ||
      !conformance.identity_consistent || !conformance.schema_consistent ||
      !conformance.dimension_consistent ||
      !conformance.unit_scale_conformant || !conformance.frame_conformant ||
      !conformance.axis_order_conformant || !conformance.sign_conformant ||
      !conformance.action_modes_conformant || !conformance.policies_conformant ||
      !conformance.timing_declaration_valid ||
      conformance.adapter_manifest_identity !=
          r->expected_adapter_manifest_identity ||
      conformance.adapter_manifest_id != manifest.manifest_id ||
      conformance.target_class != manifest.target_class ||
      conformance.target_action_schema_identity !=
          manifest.target_action_schema_identity)
    return invalid;
  if (interface.struct_size != sizeof(interface) ||
      interface.abi_version != 199 || interface.proposal_only != 1 ||
      !interface.revision || interface.available > 1 ||
      interface.target_class != manifest.target_class ||
      interface.action_dimension != manifest.action_dimension ||
      interface.reserved0 || !interface.evidence_hash ||
      !interface.interface_id || !interface.provenance_hash ||
      !interface.sealing_identity ||
      interface.adapter_manifest_identity !=
          r->expected_adapter_manifest_identity ||
      interface.adapter_conformance_identity !=
          r->expected_adapter_conformance_identity ||
      interface.canonical_action_schema_identity !=
          r->expected_action_schema_identity ||
      interface.registered_canonical_action_schema_identity != schema.schema_id ||
      interface.registered_canonical_action_schema_identity !=
          manifest.canonical_action_schema_identity ||
      interface.target_action_schema_identity !=
          manifest.target_action_schema_identity ||
      !interface.embodiment_id || !interface.action_space_id)
    return invalid;
  bool seen[WM_ADAPTER_MAX_CHANNELS] = {};
  for (uint32_t i = 0; i < WM_ADAPTER_MAX_CHANNELS; ++i) {
    const auto &axis = interface.axes[i];
    if (i >= interface.action_dimension) {
      if (!zero(&axis, sizeof(axis)))
        return invalid;
      continue;
    }
    if (axis.struct_size != sizeof(axis) || axis.abi_version != 199 ||
        axis.target_index != i || !mode_bit(axis.action_kind) ||
        !axis.target_unit || axis.reserved0 || axis.reserved1 || axis.reserved2 ||
        !axis.channel_id)
      return invalid;
    for (uint32_t prior = 0; prior < i; ++prior)
      if (interface.axes[prior].channel_id == axis.channel_id)
        return invalid;
  }
  for (uint32_t source = 0; source < manifest.action_dimension; ++source) {
    const uint32_t target = manifest.action_target_axis[source];
    if (target >= manifest.action_dimension || seen[target] ||
        (manifest.action_sign[source] != 1 &&
         manifest.action_sign[source] != -1) ||
        !std::isfinite(manifest.action_target_scale[source]) ||
        manifest.action_target_scale[source] <= 0 ||
        !std::isfinite(manifest.action_lower_limit[target]) ||
        !std::isfinite(manifest.action_upper_limit[target]) ||
        manifest.action_lower_limit[target] >
            manifest.action_upper_limit[target] ||
        !(manifest.action_mode_mask &
          mode_bit(schema.coordinates[source].action_kind)))
      return invalid;
    seen[target] = true;
  }
  for (uint32_t i = manifest.action_dimension; i < WM_ADAPTER_MAX_CHANNELS; ++i)
    if (manifest.action_target_axis[i] || manifest.action_sign[i] ||
        manifest.action_target_scale[i] != 0 ||
        manifest.action_lower_limit[i] != 0 ||
        manifest.action_upper_limit[i] != 0)
      return invalid;

  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 199;
  c.accepted = 1;
  c.revision = r->revision;
  c.target_class = manifest.target_class;
  c.action_dimension = manifest.action_dimension;
  c.adapter_conformant = 1;
  c.mapping_bijective = 1;
  c.proposal_only = 1;
  c.evidence_hash = r->evidence_hash;
  c.materialization_id = r->materialization_id;
  c.provenance_hash = r->provenance_hash;
  c.inference_identity = r->expected_inference_identity;
  c.inference_id = inference.inference_id;
  c.provider_result_identity = inference.result_identity;
  c.action_schema_identity = r->expected_action_schema_identity;
  c.adapter_manifest_identity = r->expected_adapter_manifest_identity;
  c.registered_action_schema_identity = schema.schema_id;
  c.adapter_conformance_identity = r->expected_adapter_conformance_identity;
  c.interface_identity = r->expected_interface_identity;
  c.interface_id = interface.interface_id;
  c.embodiment_id = interface.embodiment_id;
  c.action_space_id = interface.action_space_id;
  c.target_action_schema_identity = interface.target_action_schema_identity;
  bool finite = true, bounds = true;
  for (uint32_t source = 0; source < manifest.action_dimension; ++source) {
    const uint32_t target = manifest.action_target_axis[source];
    const double value = inference.proposal.canonical_action[source] *
                         manifest.action_target_scale[source] *
                         static_cast<double>(manifest.action_sign[source]);
    finite = finite && std::isfinite(value);
    bounds = bounds && value >= manifest.action_lower_limit[target] &&
             value <= manifest.action_upper_limit[target];
    c.source_coordinate_ids[target] = schema.coordinates[source].coordinate_id;
    c.channel_ids[target] = interface.axes[target].channel_id;
    c.action_kinds[target] = interface.axes[target].action_kind;
    c.target_units[target] = interface.axes[target].target_unit;
    c.values[target] = value;
    c.lower_bounds[target] = manifest.action_lower_limit[target];
    c.upper_bounds[target] = manifest.action_upper_limit[target];
  }
  c.finite_values = finite;
  c.bounds_respected = bounds;
  if (!interface.available) {
    c.status = WM_LIVE_EMBODIMENT_ACTION_ABSTAINED;
    c.abstained = 1;
    c.abstention_reason = WM_LIVE_EMBODIMENT_ACTION_ABSTAIN_UNAVAILABLE;
    std::memset(c.values, 0, sizeof(c.values));
  } else if (!finite || !bounds) {
    c.status = WM_LIVE_EMBODIMENT_ACTION_ABSTAINED;
    c.abstained = 1;
    c.abstention_reason = WM_LIVE_EMBODIMENT_ACTION_ABSTAIN_BOUNDS;
    std::memset(c.values, 0, sizeof(c.values));
  } else {
    c.status = WM_LIVE_EMBODIMENT_ACTION_MATERIALIZED;
    c.materialized = 1;
  }
  wm_live_embodiment_action_summary s{};
  summarize(c, s);
  *out = c;
  *sum = s;
  return 0;
}
