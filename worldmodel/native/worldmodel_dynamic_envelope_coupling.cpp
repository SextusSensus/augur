#include "worldmodel_dynamic_envelope_coupling.h"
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
double down(double x) {
  return std::nextafter(x, -std::numeric_limits<double>::infinity());
}
double mag(double a, double b) { return std::max(std::fabs(a), std::fabs(b)); }
thread_local wm_temporal_channel_envelope_certificate temporal_scratch;
thread_local wm_dynamic_envelope_coupling_certificate certificate_scratch;
} // namespace
extern "C" uint32_t wm_validate_dynamic_envelope_coupling(
    const wm_dynamic_envelope_coupling_request *r,
    const wm_dynamic_envelope_coupling_inputs *i,
    wm_dynamic_envelope_coupling_certificate *out,
    wm_dynamic_envelope_coupling_summary *sum) {
  if (!r || !i || !out || !sum || !r->temporal_request || !i->temporal_inputs ||
      !i->temporal_certificate || (!i->channels && i->channel_count))
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(out, sizeof(*out), r, sizeof(*r)) ||
      ov(out, sizeof(*out), i, sizeof(*i)) ||
      ov(out, sizeof(*out), r->temporal_request,
         sizeof(*r->temporal_request)) ||
      ov(out, sizeof(*out), i->temporal_inputs, sizeof(*i->temporal_inputs)) ||
      ov(out, sizeof(*out), i->temporal_certificate,
         sizeof(*i->temporal_certificate)) ||
      ov(out, sizeof(*out), i->channels,
         sizeof(*i->channels) * i->channel_count))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 59 ||
      r->proposal_only != 1 || r->force_unit != WM_FORCE_UNIT_NEWTON_METER ||
      !r->dynamics_evidence_hash || !r->dynamics_model_id ||
      !r->parameter_set_id || !r->dynamics_provenance_hash ||
      !r->embodiment_id || !r->state_sample_id ||
      i->struct_size != sizeof(*i) || i->abi_version != 59 ||
      i->channel_count > WM_MAX_ACTION_INTENT_AXES)
    return INVALID;
  auto &base = temporal_scratch;
  std::memset(&base, 0, sizeof(base));
  wm_temporal_channel_envelope_summary ts{};
  uint32_t rc = wm_validate_temporal_channel_envelope(
      r->temporal_request, i->temporal_inputs, &base, &ts);
  if (rc || std::memcmp(&base, i->temporal_certificate, sizeof(base)))
    return INVALID;
  auto &c = certificate_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 59;
  c.accepted = base.accepted;
  c.dimension = base.dimension;
  c.force_unit = r->force_unit;
  c.dynamics_evidence_hash = r->dynamics_evidence_hash;
  c.dynamics_model_id = r->dynamics_model_id;
  c.parameter_set_id = r->parameter_set_id;
  c.dynamics_provenance_hash = r->dynamics_provenance_hash;
  c.embodiment_id = r->embodiment_id;
  c.state_sample_id = r->state_sample_id;
  c.candidate_id = base.candidate_id;
  c.action_space_id = base.action_space_id;
  c.temporal = base;
  wm_dynamic_envelope_coupling_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 59;
  s.accepted = c.accepted;
  s.proposal_only = 1;
  s.dimension = c.dimension;
  s.force_unit = c.force_unit;
  s.dynamics_evidence_hash = c.dynamics_evidence_hash;
  s.dynamics_model_id = c.dynamics_model_id;
  s.parameter_set_id = c.parameter_set_id;
  s.dynamics_provenance_hash = c.dynamics_provenance_hash;
  s.embodiment_id = c.embodiment_id;
  s.state_sample_id = c.state_sample_id;
  s.candidate_id = c.candidate_id;
  s.action_space_id = c.action_space_id;
  if (!base.valid) {
    if (i->channel_count)
      return INVALID;
    c.status = WM_DYNAMIC_ENVELOPE_ABSTAINED;
    c.abstained = 1;
    s.status = c.status;
    s.abstained = 1;
    *out = c;
    *sum = s;
    return 0;
  }
  if (r->state_sample_id != base.state_sample_id ||
      i->channel_count != base.dimension)
    return INVALID;
  const wm_channel_dynamics_record *rows[WM_MAX_ACTION_INTENT_AXES]{};
  for (uint32_t a = 0; a < i->channel_count; ++a) {
    const auto &z = i->channels[a];
    if (z.struct_size != sizeof(z) || z.abi_version != 59 ||
        z.force_unit != r->force_unit ||
        z.presence_mask != WM_DYNAMICS_ALL_TERMS_PRESENT || !z.channel_id)
      return INVALID;
    uint32_t k = base.dimension;
    for (uint32_t q = 0; q < base.dimension; ++q)
      if (base.channel_ids[q] == z.channel_id) {
        k = q;
        break;
      }
    if (k == base.dimension || rows[k])
      return INVALID;
    rows[k] = &z;
    for (uint32_t q = 0; q < base.dimension; ++q)
      if (!std::isfinite(z.mass_lower[q]) || !std::isfinite(z.mass_upper[q]) ||
          z.mass_lower[q] > z.mass_upper[q])
        return INVALID;
    for (uint32_t q = base.dimension; q < WM_MAX_ACTION_INTENT_AXES; ++q)
      if (z.mass_lower[q] != 0 || z.mass_upper[q] != 0)
        return INVALID;
    const double vals[] = {z.bias_lower,        z.bias_upper,
                           z.gravity_lower,     z.gravity_upper,
                           z.contact_lower,     z.contact_upper,
                           z.disturbance_lower, z.disturbance_upper,
                           z.force_limit_lower, z.force_limit_upper};
    for (double v : vals)
      if (!std::isfinite(v))
        return INVALID;
    if (z.bias_lower > z.bias_upper || z.gravity_lower > z.gravity_upper ||
        z.contact_lower > z.contact_upper ||
        z.disturbance_lower > z.disturbance_upper ||
        z.force_limit_lower > z.force_limit_upper)
      return INVALID;
  }
  for (uint32_t a = 0; a < base.dimension; ++a) {
    double off = 0;
    for (uint32_t b = 0; b < base.dimension; ++b) {
      if (rows[a]->mass_lower[b] != rows[b]->mass_lower[a] ||
          rows[a]->mass_upper[b] != rows[b]->mass_upper[a])
        return INVALID;
      if (a != b)
        off = up(off + mag(rows[a]->mass_lower[b], rows[a]->mass_upper[b]));
    }
    if (!(rows[a]->mass_lower[a] > off))
      return INVALID;
  }
  bool feasible = true;
  for (uint32_t a = 0; a < base.dimension; ++a) {
    const auto &z = *rows[a];
    double radius = 0;
    for (uint32_t b = 0; b < base.dimension; ++b) {
      double term = mag(z.mass_lower[b], z.mass_upper[b]) *
                    base.required_acceleration_upper[b];
      if (!std::isfinite(term))
        return INVALID;
      radius = up(radius + term);
      c.mass_lower[a][b] = z.mass_lower[b];
      c.mass_upper[a][b] = z.mass_upper[b];
    }
    double lo = down(-radius + z.bias_lower + z.gravity_lower +
                     z.contact_lower + z.disturbance_lower),
           hi = up(radius + z.bias_upper + z.gravity_upper + z.contact_upper +
                   z.disturbance_upper);
    if (!std::isfinite(lo) || !std::isfinite(hi))
      return INVALID;
    c.channel_ids[a] = z.channel_id;
    c.bias_lower[a] = z.bias_lower;
    c.bias_upper[a] = z.bias_upper;
    c.gravity_lower[a] = z.gravity_lower;
    c.gravity_upper[a] = z.gravity_upper;
    c.contact_lower[a] = z.contact_lower;
    c.contact_upper[a] = z.contact_upper;
    c.disturbance_lower[a] = z.disturbance_lower;
    c.disturbance_upper[a] = z.disturbance_upper;
    c.force_lower[a] = lo;
    c.force_upper[a] = hi;
    c.force_limit_lower[a] = z.force_limit_lower;
    c.force_limit_upper[a] = z.force_limit_upper;
    if (lo < z.force_limit_lower || hi > z.force_limit_upper)
      feasible = false;
  }
  if (feasible) {
    c.status = WM_DYNAMIC_ENVELOPE_VALID;
    c.valid = 1;
    s.status = c.status;
    s.valid = 1;
  } else {
    c.status = WM_DYNAMIC_ENVELOPE_ABSTAINED;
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
