#include "worldmodel_full_lineage_reconstruction.h"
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
double rq(const wm_extended_joint_residual_set &s) {
  double r = 0;
  for (uint32_t k = 0; k < s.generator_count; ++k)
    r += std::fabs(s.generator_q_m_s[k]);
  return r;
}
double rj(const wm_extended_joint_residual_set &s) {
  double r = 0;
  for (uint32_t k = 0; k < s.generator_count; ++k)
    r += std::fabs(s.generator_j_m_s2[k]);
  return r;
}
uint64_t hid(uint64_t evidence, uint64_t cell, unsigned char axis) {
  uint64_t h = UINT64_C(1469598103934665603);
  const unsigned char tag[] = "WMREMAINDER42";
  auto add = [&](unsigned char x) {
    h ^= x;
    h *= UINT64_C(1099511628211);
  };
  for (unsigned char x : tag)
    add(x);
  for (int k = 0; k < 8; ++k)
    add((unsigned char)(evidence >> (8 * k)));
  for (int k = 0; k < 8; ++k)
    add((unsigned char)(cell >> (8 * k)));
  add(axis);
  return h;
}
bool collision(const wm_extended_joint_residual_set *sets, uint32_t n,
               uint64_t id) {
  if (!id)
    return true;
  for (uint32_t a = 0; a < n; ++a) {
    if (sets[a].curvature_generator_id == id ||
        sets[a].remainder_q_generator_id == id ||
        sets[a].remainder_j_generator_id == id)
      return true;
    for (uint32_t k = 0; k < sets[a].generator_count; ++k)
      if (sets[a].generator_ids[k] == id)
        return true;
  }
  return false;
}
int cell(const wm_taylor_time_cell *c, uint32_t n, uint64_t id) {
  for (uint32_t k = 0; k < n; ++k)
    if (c[k].cell_id == id)
      return (int)k;
  return -1;
}
int set(const wm_extended_joint_residual_set *s, uint32_t n, uint64_t id) {
  for (uint32_t k = 0; k < n; ++k)
    if (s[k].cell_id == id)
      return (int)k;
  return -1;
}
bool add_slack(wm_extended_joint_residual_set &s, uint64_t id, double amount,
               bool qaxis, wm_compatible_axis_merge *merges, uint32_t &nm,
               uint64_t oldrole) {
  if (!(amount > 0))
    return true;
  for (uint32_t k = 0; k < s.generator_count; ++k)
    if (s.generator_ids[k] == id) {
      if ((qaxis && s.generator_j_m_s2[k] != 0) ||
          (!qaxis && s.generator_q_m_s[k] != 0))
        return false;
      if (qaxis)
        s.generator_q_m_s[k] += amount;
      else
        s.generator_j_m_s2[k] += amount;
      return fin(qaxis ? s.generator_q_m_s[k] : s.generator_j_m_s2[k]);
    }
  if (s.generator_count < WM_MAX_EXTENDED_JOINT_GENERATORS) {
    uint32_t k = s.generator_count++;
    s.generator_ids[k] = id;
    s.generator_q_m_s[k] = qaxis ? amount : 0;
    s.generator_j_m_s2[k] = qaxis ? 0 : amount;
    return true;
  }
  int best = -1;
  double mag = 0;
  for (uint32_t k = 0; k < s.generator_count; ++k) {
    bool compatible =
        qaxis ? (s.generator_j_m_s2[k] == 0 && s.generator_q_m_s[k] >= 0)
              : (s.generator_q_m_s[k] == 0 && s.generator_j_m_s2[k] >= 0);
    if (!compatible)
      continue;
    double m = qaxis ? s.generator_q_m_s[k] : s.generator_j_m_s2[k];
    if (best < 0 || m < mag ||
        (m == mag && s.generator_ids[k] < s.generator_ids[best])) {
      best = (int)k;
      mag = m;
    }
  }
  if (best < 0 || nm >= WM_MAX_TAYLOR_TIME_CELLS * 2)
    return false;
  auto &z = merges[nm++];
  z.struct_size = sizeof(z);
  z.abi_version = 42;
  z.axis = qaxis ? 1 : 2;
  z.merged = 1;
  z.cell_id = s.cell_id;
  z.generator_id = s.generator_ids[best];
  z.previous_role_id = oldrole;
  z.original_radius = mag;
  z.added_radius = amount;
  if (qaxis)
    s.generator_q_m_s[best] += amount;
  else
    s.generator_j_m_s2[best] += amount;
  z.output_radius = qaxis ? s.generator_q_m_s[best] : s.generator_j_m_s2[best];
  if (qaxis)
    s.remainder_q_generator_id = s.generator_ids[best];
  else
    s.remainder_j_generator_id = s.generator_ids[best];
  return fin(z.output_radius);
}
} // namespace
extern "C" uint32_t wm_reconstruct_full_lineage_mesh(
    const wm_full_lineage_reconstruction_request *r,
    const wm_full_lineage_reconstruction_inputs *i,
    wm_full_lineage_reconstruction_certificate *out,
    wm_compliant_contact_input *fused, uint32_t cap,
    wm_full_lineage_reconstruction_summary *sum) {
  if (!r || !i || !out || !fused || !sum || !r->replay_request ||
      !i->replay_inputs || !i->replay_certificate)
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
      alias(r->replay_request, sizeof(*r->replay_request)) ||
      alias(i->replay_inputs, sizeof(*i->replay_inputs)) ||
      alias(i->replay_certificate, sizeof(*i->replay_certificate)))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 42 ||
      r->proposal_only != 1 || !r->reconstruction_evidence_hash ||
      i->struct_size != sizeof(*i) || i->abi_version != 42)
    return INVALID;
  wm_refined_mesh_replay_certificate base{};
  wm_refined_mesh_replay_summary bs{};
  wm_compliant_contact_input temp[WM_MAX_COUPLED_CONTACTS]{};
  uint32_t rc = wm_replay_refined_mesh(r->replay_request, i->replay_inputs,
                                       &base, temp, cap, &bs);
  if (rc || std::memcmp(&base, i->replay_certificate, sizeof(base)))
    return INVALID;
  wm_full_lineage_reconstruction_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 42;
  c.accepted = base.accepted;
  c.reconstruction_evidence_hash = r->reconstruction_evidence_hash;
  c.baseline = base;
  if (!base.constructed) {
    *out = c;
    wm_full_lineage_reconstruction_summary s{};
    s.struct_size = sizeof(s);
    s.abi_version = 42;
    s.accepted = c.accepted;
    s.proposal_only = 1;
    s.reconstruction_evidence_hash = r->reconstruction_evidence_hash;
    *sum = s;
    return 0;
  }
  c.cell_count = base.candidate_cell_count;
  c.set_count = base.candidate_set_count;
  std::memcpy(c.cells, base.candidate_cells, sizeof(c.cells));
  std::memcpy(c.sets, base.candidate_sets, sizeof(c.sets));
  for (uint32_t a = 0; a < c.set_count; ++a) {
    int ci = cell(c.cells, c.cell_count, c.sets[a].cell_id);
    if (ci < 0)
      return INVALID;
    if (c.cells[ci].cell_order != 0)
      continue;
    auto &s = c.sets[a];
    uint32_t n = 0;
    for (uint32_t k = 0; k < s.generator_count; ++k)
      if (s.generator_q_m_s[k] != 0 || s.generator_j_m_s2[k] != 0) {
        s.generator_ids[n] = s.generator_ids[k];
        s.generator_q_m_s[n] = s.generator_q_m_s[k];
        s.generator_j_m_s2[n] = s.generator_j_m_s2[k];
        ++n;
      }
    if (!n) {
      s.generator_ids[0] =
          s.generator_ids[0]
              ? s.generator_ids[0]
              : hid(r->reconstruction_evidence_hash, s.cell_id, 0);
      s.generator_q_m_s[0] = 0;
      s.generator_j_m_s2[0] = 0;
      n = 1;
    }
    for (uint32_t k = n; k < WM_MAX_EXTENDED_JOINT_GENERATORS; ++k) {
      s.generator_ids[k] = 0;
      s.generator_q_m_s[k] = 0;
      s.generator_j_m_s2[k] = 0;
    }
    s.generator_count = n;
    for (uint32_t order = 1;; ++order) {
      int pci = -1, cci = -1;
      for (uint32_t z = 0; z < c.cell_count; ++z)
        if (c.cells[z].partition_id == s.partition_id &&
            c.cells[z].sensor_id == s.sensor_id &&
            c.cells[z].contact_id == s.contact_id) {
          if (c.cells[z].cell_order == order - 1)
            pci = (int)z;
          if (c.cells[z].cell_order == order)
            cci = (int)z;
        }
      if (cci < 0)
        break;
      if (pci < 0)
        return INVALID;
      int psi = set(c.sets, c.set_count, c.cells[pci].cell_id),
          csi = set(c.sets, c.set_count, c.cells[cci].cell_id);
      if (psi < 0 || csi < 0)
        return INVALID;
      const auto &prev = c.sets[psi];
      auto next = c.sets[csi];
      double w = c.cells[pci].age_end_s - c.cells[pci].age_start_s, w2 = w * w;
      next.center_q_m_s = prev.center_q_m_s + w * prev.center_j_m_s2 +
                          .5 * w2 * prev.curvature_center_m_s3;
      next.center_j_m_s2 = prev.center_j_m_s2 + w * prev.curvature_center_m_s3;
      next.generator_count = 0;
      for (uint32_t k = 0; k < prev.generator_count; ++k) {
        double q = prev.generator_q_m_s[k] + w * prev.generator_j_m_s2[k],
               j = prev.generator_j_m_s2[k];
        if (q == 0 && j == 0)
          continue;
        if (next.generator_count >= WM_MAX_EXTENDED_JOINT_GENERATORS)
          return CAPACITY;
        uint32_t d = next.generator_count++;
        next.generator_ids[d] = prev.generator_ids[k];
        next.generator_q_m_s[d] = q;
        next.generator_j_m_s2[d] = j;
      }
      if (prev.curvature_radius_m_s3 > 0) {
        if (next.generator_count >= WM_MAX_EXTENDED_JOINT_GENERATORS)
          return CAPACITY;
        uint32_t d = next.generator_count++;
        next.generator_ids[d] = prev.curvature_generator_id;
        next.generator_q_m_s[d] = .5 * w2 * prev.curvature_radius_m_s3;
        next.generator_j_m_s2[d] = w * prev.curvature_radius_m_s3;
      }
      uint64_t qid = hid(r->reconstruction_evidence_hash, next.cell_id, 1),
               jid = hid(r->reconstruction_evidence_hash, next.cell_id, 2);
      if (qid == jid || collision(c.sets, c.set_count, qid) ||
          collision(c.sets, c.set_count, jid))
        return INVALID;
      uint64_t oldq = next.remainder_q_generator_id,
               oldj = next.remainder_j_generator_id;
      next.remainder_q_generator_id = qid;
      next.remainder_j_generator_id = jid;
      double dq = std::fmax(next.center_q_m_s - c.cells[cci].residual_lower_m_s,
                            c.cells[cci].residual_upper_m_s -
                                next.center_q_m_s) -
                  rq(next),
             dj = std::fmax(
                      next.center_j_m_s2 - c.cells[cci].derivative_lower_m_s2,
                      c.cells[cci].derivative_upper_m_s2 - next.center_j_m_s2) -
                  rj(next);
      if (dq < 0)
        dq = 0;
      if (dj < 0)
        dj = 0;
      if (!add_slack(next, qid, dq > 0 ? std::nextafter(dq, INFINITY) : 0, true,
                     c.merges, c.merge_count, oldq) ||
          !add_slack(next, jid, dj > 0 ? std::nextafter(dj, INFINITY) : 0,
                     false, c.merges, c.merge_count, oldj))
        return CAPACITY;
      c.sets[csi] = next;
    }
  }
  const auto &ai = *i->replay_inputs->refinement_inputs;
  const auto &gi = *ai.growth_inputs;
  const auto &ti = *gi.containment_inputs;
  const auto &ri = *ti.reduction_inputs;
  const auto &ci = *ri.consistency_inputs;
  wm_taylor_time_partition_inputs pi = *ci.partition_inputs;
  pi.cells = c.cells;
  pi.cell_count = c.cell_count;
  wm_partition_consistency_inputs nci = ci;
  nci.partition_inputs = &pi;
  nci.partition_certificate =
      &base.growth.containment.reduction.consistency.partition;
  wm_generator_order_reduction_inputs nri = ri;
  nri.consistency_inputs = &nci;
  nri.consistency_certificate = &base.growth.containment.reduction.consistency;
  nri.sets = c.sets;
  nri.set_count = c.set_count;
  wm_generator_order_reduction_certificate nr{};
  wm_generator_order_reduction_summary nrs{};
  rc = wm_reduce_joint_residual_generators(
      r->replay_request->refinement_request->growth_request->containment_request
          ->reduction_request,
      &nri, &nr, temp, cap, &nrs);
  if (rc)
    return rc;
  wm_reduced_transition_containment_inputs nti = ti;
  nti.reduction_inputs = &nri;
  nti.reduction_certificate = &nr;
  wm_reduced_transition_containment_certificate nt{};
  wm_reduced_transition_containment_summary nts{};
  rc = wm_validate_reduced_transition_containment(
      r->replay_request->refinement_request->growth_request
          ->containment_request,
      &nti, &nt, temp, cap, &nts);
  if (rc)
    return rc;
  wm_multistep_uncertainty_growth_inputs ngi = gi;
  ngi.containment_inputs = &nti;
  ngi.containment_certificate = &nt;
  wm_multistep_uncertainty_growth_summary ngs{};
  rc = wm_measure_multistep_uncertainty_growth(
      r->replay_request->refinement_request->growth_request, &ngi, &c.growth,
      temp, cap, &ngs);
  if (rc)
    return rc;
  c.reconstructed = 1;
  c.useful = nts.certified_count == nts.transition_count &&
             ngs.usable_count == ngs.prefix_count;
  c.limiting_set_id = c.useful ? 0 : ngs.limiting_set_id;
  wm_full_lineage_reconstruction_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 42;
  s.accepted = c.accepted;
  s.reconstructed = 1;
  s.cell_count = c.cell_count;
  s.set_count = c.set_count;
  s.merge_count = c.merge_count;
  s.useful = c.useful;
  s.proposal_only = 1;
  s.reconstruction_evidence_hash = r->reconstruction_evidence_hash;
  s.limiting_set_id = c.limiting_set_id;
  s.maximum_observed_inflation = ngs.maximum_observed_inflation;
  for (uint32_t k = 0; k < base.growth.prefix_count; ++k)
    if (base.growth.prefixes[k].normalized_inflation >
        s.baseline_maximum_observed_inflation)
      s.baseline_maximum_observed_inflation =
          base.growth.prefixes[k].normalized_inflation;
  *out = c;
  *sum = s;
  return 0;
}
