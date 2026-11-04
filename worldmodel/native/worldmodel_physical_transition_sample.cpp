#include "worldmodel_physical_transition_sample.h"

#include <cmath>
#include <cstddef>
#include <cstring>
#include <limits>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_physical_transition_sample_certificate cert_scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}
bool zero_channel(const wm_physical_state_channel &x) {
  wm_physical_state_channel z{};
  return std::memcmp(&x, &z, sizeof(x)) == 0;
}
bool state_key_equal(const wm_physical_state_channel &a,
                     const wm_physical_state_channel &b) {
  return a.entity_id == b.entity_id && a.entity_kind == b.entity_kind &&
         a.quantity_kind == b.quantity_kind &&
         a.component_index == b.component_index && a.unit == b.unit;
}
bool valid_binding(const wm_physical_state_snapshot_binding_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 127 || c.accepted != 1 ||
      c.bound != 1 ||
      (c.status < WM_PHYSICAL_STATE_BOUND ||
       c.status > WM_PHYSICAL_STATE_ABSTAINED) ||
      !c.binding_revision || !c.state_channel_count ||
      c.state_channel_count > WM_MAX_PHYSICAL_STATE_CHANNELS ||
      c.canonical_order != 1 || c.interval_consistent != 1 ||
      c.dimensional_consistency != 1 || c.sensor_calibration_proven ||
      c.estimator_correctness_proven || c.environment_complete ||
      c.causality_proven || c.reserved0 || !c.binding_evidence_hash ||
      !c.binding_id || !c.binding_provenance_hash || !c.freshness_identity ||
      !c.freshness_id || !c.snapshot_identity || !c.snapshot_id ||
      !c.robust_context_identity || !c.live_state_identity ||
      !c.embodiment_id || !c.action_space_id || !c.clock_domain_id ||
      !c.audit_dataset_id || !c.audit_split_id || !c.audit_partition_id ||
      !c.sensor_id || !c.assumption_declaration_id ||
      !c.family_delta_numerator || !c.family_delta_denominator ||
      !c.threshold_numerator || !c.threshold_denominator ||
      !std::isfinite(c.weakest_lower_bound) ||
      !std::isfinite(c.evidence_margin) ||
      c.action_channel_count > WM_MAX_ROBUST_ACTION_CHANNELS)
    return false;
  uint32_t j = 0, o = 0, k = 0;
  for (uint32_t i = 0; i < WM_MAX_PHYSICAL_STATE_CHANNELS; ++i) {
    const auto &x = c.state_channels[i];
    if (i < c.state_channel_count) {
      if (!x.entity_id || x.entity_kind < 1 || x.entity_kind > 3 ||
          x.reserved0 || x.reserved1 || !std::isfinite(x.nominal_value) ||
          !std::isfinite(x.lower_bound) || !std::isfinite(x.upper_bound) ||
          x.lower_bound > x.nominal_value || x.nominal_value > x.upper_bound)
        return false;
      if (x.entity_kind == 1)
        ++j;
      else if (x.entity_kind == 2)
        ++o;
      else
        ++k;
    } else if (!zero_channel(x))
      return false;
  }
  if (j != c.joint_channel_count || o != c.object_channel_count ||
      k != c.contact_channel_count)
    return false;
  if (c.status == WM_PHYSICAL_STATE_BOUND) {
    if (c.current != 1 || c.expired || c.abstained || !c.candidate_id ||
        !c.control_mode || !c.action_channel_count)
      return false;
  } else if (c.status == WM_PHYSICAL_STATE_EXPIRED) {
    if (c.current || c.expired != 1 || c.abstained || c.candidate_id ||
        c.control_mode || c.action_channel_count)
      return false;
  } else if (c.current || c.expired || c.abstained != 1 || c.candidate_id ||
             c.control_mode || c.action_channel_count)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (i < c.action_channel_count) {
      if (!c.action_axis_ids[i] || !c.action_axis_units[i] ||
          (i && c.action_axis_ids[i - 1] >= c.action_axis_ids[i]) ||
          !std::isfinite(c.proposed_values[i]) ||
          !std::isfinite(c.feasible_lower[i]) ||
          !std::isfinite(c.feasible_upper[i]) ||
          c.feasible_lower[i] > c.proposed_values[i] ||
          c.proposed_values[i] > c.feasible_upper[i])
        return false;
    } else if (c.action_axis_ids[i] || c.action_axis_units[i] ||
               c.proposed_values[i] != 0 || c.feasible_lower[i] != 0 ||
               c.feasible_upper[i] != 0)
      return false;
  return true;
}
bool valid_action(const wm_observed_transition_action &a) {
  if (a.struct_size != sizeof(a) || a.abi_version != 128 ||
      a.proposal_only != 1 || !a.action_revision ||
      a.source_kind < WM_TRANSITION_ACTION_COMMANDED ||
      a.source_kind > WM_TRANSITION_ACTION_VIRTUAL || !a.channel_count ||
      a.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS || a.reserved0 ||
      a.reserved1 || !a.action_evidence_hash || !a.action_id ||
      !a.action_provenance_hash || !a.candidate_id || !a.embodiment_id ||
      !a.action_space_id || !a.clock_domain_id ||
      a.interval_end_tick < a.interval_start_tick)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (i < a.channel_count) {
      if (!a.axis_ids[i] || !a.axis_units[i] ||
          (i && a.axis_ids[i - 1] >= a.axis_ids[i]) ||
          !std::isfinite(a.values[i]) || !std::isfinite(a.lower_bounds[i]) ||
          !std::isfinite(a.upper_bounds[i]) ||
          a.lower_bounds[i] > a.values[i] || a.values[i] > a.upper_bounds[i])
        return false;
    } else if (a.axis_ids[i] || a.axis_units[i] || a.values[i] != 0 ||
               a.lower_bounds[i] != 0 || a.upper_bounds[i] != 0)
      return false;
  return true;
}
bool valid_timing(const wm_exact_transition_timing &t) {
  if (t.struct_size != sizeof(t) || t.abi_version != 128 ||
      t.proposal_only != 1 || !t.timing_revision || t.reserved0 ||
      t.reserved1 || !t.timing_evidence_hash || !t.timing_id ||
      !t.timing_provenance_hash || !t.clock_domain_id ||
      t.after_tick <= t.before_tick || !t.seconds_numerator ||
      !t.ticks_denominator ||
      std::gcd(t.seconds_numerator, t.ticks_denominator) != 1 ||
      !t.elapsed_seconds_numerator || !t.elapsed_seconds_denominator ||
      std::gcd(t.elapsed_seconds_numerator, t.elapsed_seconds_denominator) != 1)
    return false;
  const uint64_t elapsed = t.after_tick - t.before_tick,
                 cancel = std::gcd(elapsed, t.ticks_denominator),
                 ticks = elapsed / cancel, den = t.ticks_denominator / cancel;
  if (ticks > std::numeric_limits<uint64_t>::max() / t.seconds_numerator)
    return false;
  const uint64_t num = ticks * t.seconds_numerator, g = std::gcd(num, den);
  return num / g == t.elapsed_seconds_numerator &&
         den / g == t.elapsed_seconds_denominator;
}
} // namespace

extern "C" uint32_t wm_build_physical_transition_sample(
    const wm_physical_transition_sample_request *q,
    wm_physical_transition_sample_certificate *out,
    wm_physical_transition_sample_summary *summary) {
  if (!q || !out || !summary || !q->before || !q->after || !q->action ||
      !q->timing)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->before, sizeof(*q->before)) ||
      overlaps(summary, sizeof(*summary), q->before, sizeof(*q->before)) ||
      overlaps(out, sizeof(*out), q->after, sizeof(*q->after)) ||
      overlaps(summary, sizeof(*summary), q->after, sizeof(*q->after)) ||
      overlaps(out, sizeof(*out), q->action, sizeof(*q->action)) ||
      overlaps(summary, sizeof(*summary), q->action, sizeof(*q->action)) ||
      overlaps(out, sizeof(*out), q->timing, sizeof(*q->timing)) ||
      overlaps(summary, sizeof(*summary), q->timing, sizeof(*q->timing)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 128 ||
      q->proposal_only != 1 || !q->sample_revision || q->reserved0 ||
      q->reserved1 || q->reserved2 || q->reserved3 ||
      !q->sample_evidence_hash || !q->sample_id || !q->sample_provenance_hash ||
      !q->expected_before_identity || !q->expected_after_identity ||
      !q->expected_action_identity || !q->expected_timing_identity ||
      !valid_binding(*q->before) || !valid_binding(*q->after) ||
      !valid_action(*q->action) || !valid_timing(*q->timing))
    return INVALID;
  const auto &b = *q->before;
  const auto &a = *q->after;
  const auto &u = *q->action;
  const auto &t = *q->timing;
  const uint64_t bi = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&b), sizeof(b)),
                 ai = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&a), sizeof(a)),
                 ui = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&u), sizeof(u)),
                 ti = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&t), sizeof(t));
  if (!bi || !ai || !ui || !ti || bi != q->expected_before_identity ||
      ai != q->expected_after_identity || ui != q->expected_action_identity ||
      ti != q->expected_timing_identity || b.embodiment_id != a.embodiment_id ||
      b.action_space_id != a.action_space_id ||
      b.clock_domain_id != a.clock_domain_id ||
      b.state_channel_count != a.state_channel_count ||
      a.observation_tick <= b.observation_tick ||
      t.clock_domain_id != b.clock_domain_id ||
      t.before_tick != b.observation_tick ||
      t.after_tick != a.observation_tick ||
      u.embodiment_id != b.embodiment_id ||
      u.action_space_id != b.action_space_id ||
      u.clock_domain_id != b.clock_domain_id ||
      u.interval_start_tick < b.observation_tick ||
      u.interval_end_tick > a.observation_tick)
    return INVALID;
  for (uint32_t i = 0; i < b.state_channel_count; ++i)
    if (!state_key_equal(b.state_channels[i], a.state_channels[i]))
      return INVALID;
  const bool available = b.current && a.current;
  if (available) {
    if (u.channel_count != b.action_channel_count ||
        u.candidate_id != b.candidate_id)
      return INVALID;
    for (uint32_t i = 0; i < u.channel_count; ++i)
      if (u.axis_ids[i] != b.action_axis_ids[i] ||
          u.axis_units[i] != b.action_axis_units[i])
        return INVALID;
  }
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 128;
  c.accepted = 1;
  c.status = available ? WM_PHYSICAL_TRANSITION_VALID
                       : WM_PHYSICAL_TRANSITION_UNAVAILABLE;
  c.valid = available ? 1U : 0U;
  c.unavailable = available ? 0U : 1U;
  c.sample_revision = q->sample_revision;
  c.action_source_kind = u.source_kind;
  c.schema_match = c.timing_match = c.action_match = c.interval_math_verified =
      1;
  c.sample_evidence_hash = q->sample_evidence_hash;
  c.sample_id = q->sample_id;
  c.sample_provenance_hash = q->sample_provenance_hash;
  c.before_identity = bi;
  c.before_binding_id = b.binding_id;
  c.after_identity = ai;
  c.after_binding_id = a.binding_id;
  c.action_identity = ui;
  c.action_id = u.action_id;
  c.timing_identity = ti;
  c.timing_id = t.timing_id;
  c.before_live_state_identity = b.live_state_identity;
  c.after_live_state_identity = a.live_state_identity;
  c.embodiment_id = b.embodiment_id;
  c.action_space_id = b.action_space_id;
  c.clock_domain_id = b.clock_domain_id;
  c.before_tick = t.before_tick;
  c.after_tick = t.after_tick;
  c.elapsed_ticks = t.after_tick - t.before_tick;
  c.seconds_numerator = t.seconds_numerator;
  c.ticks_denominator = t.ticks_denominator;
  c.elapsed_seconds_numerator = t.elapsed_seconds_numerator;
  c.elapsed_seconds_denominator = t.elapsed_seconds_denominator;
  if (available) {
    c.state_channel_count = b.state_channel_count;
    c.action_channel_count = u.channel_count;
    c.candidate_id = u.candidate_id;
    for (uint32_t i = 0; i < c.state_channel_count; ++i) {
      const auto &x = b.state_channels[i];
      const auto &y = a.state_channels[i];
      auto &z = c.state_channels[i];
      z.entity_id = x.entity_id;
      z.entity_kind = x.entity_kind;
      z.quantity_kind = x.quantity_kind;
      z.component_index = x.component_index;
      z.unit = x.unit;
      z.before_nominal = x.nominal_value;
      z.before_lower = x.lower_bound;
      z.before_upper = x.upper_bound;
      z.after_nominal = y.nominal_value;
      z.after_lower = y.lower_bound;
      z.after_upper = y.upper_bound;
      z.delta_nominal = y.nominal_value - x.nominal_value;
      z.delta_lower = y.lower_bound - x.upper_bound;
      z.delta_upper = y.upper_bound - x.lower_bound;
      if (!std::isfinite(z.delta_nominal) || !std::isfinite(z.delta_lower) ||
          !std::isfinite(z.delta_upper) || z.delta_lower > z.delta_nominal ||
          z.delta_nominal > z.delta_upper)
        return INVALID;
    }
    std::memcpy(c.action_axis_ids, u.axis_ids, sizeof(c.action_axis_ids));
    std::memcpy(c.action_axis_units, u.axis_units, sizeof(c.action_axis_units));
    std::memcpy(c.action_values, u.values, sizeof(c.action_values));
    std::memcpy(c.action_lower_bounds, u.lower_bounds,
                sizeof(c.action_lower_bounds));
    std::memcpy(c.action_upper_bounds, u.upper_bounds,
                sizeof(c.action_upper_bounds));
  }
  wm_physical_transition_sample_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 128;
  s.status = c.status;
  s.accepted = 1;
  s.valid = c.valid;
  s.unavailable = c.unavailable;
  s.proposal_only = 1;
  s.action_source_kind = c.action_source_kind;
  s.state_channel_count = c.state_channel_count;
  s.action_channel_count = c.action_channel_count;
  s.sample_id = c.sample_id;
  s.candidate_id = c.candidate_id;
  s.embodiment_id = c.embodiment_id;
  s.action_space_id = c.action_space_id;
  s.clock_domain_id = c.clock_domain_id;
  s.before_tick = c.before_tick;
  s.after_tick = c.after_tick;
  s.elapsed_seconds_numerator = c.elapsed_seconds_numerator;
  s.elapsed_seconds_denominator = c.elapsed_seconds_denominator;
  *out = c;
  *summary = s;
  return 0;
}
