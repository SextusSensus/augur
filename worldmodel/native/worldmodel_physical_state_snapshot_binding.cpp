#include "worldmodel_physical_state_snapshot_binding.h"

#include <cmath>
#include <cstddef>
#include <cstring>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_physical_state_snapshot_binding_certificate cert_scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}
int cmp_fraction(uint64_t an, uint64_t ad, uint64_t bn, uint64_t bd) {
  bool rev = false;
  for (;;) {
    const uint64_t aq = an / ad, bq = bn / bd;
    if (aq != bq) {
      int r = aq < bq ? -1 : 1;
      return rev ? -r : r;
    }
    const uint64_t ar = an % ad, br = bn % bd;
    if (!ar || !br) {
      int r = !ar && !br ? 0 : (!ar ? -1 : 1);
      return rev ? -r : r;
    }
    an = ad;
    ad = ar;
    bn = bd;
    bd = br;
    rev = !rev;
  }
}
bool valid_freshness(const wm_exact_current_time_freshness_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 126 || c.accepted != 1 ||
      (c.status < WM_EXACT_FRESHNESS_CURRENT ||
       c.status > WM_EXACT_FRESHNESS_ABSTAINED) ||
      !c.freshness_revision ||
      c.time_unit != WM_TIMESTAMP_REPLAY_TIME_UNIT_SECOND ||
      c.clock_match != 1 || c.exact_age_verified != 1 ||
      c.threshold_match != 1 || c.observation_authenticity_proven ||
      c.oscillator_truth_proven || c.iid_proven || c.reserved0 ||
      !c.freshness_evidence_hash || !c.freshness_id ||
      !c.freshness_provenance_hash || !c.proposal_identity ||
      !c.proposal_join_id || !c.observation_identity || !c.observation_id ||
      !c.policy_identity || !c.policy_id || !c.robust_context_identity ||
      !c.embodiment_id || !c.action_space_id || !c.live_state_identity ||
      !c.clock_domain_id || c.current_tick < c.live_sample_time ||
      c.age_ticks != c.current_tick - c.live_sample_time ||
      !c.seconds_numerator || !c.ticks_denominator ||
      std::gcd(c.seconds_numerator, c.ticks_denominator) != 1 ||
      !c.age_seconds_denominator ||
      std::gcd(c.age_seconds_numerator, c.age_seconds_denominator) != 1 ||
      !c.maximum_age_denominator ||
      std::gcd(c.maximum_age_numerator, c.maximum_age_denominator) != 1 ||
      !c.audit_dataset_id || !c.audit_split_id || !c.audit_partition_id ||
      !c.sensor_id || !c.assumption_declaration_id ||
      !c.family_delta_numerator || !c.family_delta_denominator ||
      !c.threshold_numerator || !c.threshold_denominator ||
      !std::isfinite(c.weakest_lower_bound) ||
      !std::isfinite(c.evidence_margin) ||
      c.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS)
    return false;
  const int age_cmp =
      cmp_fraction(c.age_seconds_numerator, c.age_seconds_denominator,
                   c.maximum_age_numerator, c.maximum_age_denominator);
  if (c.status == WM_EXACT_FRESHNESS_CURRENT) {
    if (c.current != 1 || c.expired || c.abstained || age_cmp > 0 ||
        !c.candidate_id || !c.control_mode || !c.channel_count)
      return false;
  } else if (c.status == WM_EXACT_FRESHNESS_EXPIRED) {
    if (c.current || c.expired != 1 || c.abstained || age_cmp <= 0 ||
        c.candidate_id || c.control_mode || c.channel_count)
      return false;
  } else if (c.current || c.expired || c.abstained != 1 || c.candidate_id ||
             c.control_mode || c.channel_count)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (i < c.channel_count) {
      if (!c.axis_ids[i] || !c.axis_units[i] ||
          (i && c.axis_ids[i - 1] >= c.axis_ids[i]) ||
          !std::isfinite(c.proposed_values[i]) ||
          !std::isfinite(c.previous_values[i]) ||
          !std::isfinite(c.maximum_slew_rates[i]) ||
          c.maximum_slew_rates[i] < 0 || !std::isfinite(c.feasible_lower[i]) ||
          !std::isfinite(c.feasible_upper[i]) ||
          c.feasible_lower[i] > c.feasible_upper[i] ||
          c.proposed_values[i] < c.feasible_lower[i] ||
          c.proposed_values[i] > c.feasible_upper[i])
        return false;
    } else if (c.axis_ids[i] || c.axis_units[i] || c.proposed_values[i] != 0 ||
               c.previous_values[i] != 0 || c.maximum_slew_rates[i] != 0 ||
               c.feasible_lower[i] != 0 || c.feasible_upper[i] != 0)
      return false;
  return true;
}
bool compatible(const wm_physical_state_channel &c) {
  if (!c.entity_id || c.entity_kind < WM_STATE_ENTITY_ROBOT_JOINT ||
      c.entity_kind > WM_STATE_ENTITY_CONTACT ||
      !std::isfinite(c.nominal_value) || !std::isfinite(c.lower_bound) ||
      !std::isfinite(c.upper_bound) || c.lower_bound > c.nominal_value ||
      c.nominal_value > c.upper_bound || c.reserved0 || c.reserved1)
    return false;
  if (c.entity_kind == WM_STATE_ENTITY_ROBOT_JOINT) {
    if (c.component_index ||
        c.quantity_kind < WM_STATE_QUANTITY_JOINT_POSITION ||
        c.quantity_kind > WM_STATE_QUANTITY_JOINT_VELOCITY)
      return false;
    return c.quantity_kind == WM_STATE_QUANTITY_JOINT_POSITION
               ? (c.unit == WM_STATE_UNIT_RADIAN ||
                  c.unit == WM_STATE_UNIT_METER)
               : (c.unit == WM_STATE_UNIT_RADIAN_PER_SECOND ||
                  c.unit == WM_STATE_UNIT_METER_PER_SECOND);
  }
  if (c.entity_kind == WM_STATE_ENTITY_OBJECT) {
    if (c.quantity_kind < WM_STATE_QUANTITY_OBJECT_POSITION ||
        c.quantity_kind > WM_STATE_QUANTITY_OBJECT_ANGULAR_VELOCITY)
      return false;
    if (c.quantity_kind == WM_STATE_QUANTITY_OBJECT_POSITION)
      return c.component_index < 3 && c.unit == WM_STATE_UNIT_METER;
    if (c.quantity_kind == WM_STATE_QUANTITY_OBJECT_ORIENTATION)
      return c.component_index < 4 && c.unit == WM_STATE_UNIT_DIMENSIONLESS;
    if (c.quantity_kind == WM_STATE_QUANTITY_OBJECT_LINEAR_VELOCITY)
      return c.component_index < 3 && c.unit == WM_STATE_UNIT_METER_PER_SECOND;
    return c.component_index < 3 && c.unit == WM_STATE_UNIT_RADIAN_PER_SECOND;
  }
  if (c.component_index || c.quantity_kind < WM_STATE_QUANTITY_CONTACT_GAP ||
      c.quantity_kind > WM_STATE_QUANTITY_CONTACT_ACTIVE)
    return false;
  if (c.quantity_kind == WM_STATE_QUANTITY_CONTACT_GAP)
    return c.unit == WM_STATE_UNIT_METER;
  if (c.quantity_kind == WM_STATE_QUANTITY_CONTACT_NORMAL_FORCE)
    return c.unit == WM_STATE_UNIT_NEWTON;
  return c.unit == WM_STATE_UNIT_BINARY && c.lower_bound >= 0 &&
         c.upper_bound <= 1;
}
bool less_key(const wm_physical_state_channel &a,
              const wm_physical_state_channel &b) {
  if (a.entity_kind != b.entity_kind)
    return a.entity_kind < b.entity_kind;
  if (a.entity_id != b.entity_id)
    return a.entity_id < b.entity_id;
  if (a.quantity_kind != b.quantity_kind)
    return a.quantity_kind < b.quantity_kind;
  return a.component_index < b.component_index;
}
bool valid_snapshot(const wm_physical_state_snapshot &s, uint32_t &j,
                    uint32_t &o, uint32_t &c) {
  if (s.struct_size != sizeof(s) || s.abi_version != 127 ||
      s.proposal_only != 1 || !s.snapshot_revision || !s.channel_count ||
      s.channel_count > WM_MAX_PHYSICAL_STATE_CHANNELS || s.reserved0 ||
      s.reserved1 || s.reserved2 || !s.snapshot_evidence_hash ||
      !s.snapshot_id || !s.snapshot_provenance_hash || !s.live_state_identity ||
      !s.embodiment_id || !s.action_space_id || !s.clock_domain_id)
    return false;
  j = o = c = 0;
  for (uint32_t i = 0; i < WM_MAX_PHYSICAL_STATE_CHANNELS; ++i) {
    const auto &x = s.channels[i];
    if (i < s.channel_count) {
      if (!compatible(x) || (i && !less_key(s.channels[i - 1], x)))
        return false;
      if (x.entity_kind == WM_STATE_ENTITY_ROBOT_JOINT)
        ++j;
      else if (x.entity_kind == WM_STATE_ENTITY_OBJECT)
        ++o;
      else
        ++c;
    } else {
      wm_physical_state_channel z{};
      if (std::memcmp(&x, &z, sizeof(x)) != 0)
        return false;
    }
  }
  return true;
}
} // namespace

extern "C" uint32_t wm_bind_physical_state_snapshot(
    const wm_physical_state_snapshot_binding_request *q,
    wm_physical_state_snapshot_binding_certificate *out,
    wm_physical_state_snapshot_binding_summary *summary) {
  if (!q || !out || !summary || !q->freshness || !q->snapshot)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->freshness, sizeof(*q->freshness)) ||
      overlaps(summary, sizeof(*summary), q->freshness,
               sizeof(*q->freshness)) ||
      overlaps(out, sizeof(*out), q->snapshot, sizeof(*q->snapshot)) ||
      overlaps(summary, sizeof(*summary), q->snapshot, sizeof(*q->snapshot)))
    return ALIAS;
  uint32_t joints = 0, objects = 0, contacts = 0;
  if (q->struct_size != sizeof(*q) || q->abi_version != 127 ||
      q->proposal_only != 1 || !q->binding_revision || q->reserved0 ||
      q->reserved1 || q->reserved2 || q->reserved3 ||
      !q->binding_evidence_hash || !q->binding_id ||
      !q->binding_provenance_hash || !q->expected_freshness_identity ||
      !q->expected_snapshot_identity || !valid_freshness(*q->freshness) ||
      !valid_snapshot(*q->snapshot, joints, objects, contacts))
    return INVALID;
  const auto &f = *q->freshness;
  const auto &s = *q->snapshot;
  const uint64_t fi = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&f), sizeof(f)),
                 si = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&s), sizeof(s));
  if (!fi || !si || fi != q->expected_freshness_identity ||
      si != q->expected_snapshot_identity ||
      s.live_state_identity != f.live_state_identity ||
      s.embodiment_id != f.embodiment_id ||
      s.action_space_id != f.action_space_id ||
      s.clock_domain_id != f.clock_domain_id ||
      s.observation_tick != f.current_tick)
    return INVALID;
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 127;
  c.accepted = 1;
  c.status = f.current ? WM_PHYSICAL_STATE_BOUND
                       : (f.expired ? WM_PHYSICAL_STATE_EXPIRED
                                    : WM_PHYSICAL_STATE_ABSTAINED);
  c.bound = 1;
  c.current = f.current;
  c.expired = f.expired;
  c.abstained = f.abstained;
  c.binding_revision = q->binding_revision;
  c.state_channel_count = s.channel_count;
  c.joint_channel_count = joints;
  c.object_channel_count = objects;
  c.contact_channel_count = contacts;
  c.canonical_order = c.interval_consistent = c.dimensional_consistency = 1;
  c.binding_evidence_hash = q->binding_evidence_hash;
  c.binding_id = q->binding_id;
  c.binding_provenance_hash = q->binding_provenance_hash;
  c.freshness_identity = fi;
  c.freshness_id = f.freshness_id;
  c.snapshot_identity = si;
  c.snapshot_id = s.snapshot_id;
  c.robust_context_identity = f.robust_context_identity;
  c.live_state_identity = f.live_state_identity;
  c.embodiment_id = f.embodiment_id;
  c.action_space_id = f.action_space_id;
  c.clock_domain_id = f.clock_domain_id;
  c.observation_tick = s.observation_tick;
  c.audit_dataset_id = f.audit_dataset_id;
  c.audit_split_id = f.audit_split_id;
  c.audit_partition_id = f.audit_partition_id;
  c.sensor_id = f.sensor_id;
  c.assumption_declaration_id = f.assumption_declaration_id;
  c.family_delta_numerator = f.family_delta_numerator;
  c.family_delta_denominator = f.family_delta_denominator;
  c.threshold_numerator = f.threshold_numerator;
  c.threshold_denominator = f.threshold_denominator;
  c.limiting_axis_id = f.limiting_axis_id;
  c.weakest_lower_bound = f.weakest_lower_bound;
  c.evidence_margin = f.evidence_margin;
  std::memcpy(c.state_channels, s.channels, sizeof(c.state_channels));
  if (f.current) {
    c.control_mode = f.control_mode;
    c.action_channel_count = f.channel_count;
    c.candidate_id = f.candidate_id;
    std::memcpy(c.action_axis_ids, f.axis_ids, sizeof(c.action_axis_ids));
    std::memcpy(c.action_axis_units, f.axis_units, sizeof(c.action_axis_units));
    std::memcpy(c.proposed_values, f.proposed_values,
                sizeof(c.proposed_values));
    std::memcpy(c.feasible_lower, f.feasible_lower, sizeof(c.feasible_lower));
    std::memcpy(c.feasible_upper, f.feasible_upper, sizeof(c.feasible_upper));
  }
  wm_physical_state_snapshot_binding_summary z{};
  z.struct_size = sizeof(z);
  z.abi_version = 127;
  z.status = c.status;
  z.accepted = 1;
  z.bound = 1;
  z.current = c.current;
  z.expired = c.expired;
  z.abstained = c.abstained;
  z.proposal_only = 1;
  z.action_channel_count = c.action_channel_count;
  z.state_channel_count = c.state_channel_count;
  z.joint_channel_count = joints;
  z.object_channel_count = objects;
  z.contact_channel_count = contacts;
  z.binding_id = c.binding_id;
  z.candidate_id = c.candidate_id;
  z.live_state_identity = c.live_state_identity;
  z.embodiment_id = c.embodiment_id;
  z.action_space_id = c.action_space_id;
  z.clock_domain_id = c.clock_domain_id;
  z.observation_tick = c.observation_tick;
  *out = c;
  *summary = z;
  return 0;
}
