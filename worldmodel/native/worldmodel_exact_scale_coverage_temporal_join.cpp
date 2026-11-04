#include "worldmodel_exact_scale_coverage_temporal_join.h"

#include <cmath>
#include <cstddef>
#include <cstring>
#include <limits>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_exact_scale_coverage_temporal_join_certificate cert_scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}
bool valid_temporal(
    const wm_coverage_qualified_temporal_replay_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 124 || c.accepted != 1 ||
      (c.status != WM_COVERAGE_TEMPORAL_REPLAY_VALID &&
       c.status != WM_COVERAGE_TEMPORAL_REPLAY_ABSTAINED) ||
      !c.join_revision || c.time_unit != WM_TIMESTAMP_REPLAY_TIME_UNIT_SECOND ||
      c.lineage_match != 1 || c.current_freshness_proven ||
      !c.join_evidence_hash || !c.join_id || !c.join_provenance_hash ||
      !c.qualified_proposal_identity || !c.qualification_id ||
      !c.temporal_replay_identity || !c.replay_id || !c.calibration_identity ||
      !c.calibration_id || !c.robust_context_identity || !c.embodiment_id ||
      !c.action_space_id || !c.live_state_identity || !c.clock_domain_id ||
      c.live_sample_time <= c.previous_sample_time ||
      c.elapsed_ticks != c.live_sample_time - c.previous_sample_time ||
      !c.audit_dataset_id || !c.audit_split_id || !c.audit_partition_id ||
      !c.sensor_id || !c.assumption_declaration_id ||
      !c.family_delta_numerator || !c.family_delta_denominator ||
      !c.threshold_numerator || !c.threshold_denominator ||
      !std::isfinite(c.seconds_per_tick) || c.seconds_per_tick <= 0 ||
      !std::isfinite(c.duration_seconds) || c.duration_seconds <= 0 ||
      c.duration_seconds !=
          static_cast<double>(c.elapsed_ticks) * c.seconds_per_tick ||
      !std::isfinite(c.weakest_lower_bound) ||
      !std::isfinite(c.evidence_margin) ||
      c.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS)
    return false;
  if (c.valid) {
    if (c.status != WM_COVERAGE_TEMPORAL_REPLAY_VALID || c.abstained ||
        c.coverage_qualified != 1 || c.temporal_feasible != 1 ||
        !c.candidate_id || !c.control_mode || !c.channel_count)
      return false;
  } else if (c.status != WM_COVERAGE_TEMPORAL_REPLAY_ABSTAINED ||
             c.abstained != 1 || c.candidate_id || c.control_mode ||
             c.channel_count)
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
bool valid_receipt(const wm_exact_clock_scale_receipt_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 111 || c.accepted != 1 ||
      (c.status != WM_EXACT_CLOCK_SCALE_FEASIBLE &&
       c.status != WM_EXACT_CLOCK_SCALE_ABSTAINED) ||
      !c.receipt_revision || c.scale_canonical != 1 || c.clock_match != 1 ||
      c.duration_match != 1 || c.reserved0 || !c.receipt_evidence_hash ||
      !c.receipt_id || !c.receipt_provenance_hash || !c.scale_identity ||
      !c.scale_id || !c.replay_identity || !c.replay_id || !c.clock_domain_id ||
      !c.seconds_numerator || !c.ticks_denominator ||
      std::gcd(c.seconds_numerator, c.ticks_denominator) != 1 ||
      !c.elapsed_ticks || !c.elapsed_seconds_numerator ||
      !c.elapsed_seconds_denominator ||
      std::gcd(c.elapsed_seconds_numerator, c.elapsed_seconds_denominator) !=
          1 ||
      !c.context_identity || !c.source_embodiment_id ||
      !c.source_action_space_id || !c.target_embodiment_id ||
      !c.target_action_space_id || !c.live_state_identity)
    return false;
  if (c.feasible)
    return c.status == WM_EXACT_CLOCK_SCALE_FEASIBLE && !c.abstained &&
           c.candidate_id;
  return c.status == WM_EXACT_CLOCK_SCALE_ABSTAINED && c.abstained == 1 &&
         !c.candidate_id;
}
} // namespace

extern "C" uint32_t wm_join_exact_scale_coverage_temporal(
    const wm_exact_scale_coverage_temporal_join_request *q,
    wm_exact_scale_coverage_temporal_join_certificate *out,
    wm_exact_scale_coverage_temporal_join_summary *summary) {
  if (!q || !out || !summary || !q->temporal || !q->scale_receipt)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->temporal, sizeof(*q->temporal)) ||
      overlaps(summary, sizeof(*summary), q->temporal, sizeof(*q->temporal)) ||
      overlaps(out, sizeof(*out), q->scale_receipt,
               sizeof(*q->scale_receipt)) ||
      overlaps(summary, sizeof(*summary), q->scale_receipt,
               sizeof(*q->scale_receipt)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 125 ||
      q->proposal_only != 1 || !q->join_revision || q->reserved0 ||
      q->reserved1 || q->reserved2 || q->reserved3 || !q->join_evidence_hash ||
      !q->join_id || !q->join_provenance_hash ||
      !q->expected_temporal_identity || !q->expected_scale_receipt_identity ||
      !valid_temporal(*q->temporal) || !valid_receipt(*q->scale_receipt))
    return INVALID;
  const auto &t = *q->temporal;
  const auto &r = *q->scale_receipt;
  const uint64_t ti = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&t), sizeof(t)),
                 ri = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&r), sizeof(r));
  if (!ti || !ri || ti != q->expected_temporal_identity ||
      ri != q->expected_scale_receipt_identity ||
      t.temporal_replay_identity != r.replay_identity ||
      t.replay_id != r.replay_id ||
      t.robust_context_identity != r.context_identity ||
      t.embodiment_id != r.target_embodiment_id ||
      t.action_space_id != r.target_action_space_id ||
      t.live_state_identity != r.live_state_identity ||
      t.clock_domain_id != r.clock_domain_id ||
      t.elapsed_ticks != r.elapsed_ticks)
    return INVALID;
  const uint64_t cancel = std::gcd(r.elapsed_ticks, r.ticks_denominator),
                 ticks = r.elapsed_ticks / cancel,
                 den = r.ticks_denominator / cancel;
  if (ticks > std::numeric_limits<uint64_t>::max() / r.seconds_numerator)
    return INVALID;
  const uint64_t num = ticks * r.seconds_numerator, g = std::gcd(num, den);
  const uint64_t reduced_num = num / g, reduced_den = den / g;
  if (reduced_num != r.elapsed_seconds_numerator ||
      reduced_den != r.elapsed_seconds_denominator ||
      static_cast<double>(r.seconds_numerator) /
              static_cast<double>(r.ticks_denominator) !=
          t.seconds_per_tick ||
      static_cast<double>(reduced_num) / static_cast<double>(reduced_den) !=
          t.duration_seconds)
    return INVALID;
  const bool valid = t.valid && r.feasible;
  if (valid && t.candidate_id != r.candidate_id)
    return INVALID;
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 125;
  c.accepted = 1;
  c.status = valid ? WM_EXACT_SCALE_COVERAGE_TEMPORAL_VALID
                   : WM_EXACT_SCALE_COVERAGE_TEMPORAL_ABSTAINED;
  c.valid = valid ? 1U : 0U;
  c.abstained = valid ? 0U : 1U;
  c.join_revision = q->join_revision;
  c.time_unit = t.time_unit;
  c.coverage_qualified = t.coverage_qualified;
  c.temporal_feasible = t.temporal_feasible;
  c.exact_duration_verified = 1;
  c.join_evidence_hash = q->join_evidence_hash;
  c.join_id = q->join_id;
  c.join_provenance_hash = q->join_provenance_hash;
  c.temporal_identity = ti;
  c.temporal_join_id = t.join_id;
  c.scale_receipt_identity = ri;
  c.scale_receipt_id = r.receipt_id;
  c.scale_identity = r.scale_identity;
  c.scale_id = r.scale_id;
  c.replay_identity = r.replay_identity;
  c.replay_id = r.replay_id;
  c.calibration_identity = t.calibration_identity;
  c.calibration_id = t.calibration_id;
  c.robust_context_identity = t.robust_context_identity;
  c.embodiment_id = t.embodiment_id;
  c.action_space_id = t.action_space_id;
  c.live_state_identity = t.live_state_identity;
  c.clock_domain_id = t.clock_domain_id;
  c.previous_sample_time = t.previous_sample_time;
  c.live_sample_time = t.live_sample_time;
  c.elapsed_ticks = t.elapsed_ticks;
  c.seconds_numerator = r.seconds_numerator;
  c.ticks_denominator = r.ticks_denominator;
  c.elapsed_seconds_numerator = reduced_num;
  c.elapsed_seconds_denominator = reduced_den;
  c.audit_dataset_id = t.audit_dataset_id;
  c.audit_split_id = t.audit_split_id;
  c.audit_partition_id = t.audit_partition_id;
  c.sensor_id = t.sensor_id;
  c.assumption_declaration_id = t.assumption_declaration_id;
  c.family_delta_numerator = t.family_delta_numerator;
  c.family_delta_denominator = t.family_delta_denominator;
  c.threshold_numerator = t.threshold_numerator;
  c.threshold_denominator = t.threshold_denominator;
  c.limiting_axis_id = t.limiting_axis_id;
  c.weakest_lower_bound = t.weakest_lower_bound;
  c.evidence_margin = t.evidence_margin;
  if (valid) {
    c.control_mode = t.control_mode;
    c.channel_count = t.channel_count;
    c.candidate_id = t.candidate_id;
    std::memcpy(c.axis_ids, t.axis_ids, sizeof(c.axis_ids));
    std::memcpy(c.axis_units, t.axis_units, sizeof(c.axis_units));
    std::memcpy(c.proposed_values, t.proposed_values,
                sizeof(c.proposed_values));
    std::memcpy(c.previous_values, t.previous_values,
                sizeof(c.previous_values));
    std::memcpy(c.maximum_slew_rates, t.maximum_slew_rates,
                sizeof(c.maximum_slew_rates));
    std::memcpy(c.feasible_lower, t.feasible_lower, sizeof(c.feasible_lower));
    std::memcpy(c.feasible_upper, t.feasible_upper, sizeof(c.feasible_upper));
  }
  wm_exact_scale_coverage_temporal_join_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 125;
  s.status = c.status;
  s.accepted = 1;
  s.valid = c.valid;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.control_mode = c.control_mode;
  s.channel_count = c.channel_count;
  s.exact_duration_verified = 1;
  s.join_id = c.join_id;
  s.candidate_id = c.candidate_id;
  s.embodiment_id = c.embodiment_id;
  s.action_space_id = c.action_space_id;
  s.live_state_identity = c.live_state_identity;
  s.clock_domain_id = c.clock_domain_id;
  s.live_sample_time = c.live_sample_time;
  s.elapsed_seconds_numerator = c.elapsed_seconds_numerator;
  s.elapsed_seconds_denominator = c.elapsed_seconds_denominator;
  *out = c;
  *summary = s;
  return 0;
}
