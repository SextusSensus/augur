#include "worldmodel_live_joint_effort_demand_binding.h"

#include <cmath>
#include <cstdint>
#include <cstring>

namespace {
constexpr uint32_t invalid = 1, alias = 7;
thread_local wm_live_joint_effort_demand_binding_certificate scratch;

uint64_t content_id(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}

bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  if (!an || !bn) return false;
  return x < y ? y - x < an : x - y < bn;
}

bool all_zero(const void *p, size_t n) {
  const auto *bytes = static_cast<const unsigned char *>(p);
  for (size_t i = 0; i < n; ++i) if (bytes[i] != 0) return false;
  return true;
}

bool valid_dimensions(const wm_live_action_dimensional_semantics_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 204 || c.accepted != 1 ||
      c.status != WM_LIVE_ACTION_DIMENSIONS_BOUND || c.bound != 1 || c.abstained ||
      c.abstention_reason || c.target_class == 0 || c.action_dimension == 0 ||
      c.action_dimension > WM_ADAPTER_MAX_CHANNELS ||
      c.descriptor_count != c.action_dimension || c.lineage_valid != 1 ||
      c.registry_valid != 1 || c.action_dimension_valid != 1 ||
      c.state_dimension_valid != 1 || c.proposal_only != 1 ||
      c.unit_conversion_proven || c.calibration_correctness_proven ||
      c.dynamics_proven || c.actuator_feasible || c.collision_free ||
      c.runtime_active || c.controller_authorized || c.policy_authorized ||
      c.hardware_approved || c.safety_authorized || c.deployment_authorized ||
      c.execution_authorized || !c.semantics_id || !c.binding_identity ||
      !c.materialization_identity || !c.action_schema_identity) return false;
  for (uint32_t i = 0; i < WM_ADAPTER_MAX_CHANNELS; ++i) {
    const auto &d = c.descriptors[i];
    if (i >= c.action_dimension) {
      if (!all_zero(&d, sizeof(d))) return false;
    } else if (d.struct_size != sizeof(d) || d.abi_version != 204 ||
               d.target_channel_id == 0 || d.source_coordinate_id == 0 ||
               d.action_kind == 0 || d.dimension_kind == 0 ||
               d.canonical_unit_code == 0 || d.target_unit_code == 0) return false;
  }
  return true;
}

bool valid_binding(const wm_live_action_state_semantic_binding_certificate &c) {
  return c.struct_size == sizeof(c) && c.abi_version == 202 && c.accepted == 1 &&
         c.status == WM_LIVE_ACTION_STATE_SEMANTICS_BOUND && c.bound == 1 &&
         !c.abstained && !c.abstention_reason && c.lineage_valid == 1 &&
         c.mapping_valid == 1 && c.state_semantics_valid == 1 &&
         c.finite_transform == 1 && c.proposal_only == 1 && !c.dynamics_proven &&
         !c.collision_free && !c.controller_authorized && !c.hardware_approved &&
         !c.safety_authorized && !c.execution_authorized && c.action_dimension > 0 &&
         c.action_dimension <= WM_ADAPTER_MAX_CHANNELS && c.binding_id != 0 &&
         c.materialization_identity != 0 && c.action_schema_identity != 0 &&
         c.current_ingress_identity != 0 && c.current_snapshot_identity != 0;
}

bool valid_materialization(const wm_live_embodiment_action_certificate &c) {
  return c.struct_size == sizeof(c) && c.abi_version == 199 && c.accepted == 1 &&
         c.status == WM_LIVE_EMBODIMENT_ACTION_MATERIALIZED && c.materialized == 1 &&
         !c.abstained && !c.abstention_reason && c.adapter_conformant == 1 &&
         c.mapping_bijective == 1 && c.finite_values == 1 && c.bounds_respected == 1 &&
         c.proposal_only == 1 && !c.runtime_active && !c.controller_authorized &&
         !c.hardware_approved && !c.safety_authorized && !c.execution_authorized &&
         c.action_dimension > 0 && c.action_dimension <= WM_ADAPTER_MAX_CHANNELS &&
         c.materialization_id != 0 && c.inference_identity != 0;
}

bool valid_inference(const wm_authenticated_live_provider_inference_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 198 || c.accepted != 1 ||
      c.status != WM_LIVE_INFERENCE_COMPLETE || c.complete != 1 || c.abstained ||
      c.abstention_reason || c.dimensions_valid != 1 || c.finite_result != 1 ||
      c.canonical_unused_zero != 1 || c.proposal_only != 1 ||
      c.controller_authorized || c.hardware_approved || c.execution_authorized ||
      c.physical_correctness_proven || c.safety_proven || c.deployment_authorized ||
      !c.inference_id || !c.action_schema_identity) return false;
  const auto &p = c.proposal;
  if (p.struct_size != sizeof(p) || p.status || p.action_dimension == 0 ||
      p.action_dimension > WM_OFFLINE_INFERENCE_MAX_VALUES || p.reserved0 ||
      p.reserved1 || p.reserved2 || p.reserved3) return false;
  for (uint32_t i = 0; i < WM_OFFLINE_INFERENCE_MAX_VALUES; ++i) {
    if (i < p.action_dimension) {
      if (!std::isfinite(p.canonical_action[i])) return false;
    } else if (p.canonical_action[i] != 0) return false;
  }
  return true;
}

bool valid_schema(const wm_canonical_live_action_schema &s) {
  if (s.struct_size != sizeof(s) || s.abi_version != 198 || s.proposal_only != 1 ||
      !s.revision || !s.action_dimension ||
      s.action_dimension > WM_OFFLINE_INFERENCE_MAX_VALUES || s.reserved0 ||
      !s.schema_id) return false;
  for (uint32_t i = 0; i < WM_OFFLINE_INFERENCE_MAX_VALUES; ++i) {
    const auto &c = s.coordinates[i];
    if (i >= s.action_dimension) {
      if (!all_zero(&c, sizeof(c))) return false;
    } else if (c.struct_size != sizeof(c) || c.abi_version != 198 ||
               c.action_index != i || !c.action_kind || !c.unit || !c.entity_id ||
               !c.coordinate_id || !std::isfinite(c.lower_bound) ||
               !std::isfinite(c.upper_bound) || c.lower_bound > c.upper_bound) return false;
  }
  return true;
}

bool valid_ingress(const wm_structured_observation_ingress_certificate &c) {
  const auto &s = c.snapshot;
  return c.struct_size == sizeof(c) && c.abi_version == 196 && c.accepted == 1 &&
         c.status == WM_WORLD_STATE_INGRESS_COMPLETE && c.complete == 1 &&
         !c.abstained && !c.abstention_reason && c.canonical_order == 1 &&
         c.interval_consistent == 1 && c.permutation_invariant == 1 &&
         !c.controller_authorized && !c.hardware_approved && !c.safety_authorized &&
         !c.execution_authorized && c.ingress_id != 0 && c.snapshot_identity != 0 &&
         c.snapshot_identity == content_id(&s, sizeof(s)) &&
         s.struct_size == sizeof(s) && s.abi_version == 127 && s.proposal_only == 1 &&
         s.channel_count > 0 && s.channel_count <= WM_MAX_PHYSICAL_STATE_CHANNELS &&
         s.snapshot_id != 0 && s.embodiment_id != 0 && s.action_space_id != 0;
}

int source_index(const wm_canonical_live_action_schema &s, uint64_t coordinate_id) {
  int found = -1;
  for (uint32_t i = 0; i < s.action_dimension; ++i) {
    if (s.coordinates[i].coordinate_id == coordinate_id) {
      if (found >= 0) return -2;
      found = static_cast<int>(i);
    }
  }
  return found;
}

void summarize(const wm_live_joint_effort_demand_binding_certificate &c,
               wm_live_joint_effort_demand_binding_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s); s.abi_version = 205; s.status = c.status;
  s.accepted = c.accepted; s.bound = c.bound; s.abstained = c.abstained;
  s.abstention_reason = c.abstention_reason; s.proposal_only = 1;
  s.target_class = c.target_class; s.action_dimension = c.action_dimension;
  s.effort_demand_count = c.effort_demand_count;
  s.torque_demand_count = c.torque_demand_count; s.force_demand_count = c.force_demand_count;
  s.lineage_valid = c.lineage_valid; s.same_joint_velocity_valid = c.same_joint_velocity_valid;
  s.finite_intervals = c.finite_intervals; s.inverse_dynamics_proven = c.inverse_dynamics_proven;
  s.actuator_feasible = c.actuator_feasible; s.runtime_active = c.runtime_active;
  s.controller_authorized = c.controller_authorized; s.hardware_approved = c.hardware_approved;
  s.safety_authorized = c.safety_authorized; s.execution_authorized = c.execution_authorized;
  s.demand_binding_id = c.demand_binding_id;
  s.dimensional_semantics_id = c.dimensional_semantics_id;
  s.semantic_binding_id = c.semantic_binding_id; s.materialization_id = c.materialization_id;
  s.inference_id = c.inference_id; s.current_ingress_id = c.current_ingress_id;
  s.current_snapshot_id = c.current_snapshot_id; s.embodiment_id = c.embodiment_id;
  s.action_space_id = c.action_space_id; s.current_tick = c.current_tick;
}
}

extern "C" uint32_t wm_bind_live_joint_effort_demands(
    const wm_live_joint_effort_demand_binding_request *q,
    wm_live_joint_effort_demand_binding_certificate *out,
    wm_live_joint_effort_demand_binding_summary *sum) {
  if (!q || !out || !sum || !q->dimensional_semantics || !q->semantic_binding ||
      !q->materialization || !q->inference || !q->action_schema || !q->current_ingress)
    return invalid;
  const void *inputs[] = {q, q->dimensional_semantics, q->semantic_binding,
                          q->materialization, q->inference, q->action_schema,
                          q->current_ingress};
  const size_t sizes[] = {sizeof(*q), sizeof(*q->dimensional_semantics),
                          sizeof(*q->semantic_binding), sizeof(*q->materialization),
                          sizeof(*q->inference), sizeof(*q->action_schema),
                          sizeof(*q->current_ingress)};
  if (overlaps(out, sizeof(*out), sum, sizeof(*sum))) return alias;
  for (size_t i = 0; i < 7; ++i)
    if (overlaps(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlaps(sum, sizeof(*sum), inputs[i], sizes[i])) return alias;
  if (q->struct_size != sizeof(*q) || q->abi_version != 205 || q->proposal_only != 1 ||
      !q->revision || q->reserved0 || q->reserved1 || q->reserved2 || q->reserved3 ||
      !q->evidence_hash || !q->demand_binding_id || !q->provenance_hash ||
      !q->expected_dimensional_semantics_identity || !q->expected_semantic_binding_identity ||
      !q->expected_materialization_identity || !q->expected_inference_identity ||
      !q->expected_action_schema_identity || !q->expected_current_ingress_identity ||
      q->expected_dimensional_semantics_identity != content_id(q->dimensional_semantics, sizeof(*q->dimensional_semantics)) ||
      q->expected_semantic_binding_identity != content_id(q->semantic_binding, sizeof(*q->semantic_binding)) ||
      q->expected_materialization_identity != content_id(q->materialization, sizeof(*q->materialization)) ||
      q->expected_inference_identity != content_id(q->inference, sizeof(*q->inference)) ||
      q->expected_action_schema_identity != content_id(q->action_schema, sizeof(*q->action_schema)) ||
      q->expected_current_ingress_identity != content_id(q->current_ingress, sizeof(*q->current_ingress)) ||
      !valid_dimensions(*q->dimensional_semantics) || !valid_binding(*q->semantic_binding) ||
      !valid_materialization(*q->materialization) || !valid_inference(*q->inference) ||
      !valid_schema(*q->action_schema) || !valid_ingress(*q->current_ingress)) return invalid;

  const auto &d = *q->dimensional_semantics; const auto &b = *q->semantic_binding;
  const auto &m = *q->materialization; const auto &i = *q->inference;
  const auto &schema = *q->action_schema; const auto &g = *q->current_ingress;
  if (d.binding_identity != q->expected_semantic_binding_identity ||
      d.materialization_identity != q->expected_materialization_identity ||
      d.action_schema_identity != q->expected_action_schema_identity ||
      b.materialization_identity != q->expected_materialization_identity ||
      b.action_schema_identity != q->expected_action_schema_identity ||
      b.current_ingress_identity != q->expected_current_ingress_identity ||
      b.current_snapshot_identity != g.snapshot_identity || b.current_snapshot_id != g.snapshot.snapshot_id ||
      m.inference_identity != q->expected_inference_identity ||
      m.action_schema_identity != q->expected_action_schema_identity ||
      i.action_schema_identity != q->expected_action_schema_identity ||
      d.action_dimension != b.action_dimension || d.action_dimension != m.action_dimension ||
      d.action_dimension != schema.action_dimension || d.action_dimension != i.proposal.action_dimension ||
      d.embodiment_id != b.embodiment_id || d.embodiment_id != m.embodiment_id ||
      d.embodiment_id != g.snapshot.embodiment_id || d.action_space_id != b.action_space_id ||
      d.action_space_id != m.action_space_id || d.action_space_id != g.snapshot.action_space_id)
    return invalid;

  auto &c = scratch; std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c); c.abi_version = 205; c.accepted = 1; c.revision = q->revision;
  c.target_class = d.target_class; c.action_dimension = d.action_dimension;
  c.proposal_only = 1; c.evidence_hash = q->evidence_hash;
  c.demand_binding_id = q->demand_binding_id; c.provenance_hash = q->provenance_hash;
  c.dimensional_semantics_identity = q->expected_dimensional_semantics_identity;
  c.dimensional_semantics_id = d.semantics_id;
  c.semantic_binding_identity = q->expected_semantic_binding_identity; c.semantic_binding_id = b.binding_id;
  c.materialization_identity = q->expected_materialization_identity; c.materialization_id = m.materialization_id;
  c.inference_identity = q->expected_inference_identity; c.inference_id = i.inference_id;
  c.action_schema_identity = q->expected_action_schema_identity;
  c.current_ingress_identity = q->expected_current_ingress_identity; c.current_ingress_id = g.ingress_id;
  c.current_snapshot_identity = g.snapshot_identity; c.current_snapshot_id = g.snapshot.snapshot_id;
  c.embodiment_id = d.embodiment_id; c.action_space_id = d.action_space_id;
  c.current_tick = g.snapshot.observation_tick;
  auto abstain = [&](uint32_t reason) {
    c.status = WM_LIVE_JOINT_EFFORT_DEMANDS_ABSTAINED; c.abstained = 1;
    c.abstention_reason = reason; summarize(c, *sum); std::memcpy(out, &c, sizeof(c));
    return uint32_t(0);
  };
  if (d.target_class != WM_ADAPTER_TARGET_ROBOT)
    return abstain(WM_LIVE_JOINT_EFFORT_ABSTAIN_UNSUPPORTED_TARGET);

  for (uint32_t target = 0; target < d.action_dimension; ++target) {
    const auto &descriptor = d.descriptors[target];
    if (descriptor.dimension_kind != WM_LIVE_ACTION_DIMENSION_TORQUE &&
        descriptor.dimension_kind != WM_LIVE_ACTION_DIMENSION_FORCE) continue;
    const auto &relation = b.relations[target];
    const int source = source_index(schema, descriptor.source_coordinate_id);
    if (source < 0 || descriptor.action_kind != WM_LIVE_ACTION_KIND_EFFORT ||
        relation.action_kind != WM_LIVE_ACTION_KIND_EFFORT ||
        relation.relation_kind != WM_LIVE_ACTION_STATE_RELATION_NO_STANDARD_ANALOG ||
        relation.entity_kind != WM_STATE_ENTITY_ROBOT_JOINT ||
        relation.source_coordinate_id != descriptor.source_coordinate_id ||
        relation.target_channel_id != descriptor.target_channel_id ||
        m.source_coordinate_ids[target] != descriptor.source_coordinate_id ||
        m.channel_ids[target] != descriptor.target_channel_id ||
        schema.coordinates[source].action_kind != WM_LIVE_ACTION_KIND_EFFORT ||
        schema.coordinates[source].unit != descriptor.canonical_unit_code ||
        schema.coordinates[source].entity_id != relation.entity_id)
      return abstain(WM_LIVE_JOINT_EFFORT_ABSTAIN_DIMENSION_MISMATCH);
    const uint32_t expected_effort = descriptor.dimension_kind == WM_LIVE_ACTION_DIMENSION_TORQUE
                                         ? WM_LIVE_ACTION_SI_UNIT_NEWTON_METER
                                         : WM_LIVE_ACTION_SI_UNIT_NEWTON;
    const uint32_t expected_velocity = descriptor.dimension_kind == WM_LIVE_ACTION_DIMENSION_TORQUE
                                           ? WM_STATE_UNIT_RADIAN_PER_SECOND
                                           : WM_STATE_UNIT_METER_PER_SECOND;
    if (descriptor.canonical_unit_code != expected_effort)
      return abstain(WM_LIVE_JOINT_EFFORT_ABSTAIN_DIMENSION_MISMATCH);
    int velocity = -1;
    for (uint32_t k = 0; k < g.snapshot.channel_count; ++k) {
      const auto &state = g.snapshot.channels[k];
      if (state.entity_id == relation.entity_id && state.entity_kind == WM_STATE_ENTITY_ROBOT_JOINT &&
          state.quantity_kind == WM_STATE_QUANTITY_JOINT_VELOCITY &&
          state.component_index == relation.component_index) {
        if (velocity >= 0) return abstain(WM_LIVE_JOINT_EFFORT_ABSTAIN_VELOCITY_AMBIGUOUS);
        velocity = static_cast<int>(k);
      }
    }
    if (velocity < 0) return abstain(WM_LIVE_JOINT_EFFORT_ABSTAIN_VELOCITY_MISSING);
    const auto &state = g.snapshot.channels[velocity];
    if (state.unit != expected_velocity)
      return abstain(WM_LIVE_JOINT_EFFORT_ABSTAIN_DIMENSION_MISMATCH);
    if (!std::isfinite(state.nominal_value) || !std::isfinite(state.lower_bound) ||
        !std::isfinite(state.upper_bound) || state.lower_bound > state.nominal_value ||
        state.nominal_value > state.upper_bound)
      return invalid;
    auto &record = c.demands[c.effort_demand_count++];
    record.struct_size = sizeof(record); record.abi_version = 205; record.target_index = target;
    record.dimension_kind = descriptor.dimension_kind;
    record.canonical_effort_unit = expected_effort; record.canonical_velocity_unit = expected_velocity;
    record.component_index = relation.component_index;
    record.source_coordinate_id = descriptor.source_coordinate_id;
    record.target_channel_id = descriptor.target_channel_id; record.joint_id = relation.entity_id;
    record.canonical_effort = i.proposal.canonical_action[source];
    record.velocity_nominal = state.nominal_value; record.velocity_lower = state.lower_bound;
    record.velocity_upper = state.upper_bound;
    if (descriptor.dimension_kind == WM_LIVE_ACTION_DIMENSION_TORQUE) ++c.torque_demand_count;
    else ++c.force_demand_count;
  }
  if (!c.effort_demand_count) return abstain(WM_LIVE_JOINT_EFFORT_ABSTAIN_NO_EFFORT_CHANNEL);
  c.lineage_valid = 1; c.dimensional_semantics_valid = 1;
  c.same_joint_velocity_valid = 1; c.finite_intervals = 1;
  c.bound = 1; c.status = WM_LIVE_JOINT_EFFORT_DEMANDS_BOUND;
  summarize(c, *sum); std::memcpy(out, &c, sizeof(c)); return 0;
}
