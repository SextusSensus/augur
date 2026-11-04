#include "worldmodel_exact_current_time_freshness.h"

#include <cmath>
#include <cstddef>
#include <cstring>
#include <limits>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_exact_current_time_freshness_certificate cert_scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}
int compare_fraction(uint64_t an, uint64_t ad, uint64_t bn, uint64_t bd) {
  bool reverse = false;
  for (;;) {
    const uint64_t aq = an / ad, bq = bn / bd;
    if (aq != bq) {
      int result = aq < bq ? -1 : 1;
      return reverse ? -result : result;
    }
    const uint64_t ar = an % ad, br = bn % bd;
    if (!ar || !br) {
      int result = !ar && !br ? 0 : (!ar ? -1 : 1);
      return reverse ? -result : result;
    }
    an = ad;
    ad = ar;
    bn = bd;
    bd = br;
    reverse = !reverse;
  }
}
bool valid_parent(const wm_exact_scale_coverage_temporal_join_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 125 || c.accepted != 1 ||
      (c.status != WM_EXACT_SCALE_COVERAGE_TEMPORAL_VALID &&
       c.status != WM_EXACT_SCALE_COVERAGE_TEMPORAL_ABSTAINED) ||
      !c.join_revision || c.time_unit != WM_TIMESTAMP_REPLAY_TIME_UNIT_SECOND ||
      c.exact_duration_verified != 1 || c.current_freshness_proven ||
      c.oscillator_truth_proven || c.reserved0 || !c.join_evidence_hash ||
      !c.join_id || !c.join_provenance_hash || !c.temporal_identity ||
      !c.temporal_join_id || !c.scale_receipt_identity || !c.scale_receipt_id ||
      !c.scale_identity || !c.scale_id || !c.replay_identity || !c.replay_id ||
      !c.calibration_identity || !c.calibration_id ||
      !c.robust_context_identity || !c.embodiment_id || !c.action_space_id ||
      !c.live_state_identity || !c.clock_domain_id ||
      c.live_sample_time <= c.previous_sample_time ||
      c.elapsed_ticks != c.live_sample_time - c.previous_sample_time ||
      !c.seconds_numerator || !c.ticks_denominator ||
      std::gcd(c.seconds_numerator, c.ticks_denominator) != 1 ||
      !c.elapsed_seconds_numerator || !c.elapsed_seconds_denominator ||
      std::gcd(c.elapsed_seconds_numerator, c.elapsed_seconds_denominator) !=
          1 ||
      !c.audit_dataset_id || !c.audit_split_id || !c.audit_partition_id ||
      !c.sensor_id || !c.assumption_declaration_id ||
      !c.family_delta_numerator || !c.family_delta_denominator ||
      !c.threshold_numerator || !c.threshold_denominator ||
      !std::isfinite(c.weakest_lower_bound) ||
      !std::isfinite(c.evidence_margin) ||
      c.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS)
    return false;
  const uint64_t cancel = std::gcd(c.elapsed_ticks, c.ticks_denominator),
                 ticks = c.elapsed_ticks / cancel,
                 den = c.ticks_denominator / cancel;
  if (ticks > std::numeric_limits<uint64_t>::max() / c.seconds_numerator)
    return false;
  const uint64_t num = ticks * c.seconds_numerator, g = std::gcd(num, den);
  if (num / g != c.elapsed_seconds_numerator ||
      den / g != c.elapsed_seconds_denominator)
    return false;
  if (c.valid) {
    if (c.status != WM_EXACT_SCALE_COVERAGE_TEMPORAL_VALID || c.abstained ||
        c.coverage_qualified != 1 || c.temporal_feasible != 1 ||
        !c.candidate_id || !c.control_mode || !c.channel_count)
      return false;
  } else if (c.status != WM_EXACT_SCALE_COVERAGE_TEMPORAL_ABSTAINED ||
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
bool valid_observation(const wm_current_clock_observation &o) {
  return o.struct_size == sizeof(o) && o.abi_version == 126 &&
         o.proposal_only == 1 && o.observation_revision && !o.reserved0 &&
         !o.reserved1 && o.observation_evidence_hash && o.observation_id &&
         o.observation_provenance_hash && o.clock_domain_id;
}
bool valid_policy(const wm_exact_maximum_age_policy &p) {
  return p.struct_size == sizeof(p) && p.abi_version == 126 &&
         p.proposal_only == 1 && p.policy_revision && !p.reserved0 &&
         !p.reserved1 && p.policy_evidence_hash && p.policy_id &&
         p.policy_provenance_hash && p.maximum_age_denominator &&
         std::gcd(p.maximum_age_numerator, p.maximum_age_denominator) == 1;
}
} // namespace

extern "C" uint32_t wm_evaluate_exact_current_time_freshness(
    const wm_exact_current_time_freshness_request *q,
    wm_exact_current_time_freshness_certificate *out,
    wm_exact_current_time_freshness_summary *summary) {
  if (!q || !out || !summary || !q->proposal || !q->observation || !q->policy)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->proposal, sizeof(*q->proposal)) ||
      overlaps(summary, sizeof(*summary), q->proposal, sizeof(*q->proposal)) ||
      overlaps(out, sizeof(*out), q->observation, sizeof(*q->observation)) ||
      overlaps(summary, sizeof(*summary), q->observation,
               sizeof(*q->observation)) ||
      overlaps(out, sizeof(*out), q->policy, sizeof(*q->policy)) ||
      overlaps(summary, sizeof(*summary), q->policy, sizeof(*q->policy)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 126 ||
      q->proposal_only != 1 || !q->freshness_revision || q->reserved0 ||
      q->reserved1 || q->reserved2 || q->reserved3 ||
      !q->freshness_evidence_hash || !q->freshness_id ||
      !q->freshness_provenance_hash || !q->expected_proposal_identity ||
      !q->expected_observation_identity || !q->expected_policy_identity ||
      !valid_parent(*q->proposal) || !valid_observation(*q->observation) ||
      !valid_policy(*q->policy))
    return INVALID;
  const auto &p = *q->proposal;
  const auto &o = *q->observation;
  const auto &m = *q->policy;
  const uint64_t pi = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&p), sizeof(p)),
                 oi = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&o), sizeof(o)),
                 mi = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&m), sizeof(m));
  if (!pi || !oi || !mi || pi != q->expected_proposal_identity ||
      oi != q->expected_observation_identity ||
      mi != q->expected_policy_identity ||
      o.clock_domain_id != p.clock_domain_id ||
      o.current_tick < p.live_sample_time)
    return INVALID;
  const uint64_t age_ticks = o.current_tick - p.live_sample_time,
                 cancel = std::gcd(age_ticks, p.ticks_denominator),
                 ticks = age_ticks / cancel, den = p.ticks_denominator / cancel;
  if (ticks &&
      p.seconds_numerator > std::numeric_limits<uint64_t>::max() / ticks)
    return INVALID;
  const uint64_t num = ticks * p.seconds_numerator, g = std::gcd(num, den),
                 age_num = num / g, age_den = den / g;
  const bool inside =
      compare_fraction(age_num, age_den, m.maximum_age_numerator,
                       m.maximum_age_denominator) <= 0;
  const bool current = p.valid && inside;
  const bool expired = p.valid && !inside;
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 126;
  c.accepted = 1;
  c.status = current ? WM_EXACT_FRESHNESS_CURRENT
                     : (expired ? WM_EXACT_FRESHNESS_EXPIRED
                                : WM_EXACT_FRESHNESS_ABSTAINED);
  c.current = current ? 1U : 0U;
  c.expired = expired ? 1U : 0U;
  c.abstained = (!current && !expired) ? 1U : 0U;
  c.freshness_revision = q->freshness_revision;
  c.time_unit = p.time_unit;
  c.clock_match = c.exact_age_verified = c.threshold_match = 1;
  c.freshness_evidence_hash = q->freshness_evidence_hash;
  c.freshness_id = q->freshness_id;
  c.freshness_provenance_hash = q->freshness_provenance_hash;
  c.proposal_identity = pi;
  c.proposal_join_id = p.join_id;
  c.observation_identity = oi;
  c.observation_id = o.observation_id;
  c.policy_identity = mi;
  c.policy_id = m.policy_id;
  c.robust_context_identity = p.robust_context_identity;
  c.embodiment_id = p.embodiment_id;
  c.action_space_id = p.action_space_id;
  c.live_state_identity = p.live_state_identity;
  c.clock_domain_id = p.clock_domain_id;
  c.live_sample_time = p.live_sample_time;
  c.current_tick = o.current_tick;
  c.age_ticks = age_ticks;
  c.seconds_numerator = p.seconds_numerator;
  c.ticks_denominator = p.ticks_denominator;
  c.age_seconds_numerator = age_num;
  c.age_seconds_denominator = age_den;
  c.maximum_age_numerator = m.maximum_age_numerator;
  c.maximum_age_denominator = m.maximum_age_denominator;
  c.audit_dataset_id = p.audit_dataset_id;
  c.audit_split_id = p.audit_split_id;
  c.audit_partition_id = p.audit_partition_id;
  c.sensor_id = p.sensor_id;
  c.assumption_declaration_id = p.assumption_declaration_id;
  c.family_delta_numerator = p.family_delta_numerator;
  c.family_delta_denominator = p.family_delta_denominator;
  c.threshold_numerator = p.threshold_numerator;
  c.threshold_denominator = p.threshold_denominator;
  c.limiting_axis_id = p.limiting_axis_id;
  c.weakest_lower_bound = p.weakest_lower_bound;
  c.evidence_margin = p.evidence_margin;
  if (current) {
    c.control_mode = p.control_mode;
    c.channel_count = p.channel_count;
    c.candidate_id = p.candidate_id;
    std::memcpy(c.axis_ids, p.axis_ids, sizeof(c.axis_ids));
    std::memcpy(c.axis_units, p.axis_units, sizeof(c.axis_units));
    std::memcpy(c.proposed_values, p.proposed_values,
                sizeof(c.proposed_values));
    std::memcpy(c.previous_values, p.previous_values,
                sizeof(c.previous_values));
    std::memcpy(c.maximum_slew_rates, p.maximum_slew_rates,
                sizeof(c.maximum_slew_rates));
    std::memcpy(c.feasible_lower, p.feasible_lower, sizeof(c.feasible_lower));
    std::memcpy(c.feasible_upper, p.feasible_upper, sizeof(c.feasible_upper));
  }
  wm_exact_current_time_freshness_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 126;
  s.status = c.status;
  s.accepted = 1;
  s.current = c.current;
  s.expired = c.expired;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.control_mode = c.control_mode;
  s.channel_count = c.channel_count;
  s.exact_age_verified = 1;
  s.freshness_id = c.freshness_id;
  s.candidate_id = c.candidate_id;
  s.embodiment_id = c.embodiment_id;
  s.action_space_id = c.action_space_id;
  s.live_state_identity = c.live_state_identity;
  s.clock_domain_id = c.clock_domain_id;
  s.live_sample_time = c.live_sample_time;
  s.current_tick = c.current_tick;
  s.age_seconds_numerator = c.age_seconds_numerator;
  s.age_seconds_denominator = c.age_seconds_denominator;
  *out = c;
  *summary = s;
  return 0;
}
