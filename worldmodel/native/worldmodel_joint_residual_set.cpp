#include "worldmodel_joint_residual_set.h"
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
int set_for(const wm_joint_residual_cell_set *x, uint32_t n, uint64_t cell) {
  for (uint32_t k = 0; k < n; ++k)
    if (x[k].cell_id == cell)
      return (int)k;
  return -1;
}
int gen(const wm_joint_residual_cell_set &x, uint64_t id) {
  for (uint32_t k = 0; k < x.generator_count; ++k)
    if (x.generator_ids[k] == id)
      return (int)k;
  return -1;
}
} // namespace
extern "C" uint32_t
wm_validate_joint_residual_sets(const wm_joint_residual_set_request *r,
                                const wm_joint_residual_set_inputs *i,
                                wm_joint_residual_set_certificate *out,
                                wm_compliant_contact_input *fused, uint32_t cap,
                                wm_joint_residual_set_summary *sum) {
  if (!r || !i || !out || !fused || !sum || !r->consistency_request ||
      !i->consistency_inputs || !i->consistency_certificate || !i->sets)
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
      alias(r->consistency_request, sizeof(*r->consistency_request)) ||
      alias(i->consistency_inputs, sizeof(*i->consistency_inputs)) ||
      alias(i->consistency_certificate, sizeof(*i->consistency_certificate)) ||
      alias(i->sets, sizeof(*i->sets) * i->set_count))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 33 ||
      r->proposal_only != 1 || !r->joint_set_evidence_hash ||
      i->struct_size != sizeof(*i) || i->abi_version != 33 || !i->set_count ||
      i->set_count > WM_MAX_TAYLOR_TIME_CELLS)
    return INVALID;
  const auto &ci = *i->consistency_inputs;
  const auto &pi = *ci.partition_inputs;
  const auto &fi =
      *pi.kinematic_inputs->frame_inputs->asynchronous_inputs->fusion_inputs;
  if (cap < fi.contact_count || i->set_count != pi.cell_count)
    return cap < fi.contact_count ? CAPACITY : INVALID;
  wm_partition_consistency_certificate replay{};
  wm_partition_consistency_summary cs{};
  wm_compliant_contact_input temp[WM_MAX_COUPLED_CONTACTS]{};
  uint32_t rc = wm_validate_partition_consistency(r->consistency_request, &ci,
                                                  &replay, temp, cap, &cs);
  if (rc || memcmp(&replay, i->consistency_certificate, sizeof(replay)))
    return INVALID;
  for (uint32_t a = 0; a < i->set_count; ++a) {
    const auto &x = i->sets[a];
    if (x.struct_size != sizeof(x) || x.abi_version != 33 || !x.set_id ||
        !x.cell_id || !x.partition_id ||
        x.provenance_hash != r->joint_set_evidence_hash ||
        x.generator_count > WM_MAX_JOINT_SET_GENERATORS ||
        !fin(x.center_q_m_s) || !fin(x.center_j_m_s2) ||
        !fin(x.curvature_center_m_s3) || !fin(x.curvature_radius_m_s3) ||
        x.curvature_radius_m_s3 < 0 ||
        x.contact_frame != r->consistency_request->partition_request
                               ->kinematic_request->horizon_contact_frame ||
        x.time_unit != 3 || x.velocity_unit != 10 ||
        x.acceleration_unit != 11 || x.jerk_unit != 13)
      return INVALID;
    double rq = 0, rj = 0;
    for (uint32_t k = 0; k < x.generator_count; ++k) {
      if (!x.generator_ids[k] || !fin(x.generator_q_m_s[k]) ||
          !fin(x.generator_j_m_s2[k]))
        return INVALID;
      rq += std::fabs(x.generator_q_m_s[k]);
      rj += std::fabs(x.generator_j_m_s2[k]);
      for (uint32_t m = 0; m < k; ++m)
        if (x.generator_ids[m] == x.generator_ids[k])
          return INVALID;
    }
    int cell = -1;
    for (uint32_t k = 0; k < pi.cell_count; ++k)
      if (pi.cells[k].cell_id == x.cell_id) {
        cell = (int)k;
        break;
      }
    if (cell < 0)
      return INVALID;
    const auto &pc = pi.cells[cell];
    if (x.partition_id != pc.partition_id || x.sensor_id != pc.sensor_id ||
        x.contact_id != pc.contact_id ||
        x.center_q_m_s - rq != pc.residual_lower_m_s ||
        x.center_q_m_s + rq != pc.residual_upper_m_s ||
        x.center_j_m_s2 - rj != pc.derivative_lower_m_s2 ||
        x.center_j_m_s2 + rj != pc.derivative_upper_m_s2 ||
        x.curvature_center_m_s3 - .0 - x.curvature_radius_m_s3 !=
            pc.curvature_lower_m_s3 ||
        x.curvature_center_m_s3 + x.curvature_radius_m_s3 !=
            pc.curvature_upper_m_s3)
      return INVALID;
    for (uint32_t b = 0; b < a; ++b)
      if (i->sets[b].set_id == x.set_id || i->sets[b].cell_id == x.cell_id)
        return INVALID;
  }
  wm_joint_residual_set_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 33;
  c.joint_set_evidence_hash = r->joint_set_evidence_hash;
  c.consistency = replay;
  for (uint32_t a = 0; a < replay.transition_count; ++a) {
    const auto &t = replay.transitions[a];
    int fi0 = set_for(i->sets, i->set_count, t.from_cell_id),
        ti0 = set_for(i->sets, i->set_count, t.to_cell_id);
    if (fi0 < 0 || ti0 < 0)
      return INVALID;
    const auto &x = i->sets[fi0];
    const auto &n = i->sets[ti0];
    int cell = -1;
    for (uint32_t k = 0; k < pi.cell_count; ++k)
      if (pi.cells[k].cell_id == x.cell_id) {
        cell = (int)k;
        break;
      }
    if (cell < 0 || x.partition_id != t.partition_id ||
        n.partition_id != t.partition_id || x.sensor_id != t.sensor_id ||
        n.sensor_id != t.sensor_id || x.contact_id != t.contact_id ||
        n.contact_id != t.contact_id)
      return INVALID;
    double w = pi.cells[cell].age_end_s - pi.cells[cell].age_start_s,
           cq = x.center_q_m_s + w * x.center_j_m_s2 +
                .5 * w * w * x.curvature_center_m_s3,
           cj = x.center_j_m_s2 + w * x.curvature_center_m_s3;
    if (n.center_q_m_s != cq || n.center_j_m_s2 != cj)
      return INVALID;
    uint32_t matched = 0;
    for (uint32_t k = 0; k < x.generator_count; ++k) {
      int m = gen(n, x.generator_ids[k]);
      if (m < 0 ||
          n.generator_q_m_s[m] !=
              x.generator_q_m_s[k] + w * x.generator_j_m_s2[k] ||
          n.generator_j_m_s2[m] != x.generator_j_m_s2[k])
        return INVALID;
      ++matched;
    }
    if (x.curvature_radius_m_s3 > 0) {
      if (!x.curvature_generator_id)
        return INVALID;
      int m = gen(n, x.curvature_generator_id);
      if (m < 0 ||
          n.generator_q_m_s[m] != .5 * w * w * x.curvature_radius_m_s3 ||
          n.generator_j_m_s2[m] != w * x.curvature_radius_m_s3)
        return INVALID;
      ++matched;
    }
    auto &z = c.transitions[c.transition_count++];
    z.struct_size = sizeof(z);
    z.abi_version = 33;
    z.certified = 1;
    z.matched_generator_count = matched;
    z.partition_id = x.partition_id;
    z.from_set_id = x.set_id;
    z.to_set_id = n.set_id;
    z.curvature_generator_id = x.curvature_generator_id;
    z.sensor_id = x.sensor_id;
    z.contact_id = x.contact_id;
    z.propagated_center_q_m_s = cq;
    z.propagated_center_j_m_s2 = cj;
  }
  c.accepted = replay.accepted;
  wm_joint_residual_set_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 33;
  s.accepted = c.accepted;
  s.transition_count = c.transition_count;
  s.certified_count = c.transition_count;
  s.proposal_only = 1;
  s.joint_set_evidence_hash = r->joint_set_evidence_hash;
  *out = c;
  if (c.accepted)
    memcpy(fused, temp, fi.contact_count * sizeof(*fused));
  *sum = s;
  return 0;
}
