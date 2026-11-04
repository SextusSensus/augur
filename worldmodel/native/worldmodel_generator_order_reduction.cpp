#include "worldmodel_generator_order_reduction.h"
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
extern "C" uint32_t wm_reduce_joint_residual_generators(
    const wm_generator_order_reduction_request *r,
    const wm_generator_order_reduction_inputs *i,
    wm_generator_order_reduction_certificate *out,
    wm_compliant_contact_input *fused, uint32_t cap,
    wm_generator_order_reduction_summary *sum) {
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
  if (r->struct_size != sizeof(*r) || r->abi_version != 34 ||
      r->proposal_only != 1 || !r->reduction_evidence_hash ||
      !fin(r->q_scale_m_s) || r->q_scale_m_s <= 0 || !fin(r->j_scale_m_s2) ||
      r->j_scale_m_s2 <= 0 || i->struct_size != sizeof(*i) ||
      i->abi_version != 34 || !i->set_count ||
      i->set_count > WM_MAX_TAYLOR_TIME_CELLS)
    return INVALID;
  const auto &ci = *i->consistency_inputs;
  if (!ci.partition_inputs || !ci.partition_certificate)
    return INVALID;
  const auto &pi = *ci.partition_inputs;
  if (!pi.kinematic_inputs || !pi.cells)
    return INVALID;
  const auto *ki = pi.kinematic_inputs;
  if (!ki->frame_inputs || !ki->frame_inputs->asynchronous_inputs ||
      !ki->frame_inputs->asynchronous_inputs->fusion_inputs)
    return INVALID;
  const auto &fi = *ki->frame_inputs->asynchronous_inputs->fusion_inputs;
  if (cap < fi.contact_count || i->set_count != pi.cell_count)
    return cap < fi.contact_count ? CAPACITY : INVALID;
  wm_partition_consistency_certificate replay{};
  wm_partition_consistency_summary cs{};
  wm_compliant_contact_input temp[WM_MAX_COUPLED_CONTACTS]{};
  uint32_t rc = wm_validate_partition_consistency(r->consistency_request, &ci,
                                                  &replay, temp, cap, &cs);
  if (rc || std::memcmp(&replay, i->consistency_certificate, sizeof(replay)))
    return INVALID;
  wm_generator_order_reduction_certificate cert{};
  cert.struct_size = sizeof(cert);
  cert.abi_version = 34;
  cert.reduction_evidence_hash = r->reduction_evidence_hash;
  cert.set_count = i->set_count;
  cert.consistency = replay;
  uint32_t reduced_count = 0;
  for (uint32_t a = 0; a < i->set_count; ++a) {
    const auto &x = i->sets[a];
    if (x.struct_size != sizeof(x) || x.abi_version != 34 || !x.set_id ||
        !x.cell_id || !x.partition_id ||
        x.provenance_hash != r->reduction_evidence_hash || !x.generator_count ||
        x.generator_count > WM_MAX_EXTENDED_JOINT_GENERATORS ||
        !fin(x.center_q_m_s) || !fin(x.center_j_m_s2) ||
        !fin(x.curvature_center_m_s3) || !fin(x.curvature_radius_m_s3) ||
        x.curvature_radius_m_s3 < 0 ||
        x.contact_frame != r->consistency_request->partition_request
                               ->kinematic_request->horizon_contact_frame ||
        x.time_unit != 3 || x.velocity_unit != 10 ||
        x.acceleration_unit != 11 || x.jerk_unit != 13)
      return INVALID;
    int cell = -1;
    for (uint32_t k = 0; k < pi.cell_count; ++k)
      if (pi.cells[k].cell_id == x.cell_id) {
        cell = (int)k;
        break;
      }
    if (cell < 0)
      return INVALID;
    const auto &pc = pi.cells[cell];
    double rq = 0, rj = 0, score[WM_MAX_EXTENDED_JOINT_GENERATORS]{};
    for (uint32_t k = 0; k < x.generator_count; ++k) {
      if (!x.generator_ids[k] || !fin(x.generator_q_m_s[k]) ||
          !fin(x.generator_j_m_s2[k]))
        return INVALID;
      for (uint32_t m = 0; m < k; ++m)
        if (x.generator_ids[m] == x.generator_ids[k])
          return INVALID;
      rq += std::fabs(x.generator_q_m_s[k]);
      rj += std::fabs(x.generator_j_m_s2[k]);
      double q = x.generator_q_m_s[k] / r->q_scale_m_s,
             j = x.generator_j_m_s2[k] / r->j_scale_m_s2;
      score[k] = q * q + j * j;
      if (!fin(rq) || !fin(rj) || !fin(score[k]))
        return INVALID;
    }
    if (x.partition_id != pc.partition_id || x.sensor_id != pc.sensor_id ||
        x.contact_id != pc.contact_id ||
        x.center_q_m_s - rq > pc.residual_lower_m_s ||
        x.center_q_m_s + rq < pc.residual_upper_m_s ||
        x.center_j_m_s2 - rj > pc.derivative_lower_m_s2 ||
        x.center_j_m_s2 + rj < pc.derivative_upper_m_s2 ||
        x.curvature_center_m_s3 - x.curvature_radius_m_s3 >
            pc.curvature_lower_m_s3 ||
        x.curvature_center_m_s3 + x.curvature_radius_m_s3 <
            pc.curvature_upper_m_s3)
      return INVALID;
    for (uint32_t b = 0; b < a; ++b)
      if (i->sets[b].set_id == x.set_id || i->sets[b].cell_id == x.cell_id)
        return INVALID;
    auto &z = cert.sets[a];
    z.struct_size = sizeof(z);
    z.abi_version = 34;
    z.input_generator_count = x.generator_count;
    z.source_set_id = x.set_id;
    auto &o = z.output;
    o.struct_size = sizeof(o);
    o.abi_version = 33;
    o.set_id = x.set_id;
    o.cell_id = x.cell_id;
    o.partition_id = x.partition_id;
    o.sensor_id = x.sensor_id;
    o.contact_id = x.contact_id;
    o.provenance_hash = x.provenance_hash;
    o.center_q_m_s = x.center_q_m_s;
    o.center_j_m_s2 = x.center_j_m_s2;
    o.curvature_center_m_s3 = x.curvature_center_m_s3;
    o.curvature_radius_m_s3 = x.curvature_radius_m_s3;
    o.curvature_generator_id = x.curvature_generator_id;
    o.contact_frame = x.contact_frame;
    o.time_unit = x.time_unit;
    o.velocity_unit = x.velocity_unit;
    o.acceleration_unit = x.acceleration_unit;
    o.jerk_unit = x.jerk_unit;
    if (x.generator_count <= WM_MAX_JOINT_SET_GENERATORS) {
      o.generator_count = x.generator_count;
      for (uint32_t k = 0; k < x.generator_count; ++k) {
        o.generator_ids[k] = x.generator_ids[k];
        o.generator_q_m_s[k] = x.generator_q_m_s[k];
        o.generator_j_m_s2[k] = x.generator_j_m_s2[k];
      }
      z.preserved_count = x.generator_count;
    } else {
      if (!x.remainder_q_generator_id || !x.remainder_j_generator_id ||
          x.remainder_q_generator_id == x.remainder_j_generator_id)
        return INVALID;
      int first = -1, second = -1;
      auto better = [&](uint32_t u, int v) {
        return v < 0 || score[u] > score[v] ||
               (score[u] == score[v] &&
                x.generator_ids[u] < x.generator_ids[v]);
      };
      for (uint32_t k = 0; k < x.generator_count; ++k) {
        bool qaxis = x.generator_ids[k] == x.remainder_q_generator_id,
             jaxis = x.generator_ids[k] == x.remainder_j_generator_id;
        if (qaxis && (x.generator_q_m_s[k] < 0 || x.generator_j_m_s2[k] != 0))
          return INVALID;
        if (jaxis && (x.generator_j_m_s2[k] < 0 || x.generator_q_m_s[k] != 0))
          return INVALID;
        if (qaxis || jaxis)
          continue;
        if (better(k, first)) {
          second = first;
          first = (int)k;
        } else if (better(k, second))
          second = (int)k;
      }
      if (first < 0 || second < 0)
        return INVALID;
      uint32_t ids[2] = {(uint32_t)first, (uint32_t)second};
      double dq = 0, dj = 0;
      for (uint32_t k = 0; k < x.generator_count; ++k)
        if ((int)k != first && (int)k != second) {
          dq += std::fabs(x.generator_q_m_s[k]);
          dj += std::fabs(x.generator_j_m_s2[k]);
        }
      for (uint32_t k = 0; k < 2; ++k) {
        uint32_t p = ids[k];
        o.generator_ids[k] = x.generator_ids[p];
        o.generator_q_m_s[k] = x.generator_q_m_s[p];
        o.generator_j_m_s2[k] = x.generator_j_m_s2[p];
      }
      o.generator_ids[2] = x.remainder_q_generator_id;
      o.generator_q_m_s[2] = dq;
      o.generator_ids[3] = x.remainder_j_generator_id;
      o.generator_j_m_s2[3] = dj;
      o.generator_count = 4;
      z.reduced = 1;
      z.preserved_count = 2;
      z.discarded_count = x.generator_count - 2;
      z.discarded_q_radius_m_s = dq;
      z.discarded_j_radius_m_s2 = dj;
      ++reduced_count;
    }
    z.output_generator_count = o.generator_count;
  }
  cert.accepted = replay.accepted;
  wm_generator_order_reduction_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 34;
  s.accepted = cert.accepted;
  s.set_count = i->set_count;
  s.reduced_count = reduced_count;
  s.proposal_only = 1;
  s.reduction_evidence_hash = r->reduction_evidence_hash;
  *out = cert;
  if (cert.accepted)
    std::memcpy(fused, temp, fi.contact_count * sizeof(*fused));
  *sum = s;
  return 0;
}
