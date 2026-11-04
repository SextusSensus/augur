#include "worldmodel_refined_mesh_replay.h"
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
double radq(const wm_extended_joint_residual_set &s) {
  double r = 0;
  for (uint32_t k = 0; k < s.generator_count; ++k)
    r += std::fabs(s.generator_q_m_s[k]);
  return r;
}
double radj(const wm_extended_joint_residual_set &s) {
  double r = 0;
  for (uint32_t k = 0; k < s.generator_count; ++k)
    r += std::fabs(s.generator_j_m_s2[k]);
  return r;
}
bool add_axis_slack(wm_extended_joint_residual_set &s, uint64_t id,
                    double amount, bool q_axis) {
  if (!(amount > 0))
    return true;
  for (uint32_t k = 0; k < s.generator_count; ++k)
    if (s.generator_ids[k] == id) {
      if ((q_axis && s.generator_j_m_s2[k] != 0) ||
          (!q_axis && s.generator_q_m_s[k] != 0))
        return false;
      if (q_axis)
        s.generator_q_m_s[k] += amount;
      else
        s.generator_j_m_s2[k] += amount;
      return fin(q_axis ? s.generator_q_m_s[k] : s.generator_j_m_s2[k]);
    }
  if (s.generator_count >= WM_MAX_EXTENDED_JOINT_GENERATORS)
    return false;
  uint32_t k = s.generator_count++;
  s.generator_ids[k] = id;
  s.generator_q_m_s[k] = q_axis ? amount : 0;
  s.generator_j_m_s2[k] = q_axis ? 0 : amount;
  return true;
}
bool reduce_for_propagation(wm_extended_joint_residual_set &s, double qs,
                            double js) {
  if (s.generator_count <= WM_MAX_JOINT_SET_GENERATORS)
    return true;
  int first = -1, second = -1;
  double first_score = 0, second_score = 0;
  for (uint32_t k = 0; k < s.generator_count; ++k) {
    if (s.generator_ids[k] == s.remainder_q_generator_id ||
        s.generator_ids[k] == s.remainder_j_generator_id)
      continue;
    double q = s.generator_q_m_s[k] / qs;
    double j = s.generator_j_m_s2[k] / js;
    double score = q * q + j * j;
    if (!fin(score))
      return false;
    auto better = [&](int index, double old_score) {
      return index < 0 || score > old_score ||
             (score == old_score &&
              s.generator_ids[k] < s.generator_ids[index]);
    };
    if (better(first, first_score)) {
      second = first;
      second_score = first_score;
      first = (int)k;
      first_score = score;
    } else if (better(second, second_score)) {
      second = (int)k;
      second_score = score;
    }
  }
  if (first < 0)
    return false;
  uint64_t ids[WM_MAX_JOINT_SET_GENERATORS]{};
  double gq[WM_MAX_JOINT_SET_GENERATORS]{}, gj[WM_MAX_JOINT_SET_GENERATORS]{};
  uint32_t count = 0;
  auto preserve = [&](int index) {
    if (index < 0)
      return;
    ids[count] = s.generator_ids[index];
    gq[count] = s.generator_q_m_s[index];
    gj[count] = s.generator_j_m_s2[index];
    ++count;
  };
  preserve(first);
  preserve(second);
  double rq = 0, rj = 0;
  for (uint32_t k = 0; k < s.generator_count; ++k)
    if ((int)k != first && (int)k != second) {
      rq += std::fabs(s.generator_q_m_s[k]);
      rj += std::fabs(s.generator_j_m_s2[k]);
    }
  if (rq > 0) {
    ids[count] = s.remainder_q_generator_id;
    gq[count++] = rq;
  }
  if (rj > 0) {
    ids[count] = s.remainder_j_generator_id;
    gj[count++] = rj;
  }
  if (count > WM_MAX_JOINT_SET_GENERATORS)
    return false;
  std::memset(s.generator_ids, 0, sizeof(s.generator_ids));
  std::memset(s.generator_q_m_s, 0, sizeof(s.generator_q_m_s));
  std::memset(s.generator_j_m_s2, 0, sizeof(s.generator_j_m_s2));
  for (uint32_t k = 0; k < count; ++k) {
    s.generator_ids[k] = ids[k];
    s.generator_q_m_s[k] = gq[k];
    s.generator_j_m_s2[k] = gj[k];
  }
  s.generator_count = count;
  return true;
}
} // namespace
extern "C" uint32_t
wm_replay_refined_mesh(const wm_refined_mesh_replay_request *r,
                       const wm_refined_mesh_replay_inputs *i,
                       wm_refined_mesh_replay_certificate *out,
                       wm_compliant_contact_input *fused, uint32_t cap,
                       wm_refined_mesh_replay_summary *sum) {
  if (!r || !i || !out || !fused || !sum || !r->refinement_request ||
      !i->refinement_inputs || !i->refinement_certificate)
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
      alias(r->refinement_request, sizeof(*r->refinement_request)) ||
      alias(i->refinement_inputs, sizeof(*i->refinement_inputs)) ||
      alias(i->refinement_certificate, sizeof(*i->refinement_certificate)))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 38 ||
      r->proposal_only != 1 || !r->replay_evidence_hash ||
      i->struct_size != sizeof(*i) || i->abi_version != 38)
    return INVALID;
  const auto &ai = *i->refinement_inputs;
  if (!ai.growth_inputs || !ai.growth_inputs->containment_inputs ||
      !ai.growth_inputs->containment_inputs->reduction_inputs)
    return INVALID;
  const auto &gi = *ai.growth_inputs;
  const auto &ci = *gi.containment_inputs;
  const auto &ri = *ci.reduction_inputs;
  if (!ri.consistency_inputs || !ri.consistency_inputs->partition_inputs)
    return INVALID;
  const auto &oldpi = *ri.consistency_inputs->partition_inputs;
  if (!oldpi.kinematic_inputs || !oldpi.cells || !ri.sets)
    return INVALID;
  const auto &fi =
      *oldpi.kinematic_inputs->frame_inputs->asynchronous_inputs->fusion_inputs;
  if (cap < fi.contact_count)
    return CAPACITY;
  if (alias(oldpi.cells, sizeof(*oldpi.cells) * oldpi.cell_count) ||
      alias(ri.sets, sizeof(*ri.sets) * ri.set_count))
    return ALIAS;
  wm_adaptive_partition_refinement_certificate ar{};
  wm_adaptive_partition_refinement_summary as{};
  wm_compliant_contact_input unused[WM_MAX_COUPLED_CONTACTS]{};
  uint32_t rc = wm_propose_adaptive_partition_refinement(
      r->refinement_request, &ai, &ar, unused, cap, &as);
  if (rc || std::memcmp(&ar, i->refinement_certificate, sizeof(ar)))
    return INVALID;
  wm_refined_mesh_replay_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 38;
  c.replay_evidence_hash = r->replay_evidence_hash;
  c.refinement = ar;
  wm_refined_mesh_replay_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 38;
  s.proposal_only = 1;
  s.replay_evidence_hash = r->replay_evidence_hash;
  s.accepted = ar.accepted;
  c.accepted = ar.accepted;
  if (!ar.proposal.proposed) {
    s.limiting_cell_id = as.limiting_cell_id;
    *out = c;
    *sum = s;
    return 0;
  }
  if (oldpi.cell_count >= WM_MAX_TAYLOR_TIME_CELLS ||
      ri.set_count != oldpi.cell_count)
    return CAPACITY;
  const auto &p = ar.proposal;
  int parent = -1, pset = -1;
  for (uint32_t k = 0; k < oldpi.cell_count; ++k)
    if (oldpi.cells[k].cell_id == p.parent_cell_id)
      parent = (int)k;
  for (uint32_t k = 0; k < ri.set_count; ++k)
    if (ri.sets[k].cell_id == p.parent_cell_id)
      pset = (int)k;
  if (parent < 0 || pset < 0)
    return INVALID;
  const auto &pc = oldpi.cells[parent];
  const auto &px = ri.sets[pset];
  if (px.generator_count + (px.curvature_radius_m_s3 > 0 ? 1U : 0U) >
      WM_MAX_EXTENDED_JOINT_GENERATORS)
    return CAPACITY;
  uint32_t nc = 0, ns = 0;
  for (uint32_t k = 0; k < oldpi.cell_count; ++k) {
    if ((int)k != parent) {
      auto x = oldpi.cells[k];
      if (x.partition_id == pc.partition_id && x.sensor_id == pc.sensor_id &&
          x.contact_id == pc.contact_id && x.cell_order > pc.cell_order)
        ++x.cell_order;
      c.candidate_cells[nc++] = x;
      continue;
    }
    auto l = pc, rr = pc;
    l.cell_id = p.left_cell_id;
    l.age_end_s = p.split_s;
    rr.cell_id = p.right_cell_id;
    rr.age_start_s = p.split_s;
    rr.cell_order = pc.cell_order + 1;
    c.candidate_cells[nc++] = l;
    c.candidate_cells[nc++] = rr;
  }
  for (uint32_t k = 0; k < ri.set_count; ++k) {
    if ((int)k != pset) {
      auto x = ri.sets[k];
      c.candidate_sets[ns++] = x;
      continue;
    }
    auto l = px;
    l.set_id = p.left_cell_id;
    l.cell_id = p.left_cell_id;
    c.candidate_sets[ns++] = l;
    wm_extended_joint_residual_set rr = px;
    rr.set_id = p.right_cell_id;
    rr.cell_id = p.right_cell_id;
    double w = p.split_s - p.age_start_s, w2 = w * w;
    rr.center_q_m_s = px.center_q_m_s + w * px.center_j_m_s2 +
                      .5 * w2 * px.curvature_center_m_s3;
    rr.center_j_m_s2 = px.center_j_m_s2 + w * px.curvature_center_m_s3;
    rr.generator_count = 0;
    for (uint32_t g = 0; g < px.generator_count; ++g) {
      double gq = px.generator_q_m_s[g] + w * px.generator_j_m_s2[g],
             gj = px.generator_j_m_s2[g];
      if (gq == 0 && gj == 0)
        continue;
      uint32_t d = rr.generator_count++;
      rr.generator_ids[d] = px.generator_ids[g];
      rr.generator_q_m_s[d] = gq;
      rr.generator_j_m_s2[d] = gj;
    }
    if (px.curvature_radius_m_s3 > 0) {
      if (rr.generator_count >= WM_MAX_EXTENDED_JOINT_GENERATORS)
        return CAPACITY;
      uint32_t g = rr.generator_count++;
      for (uint32_t z = 0; z < rr.generator_count - 1; ++z)
        if (rr.generator_ids[z] == px.curvature_generator_id)
          return INVALID;
      rr.generator_ids[g] = px.curvature_generator_id;
      rr.generator_q_m_s[g] = .5 * w2 * px.curvature_radius_m_s3;
      rr.generator_j_m_s2[g] = w * px.curvature_radius_m_s3;
    }
    for (uint32_t z = 0; z < ri.set_count; ++z)
      if (ri.sets[z].partition_id == pc.partition_id &&
          ri.sets[z].sensor_id == pc.sensor_id &&
          ri.sets[z].contact_id == pc.contact_id) {
        int zi = -1;
        for (uint32_t y = 0; y < oldpi.cell_count; ++y)
          if (oldpi.cells[y].cell_id == ri.sets[z].cell_id)
            zi = (int)y;
        if (zi >= 0 && oldpi.cells[zi].cell_order == pc.cell_order + 1)
          rr.curvature_generator_id = ri.sets[z].curvature_generator_id;
      }
    double iqlo = pc.residual_lower_m_s + w * pc.derivative_lower_m_s2 +
                  .5 * w2 * pc.curvature_lower_m_s3,
           iqhi = pc.residual_upper_m_s + w * pc.derivative_upper_m_s2 +
                  .5 * w2 * pc.curvature_upper_m_s3,
           ijlo = pc.derivative_lower_m_s2 + w * pc.curvature_lower_m_s3,
           ijhi = pc.derivative_upper_m_s2 + w * pc.curvature_upper_m_s3,
           qrad = radq(rr), jrad = radj(rr),
           needq =
               std::fmax(rr.center_q_m_s - iqlo, iqhi - rr.center_q_m_s) - qrad,
           needj = std::fmax(rr.center_j_m_s2 - ijlo, ijhi - rr.center_j_m_s2) -
                   jrad;
    if (needq < 0)
      needq = 0;
    if (needj < 0)
      needj = 0;
    if (!add_axis_slack(rr, px.remainder_q_generator_id,
                        needq > 0 ? std::nextafter(needq, INFINITY) : 0,
                        true) ||
        !add_axis_slack(rr, px.remainder_j_generator_id,
                        needj > 0 ? std::nextafter(needj, INFINITY) : 0, false))
      return CAPACITY;
    c.candidate_sets[ns++] = rr;
    for (uint32_t z = 0; z < nc; ++z)
      if (c.candidate_cells[z].cell_id == p.right_cell_id) {
        c.candidate_cells[z].residual_lower_m_s = iqlo;
        c.candidate_cells[z].residual_upper_m_s = iqhi;
        c.candidate_cells[z].derivative_lower_m_s2 = ijlo;
        c.candidate_cells[z].derivative_upper_m_s2 = ijhi;
      }
  }
  for (uint32_t order = pc.cell_order + 2;; ++order) {
    int prev = -1, cur = -1;
    for (uint32_t z = 0; z < nc; ++z) {
      const auto &x = c.candidate_cells[z];
      if (x.partition_id == pc.partition_id && x.sensor_id == pc.sensor_id &&
          x.contact_id == pc.contact_id) {
        if (x.cell_order == order - 1)
          prev = (int)z;
        if (x.cell_order == order)
          cur = (int)z;
      }
    }
    if (cur < 0)
      break;
    if (prev < 0)
      return INVALID;
    const auto &a = c.candidate_cells[prev];
    auto &b = c.candidate_cells[cur];
    double dw = a.age_end_s - a.age_start_s, dw2 = dw * dw;
    b.residual_lower_m_s = a.residual_lower_m_s + dw * a.derivative_lower_m_s2 +
                           .5 * dw2 * a.curvature_lower_m_s3;
    b.residual_upper_m_s = a.residual_upper_m_s + dw * a.derivative_upper_m_s2 +
                           .5 * dw2 * a.curvature_upper_m_s3;
    b.derivative_lower_m_s2 =
        a.derivative_lower_m_s2 + dw * a.curvature_lower_m_s3;
    b.derivative_upper_m_s2 =
        a.derivative_upper_m_s2 + dw * a.curvature_upper_m_s3;
  }
  for (uint32_t order = pc.cell_order + 2;; ++order) {
    int pci = -1, cci = -1, psi = -1, csi = -1;
    for (uint32_t z = 0; z < nc; ++z) {
      const auto &x = c.candidate_cells[z];
      if (x.partition_id == pc.partition_id && x.sensor_id == pc.sensor_id &&
          x.contact_id == pc.contact_id) {
        if (x.cell_order == order - 1)
          pci = (int)z;
        if (x.cell_order == order)
          cci = (int)z;
      }
    }
    if (cci < 0)
      break;
    for (uint32_t z = 0; z < ns; ++z) {
      if (c.candidate_sets[z].cell_id == c.candidate_cells[pci].cell_id)
        psi = (int)z;
      if (c.candidate_sets[z].cell_id == c.candidate_cells[cci].cell_id)
        csi = (int)z;
    }
    if (pci < 0 || psi < 0 || csi < 0)
      return INVALID;
    auto prev = c.candidate_sets[psi];
    const auto &reduction_request =
        *r->refinement_request->growth_request->containment_request
             ->reduction_request;
    if (!reduce_for_propagation(prev, reduction_request.q_scale_m_s,
                                reduction_request.j_scale_m_s2))
      return CAPACITY;
    auto next = c.candidate_sets[csi];
    uint64_t destination_curvature_id = next.curvature_generator_id;
    const auto &a = c.candidate_cells[pci];
    const auto &b = c.candidate_cells[cci];
    double dw = a.age_end_s - a.age_start_s, dw2 = dw * dw;
    next.center_q_m_s = prev.center_q_m_s + dw * prev.center_j_m_s2 +
                        .5 * dw2 * prev.curvature_center_m_s3;
    next.center_j_m_s2 = prev.center_j_m_s2 + dw * prev.curvature_center_m_s3;
    next.generator_count = 0;
    for (uint32_t g = 0; g < prev.generator_count; ++g) {
      double gq = prev.generator_q_m_s[g] + dw * prev.generator_j_m_s2[g],
             gj = prev.generator_j_m_s2[g];
      if (gq == 0 && gj == 0)
        continue;
      if (next.generator_count >= WM_MAX_EXTENDED_JOINT_GENERATORS)
        return CAPACITY;
      uint32_t d = next.generator_count++;
      next.generator_ids[d] = prev.generator_ids[g];
      next.generator_q_m_s[d] = gq;
      next.generator_j_m_s2[d] = gj;
    }
    if (prev.curvature_radius_m_s3 > 0) {
      if (next.generator_count >= WM_MAX_EXTENDED_JOINT_GENERATORS)
        return CAPACITY;
      uint32_t d = next.generator_count++;
      for (uint32_t z = 0; z < d; ++z)
        if (next.generator_ids[z] == prev.curvature_generator_id)
          return INVALID;
      next.generator_ids[d] = prev.curvature_generator_id;
      next.generator_q_m_s[d] = .5 * dw2 * prev.curvature_radius_m_s3;
      next.generator_j_m_s2[d] = dw * prev.curvature_radius_m_s3;
    }
    next.curvature_generator_id = destination_curvature_id;
    double qr = radq(next), jr = radj(next),
           dq = std::fmax(next.center_q_m_s - b.residual_lower_m_s,
                          b.residual_upper_m_s - next.center_q_m_s) -
                qr,
           dj = std::fmax(next.center_j_m_s2 - b.derivative_lower_m_s2,
                          b.derivative_upper_m_s2 - next.center_j_m_s2) -
                jr;
    if (dq < 0)
      dq = 0;
    if (dj < 0)
      dj = 0;
    if (!add_axis_slack(next, next.remainder_q_generator_id,
                        dq > 0 ? std::nextafter(dq, INFINITY) : 0, true) ||
        !add_axis_slack(next, next.remainder_j_generator_id,
                        dj > 0 ? std::nextafter(dj, INFINITY) : 0, false))
      return CAPACITY;
    c.candidate_sets[csi] = next;
  }
  c.candidate_cell_count = nc;
  c.candidate_set_count = ns;
  c.parent_cell_id = p.parent_cell_id;
  c.left_cell_id = p.left_cell_id;
  c.right_cell_id = p.right_cell_id;
  for (uint32_t a = 0; a < ns; ++a) {
    const auto &x = c.candidate_sets[a];
    int cell = -1;
    for (uint32_t z = 0; z < nc; ++z)
      if (c.candidate_cells[z].cell_id == x.cell_id)
        cell = (int)z;
    if (cell < 0)
      return INVALID;
    for (uint32_t g = 0; g < x.generator_count; ++g)
      for (uint32_t z = 0; z < g; ++z)
        if (x.generator_ids[g] == x.generator_ids[z])
          return INVALID;
    const auto &b = c.candidate_cells[cell];
    if (x.partition_id != b.partition_id || x.sensor_id != b.sensor_id ||
        x.contact_id != b.contact_id ||
        x.provenance_hash !=
            r->refinement_request->growth_request->containment_request
                ->reduction_request->reduction_evidence_hash ||
        x.contact_frame != b.contact_frame || x.time_unit != 3 ||
        x.velocity_unit != 10 || x.acceleration_unit != 11 || x.jerk_unit != 13)
      return INVALID;
    if (x.curvature_center_m_s3 - x.curvature_radius_m_s3 >
            b.curvature_lower_m_s3 ||
        x.curvature_center_m_s3 + x.curvature_radius_m_s3 <
            b.curvature_upper_m_s3)
      return INVALID;
    double qr = radq(x), jr = radj(x);
    if (x.center_q_m_s - qr > b.residual_lower_m_s ||
        x.center_q_m_s + qr < b.residual_upper_m_s ||
        x.center_j_m_s2 - jr > b.derivative_lower_m_s2 ||
        x.center_j_m_s2 + jr < b.derivative_upper_m_s2)
      return INVALID;
  }
  wm_taylor_time_partition_inputs npi = oldpi;
  npi.cells = c.candidate_cells;
  npi.cell_count = nc;
  wm_taylor_time_partition_certificate npc{};
  wm_taylor_time_partition_summary nps{};
  rc = wm_integrate_taylor_time_partition(
      r->refinement_request->growth_request->containment_request
          ->reduction_request->consistency_request->partition_request,
      &npi, &npc, unused, cap, &nps);
  if (rc)
    return rc;
  wm_partition_consistency_inputs nci = *ri.consistency_inputs;
  nci.partition_inputs = &npi;
  nci.partition_certificate = &npc;
  wm_partition_consistency_certificate ncc{};
  wm_partition_consistency_summary ncs{};
  rc = wm_validate_partition_consistency(
      r->refinement_request->growth_request->containment_request
          ->reduction_request->consistency_request,
      &nci, &ncc, unused, cap, &ncs);
  if (rc)
    return rc;
  wm_generator_order_reduction_inputs nri = ri;
  nri.consistency_inputs = &nci;
  nri.consistency_certificate = &ncc;
  nri.sets = c.candidate_sets;
  nri.set_count = ns;
  wm_generator_order_reduction_certificate nrc{};
  wm_generator_order_reduction_summary nrs{};
  rc = wm_reduce_joint_residual_generators(
      r->refinement_request->growth_request->containment_request
          ->reduction_request,
      &nri, &nrc, unused, cap, &nrs);
  if (rc)
    return rc;
  wm_reduced_transition_containment_inputs nti = ci;
  nti.reduction_inputs = &nri;
  nti.reduction_certificate = &nrc;
  wm_reduced_transition_containment_certificate ntc{};
  wm_reduced_transition_containment_summary nts{};
  rc = wm_validate_reduced_transition_containment(
      r->refinement_request->growth_request->containment_request, &nti, &ntc,
      unused, cap, &nts);
  if (rc)
    return rc;
  wm_multistep_uncertainty_growth_inputs ngi = gi;
  ngi.containment_inputs = &nti;
  ngi.containment_certificate = &ntc;
  wm_multistep_uncertainty_growth_certificate ngc{};
  wm_multistep_uncertainty_growth_summary ngs{};
  rc = wm_measure_multistep_uncertainty_growth(
      r->refinement_request->growth_request, &ngi, &ngc, unused, cap, &ngs);
  if (rc)
    return rc;
  c.growth = ngc;
  c.constructed = 1;
  c.useful = ngs.usable_count == ngs.prefix_count &&
             nts.certified_count == nts.transition_count;
  s.constructed = 1;
  s.useful = c.useful;
  s.limiting_cell_id = c.useful ? 0 : ngs.limiting_set_id;
  *out = c;
  if (c.accepted && c.useful)
    std::memcpy(fused, unused, fi.contact_count * sizeof(*fused));
  *sum = s;
  return 0;
}
