#include "worldmodel_reduced_transition_containment.h"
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
int cell_set(const wm_generator_order_reduction_certificate &c, uint64_t id) {
  for (uint32_t k = 0; k < c.set_count; ++k)
    if (c.sets[k].output.cell_id == id)
      return (int)k;
  return -1;
}
int gen(const wm_joint_residual_cell_set &s, uint64_t id) {
  for (uint32_t k = 0; k < s.generator_count; ++k)
    if (s.generator_ids[k] == id)
      return (int)k;
  return -1;
}
} // namespace
extern "C" uint32_t wm_validate_reduced_transition_containment(
    const wm_reduced_transition_containment_request *r,
    const wm_reduced_transition_containment_inputs *i,
    wm_reduced_transition_containment_certificate *out,
    wm_compliant_contact_input *fused, uint32_t cap,
    wm_reduced_transition_containment_summary *sum) {
  if (!r || !i || !out || !fused || !sum || !r->reduction_request ||
      !i->reduction_inputs || !i->reduction_certificate)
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
      alias(r->reduction_request, sizeof(*r->reduction_request)) ||
      alias(i->reduction_inputs, sizeof(*i->reduction_inputs)) ||
      alias(i->reduction_certificate, sizeof(*i->reduction_certificate)))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 35 ||
      r->proposal_only != 1 || !r->containment_evidence_hash ||
      i->struct_size != sizeof(*i) || i->abi_version != 35)
    return INVALID;
  const auto &ri = *i->reduction_inputs;
  if (!ri.consistency_inputs || !ri.consistency_inputs->partition_inputs ||
      !ri.sets)
    return INVALID;
  const auto &pi = *ri.consistency_inputs->partition_inputs;
  if (!pi.kinematic_inputs || !pi.cells || !pi.kinematic_inputs->frame_inputs ||
      !pi.kinematic_inputs->frame_inputs->asynchronous_inputs ||
      !pi.kinematic_inputs->frame_inputs->asynchronous_inputs->fusion_inputs)
    return INVALID;
  const auto &fi =
      *pi.kinematic_inputs->frame_inputs->asynchronous_inputs->fusion_inputs;
  if (cap < fi.contact_count)
    return CAPACITY;
  if (alias(ri.sets, sizeof(*ri.sets) * ri.set_count) ||
      alias(pi.cells, sizeof(*pi.cells) * pi.cell_count))
    return ALIAS;
  wm_generator_order_reduction_certificate replay{};
  wm_generator_order_reduction_summary rs{};
  wm_compliant_contact_input temp[WM_MAX_COUPLED_CONTACTS]{};
  uint32_t rc = wm_reduce_joint_residual_generators(r->reduction_request, &ri,
                                                    &replay, temp, cap, &rs);
  if (rc || std::memcmp(&replay, i->reduction_certificate, sizeof(replay)))
    return INVALID;
  wm_reduced_transition_containment_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 35;
  c.containment_evidence_hash = r->containment_evidence_hash;
  c.reduction = replay;
  uint32_t good = 0;
  for (uint32_t a = 0; a < replay.consistency.transition_count; ++a) {
    const auto &t = replay.consistency.transitions[a];
    int fi0 = cell_set(replay, t.from_cell_id),
        ti0 = cell_set(replay, t.to_cell_id);
    if (fi0 < 0 || ti0 < 0)
      return INVALID;
    const auto &x = replay.sets[fi0].output;
    const auto &n = replay.sets[ti0].output;
    int ci = -1;
    for (uint32_t k = 0; k < pi.cell_count; ++k)
      if (pi.cells[k].cell_id == x.cell_id) {
        ci = (int)k;
        break;
      }
    if (ci < 0)
      return INVALID;
    double w = pi.cells[ci].age_end_s - pi.cells[ci].age_start_s,
           cq = x.center_q_m_s + w * x.center_j_m_s2 +
                .5 * w * w * x.curvature_center_m_s3,
           cj = x.center_j_m_s2 + w * x.curvature_center_m_s3, rq = 0, rj = 0;
    uint32_t matched = 0, unmatched = 0;
    for (uint32_t k = 0; k < x.generator_count; ++k) {
      double gq = x.generator_q_m_s[k] + w * x.generator_j_m_s2[k],
             gj = x.generator_j_m_s2[k];
      int m = gen(n, x.generator_ids[k]);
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
      int m = gen(n, x.curvature_generator_id);
      if (x.curvature_generator_id && m >= 0 && n.generator_q_m_s[m] == gq &&
          n.generator_j_m_s2[m] == gj)
        ++matched;
      else {
        rq += std::fabs(gq);
        rj += std::fabs(gj);
        ++unmatched;
      }
    }
    const auto &source = ri.sets[ti0];
    double bq = 0, bj = 0;
    int qm = gen(n, source.remainder_q_generator_id),
        jm = gen(n, source.remainder_j_generator_id);
    if (qm >= 0 && n.generator_j_m_s2[qm] == 0 && n.generator_q_m_s[qm] >= 0)
      bq = n.generator_q_m_s[qm];
    if (jm >= 0 && n.generator_q_m_s[jm] == 0 && n.generator_j_m_s2[jm] >= 0)
      bj = n.generator_j_m_s2[jm];
    if (!fin(rq) || !fin(rj))
      return INVALID;
    auto &z = c.transitions[c.transition_count++];
    z.struct_size = sizeof(z);
    z.abi_version = 35;
    z.partition_id = x.partition_id;
    z.from_set_id = x.set_id;
    z.to_set_id = n.set_id;
    z.sensor_id = x.sensor_id;
    z.contact_id = x.contact_id;
    z.propagated_center_q_m_s = cq;
    z.propagated_center_j_m_s2 = cj;
    z.residual_q_radius_m_s = rq;
    z.residual_j_radius_m_s2 = rj;
    z.successor_q_budget_m_s = bq;
    z.successor_j_budget_m_s2 = bj;
    z.matched_generator_count = matched;
    z.unmatched_generator_count = unmatched;
    z.certified =
        n.center_q_m_s == cq && n.center_j_m_s2 == cj && bq >= rq && bj >= rj;
    if (z.certified)
      ++good;
  }
  c.accepted = replay.accepted;
  wm_reduced_transition_containment_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 35;
  s.accepted = c.accepted;
  s.transition_count = c.transition_count;
  s.certified_count = good;
  s.proposal_only = 1;
  s.containment_evidence_hash = r->containment_evidence_hash;
  if (good < c.transition_count)
    s.limiting_set_id = c.transitions[good].to_set_id;
  *out = c;
  if (c.accepted && good == c.transition_count)
    std::memcpy(fused, temp, fi.contact_count * sizeof(*fused));
  *sum = s;
  return 0;
}
