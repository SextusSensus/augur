#include "worldmodel_novel_representation_loss.h"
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
int cell_index(const wm_taylor_time_partition_inputs &p, uint64_t id) {
  for (uint32_t k = 0; k < p.cell_count; ++k)
    if (p.cells[k].cell_id == id)
      return (int)k;
  return -1;
}
int source_index(const wm_generator_order_reduction_inputs &r, uint64_t id) {
  for (uint32_t k = 0; k < r.set_count; ++k)
    if (r.sets[k].set_id == id)
      return (int)k;
  return -1;
}
double inherited_axis(const wm_extended_joint_residual_set &s, uint64_t id,
                      bool qaxis) {
  for (uint32_t k = 0; k < s.generator_count; ++k)
    if (s.generator_ids[k] == id) {
      double q = s.generator_q_m_s[k], j = s.generator_j_m_s2[k];
      if ((qaxis && (q < 0 || j != 0)) || (!qaxis && (j < 0 || q != 0)))
        return NAN;
      return qaxis ? q : j;
    }
  return 0;
}
double witnessed_inherited_axis(const wm_generator_order_reduction_inputs &ri,
                                const wm_taylor_time_partition_inputs &pi,
                                const wm_extended_joint_residual_set &current,
                                uint64_t id, bool qaxis) {
  double amount = inherited_axis(current, id, qaxis);
  if (!fin(amount) || amount == 0)
    return amount;
  int ci = cell_index(pi, current.cell_id);
  if (ci < 0 || pi.cells[ci].cell_order == 0)
    return 0;
  int predecessor = -1;
  for (uint32_t k = 0; k < pi.cell_count; ++k)
    if (pi.cells[k].partition_id == current.partition_id &&
        pi.cells[k].sensor_id == current.sensor_id &&
        pi.cells[k].contact_id == current.contact_id &&
        pi.cells[k].cell_order + 1 == pi.cells[ci].cell_order) {
      if (predecessor >= 0)
        return NAN;
      predecessor = (int)k;
    }
  if (predecessor < 0)
    return NAN;
  int psi = -1;
  for (uint32_t k = 0; k < ri.set_count; ++k)
    if (ri.sets[k].cell_id == pi.cells[predecessor].cell_id) {
      if (psi >= 0)
        return NAN;
      psi = (int)k;
    }
  if (psi < 0)
    return NAN;
  const auto &previous = ri.sets[psi];
  double w =
      pi.cells[predecessor].age_end_s - pi.cells[predecessor].age_start_s;
  for (uint32_t k = 0; k < previous.generator_count; ++k)
    if (previous.generator_ids[k] == id) {
      double propagated_q =
                 previous.generator_q_m_s[k] + w * previous.generator_j_m_s2[k],
             propagated_j = previous.generator_j_m_s2[k], current_q = 0,
             current_j = 0;
      for (uint32_t z = 0; z < current.generator_count; ++z)
        if (current.generator_ids[z] == id) {
          current_q = current.generator_q_m_s[z];
          current_j = current.generator_j_m_s2[z];
        }
      return propagated_q == current_q && propagated_j == current_j ? amount
                                                                    : 0;
    }
  return 0;
}
} // namespace
extern "C" uint32_t wm_measure_novel_representation_loss(
    const wm_novel_representation_loss_request *r,
    const wm_novel_representation_loss_inputs *i,
    wm_novel_representation_loss_certificate *out,
    wm_compliant_contact_input *fused, uint32_t cap,
    wm_novel_representation_loss_summary *sum) {
  if (!r || !i || !out || !fused || !sum || !r->growth_request ||
      !i->growth_inputs || !i->growth_certificate)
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
      alias(r->growth_request, sizeof(*r->growth_request)) ||
      alias(i->growth_inputs, sizeof(*i->growth_inputs)) ||
      alias(i->growth_certificate, sizeof(*i->growth_certificate)))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 40 ||
      r->proposal_only != 1 || !r->loss_evidence_hash ||
      !fin(r->subtraction_tolerance) || r->subtraction_tolerance < 0 ||
      i->struct_size != sizeof(*i) || i->abi_version != 40)
    return INVALID;
  const auto &gi = *i->growth_inputs;
  if (!gi.containment_inputs || !gi.containment_inputs->reduction_inputs ||
      !gi.containment_inputs->reduction_inputs->consistency_inputs ||
      !gi.containment_inputs->reduction_inputs->consistency_inputs
           ->partition_inputs)
    return INVALID;
  const auto &ri = *gi.containment_inputs->reduction_inputs;
  const auto &pi = *ri.consistency_inputs->partition_inputs;
  if (!pi.kinematic_inputs || !pi.cells || !ri.sets)
    return INVALID;
  const auto &fi =
      *pi.kinematic_inputs->frame_inputs->asynchronous_inputs->fusion_inputs;
  if (cap < fi.contact_count)
    return CAPACITY;
  if (alias(pi.cells, sizeof(*pi.cells) * pi.cell_count) ||
      alias(ri.sets, sizeof(*ri.sets) * ri.set_count))
    return ALIAS;
  wm_multistep_uncertainty_growth_certificate replay{};
  wm_multistep_uncertainty_growth_summary gs{};
  wm_compliant_contact_input temp[WM_MAX_COUPLED_CONTACTS]{};
  uint32_t rc = wm_measure_multistep_uncertainty_growth(
      r->growth_request, &gi, &replay, temp, cap, &gs);
  if (rc || std::memcmp(&replay, i->growth_certificate, sizeof(replay)))
    return INVALID;
  const auto &rr = *r->growth_request->containment_request->reduction_request;
  wm_novel_representation_loss_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 40;
  c.loss_evidence_hash = r->loss_evidence_hash;
  c.growth = replay;
  wm_novel_representation_loss_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 40;
  s.proposal_only = 1;
  s.loss_evidence_hash = r->loss_evidence_hash;
  uint32_t usable = 0;
  for (uint32_t a = 0; a < replay.prefix_count; ++a) {
    const auto &gp = replay.prefixes[a];
    int ci = cell_index(pi, gp.cell_id), zi = -1;
    for (uint32_t k = 0; k < replay.containment.reduction.set_count; ++k)
      if (replay.containment.reduction.sets[k].source_set_id == gp.set_id) {
        zi = (int)k;
        break;
      }
    int si = source_index(ri, gp.set_id);
    if (ci < 0 || zi < 0 || si < 0)
      return INVALID;
    const auto &cell = pi.cells[ci];
    const auto &zr = replay.containment.reduction.sets[zi];
    const auto &src = ri.sets[si];
    double iq = witnessed_inherited_axis(ri, pi, src,
                                         src.remainder_q_generator_id, true),
           ij = witnessed_inherited_axis(ri, pi, src,
                                         src.remainder_j_generator_id, false);
    if (!fin(iq) || !fin(ij))
      return INVALID;
    double nq = zr.discarded_q_radius_m_s - (zr.reduced ? iq : 0),
           nj = zr.discarded_j_radius_m_s2 - (zr.reduced ? ij : 0);
    if (nq < 0 && nq >= -r->subtraction_tolerance)
      nq = 0;
    if (nj < 0 && nj >= -r->subtraction_tolerance)
      nj = 0;
    if (nq < 0 || nj < 0 || !fin(nq) || !fin(nj))
      return INVALID;
    double lq = 0, lj = 0, elapsed = 0;
    for (uint32_t order = 0; order <= cell.cell_order; ++order) {
      int pj = -1, ps = -1;
      for (uint32_t k = 0; k < replay.prefix_count; ++k)
        if (replay.prefixes[k].partition_id == gp.partition_id &&
            replay.prefixes[k].sensor_id == gp.sensor_id &&
            replay.prefixes[k].contact_id == gp.contact_id &&
            replay.prefixes[k].prefix_order == order) {
          if (pj >= 0)
            return INVALID;
          pj = (int)k;
        }
      if (pj < 0)
        return INVALID;
      for (uint32_t k = 0; k < replay.containment.reduction.set_count; ++k)
        if (replay.containment.reduction.sets[k].source_set_id ==
            replay.prefixes[pj].set_id)
          ps = (int)k;
      if (ps < 0)
        return INVALID;
      int xsi = source_index(ri, replay.prefixes[pj].set_id),
          xci = cell_index(pi, replay.prefixes[pj].cell_id);
      if (xsi < 0 || xci < 0)
        return INVALID;
      if (order > 0) {
        int prev = -1;
        for (uint32_t k = 0; k < pi.cell_count; ++k)
          if (pi.cells[k].partition_id == gp.partition_id &&
              pi.cells[k].sensor_id == gp.sensor_id &&
              pi.cells[k].contact_id == gp.contact_id &&
              pi.cells[k].cell_order == order - 1)
            prev = (int)k;
        if (prev < 0)
          return INVALID;
        double w = pi.cells[prev].age_end_s - pi.cells[prev].age_start_s;
        lq += w * lj;
        elapsed += w;
      }
      const auto &px = ri.sets[xsi];
      double xiq = witnessed_inherited_axis(ri, pi, px,
                                            px.remainder_q_generator_id, true),
             xij = witnessed_inherited_axis(ri, pi, px,
                                            px.remainder_j_generator_id, false),
             xnq =
                 replay.containment.reduction.sets[ps].discarded_q_radius_m_s -
                 (replay.containment.reduction.sets[ps].reduced ? xiq : 0),
             xnj =
                 replay.containment.reduction.sets[ps].discarded_j_radius_m_s2 -
                 (replay.containment.reduction.sets[ps].reduced ? xij : 0);
      if (xnq < 0 && xnq >= -r->subtraction_tolerance)
        xnq = 0;
      if (xnj < 0 && xnj >= -r->subtraction_tolerance)
        xnj = 0;
      if (xnq < 0 || xnj < 0)
        return INVALID;
      lq += xnq;
      lj += xnj;
    }
    double metric = lq / rr.q_scale_m_s + lj / rr.j_scale_m_s2;
    if (!fin(metric))
      return INVALID;
    auto &z = c.prefixes[c.prefix_count++];
    z.struct_size = sizeof(z);
    z.abi_version = 40;
    z.prefix_order = gp.prefix_order;
    z.partition_id = gp.partition_id;
    z.set_id = gp.set_id;
    z.cell_id = gp.cell_id;
    z.sensor_id = gp.sensor_id;
    z.contact_id = gp.contact_id;
    z.elapsed_s = elapsed;
    z.total_discarded_q_radius_m_s = zr.discarded_q_radius_m_s;
    z.total_discarded_j_radius_m_s2 = zr.discarded_j_radius_m_s2;
    z.inherited_q_radius_m_s = iq;
    z.inherited_j_radius_m_s2 = ij;
    z.novel_q_radius_m_s = nq;
    z.novel_j_radius_m_s2 = nj;
    z.lineage_q_radius_m_s = lq;
    z.lineage_j_radius_m_s2 = lj;
    z.normalized_novel_loss = metric;
    z.usable = metric <= r->growth_request->maximum_normalized_inflation;
    if (z.usable)
      ++usable;
    else if (!s.limiting_set_id)
      s.limiting_set_id = z.set_id;
    if (metric > s.maximum_observed_novel_loss)
      s.maximum_observed_novel_loss = metric;
  }
  c.accepted = replay.accepted;
  s.accepted = c.accepted;
  s.prefix_count = c.prefix_count;
  s.usable_count = usable;
  *out = c;
  if (c.accepted && usable == c.prefix_count)
    std::memcpy(fused, temp, fi.contact_count * sizeof(*fused));
  *sum = s;
  return 0;
}
