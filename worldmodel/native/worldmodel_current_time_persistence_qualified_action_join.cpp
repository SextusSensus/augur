#include "worldmodel_current_time_persistence_qualified_action_join.h"
#include <cmath>
#include <cstring>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_current_time_persistence_qualified_action_join_certificate
    scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool valid_action_summary(
    const wm_persistence_qualified_robust_action_context_join_certificate &c,
    const wm_persistence_qualified_robust_action_context_join_summary &s) {
  return s.struct_size == sizeof(s) && s.abi_version == 147 &&
         s.status == c.status && s.accepted == 1 && s.admitted == c.admitted &&
         s.abstained == c.abstained && s.proposal_only == 1 &&
         s.abstention_reason == c.abstention_reason &&
         s.required_persistence_threshold == c.required_persistence_threshold &&
         s.context_match == c.context_match &&
         s.persistence_match == c.persistence_match &&
         s.action_available == c.action_available &&
         s.control_mode == c.control_mode &&
         s.channel_count == c.channel_count && !s.clock_compatibility_proven &&
         !s.current_freshness_proven && !s.minimax_optimality_proven &&
         !s.safety_proven && !s.controller_authorized && !s.runtime_active &&
         !s.hardware_approved && !s.execution_authorized &&
         !s.policy_authorized && !s.safety_authorized &&
         s.join_id == c.join_id && s.reconstruction_id == c.reconstruction_id &&
         s.action_id == c.action_id && s.candidate_id == c.candidate_id &&
         s.embodiment_id == c.embodiment_id &&
         s.action_space_id == c.action_space_id &&
         s.live_state_identity == c.live_state_identity;
}
bool valid_action(
    const wm_persistence_qualified_robust_action_context_join_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 147 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.admitted + c.abstained != 1 ||
      c.status != (c.admitted ? 1u : 2u) || !c.join_revision ||
      c.abstention_reason > 3 || !c.required_persistence_threshold ||
      !c.context_identity || !c.reconstruction_id || !c.sensitivity_audit_id ||
      !c.action_identity || !c.action_id || !c.action_schema_id ||
      !c.action_context_identity || !c.live_state_identity ||
      !c.embodiment_id || !c.action_space_id || !c.clock_domain_id ||
      !c.calibration_identity || !c.final_evaluation_partition_id ||
      c.clock_compatibility_proven || c.current_freshness_proven ||
      c.minimax_optimality_proven || c.safety_proven || c.reserved0 ||
      c.reserved1)
    return false;
  if (c.admitted) {
    if (c.abstention_reason || c.context_match != 1 ||
        c.persistence_match != 1 || c.action_available != 1 ||
        c.all_regimes_qualified != 1 || !c.candidate_id || !c.control_mode ||
        !c.channel_count || c.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS)
      return false;
  } else if (!c.abstention_reason || c.candidate_id || c.control_mode ||
             c.channel_count)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i) {
    if (i < c.channel_count) {
      if (!c.axis_ids[i] || !c.axis_units[i] ||
          (i && c.axis_ids[i - 1] >= c.axis_ids[i]) ||
          !std::isfinite(c.values[i]) || !std::isfinite(c.lower_bounds[i]) ||
          !std::isfinite(c.upper_bounds[i]) ||
          c.lower_bounds[i] > c.values[i] || c.values[i] > c.upper_bounds[i])
        return false;
    } else if (c.axis_ids[i] || c.axis_units[i] || c.values[i] != 0 ||
               c.lower_bounds[i] != 0 || c.upper_bounds[i] != 0)
      return false;
  }
  return true;
}
bool valid_freshness_summary(
    const wm_exact_current_time_freshness_certificate &c,
    const wm_exact_current_time_freshness_summary &s) {
  return s.struct_size == sizeof(s) && s.abi_version == 126 &&
         s.status == c.status && s.accepted == 1 && s.current == c.current &&
         s.expired == c.expired && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.control_mode == c.control_mode &&
         s.channel_count == c.channel_count &&
         s.exact_age_verified == c.exact_age_verified &&
         !s.observation_authenticity_proven && !s.oscillator_truth_proven &&
         !s.iid_proven && !s.controller_authorized && !s.runtime_active &&
         !s.hardware_approved && !s.execution_authorized &&
         !s.policy_authorized && !s.safety_authorized &&
         s.freshness_id == c.freshness_id && s.candidate_id == c.candidate_id &&
         s.embodiment_id == c.embodiment_id &&
         s.action_space_id == c.action_space_id &&
         s.live_state_identity == c.live_state_identity &&
         s.clock_domain_id == c.clock_domain_id &&
         s.live_sample_time == c.live_sample_time &&
         s.current_tick == c.current_tick &&
         s.age_seconds_numerator == c.age_seconds_numerator &&
         s.age_seconds_denominator == c.age_seconds_denominator;
}
bool valid_freshness(const wm_exact_current_time_freshness_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 126 || c.accepted != 1 ||
      (c.status < 1 || c.status > 3) ||
      c.current + c.expired + c.abstained != 1 ||
      c.status != (c.current ? 1u : (c.expired ? 2u : 3u)) ||
      !c.freshness_revision || !c.time_unit || c.clock_match != 1 ||
      c.exact_age_verified != 1 || c.threshold_match != 1 ||
      c.observation_authenticity_proven || c.oscillator_truth_proven ||
      c.iid_proven || c.reserved0 || !c.freshness_evidence_hash ||
      !c.freshness_id || !c.freshness_provenance_hash || !c.proposal_identity ||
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
      std::gcd(c.maximum_age_numerator, c.maximum_age_denominator) != 1)
    return false;
  uint64_t cancel = std::gcd(c.age_ticks, c.ticks_denominator),
           ticks = c.age_ticks / cancel, den = c.ticks_denominator / cancel;
  if (ticks && c.seconds_numerator > UINT64_MAX / ticks)
    return false;
  uint64_t num = ticks * c.seconds_numerator, g = std::gcd(num, den);
  if (num / g != c.age_seconds_numerator ||
      den / g != c.age_seconds_denominator)
    return false;
  if (c.current) {
    if (!c.candidate_id || !c.control_mode || !c.channel_count ||
        c.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS)
      return false;
  } else if (c.candidate_id || c.control_mode || c.channel_count)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i) {
    if (i < c.channel_count) {
      if (!c.axis_ids[i] || !c.axis_units[i] ||
          (i && c.axis_ids[i - 1] >= c.axis_ids[i]) ||
          !std::isfinite(c.proposed_values[i]) ||
          !std::isfinite(c.feasible_lower[i]) ||
          !std::isfinite(c.feasible_upper[i]) ||
          c.feasible_lower[i] > c.proposed_values[i] ||
          c.proposed_values[i] > c.feasible_upper[i])
        return false;
    } else if (c.axis_ids[i] || c.axis_units[i] || c.proposed_values[i] != 0 ||
               c.previous_values[i] != 0 || c.maximum_slew_rates[i] != 0 ||
               c.feasible_lower[i] != 0 || c.feasible_upper[i] != 0)
      return false;
  }
  return true;
}
} // namespace

extern "C" uint32_t wm_join_current_time_persistence_qualified_action(
    const wm_current_time_persistence_qualified_action_join_request *q,
    wm_current_time_persistence_qualified_action_join_certificate *out,
    wm_current_time_persistence_qualified_action_join_summary *summary) {
  if (!q || !out || !summary || !q->action_join || !q->action_join_summary ||
      !q->freshness || !q->freshness_summary)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->action_join, sizeof(*q->action_join)) ||
      overlaps(summary, sizeof(*summary), q->action_join,
               sizeof(*q->action_join)) ||
      overlaps(out, sizeof(*out), q->action_join_summary,
               sizeof(*q->action_join_summary)) ||
      overlaps(summary, sizeof(*summary), q->action_join_summary,
               sizeof(*q->action_join_summary)) ||
      overlaps(out, sizeof(*out), q->freshness, sizeof(*q->freshness)) ||
      overlaps(summary, sizeof(*summary), q->freshness,
               sizeof(*q->freshness)) ||
      overlaps(out, sizeof(*out), q->freshness_summary,
               sizeof(*q->freshness_summary)) ||
      overlaps(summary, sizeof(*summary), q->freshness_summary,
               sizeof(*q->freshness_summary)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 148 ||
      q->proposal_only != 1 || !q->join_revision || q->reserved0 ||
      q->reserved1 || q->reserved2 || q->reserved3 || !q->join_evidence_hash ||
      !q->join_id || !q->join_provenance_hash ||
      !q->expected_action_join_identity || !q->expected_freshness_identity ||
      !valid_action(*q->action_join) ||
      !valid_action_summary(*q->action_join, *q->action_join_summary) ||
      !valid_freshness(*q->freshness) ||
      !valid_freshness_summary(*q->freshness, *q->freshness_summary))
    return INVALID;
  const auto &a = *q->action_join;
  const auto &f = *q->freshness;
  uint64_t ai = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&a), sizeof(a)),
           fi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&f), sizeof(f));
  if (!ai || !fi || ai != q->expected_action_join_identity ||
      fi != q->expected_freshness_identity)
    return INVALID;
  bool base = a.action_context_identity == f.robust_context_identity &&
              a.live_state_identity == f.live_state_identity &&
              a.embodiment_id == f.embodiment_id &&
              a.action_space_id == f.action_space_id;
  if (a.admitted && f.current) {
    if (!base || a.candidate_id != f.candidate_id ||
        a.control_mode != f.control_mode || a.channel_count != f.channel_count)
      return INVALID;
    for (uint32_t i = 0; i < a.channel_count; ++i)
      if (a.axis_ids[i] != f.axis_ids[i] ||
          a.axis_units[i] != f.axis_units[i] ||
          a.values[i] != f.proposed_values[i] ||
          a.lower_bounds[i] != f.feasible_lower[i] ||
          a.upper_bounds[i] != f.feasible_upper[i])
        return INVALID;
  } else if (!base)
    return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 148;
  c.accepted = 1;
  c.join_revision = q->join_revision;
  c.required_persistence_threshold = a.required_persistence_threshold;
  c.action_match = a.admitted && f.current;
  c.physical_context_match = base;
  c.clock_match = a.clock_domain_id == f.clock_domain_id;
  c.exact_age_verified = f.exact_age_verified;
  c.join_evidence_hash = q->join_evidence_hash;
  c.join_id = q->join_id;
  c.join_provenance_hash = q->join_provenance_hash;
  c.action_join_identity = ai;
  c.action_join_id = a.join_id;
  c.reconstruction_id = a.reconstruction_id;
  c.freshness_identity = fi;
  c.freshness_id = f.freshness_id;
  c.freshness_proposal_identity = f.proposal_identity;
  c.observation_identity = f.observation_identity;
  c.observation_id = f.observation_id;
  c.maximum_age_policy_identity = f.policy_identity;
  c.maximum_age_policy_id = f.policy_id;
  c.action_context_identity = a.action_context_identity;
  c.live_state_identity = a.live_state_identity;
  c.embodiment_id = a.embodiment_id;
  c.action_space_id = a.action_space_id;
  c.clock_domain_id = a.clock_domain_id;
  c.live_sample_time = f.live_sample_time;
  c.current_tick = f.current_tick;
  c.age_ticks = f.age_ticks;
  c.seconds_numerator = f.seconds_numerator;
  c.ticks_denominator = f.ticks_denominator;
  c.age_seconds_numerator = f.age_seconds_numerator;
  c.age_seconds_denominator = f.age_seconds_denominator;
  c.maximum_age_numerator = f.maximum_age_numerator;
  c.maximum_age_denominator = f.maximum_age_denominator;
  if (a.abstained)
    c.abstention_reason = 1;
  else if (!c.clock_match)
    c.abstention_reason = 2;
  else if (f.expired)
    c.abstention_reason = 3;
  else if (f.abstained)
    c.abstention_reason = 4;
  if (c.abstention_reason) {
    c.status = 2;
    c.abstained = 1;
  } else {
    c.status = 1;
    c.current = 1;
    c.candidate_id = a.candidate_id;
    c.control_mode = a.control_mode;
    c.channel_count = a.channel_count;
    std::memcpy(c.axis_ids, a.axis_ids, sizeof(c.axis_ids));
    std::memcpy(c.axis_units, a.axis_units, sizeof(c.axis_units));
    std::memcpy(c.values, a.values, sizeof(c.values));
    std::memcpy(c.lower_bounds, a.lower_bounds, sizeof(c.lower_bounds));
    std::memcpy(c.upper_bounds, a.upper_bounds, sizeof(c.upper_bounds));
  }
  wm_current_time_persistence_qualified_action_join_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 148;
  s.status = c.status;
  s.accepted = 1;
  s.current = c.current;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.required_persistence_threshold = c.required_persistence_threshold;
  s.action_match = c.action_match;
  s.physical_context_match = c.physical_context_match;
  s.clock_match = c.clock_match;
  s.exact_age_verified = c.exact_age_verified;
  s.control_mode = c.control_mode;
  s.channel_count = c.channel_count;
  s.join_id = c.join_id;
  s.action_join_id = c.action_join_id;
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
