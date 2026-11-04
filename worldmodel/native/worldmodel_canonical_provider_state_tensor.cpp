#include "worldmodel_canonical_provider_state_tensor.h"

#include <cmath>
#include <cstddef>
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_canonical_provider_state_tensor_certificate scratch;

bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  if (!an || !bn)
    return false;
  return x < y ? y - x < an : x - y < bn;
}

bool zero_feature(const wm_provider_state_feature_mapping &f) {
  wm_provider_state_feature_mapping z{};
  return std::memcmp(&f, &z, sizeof(f)) == 0;
}

template <class T> bool zero_record(const T &value) {
  T zero{};
  return std::memcmp(&value, &zero, sizeof(value)) == 0;
}

template <class A, class B> bool same_channel(const A &a, const B &b) {
  return a.entity_id == b.entity_id && a.entity_kind == b.entity_kind &&
         a.quantity_kind == b.quantity_kind &&
         a.component_index == b.component_index && a.unit == b.unit;
}

template <class A> bool channel_less(const A &a, const A &b) {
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

bool valid_state_channel(const wm_physical_state_channel &s) {
  if (!s.entity_id || s.reserved0 || s.reserved1 ||
      !std::isfinite(s.nominal_value) || !std::isfinite(s.lower_bound) ||
      !std::isfinite(s.upper_bound) || s.lower_bound > s.nominal_value ||
      s.nominal_value > s.upper_bound)
    return false;
  if (s.entity_kind == WM_STATE_ENTITY_ROBOT_JOINT)
    return s.component_index == 0 &&
           ((s.quantity_kind == WM_STATE_QUANTITY_JOINT_POSITION &&
             (s.unit == WM_STATE_UNIT_RADIAN || s.unit == WM_STATE_UNIT_METER)) ||
            (s.quantity_kind == WM_STATE_QUANTITY_JOINT_VELOCITY &&
             (s.unit == WM_STATE_UNIT_RADIAN_PER_SECOND ||
              s.unit == WM_STATE_UNIT_METER_PER_SECOND)));
  if (s.entity_kind == WM_STATE_ENTITY_OBJECT) {
    if (s.quantity_kind == WM_STATE_QUANTITY_OBJECT_POSITION)
      return s.component_index < 3 && s.unit == WM_STATE_UNIT_METER;
    if (s.quantity_kind == WM_STATE_QUANTITY_OBJECT_ORIENTATION)
      return s.component_index < 4 && s.unit == WM_STATE_UNIT_DIMENSIONLESS;
    if (s.quantity_kind == WM_STATE_QUANTITY_OBJECT_LINEAR_VELOCITY)
      return s.component_index < 3 &&
             s.unit == WM_STATE_UNIT_METER_PER_SECOND;
    return s.quantity_kind == WM_STATE_QUANTITY_OBJECT_ANGULAR_VELOCITY &&
           s.component_index < 3 &&
           s.unit == WM_STATE_UNIT_RADIAN_PER_SECOND;
  }
  if (s.entity_kind != WM_STATE_ENTITY_CONTACT || s.component_index)
    return false;
  if (s.quantity_kind == WM_STATE_QUANTITY_CONTACT_GAP)
    return s.unit == WM_STATE_UNIT_METER;
  if (s.quantity_kind == WM_STATE_QUANTITY_CONTACT_NORMAL_FORCE)
    return s.unit == WM_STATE_UNIT_NEWTON;
  return s.quantity_kind == WM_STATE_QUANTITY_CONTACT_ACTIVE &&
         s.unit == WM_STATE_UNIT_BINARY && s.lower_bound >= 0 &&
         s.upper_bound <= 1;
}

bool valid_ingress(const wm_structured_observation_ingress_certificate &c) {
  if (c.struct_size != sizeof(c) ||
      c.abi_version != WM_STRUCTURED_OBSERVATION_INGRESS_ABI_VERSION ||
      c.accepted != 1 || !c.revision || !c.source_count ||
      c.source_count > WM_MAX_OBSERVATION_SOURCES ||
      c.observation_count > WM_MAX_STRUCTURED_OBSERVATIONS || !c.channel_count ||
      c.channel_count > WM_MAX_PHYSICAL_STATE_CHANNELS ||
      c.canonical_order != 1 || c.permutation_invariant != 1 ||
      c.perception_correctness_proven || c.environment_complete ||
      c.causality_proven || c.controller_authorized || c.runtime_active ||
      c.hardware_approved || c.safety_authorized || c.execution_authorized ||
      c.image_processing_used || c.video_processing_used ||
      c.world_generation_used || c.reserved0 || !c.evidence_hash ||
      !c.ingress_id || !c.provenance_hash || !c.input_content_identity ||
      !c.snapshot_identity)
    return false;
  if ((c.status == WM_WORLD_STATE_INGRESS_COMPLETE) != (c.complete == 1) ||
      (c.status == WM_WORLD_STATE_INGRESS_ABSTAINED) != (c.abstained == 1) ||
      c.complete + c.abstained != 1)
    return false;
  const auto snapshot_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&c.snapshot), sizeof(c.snapshot));
  if (snapshot_identity != c.snapshot_identity ||
      c.snapshot.struct_size != sizeof(c.snapshot) ||
      c.snapshot.abi_version != WM_PHYSICAL_STATE_SNAPSHOT_BINDING_ABI_VERSION ||
      c.snapshot.proposal_only != 1 ||
      !c.snapshot.snapshot_revision || c.snapshot.reserved0 ||
      c.snapshot.reserved1 || c.snapshot.reserved2 ||
      c.snapshot.channel_count != c.channel_count ||
      !c.snapshot.snapshot_evidence_hash || !c.snapshot.snapshot_id ||
      !c.snapshot.snapshot_provenance_hash || !c.snapshot.live_state_identity ||
      c.snapshot.embodiment_id == 0 || c.snapshot.action_space_id == 0 ||
      c.snapshot.clock_domain_id == 0)
    return false;
  if (c.observed_count + c.persisted_count + c.missing_count +
          c.conflicting_count !=
      c.channel_count)
    return false;
  uint32_t observed = 0, persisted = 0, missing = 0, conflicting = 0;
  for (uint32_t i = 0; i < WM_MAX_PHYSICAL_STATE_CHANNELS; ++i) {
    if (i >= c.channel_count) {
      if (!zero_record(c.receipts[i]) || !zero_record(c.snapshot.channels[i]))
        return false;
      continue;
    }
    const auto &r = c.receipts[i];
    if (!r.entity_id || r.reserved0 || r.status < WM_WORLD_STATE_CHANNEL_OBSERVED ||
        r.status > WM_WORLD_STATE_CHANNEL_CONFLICTING)
      return false;
    if (i && !channel_less(c.receipts[i - 1], r))
      return false;
    observed += r.status == WM_WORLD_STATE_CHANNEL_OBSERVED;
    persisted += r.status == WM_WORLD_STATE_CHANNEL_PERSISTED;
    missing += r.status == WM_WORLD_STATE_CHANNEL_MISSING;
    conflicting += r.status == WM_WORLD_STATE_CHANNEL_CONFLICTING;
    if (c.complete) {
      const auto &s = c.snapshot.channels[i];
      if (!valid_state_channel(s) || !same_channel(r, s) ||
          (r.status != WM_WORLD_STATE_CHANNEL_OBSERVED &&
           r.status != WM_WORLD_STATE_CHANNEL_PERSISTED) ||
          r.lower_bound != s.lower_bound || r.upper_bound != s.upper_bound)
        return false;
    } else if ((r.status == WM_WORLD_STATE_CHANNEL_MISSING ||
                r.status == WM_WORLD_STATE_CHANNEL_CONFLICTING) &&
               !zero_record(c.snapshot.channels[i])) {
      return false;
    }
  }
  return observed == c.observed_count && persisted == c.persisted_count &&
         missing == c.missing_count && conflicting == c.conflicting_count;
}

bool valid_schema(const wm_provider_state_tensor_schema &s) {
  if (s.struct_size != sizeof(s) ||
      s.abi_version != WM_CANONICAL_PROVIDER_STATE_TENSOR_ABI_VERSION ||
      s.proposal_only != 1 || !s.revision || !s.state_dimension ||
      s.state_dimension > WM_OFFLINE_INFERENCE_MAX_VALUES ||
      s.memory_dimension > WM_OFFLINE_INFERENCE_MAX_VALUES ||
      s.numerical_mode != WM_OFFLINE_INFERENCE_NUMERICAL_BINARY64 ||
      s.tensor_layout != WM_OFFLINE_INFERENCE_LAYOUT_DENSE_ROW_MAJOR ||
      s.missing_data_policy != WM_ADAPTER_MISSING_REJECT || s.reserved0 ||
      s.reserved1 || s.reserved2 || !s.evidence_hash || !s.schema_id ||
      !s.provenance_hash || !s.sealing_identity)
    return false;
  for (uint32_t i = 0; i < WM_OFFLINE_INFERENCE_MAX_VALUES; ++i) {
    const auto &f = s.features[i];
    if (i >= s.state_dimension) {
      if (!zero_feature(f))
        return false;
      continue;
    }
    if (f.struct_size != sizeof(f) ||
        f.abi_version != WM_CANONICAL_PROVIDER_STATE_TENSOR_ABI_VERSION ||
        f.tensor_index != i ||
        f.statistic < WM_PROVIDER_STATE_STATISTIC_NOMINAL ||
        f.statistic > WM_PROVIDER_STATE_STATISTIC_WIDTH || !f.entity_id ||
        !f.entity_kind || !f.quantity_kind || !f.unit ||
        !std::isfinite(f.offset) || !std::isfinite(f.scale) || f.scale == 0)
      return false;
    for (uint32_t j = 0; j < i; ++j)
      if (same_channel(f, s.features[j]) &&
          f.statistic == s.features[j].statistic)
        return false;
  }
  return true;
}

void fill_summary(const wm_canonical_provider_state_tensor_certificate &c,
                  wm_canonical_provider_state_tensor_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = WM_CANONICAL_PROVIDER_STATE_TENSOR_ABI_VERSION;
  s.status = c.status;
  s.accepted = c.accepted;
  s.materialized = c.materialized;
  s.abstained = c.abstained;
  s.abstention_reason = c.abstention_reason;
  s.proposal_only = 1;
  s.state_dimension = c.state_dimension;
  s.memory_dimension = c.memory_dimension;
  s.mapped_feature_count = c.mapped_feature_count;
  s.materialization_id = c.materialization_id;
  s.ingress_id = c.ingress_id;
  s.schema_id = c.schema_id;
}
} // namespace

extern "C" uint32_t wm_materialize_canonical_provider_state_tensor(
    const wm_canonical_provider_state_tensor_request *q,
    wm_canonical_provider_state_tensor_certificate *out,
    wm_canonical_provider_state_tensor_summary *summary) {
  if (!q || !out || !summary || !q->ingress || !q->schema)
    return INVALID;
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlap(out, sizeof(*out), q, sizeof(*q)) ||
      overlap(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlap(out, sizeof(*out), q->ingress, sizeof(*q->ingress)) ||
      overlap(summary, sizeof(*summary), q->ingress, sizeof(*q->ingress)) ||
      overlap(out, sizeof(*out), q->schema, sizeof(*q->schema)) ||
      overlap(summary, sizeof(*summary), q->schema, sizeof(*q->schema)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) ||
      q->abi_version != WM_CANONICAL_PROVIDER_STATE_TENSOR_ABI_VERSION ||
      q->proposal_only != 1 || !q->revision || q->reserved0 || q->reserved1 ||
      q->reserved2 || !q->evidence_hash || !q->materialization_id ||
      !q->provenance_hash || !q->expected_ingress_identity ||
      !q->expected_schema_identity || !valid_ingress(*q->ingress) ||
      !valid_schema(*q->schema))
    return INVALID;
  const uint64_t ingress_identity = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(q->ingress),
                     sizeof(*q->ingress)),
                 schema_identity = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(q->schema),
                     sizeof(*q->schema));
  if (ingress_identity != q->expected_ingress_identity ||
      schema_identity != q->expected_schema_identity)
    return INVALID;
  for (uint32_t i = 0; i < WM_OFFLINE_INFERENCE_MAX_VALUES; ++i)
    if ((i < q->schema->memory_dimension && !std::isfinite(q->memory_in[i])) ||
        (i >= q->schema->memory_dimension && q->memory_in[i] != 0))
      return INVALID;

  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = WM_CANONICAL_PROVIDER_STATE_TENSOR_ABI_VERSION;
  c.accepted = 1;
  c.revision = q->revision;
  c.state_dimension = q->schema->state_dimension;
  c.memory_dimension = q->schema->memory_dimension;
  c.evidence_hash = q->evidence_hash;
  c.materialization_id = q->materialization_id;
  c.provenance_hash = q->provenance_hash;
  c.ingress_identity = ingress_identity;
  c.ingress_id = q->ingress->ingress_id;
  c.schema_identity = schema_identity;
  c.schema_id = q->schema->schema_id;
  const uint64_t identity_parts[] = {q->evidence_hash, q->materialization_id,
                                     q->provenance_hash, ingress_identity,
                                     schema_identity, q->step_index,
                                     wm_certificate_content_id(
                                         reinterpret_cast<const unsigned char *>(
                                             q->memory_in),
                                         sizeof(q->memory_in))};
  c.input_content_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(identity_parts),
      sizeof(identity_parts));
  c.provider_input.struct_size = sizeof(c.provider_input);
  c.provider_input.state_dimension = q->schema->state_dimension;
  c.provider_input.memory_dimension = q->schema->memory_dimension;
  c.provider_input.step_index = q->step_index;
  std::memcpy(c.provider_input.memory_in, q->memory_in,
              sizeof(c.provider_input.memory_in));

  if (!q->ingress->complete) {
    c.status = WM_PROVIDER_STATE_TENSOR_ABSTAINED;
    c.abstained = 1;
    c.abstention_reason = WM_PROVIDER_STATE_TENSOR_ABSTAIN_INGRESS;
  } else {
    for (uint32_t i = 0; i < q->schema->state_dimension; ++i) {
      const auto &f = q->schema->features[i];
      const wm_physical_state_channel *channel = nullptr;
      for (uint32_t j = 0; j < q->ingress->snapshot.channel_count; ++j)
        if (same_channel(f, q->ingress->snapshot.channels[j])) {
          channel = &q->ingress->snapshot.channels[j];
          break;
        }
      if (!channel) {
        c.status = WM_PROVIDER_STATE_TENSOR_ABSTAINED;
        c.abstained = 1;
        c.abstention_reason = WM_PROVIDER_STATE_TENSOR_ABSTAIN_CHANNEL;
        std::memset(c.provider_input.canonical_state, 0,
                    sizeof(c.provider_input.canonical_state));
        c.mapped_feature_count = 0;
        break;
      }
      double source = channel->nominal_value;
      if (f.statistic == WM_PROVIDER_STATE_STATISTIC_LOWER)
        source = channel->lower_bound;
      else if (f.statistic == WM_PROVIDER_STATE_STATISTIC_UPPER)
        source = channel->upper_bound;
      else if (f.statistic == WM_PROVIDER_STATE_STATISTIC_WIDTH)
        source = channel->upper_bound - channel->lower_bound;
      const double value = (source - f.offset) * f.scale;
      if (!std::isfinite(source) || !std::isfinite(value))
        return INVALID;
      c.provider_input.canonical_state[i] = value;
      ++c.mapped_feature_count;
    }
    if (!c.abstained) {
      c.status = WM_PROVIDER_STATE_TENSOR_MATERIALIZED;
      c.materialized = 1;
      c.exact_channel_identity = 1;
      c.affine_transform_verified = 1;
      c.finite_output = 1;
      c.canonical_tensor_order = 1;
    }
  }
  wm_canonical_provider_state_tensor_summary s{};
  fill_summary(c, s);
  *out = c;
  *summary = s;
  return 0;
}
