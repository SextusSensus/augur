#include "worldmodel_exact_clock_scale_receipt.h"

#include <cmath>
#include <cstddef>
#include <cstring>
#include <limits>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1;
constexpr uint32_t ALIAS = 7;
thread_local wm_exact_clock_scale_receipt_certificate cert_scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}
bool valid_scale(const wm_exact_clock_scale &s) {
  return s.struct_size == sizeof(s) && s.abi_version == 111 &&
         s.proposal_only == 1 && s.scale_revision && !s.reserved0 &&
         !s.reserved1 && s.scale_evidence_hash && s.scale_id &&
         s.scale_provenance_hash && s.clock_domain_id && s.seconds_numerator &&
         s.ticks_denominator &&
         std::gcd(s.seconds_numerator, s.ticks_denominator) == 1;
}
bool valid_replay(const wm_timestamp_derived_temporal_replay_certificate &r) {
  if (r.struct_size != sizeof(r) || r.abi_version != 110 || r.accepted != 1 ||
      (r.status != WM_TIMESTAMP_REPLAY_FEASIBLE &&
       r.status != WM_TIMESTAMP_REPLAY_ABSTAINED) ||
      !r.replay_revision || !r.time_unit || r.mapping_verified != 1 ||
      r.clock_verified != 1 || r.time_monotonic != 1 || r.reserved0 ||
      !r.replay_evidence_hash || !r.replay_id || !r.replay_provenance_hash ||
      !r.previous_identity || !r.previous_state_id || !r.calibration_identity ||
      !r.calibration_id || !r.mapping_identity || !r.mapping_id ||
      !r.revalidation_identity || !r.revalidation_id || !r.context_identity ||
      !r.source_embodiment_id || !r.source_action_space_id ||
      !r.target_embodiment_id || !r.target_action_space_id ||
      !r.live_state_identity || !r.clock_domain_id ||
      r.live_sample_time <= r.previous_sample_time ||
      r.elapsed_ticks != r.live_sample_time - r.previous_sample_time ||
      !std::isfinite(r.seconds_per_tick) || r.seconds_per_tick <= 0.0 ||
      !std::isfinite(r.duration_seconds) || r.duration_seconds <= 0.0 ||
      r.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS)
    return false;
  if (r.status == WM_TIMESTAMP_REPLAY_FEASIBLE) {
    if (r.feasible != 1 || r.abstained || !r.candidate_id || !r.channel_count)
      return false;
  } else if (r.feasible || r.abstained != 1 ||
             (r.channel_count && !r.candidate_id))
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i) {
    if (i < r.channel_count) {
      if (!r.axis_ids[i] || !r.axis_units[i] ||
          !std::isfinite(r.proposed_values[i]) ||
          !std::isfinite(r.previous_values[i]) ||
          !std::isfinite(r.maximum_slew_rates[i]) ||
          !std::isfinite(r.reachable_lower[i]) ||
          !std::isfinite(r.reachable_upper[i]) ||
          !std::isfinite(r.feasible_lower[i]) ||
          !std::isfinite(r.feasible_upper[i]))
        return false;
    } else if (r.axis_ids[i] || r.axis_units[i] ||
               r.proposed_values[i] != 0.0 || r.previous_values[i] != 0.0 ||
               r.maximum_slew_rates[i] != 0.0 || r.reachable_lower[i] != 0.0 ||
               r.reachable_upper[i] != 0.0 || r.feasible_lower[i] != 0.0 ||
               r.feasible_upper[i] != 0.0)
      return false;
  }
  return true;
}
} // namespace

extern "C" uint32_t
wm_verify_exact_clock_scale(const wm_exact_clock_scale_receipt_request *request,
                            wm_exact_clock_scale_receipt_certificate *output,
                            wm_exact_clock_scale_receipt_summary *summary) {
  if (!request || !output || !summary || !request->scale || !request->replay)
    return INVALID;
  if (overlaps(output, sizeof(*output), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(summary, sizeof(*summary), request, sizeof(*request)) ||
      overlaps(output, sizeof(*output), request->scale,
               sizeof(*request->scale)) ||
      overlaps(summary, sizeof(*summary), request->scale,
               sizeof(*request->scale)) ||
      overlaps(output, sizeof(*output), request->replay,
               sizeof(*request->replay)) ||
      overlaps(summary, sizeof(*summary), request->replay,
               sizeof(*request->replay)))
    return ALIAS;
  if (request->struct_size != sizeof(*request) || request->abi_version != 111 ||
      request->proposal_only != 1 || !request->receipt_revision ||
      request->reserved0 || request->reserved1 ||
      !request->receipt_evidence_hash || !request->receipt_id ||
      !request->receipt_provenance_hash || !request->expected_scale_identity ||
      !request->expected_replay_identity || !valid_scale(*request->scale) ||
      !valid_replay(*request->replay))
    return INVALID;
  const auto &s0 = *request->scale;
  const auto &r = *request->replay;
  const uint64_t si = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&s0), sizeof(s0));
  const uint64_t ri = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&r), sizeof(r));
  if (!si || !ri || si != request->expected_scale_identity ||
      ri != request->expected_replay_identity ||
      s0.clock_domain_id != r.clock_domain_id)
    return INVALID;
  const double scale = static_cast<double>(s0.seconds_numerator) /
                       static_cast<double>(s0.ticks_denominator);
  const double duration = static_cast<double>(r.elapsed_ticks) * scale;
  if (!std::isfinite(scale) || !std::isfinite(duration) ||
      scale != r.seconds_per_tick || duration != r.duration_seconds)
    return INVALID;
  const uint64_t cancel = std::gcd(r.elapsed_ticks, s0.ticks_denominator);
  const uint64_t ticks_reduced = r.elapsed_ticks / cancel;
  const uint64_t denominator = s0.ticks_denominator / cancel;
  if (ticks_reduced >
      std::numeric_limits<uint64_t>::max() / s0.seconds_numerator)
    return INVALID;
  const uint64_t numerator = ticks_reduced * s0.seconds_numerator;
  const bool feasible = r.feasible != 0;
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 111;
  c.accepted = 1;
  c.status =
      feasible ? WM_EXACT_CLOCK_SCALE_FEASIBLE : WM_EXACT_CLOCK_SCALE_ABSTAINED;
  c.feasible = feasible ? 1U : 0U;
  c.abstained = feasible ? 0U : 1U;
  c.receipt_revision = request->receipt_revision;
  c.scale_canonical = c.clock_match = c.duration_match = 1;
  c.receipt_evidence_hash = request->receipt_evidence_hash;
  c.receipt_id = request->receipt_id;
  c.receipt_provenance_hash = request->receipt_provenance_hash;
  c.scale_identity = si;
  c.scale_id = s0.scale_id;
  c.replay_identity = ri;
  c.replay_id = r.replay_id;
  c.clock_domain_id = s0.clock_domain_id;
  c.seconds_numerator = s0.seconds_numerator;
  c.ticks_denominator = s0.ticks_denominator;
  c.elapsed_ticks = r.elapsed_ticks;
  c.elapsed_seconds_numerator = numerator;
  c.elapsed_seconds_denominator = denominator;
  c.context_identity = r.context_identity;
  c.source_embodiment_id = r.source_embodiment_id;
  c.source_action_space_id = r.source_action_space_id;
  c.target_embodiment_id = r.target_embodiment_id;
  c.target_action_space_id = r.target_action_space_id;
  c.live_state_identity = r.live_state_identity;
  if (feasible)
    c.candidate_id = r.candidate_id;
  wm_exact_clock_scale_receipt_summary out{};
  out.struct_size = sizeof(out);
  out.abi_version = 111;
  out.status = c.status;
  out.accepted = 1;
  out.feasible = c.feasible;
  out.abstained = c.abstained;
  out.proposal_only = 1;
  out.receipt_id = c.receipt_id;
  out.candidate_id = c.candidate_id;
  out.clock_domain_id = c.clock_domain_id;
  out.live_state_identity = c.live_state_identity;
  *output = c;
  *summary = out;
  return 0;
}
