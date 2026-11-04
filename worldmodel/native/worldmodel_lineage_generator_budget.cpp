#include "worldmodel_lineage_generator_budget.h"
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
int cell(const wm_taylor_time_partition_inputs &p, uint64_t id) {
  for (uint32_t k = 0; k < p.cell_count; ++k)
    if (p.cells[k].cell_id == id)
      return (int)k;
  return -1;
}
int source(const wm_generator_order_reduction_inputs &r, uint64_t id) {
  for (uint32_t k = 0; k < r.set_count; ++k)
    if (r.sets[k].set_id == id)
      return (int)k;
  return -1;
}
int source_cell(const wm_generator_order_reduction_inputs &r, uint64_t id) {
  for (uint32_t k = 0; k < r.set_count; ++k)
    if (r.sets[k].cell_id == id)
      return (int)k;
  return -1;
}
int generator(const wm_joint_residual_cell_set &s, uint64_t id) {
  for (uint32_t k = 0; k < s.generator_count; ++k)
    if (s.generator_ids[k] == id)
      return (int)k;
  return -1;
}
int predecessor(const wm_taylor_time_partition_inputs &p,
                const wm_taylor_time_cell &c) {
  int z = -1;
  for (uint32_t k = 0; k < p.cell_count; ++k)
    if (p.cells[k].partition_id == c.partition_id &&
        p.cells[k].sensor_id == c.sensor_id &&
        p.cells[k].contact_id == c.contact_id &&
        p.cells[k].cell_order + 1 == c.cell_order) {
      if (z >= 0)
        return -2;
      z = (int)k;
    }
  return z;
}
bool exact(const wm_extended_joint_residual_set &prev,
           const wm_taylor_time_cell &pc,
           const wm_extended_joint_residual_set &now, uint32_t k) {
  double w = pc.age_end_s - pc.age_start_s;
  for (uint32_t z = 0; z < prev.generator_count; ++z)
    if (prev.generator_ids[z] == now.generator_ids[k])
      return prev.generator_q_m_s[z] + w * prev.generator_j_m_s2[z] ==
                 now.generator_q_m_s[k] &&
             prev.generator_j_m_s2[z] == now.generator_j_m_s2[k];
  return false;
}
} // namespace
extern "C" uint32_t
wm_select_lineage_generator_budget(const wm_lineage_generator_budget_request *r,
                                   const wm_lineage_generator_budget_inputs *i,
                                   wm_lineage_generator_budget_certificate *out,
                                   wm_compliant_contact_input *fused,
                                   uint32_t cap,
                                   wm_lineage_generator_budget_summary *sum) {
  if (!r || !i || !out || !fused || !sum || !r->baseline_request ||
      !i->baseline_inputs || !i->baseline_certificate)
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
      alias(r->baseline_request, sizeof(*r->baseline_request)) ||
      alias(i->baseline_inputs, sizeof(*i->baseline_inputs)) ||
      alias(i->baseline_certificate, sizeof(*i->baseline_certificate)))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 41 ||
      r->proposal_only != 1 || !r->lineage_evidence_hash ||
      !fin(r->subtraction_tolerance) || r->subtraction_tolerance < 0 ||
      i->struct_size != sizeof(*i) || i->abi_version != 41)
    return INVALID;
  const auto &ri = *i->baseline_inputs;
  if (!ri.consistency_inputs || !ri.consistency_inputs->partition_inputs ||
      !ri.sets)
    return INVALID;
  const auto &pi = *ri.consistency_inputs->partition_inputs;
  if (!pi.kinematic_inputs || !pi.cells)
    return INVALID;
  const auto &fi =
      *pi.kinematic_inputs->frame_inputs->asynchronous_inputs->fusion_inputs;
  if (cap < fi.contact_count)
    return CAPACITY;
  if (alias(pi.cells, sizeof(*pi.cells) * pi.cell_count) ||
      alias(ri.sets, sizeof(*ri.sets) * ri.set_count))
    return ALIAS;
  wm_generator_order_reduction_certificate baseline{};
  wm_generator_order_reduction_summary bs{};
  wm_compliant_contact_input temp[WM_MAX_COUPLED_CONTACTS]{};
  uint32_t rc = wm_reduce_joint_residual_generators(r->baseline_request, &ri,
                                                    &baseline, temp, cap, &bs);
  if (rc || std::memcmp(&baseline, i->baseline_certificate, sizeof(baseline)))
    return INVALID;
  wm_lineage_generator_budget_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 41;
  c.accepted = baseline.accepted;
  c.set_count = baseline.set_count;
  c.lineage_evidence_hash = r->lineage_evidence_hash;
  c.baseline = baseline;
  for (uint32_t a = 0; a < ri.set_count; ++a) {
    const auto &x = ri.sets[a];
    int ci = cell(pi, x.cell_id);
    if (ci < 0)
      return INVALID;
    const auto &pc = pi.cells[ci];
    int pred = pc.cell_order ? predecessor(pi, pc) : -1;
    if (pred == -2 || (pc.cell_order && pred < 0))
      return INVALID;
    int psi = pred >= 0 ? source_cell(ri, pi.cells[pred].cell_id) : -1;
    if (pred >= 0 && psi < 0)
      return INVALID;
    auto &z = c.sets[a];
    z.struct_size = sizeof(z);
    z.abi_version = 41;
    z.input_generator_count = x.generator_count;
    z.source_set_id = x.set_id;
    auto &o = z.output;
    const auto &bo = baseline.sets[a].output;
    o = bo;
    if (x.generator_count <= WM_MAX_JOINT_SET_GENERATORS ||
        pc.cell_order == 0) {
      z.reduced = baseline.sets[a].reduced;
      z.output_generator_count = baseline.sets[a].output_generator_count;
      z.preserved_count = baseline.sets[a].preserved_count;
      z.discarded_q_radius_m_s = baseline.sets[a].discarded_q_radius_m_s;
      z.discarded_j_radius_m_s2 = baseline.sets[a].discarded_j_radius_m_s2;
      continue;
    }
    double score[WM_MAX_EXTENDED_JOINT_GENERATORS]{};
    bool matched[WM_MAX_EXTENDED_JOINT_GENERATORS]{};
    for (uint32_t k = 0; k < x.generator_count; ++k) {
      bool qa = x.generator_ids[k] == x.remainder_q_generator_id,
           ja = x.generator_ids[k] == x.remainder_j_generator_id;
      if (qa && (x.generator_q_m_s[k] < 0 || x.generator_j_m_s2[k] != 0))
        return INVALID;
      if (ja && (x.generator_j_m_s2[k] < 0 || x.generator_q_m_s[k] != 0))
        return INVALID;
      double q = x.generator_q_m_s[k] / r->baseline_request->q_scale_m_s,
             j = x.generator_j_m_s2[k] / r->baseline_request->j_scale_m_s2;
      score[k] = q * q + j * j;
      if (!fin(score[k]))
        return INVALID;
      if (!qa && !ja) {
        matched[k] = exact(ri.sets[psi], pi.cells[pred], x, k);
        if (matched[k])
          ++z.lineage_matched_count;
      }
    }
    int first = -1, second = -1;
    auto better = [&](uint32_t u, int v) {
      return v < 0 || matched[u] != matched[v]
                 ? matched[u]
                 : (score[u] > score[v] ||
                    (score[u] == score[v] &&
                     x.generator_ids[u] < x.generator_ids[v]));
    };
    for (uint32_t k = 0; k < x.generator_count; ++k) {
      if (x.generator_ids[k] == x.remainder_q_generator_id ||
          x.generator_ids[k] == x.remainder_j_generator_id)
        continue;
      if (better(k, first)) {
        second = first;
        first = (int)k;
      } else if (better(k, second))
        second = (int)k;
    }
    if (first < 0)
      return INVALID;
    std::memset(o.generator_ids, 0, sizeof(o.generator_ids));
    std::memset(o.generator_q_m_s, 0, sizeof(o.generator_q_m_s));
    std::memset(o.generator_j_m_s2, 0, sizeof(o.generator_j_m_s2));
    int keep[2] = {first, second};
    double dq = 0, dj = 0;
    for (uint32_t k = 0; k < x.generator_count; ++k)
      if ((int)k != first && (second < 0 || (int)k != second)) {
        dq += std::fabs(x.generator_q_m_s[k]);
        dj += std::fabs(x.generator_j_m_s2[k]);
      }
    uint32_t selected_count = second >= 0 ? 2U : 1U;
    for (uint32_t k = 0; k < selected_count; ++k) {
      int q = keep[k];
      o.generator_ids[k] = x.generator_ids[q];
      o.generator_q_m_s[k] = x.generator_q_m_s[q];
      o.generator_j_m_s2[k] = x.generator_j_m_s2[q];
      if (matched[q])
        ++z.selected_lineage_count;
    }
    o.generator_ids[selected_count] = x.remainder_q_generator_id;
    o.generator_q_m_s[selected_count] = dq;
    o.generator_ids[selected_count + 1] = x.remainder_j_generator_id;
    o.generator_j_m_s2[selected_count + 1] = dj;
    o.generator_count = selected_count + 2;
    z.reduced = 1;
    z.output_generator_count = o.generator_count;
    z.preserved_count = selected_count;
    z.discarded_q_radius_m_s = dq;
    z.discarded_j_radius_m_s2 = dj;
  }
  // Candidate transition replay and loss recurrence are completed after
  // selection.
  uint32_t good = 0;
  for (uint32_t a = 0; a < baseline.consistency.transition_count; ++a) {
    const auto &t = baseline.consistency.transitions[a];
    int fi0 = -1, ti0 = -1;
    for (uint32_t k = 0; k < c.set_count; ++k) {
      if (c.sets[k].output.cell_id == t.from_cell_id)
        fi0 = (int)k;
      if (c.sets[k].output.cell_id == t.to_cell_id)
        ti0 = (int)k;
    }
    if (fi0 < 0 || ti0 < 0)
      return INVALID;
    const auto &x = c.sets[fi0].output;
    const auto &n = c.sets[ti0].output;
    int ci = cell(pi, x.cell_id);
    double w = pi.cells[ci].age_end_s - pi.cells[ci].age_start_s, rq = 0,
           rj = 0;
    uint32_t matched = 0, unmatched = 0;
    for (uint32_t k = 0; k < x.generator_count; ++k) {
      double gq = x.generator_q_m_s[k] + w * x.generator_j_m_s2[k],
             gj = x.generator_j_m_s2[k];
      int m = generator(n, x.generator_ids[k]);
      if (m >= 0 && n.generator_q_m_s[m] == gq && n.generator_j_m_s2[m] == gj)
        ++matched;
      else {
        rq += std::fabs(gq);
        rj += std::fabs(gj);
        ++unmatched;
      }
    }
    if (x.curvature_radius_m_s3 > 0) {
      double gq = .5 * w * w * x.curvature_radius_m_s3,
             gj = w * x.curvature_radius_m_s3;
      int m = generator(n, x.curvature_generator_id);
      if (m >= 0 && n.generator_q_m_s[m] == gq && n.generator_j_m_s2[m] == gj)
        ++matched;
      else {
        rq += std::fabs(gq);
        rj += std::fabs(gj);
        ++unmatched;
      }
    }
    int si = source(ri, n.set_id);
    double bq = 0, bj = 0;
    int qm = generator(n, ri.sets[si].remainder_q_generator_id),
        jm = generator(n, ri.sets[si].remainder_j_generator_id);
    if (qm >= 0)
      bq = n.generator_q_m_s[qm];
    if (jm >= 0)
      bj = n.generator_j_m_s2[jm];
    auto &z = c.transitions[c.transition_count++];
    z.struct_size = sizeof(z);
    z.abi_version = 41;
    z.from_set_id = x.set_id;
    z.to_set_id = n.set_id;
    z.residual_q_radius_m_s = rq;
    z.residual_j_radius_m_s2 = rj;
    z.successor_q_budget_m_s = bq;
    z.successor_j_budget_m_s2 = bj;
    z.matched_generator_count = matched;
    z.unmatched_generator_count = unmatched;
    z.certified = bq >= rq && bj >= rj;
    if (z.certified)
      ++good;
  }
  c.certified_count = good;
  // Frozen ABI40-style novel-loss recurrence; candidate outputs determine loss.
  const double qs = r->baseline_request->q_scale_m_s,
               js = r->baseline_request->j_scale_m_s2;
  uint32_t usable = 0;
  for (uint32_t a = 0; a < c.set_count; ++a) {
    int ci = cell(pi, c.sets[a].output.cell_id);
    const auto &pc = pi.cells[ci];
    double lq = 0, lj = 0;
    for (uint32_t order = 0; order <= pc.cell_order; ++order) {
      int si = -1;
      for (uint32_t k = 0; k < c.set_count; ++k) {
        int z = cell(pi, c.sets[k].output.cell_id);
        if (pi.cells[z].partition_id == pc.partition_id &&
            pi.cells[z].sensor_id == pc.sensor_id &&
            pi.cells[z].contact_id == pc.contact_id &&
            pi.cells[z].cell_order == order)
          si = (int)k;
      }
      if (si < 0)
        return INVALID;
      if (order) {
        int prev = -1;
        for (uint32_t k = 0; k < pi.cell_count; ++k)
          if (pi.cells[k].partition_id == pc.partition_id &&
              pi.cells[k].sensor_id == pc.sensor_id &&
              pi.cells[k].contact_id == pc.contact_id &&
              pi.cells[k].cell_order == order - 1)
            prev = (int)k;
        lq += (pi.cells[prev].age_end_s - pi.cells[prev].age_start_s) * lj;
      }
      lq += c.sets[si].discarded_q_radius_m_s;
      lj += c.sets[si].discarded_j_radius_m_s2;
    }
    auto &z = c.prefixes[c.prefix_count++];
    z.struct_size = sizeof(z);
    z.abi_version = 41;
    z.prefix_order = pc.cell_order;
    z.set_id = c.sets[a].output.set_id;
    z.cell_id = pc.cell_id;
    z.novel_q_radius_m_s = c.sets[a].discarded_q_radius_m_s;
    z.novel_j_radius_m_s2 = c.sets[a].discarded_j_radius_m_s2;
    z.lineage_q_radius_m_s = lq;
    z.lineage_j_radius_m_s2 = lj;
    z.normalized_novel_loss = lq / qs + lj / js;
    z.usable = 1;
    ++usable;
    if (z.normalized_novel_loss > c.maximum_novel_loss)
      c.maximum_novel_loss = z.normalized_novel_loss;
  }
  c.usable_count = usable;
  // Baseline maximum uses the same recurrence over unchanged ABI34 discards.
  for (uint32_t a = 0; a < baseline.set_count; ++a) {
    int ci = cell(pi, baseline.sets[a].output.cell_id);
    double lq = 0, lj = 0;
    for (uint32_t order = 0; order <= pi.cells[ci].cell_order; ++order) {
      int si = -1;
      for (uint32_t k = 0; k < baseline.set_count; ++k) {
        int z = cell(pi, baseline.sets[k].output.cell_id);
        if (pi.cells[z].partition_id == pi.cells[ci].partition_id &&
            pi.cells[z].sensor_id == pi.cells[ci].sensor_id &&
            pi.cells[z].contact_id == pi.cells[ci].contact_id &&
            pi.cells[z].cell_order == order)
          si = (int)k;
      }
      if (order) {
        int prev = -1;
        for (uint32_t k = 0; k < pi.cell_count; ++k)
          if (pi.cells[k].partition_id == pi.cells[ci].partition_id &&
              pi.cells[k].sensor_id == pi.cells[ci].sensor_id &&
              pi.cells[k].contact_id == pi.cells[ci].contact_id &&
              pi.cells[k].cell_order == order - 1)
            prev = (int)k;
        lq += (pi.cells[prev].age_end_s - pi.cells[prev].age_start_s) * lj;
      }
      lq += baseline.sets[si].discarded_q_radius_m_s;
      lj += baseline.sets[si].discarded_j_radius_m_s2;
    }
    double m = lq / qs + lj / js;
    if (m > c.baseline_maximum_novel_loss)
      c.baseline_maximum_novel_loss = m;
  }
  wm_lineage_generator_budget_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 41;
  s.accepted = c.accepted;
  s.set_count = c.set_count;
  s.transition_count = c.transition_count;
  s.certified_count = c.certified_count;
  s.prefix_count = c.prefix_count;
  s.usable_count = c.usable_count;
  s.proposal_only = 1;
  s.lineage_evidence_hash = r->lineage_evidence_hash;
  s.maximum_novel_loss = c.maximum_novel_loss;
  s.baseline_maximum_novel_loss = c.baseline_maximum_novel_loss;
  *out = c;
  *sum = s;
  return 0;
}
