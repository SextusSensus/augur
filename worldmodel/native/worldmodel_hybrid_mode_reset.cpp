#include "worldmodel_hybrid_mode_reset.h"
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
double mag(double a, double b) { return std::max(std::fabs(a), std::fabs(b)); }
thread_local wm_nonlinear_residual_tube_certificate source_scratch,
    target_scratch;
thread_local wm_hybrid_mode_reset_certificate certificate_scratch;
} // namespace
extern "C" uint32_t wm_validate_hybrid_mode_reset(
    const wm_hybrid_mode_reset_request *r, const wm_hybrid_mode_reset_inputs *i,
    wm_hybrid_mode_reset_certificate *out, wm_hybrid_mode_reset_summary *sum) {
  if (!r || !i || !out || !sum || !r->source_request || !r->target_request ||
      !i->source_inputs || !i->source_certificate || !i->target_inputs ||
      !i->target_certificate || (!i->reset_axes && i->axis_count))
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(out, sizeof(*out), r, sizeof(*r)) ||
      ov(out, sizeof(*out), i, sizeof(*i)) ||
      ov(out, sizeof(*out), i->source_certificate,
         sizeof(*i->source_certificate)) ||
      ov(out, sizeof(*out), i->target_certificate,
         sizeof(*i->target_certificate)) ||
      ov(out, sizeof(*out), i->reset_axes,
         sizeof(*i->reset_axes) * i->axis_count))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 64 ||
      r->proposal_only != 1 || !r->reset_revision ||
      !r->transition_evidence_hash || !r->transition_id || !r->reset_model_id ||
      !r->reset_provenance_hash || !r->event_sample_id || !r->clock_domain_id ||
      !r->event_time || !r->embodiment_id || !r->state_sample_id ||
      !r->source_mode_id || !r->target_mode_id ||
      r->source_mode_id == r->target_mode_id || i->struct_size != sizeof(*i) ||
      i->abi_version != 64 || i->axis_count > WM_MAX_ACTION_INTENT_AXES)
    return INVALID;
  auto &src = source_scratch;
  auto &dst = target_scratch;
  std::memset(&src, 0, sizeof(src));
  std::memset(&dst, 0, sizeof(dst));
  wm_nonlinear_residual_tube_summary ss{}, ts{};
  uint32_t rc = wm_validate_nonlinear_residual_tube(
      r->source_request, i->source_inputs, &src, &ss);
  if (rc || std::memcmp(&src, i->source_certificate, sizeof(src)))
    return INVALID;
  rc = wm_validate_nonlinear_residual_tube(r->target_request, i->target_inputs,
                                           &dst, &ts);
  if (rc || std::memcmp(&dst, i->target_certificate, sizeof(dst)))
    return INVALID;
  auto &c = certificate_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 64;
  c.accepted = src.accepted && dst.accepted;
  c.dimension = src.dimension;
  c.reset_revision = r->reset_revision;
  c.transition_evidence_hash = r->transition_evidence_hash;
  c.transition_id = r->transition_id;
  c.reset_model_id = r->reset_model_id;
  c.reset_provenance_hash = r->reset_provenance_hash;
  c.event_sample_id = r->event_sample_id;
  c.clock_domain_id = r->clock_domain_id;
  c.event_time = r->event_time;
  c.embodiment_id = r->embodiment_id;
  c.state_sample_id = r->state_sample_id;
  c.source_mode_id = r->source_mode_id;
  c.target_mode_id = r->target_mode_id;
  c.candidate_id = src.candidate_id;
  c.action_space_id = src.action_space_id;
  c.source = src;
  c.target = dst;
  wm_hybrid_mode_reset_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 64;
  s.accepted = c.accepted;
  s.proposal_only = 1;
  s.dimension = c.dimension;
  s.reset_revision = c.reset_revision;
  s.transition_evidence_hash = c.transition_evidence_hash;
  s.transition_id = c.transition_id;
  s.event_sample_id = c.event_sample_id;
  s.clock_domain_id = c.clock_domain_id;
  s.event_time = c.event_time;
  s.source_mode_id = c.source_mode_id;
  s.target_mode_id = c.target_mode_id;
  s.candidate_id = c.candidate_id;
  s.action_space_id = c.action_space_id;
  if (!src.valid || !dst.valid) {
    if (i->axis_count)
      return INVALID;
    c.status = WM_HYBRID_RESET_ABSTAINED;
    c.abstained = 1;
    s.status = c.status;
    s.abstained = 1;
    *out = c;
    *sum = s;
    return 0;
  }
  if (src.contact_mode_id != r->source_mode_id ||
      dst.contact_mode_id != r->target_mode_id ||
      src.embodiment_id != r->embodiment_id ||
      dst.embodiment_id != r->embodiment_id ||
      src.state_sample_id != r->state_sample_id ||
      dst.state_sample_id != r->state_sample_id ||
      src.dimension != dst.dimension ||
      src.action_space_id != dst.action_space_id ||
      src.candidate_id != dst.candidate_id || i->axis_count != src.dimension)
    return INVALID;
  const wm_hybrid_reset_axis *rows[WM_MAX_ACTION_INTENT_AXES]{};
  const wm_closed_loop_error_axis *target_axes[WM_MAX_ACTION_INTENT_AXES]{};
  for (uint32_t a = 0; a < i->target_inputs->closed_loop_inputs->axis_count;
       ++a)
    for (uint32_t k = 0; k < dst.dimension; ++k)
      if (i->target_inputs->closed_loop_inputs->axes[a].channel_id ==
          dst.channel_ids[k])
        target_axes[k] = &i->target_inputs->closed_loop_inputs->axes[a];
  bool feasible = true;
  for (uint32_t a = 0; a < i->axis_count; ++a) {
    const auto &z = i->reset_axes[a];
    if (z.struct_size != sizeof(z) || z.abi_version != 64 || !z.channel_id ||
        !std::isfinite(z.guard_position_radius) ||
        !std::isfinite(z.guard_rate_radius) ||
        !std::isfinite(z.guard_force_radius) ||
        !std::isfinite(z.position_reset_residual) ||
        !std::isfinite(z.rate_reset_residual) ||
        !std::isfinite(z.force_reset_residual) || z.guard_position_radius < 0 ||
        z.guard_rate_radius < 0 || z.guard_force_radius < 0 ||
        z.position_reset_residual < 0 || z.rate_reset_residual < 0 ||
        z.force_reset_residual < 0)
      return INVALID;
    uint32_t k = src.dimension;
    for (uint32_t q = 0; q < src.dimension; ++q)
      if (src.channel_ids[q] == z.channel_id) {
        k = q;
        break;
      }
    if (k == src.dimension || rows[k])
      return INVALID;
    rows[k] = &z;
    for (uint32_t q = 0; q < src.dimension; ++q)
      if (!std::isfinite(z.reset_lower[q]) ||
          !std::isfinite(z.reset_upper[q]) ||
          z.reset_lower[q] > z.reset_upper[q])
        return INVALID;
    for (uint32_t q = src.dimension; q < WM_MAX_ACTION_INTENT_AXES; ++q)
      if (z.reset_lower[q] != 0 || z.reset_upper[q] != 0)
        return INVALID;
    if (src.maximum_position_radius[k] > z.guard_position_radius ||
        src.maximum_rate_radius[k] > z.guard_rate_radius ||
        src.maximum_force_radius[k] > z.guard_force_radius)
      feasible = false;
  }
  for (uint32_t a = 0; a < src.dimension; ++a) {
    if (!rows[a] || !target_axes[a])
      return INVALID;
    double p = 0, v = 0, f = 0;
    for (uint32_t b = 0; b < src.dimension; ++b) {
      double m = mag(rows[a]->reset_lower[b], rows[a]->reset_upper[b]);
      c.reset_lower[a][b] = rows[a]->reset_lower[b];
      c.reset_upper[a][b] = rows[a]->reset_upper[b];
      p = up(p + m * src.maximum_position_radius[b]);
      v = up(v + m * src.maximum_rate_radius[b]);
      f = up(f + m * src.maximum_force_radius[b]);
    }
    p = up(p + rows[a]->position_reset_residual);
    v = up(v + rows[a]->rate_reset_residual);
    f = up(f + rows[a]->force_reset_residual);
    c.channel_ids[a] = src.channel_ids[a];
    c.guard_position_radius[a] = rows[a]->guard_position_radius;
    c.guard_rate_radius[a] = rows[a]->guard_rate_radius;
    c.guard_force_radius[a] = rows[a]->guard_force_radius;
    c.position_reset_residual[a] = rows[a]->position_reset_residual;
    c.rate_reset_residual[a] = rows[a]->rate_reset_residual;
    c.force_reset_residual[a] = rows[a]->force_reset_residual;
    c.reset_position_radius[a] = p;
    c.reset_rate_radius[a] = v;
    c.reset_force_radius[a] = f;
    if (p > dst.position_domain_radius[a] || v > dst.rate_domain_radius[a] ||
        f > dst.force_domain_radius[a] ||
        p > dst.closed_loop.position_margin[a] ||
        v > dst.closed_loop.rate_margin[a] ||
        f > dst.closed_loop.force_margin[a])
      feasible = false;
    if (target_axes[a]->initial_position_radius != p ||
        target_axes[a]->initial_rate_radius != v ||
        target_axes[a]->initial_force_radius != f)
      feasible = false;
  }
  if (feasible) {
    c.status = WM_HYBRID_RESET_VALID;
    c.valid = 1;
    s.status = c.status;
    s.valid = 1;
  } else {
    c.status = WM_HYBRID_RESET_ABSTAINED;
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
