#include "worldmodel_temporal_channel_envelope.h"
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>
#include <limits>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
double up(double x) {
  return std::nextafter(x, std::numeric_limits<double>::infinity());
}
double absmax(double a, double b) {
  return std::max(std::fabs(a), std::fabs(b));
}
thread_local wm_calibrated_axis_transform_certificate calibration_scratch;
thread_local wm_temporal_channel_envelope_certificate certificate_scratch;
} // namespace
extern "C" uint32_t wm_validate_temporal_channel_envelope(
    const wm_temporal_channel_envelope_request *r,
    const wm_temporal_channel_envelope_inputs *i,
    wm_temporal_channel_envelope_certificate *out,
    wm_temporal_channel_envelope_summary *sum) {
  if (!r || !i || !out || !sum || !r->calibration_request ||
      !i->calibration_inputs || !i->calibration_certificate ||
      (!i->channels && i->channel_count))
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(out, sizeof(*out), r, sizeof(*r)) ||
      ov(out, sizeof(*out), i, sizeof(*i)) ||
      ov(out, sizeof(*out), r->calibration_request,
         sizeof(*r->calibration_request)) ||
      ov(out, sizeof(*out), i->calibration_inputs,
         sizeof(*i->calibration_inputs)) ||
      ov(out, sizeof(*out), i->calibration_certificate,
         sizeof(*i->calibration_certificate)) ||
      ov(out, sizeof(*out), i->channels,
         sizeof(*i->channels) * i->channel_count))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 58 ||
      r->proposal_only != 1 || r->duration_unit != WM_DURATION_UNIT_SECOND ||
      !r->envelope_evidence_hash || !r->envelope_id ||
      !r->envelope_provenance_hash || !r->clock_domain_id ||
      !r->state_sample_id || !std::isfinite(r->duration) || r->duration <= 0 ||
      i->struct_size != sizeof(*i) || i->abi_version != 58 ||
      i->channel_count > WM_MAX_ACTION_INTENT_AXES)
    return INVALID;
  auto &base = calibration_scratch;
  std::memset(&base, 0, sizeof(base));
  wm_calibrated_axis_transform_summary cs{};
  uint32_t rc = wm_validate_calibrated_axis_transform(
      r->calibration_request, i->calibration_inputs, &base, &cs);
  if (rc || std::memcmp(&base, i->calibration_certificate, sizeof(base)))
    return INVALID;
  auto &c = certificate_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 58;
  c.accepted = base.accepted;
  c.dimension = base.dimension;
  c.duration_unit = r->duration_unit;
  c.envelope_evidence_hash = r->envelope_evidence_hash;
  c.envelope_id = r->envelope_id;
  c.envelope_provenance_hash = r->envelope_provenance_hash;
  c.clock_domain_id = r->clock_domain_id;
  c.state_sample_id = r->state_sample_id;
  c.candidate_id = base.candidate_id;
  c.action_space_id = base.action_space_id;
  c.duration = r->duration;
  c.calibration = base;
  wm_temporal_channel_envelope_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 58;
  s.accepted = c.accepted;
  s.proposal_only = 1;
  s.dimension = c.dimension;
  s.duration_unit = c.duration_unit;
  s.envelope_evidence_hash = c.envelope_evidence_hash;
  s.envelope_id = c.envelope_id;
  s.envelope_provenance_hash = c.envelope_provenance_hash;
  s.clock_domain_id = c.clock_domain_id;
  s.state_sample_id = c.state_sample_id;
  s.candidate_id = c.candidate_id;
  s.action_space_id = c.action_space_id;
  s.duration = c.duration;
  if (!base.valid) {
    if (i->channel_count)
      return INVALID;
    c.status = WM_TEMPORAL_ENVELOPE_ABSTAINED;
    c.abstained = 1;
    s.status = c.status;
    s.abstained = 1;
    *out = c;
    *sum = s;
    return 0;
  }
  if (i->channel_count != base.dimension)
    return INVALID;
  bool feasible = true;
  for (uint32_t a = 0; a < i->channel_count; ++a) {
    const auto &z = i->channels[a];
    if (z.struct_size != sizeof(z) || z.abi_version != 58 || !z.channel_id ||
        !std::isfinite(z.initial_lower) || !std::isfinite(z.initial_upper) ||
        !std::isfinite(z.initial_rate_lower) ||
        !std::isfinite(z.initial_rate_upper) ||
        !std::isfinite(z.terminal_rate_lower) ||
        !std::isfinite(z.terminal_rate_upper) || !std::isfinite(z.rate_limit) ||
        !std::isfinite(z.acceleration_limit) ||
        z.initial_lower > z.initial_upper ||
        z.initial_rate_lower > z.initial_rate_upper ||
        z.terminal_rate_lower > z.terminal_rate_upper || z.rate_limit < 0 ||
        z.acceleration_limit < 0)
      return INVALID;
    uint32_t k = base.dimension;
    for (uint32_t q = 0; q < base.dimension; ++q)
      if (base.channel_ids[q] == z.channel_id) {
        k = q;
        break;
      }
    if (k == base.dimension)
      return INVALID;
    for (uint32_t b = 0; b < a; ++b)
      if (i->channels[b].channel_id == z.channel_id)
        return INVALID;
    double dlo = base.calibrated_lower[k] - z.initial_upper,
           dhi = base.calibrated_upper[k] - z.initial_lower;
    if (!std::isfinite(dlo) || !std::isfinite(dhi))
      return INVALID;
    double vlo = dlo / r->duration, vhi = dhi / r->duration;
    if (!std::isfinite(vlo) || !std::isfinite(vhi))
      return INVALID;
    double required_v = up(absmax(vlo, vhi));
    double initial_delta = std::max(
        absmax(vlo - z.initial_rate_upper, vhi - z.initial_rate_lower),
        absmax(vlo - z.initial_rate_lower, vhi - z.initial_rate_upper));
    double terminal_delta = std::max(
        absmax(vlo - z.terminal_rate_upper, vhi - z.terminal_rate_lower),
        absmax(vlo - z.terminal_rate_lower, vhi - z.terminal_rate_upper));
    double required_a =
        up(std::max(initial_delta, terminal_delta) / r->duration);
    if (!std::isfinite(required_a))
      return INVALID;
    c.channel_ids[k] = z.channel_id;
    c.initial_lower[k] = z.initial_lower;
    c.initial_upper[k] = z.initial_upper;
    c.initial_rate_lower[k] = z.initial_rate_lower;
    c.initial_rate_upper[k] = z.initial_rate_upper;
    c.terminal_rate_lower[k] = z.terminal_rate_lower;
    c.terminal_rate_upper[k] = z.terminal_rate_upper;
    c.target_lower[k] = base.calibrated_lower[k];
    c.target_upper[k] = base.calibrated_upper[k];
    c.required_rate_upper[k] = required_v;
    c.required_acceleration_upper[k] = required_a;
    c.rate_limits[k] = z.rate_limit;
    c.acceleration_limits[k] = z.acceleration_limit;
    if (vlo < z.terminal_rate_lower || vhi > z.terminal_rate_upper ||
        required_v > z.rate_limit || required_a > z.acceleration_limit)
      feasible = false;
  }
  if (feasible) {
    c.status = WM_TEMPORAL_ENVELOPE_VALID;
    c.valid = 1;
    s.status = c.status;
    s.valid = 1;
  } else {
    c.status = WM_TEMPORAL_ENVELOPE_ABSTAINED;
    c.abstained = 1;
    c.candidate_id = 0;
    s.status = c.status;
    s.abstained = 1;
    s.candidate_id = 0;
  }
  *out = c;
  *sum = s;
  return 0;
}
