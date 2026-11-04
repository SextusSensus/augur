#include "worldmodel_interval_materialization.h"
#include <algorithm>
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
thread_local wm_bounded_curvature_transition_certificate transition_scratch;
thread_local wm_interval_materialization_certificate certificate_scratch;
struct Term {
  double value;
  uint64_t id;
};
} // namespace
extern "C" uint32_t
wm_materialize_affine_state_interval(const wm_affine_uncertainty_state *u,
                                     uint32_t algorithm,
                                     wm_interval_state_receipt *out) {
  if (!u || !out || ov(u, sizeof(*u), out, sizeof(*out)) ||
      algorithm != WM_INTERVAL_ACCUMULATION_ALGORITHM ||
      u->struct_size != sizeof(*u) || u->abi_version != 44 || !u->dimension ||
      u->dimension > WM_MAX_AFFINE_DIMENSION ||
      u->axis_count > WM_MAX_AFFINE_AXES ||
      (u->status != WM_SEMANTIC_STATUS_EXACT &&
       u->status != WM_SEMANTIC_STATUS_COARSENED))
    return u && out && ov(u, sizeof(*u), out, sizeof(*out)) ? ALIAS : INVALID;
  wm_interval_state_receipt z{};
  z.struct_size = sizeof(z);
  z.abi_version = 47;
  z.status = u->status == WM_SEMANTIC_STATUS_EXACT
                 ? WM_TRANSITION_STATUS_EXACT
                 : WM_TRANSITION_STATUS_GEOMETRIC_ONLY;
  z.semantic_loss = u->semantic_loss;
  z.dimension = u->dimension;
  z.algorithm = algorithm;
  z.contact_frame = u->contact_frame;
  z.state_id = u->state_id;
  z.partition_id = u->partition_id;
  z.sensor_id = u->sensor_id;
  z.contact_id = u->contact_id;
  z.provenance_hash = u->provenance_hash;
  for (uint32_t k = 0; k < u->axis_count; ++k) {
    if (!u->axis_ids[k])
      return INVALID;
    for (uint32_t m = 0; m < k; ++m)
      if (u->axis_ids[m] == u->axis_ids[k])
        return INVALID;
  }
  for (uint32_t d = 0; d < u->dimension; ++d) {
    if (!fin(u->center[d]))
      return INVALID;
    z.coordinate_units[d] = u->coordinate_units[d];
    Term terms[WM_MAX_AFFINE_AXES]{};
    for (uint32_t k = 0; k < u->axis_count; ++k) {
      if (!fin(u->axis_values[k][d]))
        return INVALID;
      terms[k] = {std::fabs(u->axis_values[k][d]), u->axis_ids[k]};
    }
    std::sort(terms, terms + u->axis_count, [](const Term &a, const Term &b) {
      return a.value < b.value || (a.value == b.value && a.id < b.id);
    });
    double radius = 0;
    for (uint32_t k = 0; k < u->axis_count; ++k) {
      radius = std::nextafter(radius + terms[k].value, INFINITY);
      if (!fin(radius))
        return INVALID;
    }
    double lower = std::nextafter(u->center[d] - radius, -INFINITY),
           upper = std::nextafter(u->center[d] + radius, INFINITY);
    if (!fin(lower) || !fin(upper))
      return INVALID;
    z.coordinates[d] = {lower, upper, radius};
  }
  *out = z;
  return 0;
}
extern "C" uint32_t
wm_materialize_semantic_intervals(const wm_interval_materialization_request *r,
                                  const wm_interval_materialization_inputs *i,
                                  wm_interval_materialization_certificate *out,
                                  wm_compliant_contact_input *fused,
                                  uint32_t cap,
                                  wm_interval_materialization_summary *sum) {
  if (!r || !i || !out || !fused || !sum || !r->transition_request ||
      !i->transition_inputs || !i->transition_certificate)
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
      alias(r->transition_request, sizeof(*r->transition_request)) ||
      alias(i->transition_inputs, sizeof(*i->transition_inputs)) ||
      alias(i->transition_certificate, sizeof(*i->transition_certificate)))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 47 ||
      r->proposal_only != 1 ||
      r->algorithm != WM_INTERVAL_ACCUMULATION_ALGORITHM ||
      !r->interval_evidence_hash || i->struct_size != sizeof(*i) ||
      i->abi_version != 47)
    return INVALID;
  auto &base = transition_scratch;
  std::memset(&base, 0, sizeof(base));
  wm_bounded_curvature_transition_summary bs{};
  wm_compliant_contact_input temp[WM_MAX_COUPLED_CONTACTS]{};
  uint32_t rc = wm_propagate_bounded_curvature_transition(
      r->transition_request, i->transition_inputs, &base, temp, cap, &bs);
  if (rc || std::memcmp(&base, i->transition_certificate, sizeof(base)))
    return INVALID;
  auto &c = certificate_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 47;
  c.accepted = base.accepted;
  c.receipt_count = base.result_count;
  c.interval_evidence_hash = r->interval_evidence_hash;
  c.transition = base;
  wm_interval_materialization_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 47;
  s.accepted = c.accepted;
  s.receipt_count = c.receipt_count;
  s.proposal_only = 1;
  s.interval_evidence_hash = r->interval_evidence_hash;
  for (uint32_t a = 0; a < base.result_count; ++a) {
    const auto &x = base.results[a];
    auto &z = c.receipts[a];
    z.struct_size = sizeof(z);
    z.abi_version = 47;
    z.status = x.status;
    z.semantic_loss = x.semantic_loss;
    z.algorithm = r->algorithm;
    z.state_id = x.source_state_id;
    z.partition_id = x.partition_id;
    z.sensor_id = x.sensor_id;
    z.contact_id = x.contact_id;
    z.provenance_hash = x.provenance_hash;
    if (x.status == WM_TRANSITION_STATUS_NO_TRANSITION) {
      ++c.no_interval_count;
      if (!c.limiting_state_id)
        c.limiting_state_id = x.source_state_id;
      continue;
    }
    if (x.status != WM_TRANSITION_STATUS_EXACT &&
        x.status != WM_TRANSITION_STATUS_GEOMETRIC_ONLY)
      return INVALID;
    const auto &u = x.output;
    if (!u.dimension || u.dimension > WM_MAX_AFFINE_DIMENSION ||
        u.axis_count > WM_MAX_AFFINE_AXES)
      return INVALID;
    z.dimension = u.dimension;
    z.contact_frame = u.contact_frame;
    for (uint32_t d = 0; d < u.dimension; ++d) {
      if (!fin(u.center[d]))
        return INVALID;
      z.coordinate_units[d] = u.coordinate_units[d];
      Term terms[WM_MAX_AFFINE_AXES]{};
      for (uint32_t k = 0; k < u.axis_count; ++k) {
        if (!u.axis_ids[k] || !fin(u.axis_values[k][d]))
          return INVALID;
        for (uint32_t m = 0; m < k; ++m)
          if (u.axis_ids[m] == u.axis_ids[k])
            return INVALID;
        terms[k] = {std::fabs(u.axis_values[k][d]), u.axis_ids[k]};
      }
      std::sort(terms, terms + u.axis_count, [](const Term &a, const Term &b) {
        return a.value < b.value || (a.value == b.value && a.id < b.id);
      });
      double radius = 0;
      for (uint32_t k = 0; k < u.axis_count; ++k) {
        radius = std::nextafter(radius + terms[k].value, INFINITY);
        if (!fin(radius))
          return INVALID;
      }
      double lower = std::nextafter(u.center[d] - radius, -INFINITY),
             upper = std::nextafter(u.center[d] + radius, INFINITY);
      if (!fin(lower) || !fin(upper))
        return INVALID;
      z.coordinates[d] = {lower, upper, radius};
    }
    if (x.status == WM_TRANSITION_STATUS_EXACT)
      ++c.exact_source_count;
    else
      ++c.geometric_source_count;
  }
  s.exact_source_count = c.exact_source_count;
  s.geometric_source_count = c.geometric_source_count;
  s.no_interval_count = c.no_interval_count;
  s.limiting_state_id = c.limiting_state_id;
  s.status = c.no_interval_count ? 3 : (c.geometric_source_count ? 2 : 1);
  *out = c;
  *sum = s;
  return 0;
}
