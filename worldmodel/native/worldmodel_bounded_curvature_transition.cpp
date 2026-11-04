#include "worldmodel_bounded_curvature_transition.h"
#include <cmath>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
bool fin(double x) { return std::isfinite(x) != 0; }
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
thread_local wm_semantic_uncertainty_certificate uncertainty_scratch;
thread_local wm_bounded_curvature_transition_certificate certificate_scratch;
} // namespace
extern "C" uint32_t wm_propagate_bounded_curvature_transition(
    const wm_bounded_curvature_transition_request *r,
    const wm_bounded_curvature_transition_inputs *i,
    wm_bounded_curvature_transition_certificate *out,
    wm_compliant_contact_input *fused, uint32_t cap,
    wm_bounded_curvature_transition_summary *sum) {
  if (!r || !i || !out || !fused || !sum || !r->uncertainty_request ||
      !i->uncertainty_inputs || !i->uncertainty_certificate || !i->curvatures)
    return INVALID;
  if (ov(out, sizeof(*out), fused, sizeof(*fused) * cap) ||
      ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(fused, sizeof(*fused) * cap, sum, sizeof(*sum)))
    return ALIAS;
  auto alias = [&](const void *x, size_t n) {
    return ov(out, sizeof(*out), x, n) ||
           ov(fused, sizeof(*fused) * cap, x, n) || ov(sum, sizeof(*sum), x, n);
  };
  if (alias(r, sizeof(*r)) || alias(i, sizeof(*i)) ||
      alias(r->uncertainty_request, sizeof(*r->uncertainty_request)) ||
      alias(i->uncertainty_inputs, sizeof(*i->uncertainty_inputs)) ||
      alias(i->uncertainty_certificate, sizeof(*i->uncertainty_certificate)) ||
      alias(i->curvatures, sizeof(*i->curvatures) * i->curvature_count))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 46 ||
      r->proposal_only != 1 || (r->policy != 1 && r->policy != 2) ||
      !r->consumer_axis_capacity ||
      r->consumer_axis_capacity > WM_MAX_AFFINE_AXES ||
      !r->curvature_evidence_hash || !fin(r->duration_s) || r->duration_s < 0 ||
      i->struct_size != sizeof(*i) || i->abi_version != 46)
    return INVALID;
  auto &base = uncertainty_scratch;
  std::memset(&base, 0, sizeof(base));
  wm_semantic_uncertainty_summary bs{};
  wm_compliant_contact_input temp[WM_MAX_COUPLED_CONTACTS]{};
  uint32_t rc = wm_negotiate_semantic_uncertainty(
      r->uncertainty_request, i->uncertainty_inputs, &base, temp, cap, &bs);
  if (rc || std::memcmp(&base, i->uncertainty_certificate, sizeof(base)) ||
      i->curvature_count != base.state_count)
    return INVALID;
  auto &c = certificate_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 46;
  c.accepted = base.accepted;
  c.result_count = base.state_count;
  c.curvature_evidence_hash = r->curvature_evidence_hash;
  c.uncertainty = base;
  wm_bounded_curvature_transition_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 46;
  s.accepted = c.accepted;
  s.result_count = c.result_count;
  s.proposal_only = 1;
  s.curvature_evidence_hash = r->curvature_evidence_hash;
  for (uint32_t a = 0; a < base.state_count; ++a) {
    const auto &x = base.states[a];
    const auto &k = i->curvatures[a];
    auto &z = c.results[a];
    if (k.struct_size != sizeof(k) || k.abi_version != 46 || !k.generator_id ||
        k.partition_id != x.partition_id || k.sensor_id != x.sensor_id ||
        k.contact_id != x.contact_id ||
        k.provenance_hash != x.provenance_hash || !fin(k.center_m_s3) ||
        !fin(k.radius_m_s3) || k.radius_m_s3 <= 0 || k.jerk_unit != 13 ||
        k.contact_frame != x.contact_frame)
      return INVALID;
    for (uint32_t g = 0; g < x.axis_count; ++g)
      if (x.axis_ids[g] == k.generator_id)
        return INVALID;
    z.struct_size = sizeof(z);
    z.abi_version = 46;
    z.source_state_id = x.state_id;
    z.partition_id = x.partition_id;
    z.sensor_id = x.sensor_id;
    z.contact_id = x.contact_id;
    z.provenance_hash = x.provenance_hash;
    z.duration_s = r->duration_s;
    z.curvature_center_m_s3 = k.center_m_s3;
    if (x.status == WM_SEMANTIC_STATUS_ABSTAINED) {
      z.status = WM_TRANSITION_STATUS_NO_TRANSITION;
      ++c.no_transition_count;
      if (!c.limiting_state_id)
        c.limiting_state_id = x.state_id;
      continue;
    }
    if ((x.status != WM_SEMANTIC_STATUS_EXACT &&
         x.status != WM_SEMANTIC_STATUS_COARSENED) ||
        x.dimension != 2 || x.axis_count > WM_MAX_AFFINE_AXES)
      return INVALID;
    if (x.axis_count + 1 > r->consumer_axis_capacity) {
      z.status = WM_TRANSITION_STATUS_NO_TRANSITION;
      ++c.no_transition_count;
      if (!c.limiting_state_id)
        c.limiting_state_id = x.state_id;
      continue;
    }
    z.output = x;
    z.output.center[0] = x.center[0] + r->duration_s * x.center[1] +
                         .5 * r->duration_s * r->duration_s * k.center_m_s3;
    z.output.center[1] = x.center[1] + r->duration_s * k.center_m_s3;
    for (uint32_t g = 0; g < x.axis_count; ++g) {
      z.output.axis_values[g][0] =
          x.axis_values[g][0] + r->duration_s * x.axis_values[g][1];
      z.output.axis_values[g][1] = x.axis_values[g][1];
      if (!fin(z.output.axis_values[g][0]))
        return INVALID;
    }
    uint32_t d = z.output.axis_count++;
    z.output.axis_ids[d] = k.generator_id;
    z.output.axis_values[d][0] =
        .5 * r->duration_s * r->duration_s * k.radius_m_s3;
    z.output.axis_values[d][1] = r->duration_s * k.radius_m_s3;
    if (!fin(z.output.axis_values[d][0]) || !fin(z.output.axis_values[d][1]))
      return INVALID;
    if (x.status == WM_SEMANTIC_STATUS_EXACT) {
      z.status = WM_TRANSITION_STATUS_EXACT;
      z.output.status = WM_SEMANTIC_STATUS_EXACT;
      ++c.exact_count;
    } else {
      z.status = WM_TRANSITION_STATUS_GEOMETRIC_ONLY;
      z.semantic_loss = 1;
      z.output.status = WM_SEMANTIC_STATUS_COARSENED;
      z.output.semantic_loss = 1;
      ++c.geometric_only_count;
    }
  }
  s.exact_count = c.exact_count;
  s.geometric_only_count = c.geometric_only_count;
  s.no_transition_count = c.no_transition_count;
  s.limiting_state_id = c.limiting_state_id;
  s.status = c.no_transition_count ? 3 : (c.geometric_only_count ? 2 : 1);
  *out = c;
  *sum = s;
  return 0;
}
