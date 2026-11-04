#include "worldmodel_structured_observation_world_state_ingress.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_structured_observation_ingress_certificate certificate_scratch;

bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  if (!an || !bn)
    return false;
  return x < y ? y - x < an : x - y < bn;
}

bool finite_interval(double nominal, double lower, double upper) {
  return std::isfinite(nominal) && std::isfinite(lower) &&
         std::isfinite(upper) && lower <= nominal && nominal <= upper;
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

int source_index(const wm_structured_observation_ingress_request &r,
                 uint64_t id) {
  for (uint32_t i = 0; i < r.source_count; ++i)
    if (r.sources[i].source_id == id)
      return static_cast<int>(i);
  return -1;
}

int prior_index(const wm_physical_state_snapshot *p,
                const wm_required_world_state_channel &required) {
  if (!p)
    return -1;
  for (uint32_t i = 0; i < p->channel_count; ++i)
    if (same_channel(p->channels[i], required))
      return static_cast<int>(i);
  return -1;
}

uint64_t canonical_record_identity(const void *records, size_t record_size,
                                   uint32_t count) {
  uint64_t identities[WM_MAX_STRUCTURED_OBSERVATIONS]{};
  const auto *bytes = static_cast<const unsigned char *>(records);
  for (uint32_t i = 0; i < count; ++i)
    identities[i] =
        wm_certificate_content_id(bytes + record_size * i, record_size);
  std::sort(identities, identities + count);
  return wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(identities),
      sizeof(*identities) * count);
}

uint64_t input_identity(const wm_structured_observation_ingress_request &r) {
  const uint64_t parts[] = {
      r.evidence_hash,
      r.ingress_id,
      r.provenance_hash,
      r.sealing_identity,
      r.snapshot_id,
      r.live_state_identity,
      r.embodiment_id,
      r.action_space_id,
      r.canonical_frame_id,
      r.clock_domain_id,
      r.current_tick,
      canonical_record_identity(r.sources, sizeof(*r.sources), r.source_count),
      canonical_record_identity(r.observations, sizeof(*r.observations),
                                r.observation_count),
      canonical_record_identity(r.required_channels,
                                sizeof(*r.required_channels),
                                r.required_channel_count),
      r.prior_snapshot ? wm_certificate_content_id(
                             reinterpret_cast<const unsigned char *>(
                                 r.prior_snapshot),
                             sizeof(*r.prior_snapshot))
                       : 0};
  return wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(parts), sizeof(parts));
}

void fill_summary(const wm_structured_observation_ingress_certificate &c,
                  wm_structured_observation_ingress_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = WM_STRUCTURED_OBSERVATION_INGRESS_ABI_VERSION;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.abstention_reason = c.abstention_reason;
  s.proposal_only = 1;
  s.source_count = c.source_count;
  s.observation_count = c.observation_count;
  s.channel_count = c.channel_count;
  s.observed_count = c.observed_count;
  s.persisted_count = c.persisted_count;
  s.missing_count = c.missing_count;
  s.conflicting_count = c.conflicting_count;
  s.ingress_id = c.ingress_id;
  s.snapshot_id = c.snapshot.snapshot_id;
  s.live_state_identity = c.snapshot.live_state_identity;
  s.observation_tick = c.snapshot.observation_tick;
}
} // namespace

extern "C" uint32_t wm_ingest_structured_observations(
    const wm_structured_observation_ingress_request *request,
    wm_structured_observation_ingress_certificate *output,
    wm_structured_observation_ingress_summary *summary) {
  if (!request || !output || !summary || !request->sources ||
      !request->required_channels)
    return INVALID;
  if (request->struct_size != sizeof(*request) ||
      request->abi_version != WM_STRUCTURED_OBSERVATION_INGRESS_ABI_VERSION ||
      request->proposal_only != 1 || !request->revision ||
      !request->source_count ||
      request->source_count > WM_MAX_OBSERVATION_SOURCES ||
      request->observation_count > WM_MAX_STRUCTURED_OBSERVATIONS ||
      !request->required_channel_count ||
      request->required_channel_count > WM_MAX_PHYSICAL_STATE_CHANNELS ||
      request->reserved0 || !request->evidence_hash || !request->ingress_id ||
      !request->provenance_hash || !request->sealing_identity ||
      !request->snapshot_id || !request->live_state_identity ||
      !request->embodiment_id || !request->action_space_id ||
      !request->canonical_frame_id || !request->clock_domain_id)
    return INVALID;
  if (request->observation_count && !request->observations)
    return INVALID;

  const size_t source_bytes = sizeof(*request->sources) * request->source_count;
  const size_t observation_bytes =
      sizeof(*request->observations) * request->observation_count;
  const size_t required_bytes =
      sizeof(*request->required_channels) * request->required_channel_count;
  const size_t prior_bytes = request->prior_snapshot ? sizeof(*request->prior_snapshot) : 0;
  const bool output_alias =
      overlap(output, sizeof(*output), summary, sizeof(*summary)) ||
      overlap(output, sizeof(*output), request, sizeof(*request)) ||
      overlap(summary, sizeof(*summary), request, sizeof(*request)) ||
      overlap(output, sizeof(*output), request->sources, source_bytes) ||
      overlap(summary, sizeof(*summary), request->sources, source_bytes) ||
      overlap(output, sizeof(*output), request->observations, observation_bytes) ||
      overlap(summary, sizeof(*summary), request->observations, observation_bytes) ||
      overlap(output, sizeof(*output), request->required_channels, required_bytes) ||
      overlap(summary, sizeof(*summary), request->required_channels, required_bytes) ||
      overlap(output, sizeof(*output), request->prior_snapshot, prior_bytes) ||
      overlap(summary, sizeof(*summary), request->prior_snapshot, prior_bytes);
  if (output_alias)
    return ALIAS;

  for (uint32_t i = 0; i < request->source_count; ++i) {
    const auto &s = request->sources[i];
    if (s.struct_size != sizeof(s) ||
        s.abi_version != WM_STRUCTURED_OBSERVATION_INGRESS_ABI_VERSION ||
        s.proposal_only != 1 || !s.revision || !s.source_kind || s.reserved0 ||
        s.reserved1 || s.reserved2 || !s.source_id || !s.adapter_id ||
        !s.schema_id || s.canonical_frame_id != request->canonical_frame_id ||
        s.clock_domain_id != request->clock_domain_id || !s.calibration_id ||
        !s.provenance_hash || !s.sealing_identity)
      return INVALID;
    for (uint32_t j = 0; j < i; ++j)
      if (request->sources[j].source_id == s.source_id)
        return INVALID;
  }

  uint32_t order[WM_MAX_PHYSICAL_STATE_CHANNELS]{};
  for (uint32_t i = 0; i < request->required_channel_count; ++i) {
    const auto &q = request->required_channels[i];
    if (q.struct_size != sizeof(q) ||
        q.abi_version != WM_STRUCTURED_OBSERVATION_INGRESS_ABI_VERSION ||
        !q.entity_id || q.required != 1 || q.reserved0 ||
        !channel_semantics(q.entity_kind, q.quantity_kind, q.component_index,
                           q.unit) ||
        !std::isfinite(q.maximum_drift_per_tick) ||
        q.maximum_drift_per_tick < 0)
      return INVALID;
    for (uint32_t j = 0; j < i; ++j)
      if (same_channel(request->required_channels[j], q))
        return INVALID;
    order[i] = i;
  }
  std::sort(order, order + request->required_channel_count,
            [&](uint32_t a, uint32_t b) {
              return channel_less(request->required_channels[a],
                                  request->required_channels[b]);
            });

  for (uint32_t i = 0; i < request->observation_count; ++i) {
    const auto &o = request->observations[i];
    const int si = source_index(*request, o.source_id);
    if (o.struct_size != sizeof(o) ||
        o.abi_version != WM_STRUCTURED_OBSERVATION_INGRESS_ABI_VERSION ||
        (o.value_status != WM_OBSERVATION_VALUE_OBSERVED &&
         o.value_status != WM_OBSERVATION_VALUE_MISSING) ||
        o.reserved0 || si < 0 || !o.sequence || !o.entity_id ||
        o.observation_tick > request->current_tick ||
        !channel_semantics(o.entity_kind, o.quantity_kind, o.component_index,
                           o.unit))
      return INVALID;
    const auto &source = request->sources[si];
    if (o.sequence < source.minimum_sequence ||
        request->current_tick - o.observation_tick > source.maximum_age_ticks ||
        (o.value_status == WM_OBSERVATION_VALUE_OBSERVED &&
         !finite_interval(o.nominal_value, o.lower_bound, o.upper_bound)) ||
        (o.quantity_kind == WM_STATE_QUANTITY_CONTACT_ACTIVE &&
         o.value_status == WM_OBSERVATION_VALUE_OBSERVED &&
         (o.lower_bound < 0 || o.upper_bound > 1)) ||
        (o.value_status == WM_OBSERVATION_VALUE_MISSING &&
         (o.nominal_value != 0 || o.lower_bound != 0 || o.upper_bound != 0)))
      return INVALID;
    bool declared = false;
    for (uint32_t q = 0; q < request->required_channel_count; ++q)
      declared = declared || same_channel(o, request->required_channels[q]);
    if (!declared)
      return INVALID;
    for (uint32_t j = 0; j < i; ++j)
      if (request->observations[j].source_id == o.source_id &&
          same_channel(request->observations[j], o))
        return INVALID;
  }

  bool prior_valid = !request->prior_snapshot;
  uint64_t prior_identity = 0;
  if (request->prior_snapshot) {
    const auto &p = *request->prior_snapshot;
    prior_identity = wm_certificate_content_id(
        reinterpret_cast<const unsigned char *>(&p), sizeof(p));
    prior_valid = request->expected_prior_snapshot_identity == prior_identity &&
                  p.struct_size == sizeof(p) && p.abi_version == 127 &&
                  p.proposal_only == 1 &&
                  !p.reserved0 && !p.reserved1 && !p.reserved2 &&
                  p.snapshot_revision && p.snapshot_evidence_hash &&
                  p.snapshot_id && p.snapshot_provenance_hash &&
                  p.live_state_identity == request->live_state_identity &&
                  p.embodiment_id == request->embodiment_id &&
                  p.action_space_id == request->action_space_id &&
                  p.clock_domain_id == request->clock_domain_id &&
                  p.observation_tick <= request->current_tick &&
                  request->current_tick - p.observation_tick <=
                      request->maximum_persistence_ticks &&
                  p.channel_count <= WM_MAX_PHYSICAL_STATE_CHANNELS;
    if (!prior_valid)
      return INVALID;
    for (uint32_t i = 0; i < p.channel_count; ++i) {
      const auto &channel = p.channels[i];
      if (!channel.entity_id || channel.reserved0 || channel.reserved1 ||
          !channel_semantics(channel.entity_kind, channel.quantity_kind,
                             channel.component_index, channel.unit) ||
          !finite_interval(channel.nominal_value, channel.lower_bound,
                           channel.upper_bound))
        return INVALID;
      if (channel.quantity_kind == WM_STATE_QUANTITY_CONTACT_ACTIVE &&
          (channel.lower_bound < 0 || channel.upper_bound > 1))
        return INVALID;
      for (uint32_t j = 0; j < i; ++j)
        if (same_channel(p.channels[j], channel))
          return INVALID;
    }
  } else if (request->expected_prior_snapshot_identity ||
             request->maximum_persistence_ticks) {
    return INVALID;
  }

  auto &c = certificate_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = WM_STRUCTURED_OBSERVATION_INGRESS_ABI_VERSION;
  c.accepted = 1;
  c.revision = request->revision;
  c.source_count = request->source_count;
  c.observation_count = request->observation_count;
  c.channel_count = request->required_channel_count;
  c.canonical_order = 1;
  c.interval_consistent = 1;
  c.prior_lineage_valid = prior_valid;
  c.permutation_invariant = 1;
  c.evidence_hash = request->evidence_hash;
  c.ingress_id = request->ingress_id;
  c.provenance_hash = request->provenance_hash;
  c.input_content_identity = input_identity(*request);
  c.prior_snapshot_identity = prior_identity;
  auto &snapshot = c.snapshot;
  snapshot.struct_size = sizeof(snapshot);
  snapshot.abi_version = WM_PHYSICAL_STATE_SNAPSHOT_BINDING_ABI_VERSION;
  snapshot.proposal_only = 1;
  snapshot.snapshot_revision = request->revision;
  snapshot.channel_count = request->required_channel_count;
  snapshot.snapshot_evidence_hash = request->evidence_hash;
  snapshot.snapshot_id = request->snapshot_id;
  snapshot.snapshot_provenance_hash = c.input_content_identity;
  snapshot.live_state_identity = request->live_state_identity;
  snapshot.embodiment_id = request->embodiment_id;
  snapshot.action_space_id = request->action_space_id;
  snapshot.clock_domain_id = request->clock_domain_id;
  snapshot.observation_tick = request->current_tick;

  for (uint32_t out_index = 0; out_index < request->required_channel_count;
       ++out_index) {
    const auto &required = request->required_channels[order[out_index]];
    auto &receipt = c.receipts[out_index];
    receipt.entity_id = required.entity_id;
    receipt.entity_kind = required.entity_kind;
    receipt.quantity_kind = required.quantity_kind;
    receipt.component_index = required.component_index;
    receipt.unit = required.unit;
    double lower = 0, upper = 0;
    bool have = false;
    for (uint32_t j = 0; j < request->observation_count; ++j) {
      const auto &o = request->observations[j];
      if (!same_channel(o, required) ||
          o.value_status != WM_OBSERVATION_VALUE_OBSERVED)
        continue;
      if (!have) {
        lower = o.lower_bound;
        upper = o.upper_bound;
        have = true;
      } else {
        lower = std::max(lower, o.lower_bound);
        upper = std::min(upper, o.upper_bound);
      }
      ++receipt.contributing_source_count;
    }
    if (have)
      for (uint32_t j = 0; j < request->observation_count; ++j) {
        const auto &o = request->observations[j];
        if (same_channel(o, required) &&
            o.value_status == WM_OBSERVATION_VALUE_OBSERVED &&
            (o.lower_bound == lower || o.upper_bound == upper) &&
            (!receipt.limiting_source_id ||
             o.source_id < receipt.limiting_source_id))
          receipt.limiting_source_id = o.source_id;
      }
    if (have && lower > upper) {
      receipt.status = WM_WORLD_STATE_CHANNEL_CONFLICTING;
      receipt.lower_bound = lower;
      receipt.upper_bound = upper;
      ++c.conflicting_count;
      c.interval_consistent = 0;
      continue;
    }
    if (!have) {
      const int pi = prior_index(request->prior_snapshot, required);
      if (pi >= 0) {
        const auto &old = request->prior_snapshot->channels[pi];
        const double age = static_cast<double>(
            request->current_tick - request->prior_snapshot->observation_tick);
        const double expansion = required.maximum_drift_per_tick * age;
        lower = old.lower_bound - expansion;
        upper = old.upper_bound + expansion;
        if (!finite_interval(old.nominal_value, old.lower_bound,
                             old.upper_bound) ||
            !std::isfinite(expansion) || !std::isfinite(lower) ||
            !std::isfinite(upper))
          return INVALID;
        have = true;
        receipt.status = WM_WORLD_STATE_CHANNEL_PERSISTED;
        receipt.used_prior = 1;
        ++c.persisted_count;
      } else {
        receipt.status = WM_WORLD_STATE_CHANNEL_MISSING;
        ++c.missing_count;
        continue;
      }
    } else {
      receipt.status = WM_WORLD_STATE_CHANNEL_OBSERVED;
      ++c.observed_count;
    }
    receipt.lower_bound = lower;
    receipt.upper_bound = upper;
    auto &state = snapshot.channels[out_index];
    state.entity_id = required.entity_id;
    state.entity_kind = required.entity_kind;
    state.quantity_kind = required.quantity_kind;
    state.component_index = required.component_index;
    state.unit = required.unit;
    state.lower_bound = lower;
    state.upper_bound = upper;
    state.nominal_value = lower + (upper - lower) * 0.5;
  }

  if (c.conflicting_count) {
    c.status = WM_WORLD_STATE_INGRESS_ABSTAINED;
    c.abstained = 1;
    c.abstention_reason = WM_WORLD_STATE_INGRESS_ABSTAIN_CONFLICT;
  } else if (c.missing_count) {
    c.status = WM_WORLD_STATE_INGRESS_ABSTAINED;
    c.abstained = 1;
    c.abstention_reason = WM_WORLD_STATE_INGRESS_ABSTAIN_MISSING;
  } else {
    c.status = WM_WORLD_STATE_INGRESS_COMPLETE;
    c.complete = 1;
  }
  c.snapshot_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&snapshot), sizeof(snapshot));
  wm_structured_observation_ingress_summary s{};
  fill_summary(c, s);
  *output = c;
  *summary = s;
  return 0;
}
