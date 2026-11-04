#include "worldmodel_multistep_uncertainty_growth.h"
#include <cmath>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, CAPACITY = 2, ALIAS = 7;
bool fin(double x) { return std::isfinite(x) != 0; }
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
} // namespace
extern "C" uint32_t wm_measure_multistep_uncertainty_growth(
    const wm_multistep_uncertainty_growth_request *r,
    const wm_multistep_uncertainty_growth_inputs *i,
    wm_multistep_uncertainty_growth_certificate *out,
    wm_compliant_contact_input *fused, uint32_t cap,
    wm_multistep_uncertainty_growth_summary *sum) {
  if (!r || !i || !out || !fused || !sum || !r->containment_request ||
      !i->containment_inputs || !i->containment_certificate)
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
      alias(r->containment_request, sizeof(*r->containment_request)) ||
      alias(i->containment_inputs, sizeof(*i->containment_inputs)) ||
      alias(i->containment_certificate, sizeof(*i->containment_certificate)))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 36 ||
      r->proposal_only != 1 || !r->growth_evidence_hash ||
      !fin(r->maximum_normalized_inflation) ||
      r->maximum_normalized_inflation < 0 || i->struct_size != sizeof(*i) ||
      i->abi_version != 36)
    return INVALID;
  const auto &ci = *i->containment_inputs;
  if (!ci.reduction_inputs || !ci.reduction_inputs->consistency_inputs ||
      !ci.reduction_inputs->consistency_inputs->partition_inputs)
    return INVALID;
  const auto &pi = *ci.reduction_inputs->consistency_inputs->partition_inputs;
  if (!pi.kinematic_inputs || !pi.cells || !pi.kinematic_inputs->frame_inputs ||
      !pi.kinematic_inputs->frame_inputs->asynchronous_inputs ||
      !pi.kinematic_inputs->frame_inputs->asynchronous_inputs->fusion_inputs)
    return INVALID;
  const auto &fi =
      *pi.kinematic_inputs->frame_inputs->asynchronous_inputs->fusion_inputs;
  if (cap < fi.contact_count)
    return CAPACITY;
  if (alias(pi.cells, sizeof(*pi.cells) * pi.cell_count) ||
      alias(ci.reduction_inputs->sets, sizeof(*ci.reduction_inputs->sets) *
                                           ci.reduction_inputs->set_count))
    return ALIAS;
  wm_reduced_transition_containment_certificate replay{};
  wm_reduced_transition_containment_summary cs{};
  wm_compliant_contact_input temp[WM_MAX_COUPLED_CONTACTS]{};
  uint32_t rc = wm_validate_reduced_transition_containment(
      r->containment_request, &ci, &replay, temp, cap, &cs);
  if (rc || std::memcmp(&replay, i->containment_certificate, sizeof(replay)))
    return INVALID;
  const auto &rr = *r->containment_request->reduction_request;
  if (!fin(rr.q_scale_m_s) || rr.q_scale_m_s <= 0 || !fin(rr.j_scale_m_s2) ||
      rr.j_scale_m_s2 <= 0)
    return INVALID;
  wm_multistep_uncertainty_growth_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 36;
  c.growth_evidence_hash = r->growth_evidence_hash;
  c.containment = replay;
  wm_multistep_uncertainty_growth_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 36;
  s.proposal_only = 1;
  s.growth_evidence_hash = r->growth_evidence_hash;
  uint32_t usable = 0;
  for (uint32_t a = 0; a < replay.reduction.set_count; ++a) {
    const auto &zr = replay.reduction.sets[a];
    const auto &set = zr.output;
    int ix = -1;
    for (uint32_t k = 0; k < pi.cell_count; ++k)
      if (pi.cells[k].cell_id == set.cell_id) {
        ix = (int)k;
        break;
      }
    if (ix < 0)
      return INVALID;
    const auto &cell = pi.cells[ix];
    double eq = 0, ej = 0, elapsed = 0;
    for (uint32_t order = 0; order <= cell.cell_order; ++order) {
      int bi = -1, jx = -1;
      for (uint32_t b = 0; b < replay.reduction.set_count; ++b) {
        const auto &ps = replay.reduction.sets[b].output;
        for (uint32_t k = 0; k < pi.cell_count; ++k)
          if (pi.cells[k].cell_id == ps.cell_id &&
              ps.partition_id == set.partition_id &&
              ps.sensor_id == set.sensor_id &&
              ps.contact_id == set.contact_id &&
              pi.cells[k].cell_order == order) {
            if (bi >= 0)
              return INVALID;
            bi = (int)b;
            jx = (int)k;
          }
      }
      if (bi < 0 || jx < 0)
        return INVALID;
      if (order > 0) {
        int prev = -1;
        for (uint32_t k = 0; k < pi.cell_count; ++k)
          if (pi.cells[k].partition_id == set.partition_id &&
              pi.cells[k].sensor_id == set.sensor_id &&
              pi.cells[k].contact_id == set.contact_id &&
              pi.cells[k].cell_order == order - 1) {
            if (prev >= 0)
              return INVALID;
            prev = (int)k;
          }
        if (prev < 0)
          return INVALID;
        double w = pi.cells[prev].age_end_s - pi.cells[prev].age_start_s;
        eq += w * ej;
        elapsed += w;
      }
      eq += replay.reduction.sets[bi].discarded_q_radius_m_s;
      ej += replay.reduction.sets[bi].discarded_j_radius_m_s2;
    }
    double pq = 0, pj = 0;
    for (uint32_t k = 0; k < set.generator_count; ++k) {
      pq += std::fabs(set.generator_q_m_s[k]);
      pj += std::fabs(set.generator_j_m_s2[k]);
    }
    double metric = eq / rr.q_scale_m_s + ej / rr.j_scale_m_s2;
    if (!fin(eq) || !fin(ej) || !fin(metric))
      return INVALID;
    auto &z = c.prefixes[c.prefix_count++];
    z.struct_size = sizeof(z);
    z.abi_version = 36;
    z.prefix_order = cell.cell_order;
    z.partition_id = set.partition_id;
    z.set_id = set.set_id;
    z.cell_id = set.cell_id;
    z.sensor_id = set.sensor_id;
    z.contact_id = set.contact_id;
    z.elapsed_s = elapsed;
    z.physical_q_radius_m_s = pq;
    z.physical_j_radius_m_s2 = pj;
    z.representation_q_radius_m_s = eq;
    z.representation_j_radius_m_s2 = ej;
    z.normalized_inflation = metric;
    z.usable = metric <= r->maximum_normalized_inflation;
    if (z.usable)
      ++usable;
    else if (!s.limiting_set_id)
      s.limiting_set_id = set.set_id;
    if (metric > s.maximum_observed_inflation)
      s.maximum_observed_inflation = metric;
  }
  c.accepted = replay.accepted;
  s.accepted = c.accepted;
  s.prefix_count = c.prefix_count;
  s.usable_count = usable;
  *out = c;
  if (c.accepted && usable == c.prefix_count &&
      cs.certified_count == cs.transition_count)
    std::memcpy(fused, temp, fi.contact_count * sizeof(*fused));
  *sum = s;
  return 0;
}
