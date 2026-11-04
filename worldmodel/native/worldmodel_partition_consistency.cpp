#include "worldmodel_partition_consistency.h"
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
void mul(double al, double au, double bl, double bu, double &lo, double &hi) {
  double x[4] = {al * bl, al * bu, au * bl, au * bu};
  lo = hi = x[0];
  for (int k = 1; k < 4; ++k) {
    lo = std::fmin(lo, x[k]);
    hi = std::fmax(hi, x[k]);
  }
}
} // namespace
extern "C" uint32_t
wm_validate_partition_consistency(const wm_partition_consistency_request *r,
                                  const wm_partition_consistency_inputs *i,
                                  wm_partition_consistency_certificate *out,
                                  wm_compliant_contact_input *fused,
                                  uint32_t cap,
                                  wm_partition_consistency_summary *sum) {
  if (!r || !i || !out || !fused || !sum || !r->partition_request ||
      !i->partition_inputs || !i->partition_certificate)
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
      alias(r->partition_request, sizeof(*r->partition_request)) ||
      alias(i->partition_inputs, sizeof(*i->partition_inputs)) ||
      alias(i->partition_certificate, sizeof(*i->partition_certificate)))
    return ALIAS;
  const auto &pi = *i->partition_inputs;
  if (!pi.kinematic_inputs || !pi.cells)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 32 ||
      r->proposal_only != 1 || !r->consistency_evidence_hash ||
      i->struct_size != sizeof(*i) || i->abi_version != 32)
    return INVALID;
  const auto &fi =
      *pi.kinematic_inputs->frame_inputs->asynchronous_inputs->fusion_inputs;
  if (cap < fi.contact_count)
    return CAPACITY;
  if (alias(pi.cells, sizeof(*pi.cells) * pi.cell_count))
    return ALIAS;
  wm_taylor_time_partition_certificate replay{};
  wm_taylor_time_partition_summary ps{};
  wm_compliant_contact_input temp[WM_MAX_COUPLED_CONTACTS]{};
  uint32_t rc = wm_integrate_taylor_time_partition(r->partition_request, &pi,
                                                   &replay, temp, cap, &ps);
  if (rc || memcmp(&replay, i->partition_certificate, sizeof(replay)))
    return INVALID;
  wm_partition_consistency_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 32;
  c.consistency_evidence_hash = r->consistency_evidence_hash;
  c.partition = replay;
  uint32_t good = 0;
  for (uint32_t a = 0; a < pi.cell_count; ++a) {
    const auto &x = pi.cells[a];
    if (x.cell_order + 1 >= WM_MAX_TAYLOR_TIME_CELLS)
      continue;
    int ni = -1;
    for (uint32_t b = 0; b < pi.cell_count; ++b)
      if (pi.cells[b].partition_id == x.partition_id &&
          pi.cells[b].kinematic_id == x.kinematic_id &&
          pi.cells[b].sensor_id == x.sensor_id &&
          pi.cells[b].contact_id == x.contact_id &&
          pi.cells[b].cell_order == x.cell_order + 1) {
        if (ni >= 0)
          return INVALID;
        ni = (int)b;
      }
    if (ni < 0)
      continue;
    const auto &n = pi.cells[ni];
    double w = x.age_end_s - x.age_start_s, w2 = w * w, kql, kqu, kjl, kju;
    mul(x.curvature_lower_m_s3, x.curvature_upper_m_s3, w2, w2, kql, kqu);
    mul(x.curvature_lower_m_s3, x.curvature_upper_m_s3, w, w, kjl, kju);
    double pqlo = x.residual_lower_m_s + x.derivative_lower_m_s2 * w + .5 * kql,
           pqhi = x.residual_upper_m_s + x.derivative_upper_m_s2 * w + .5 * kqu,
           pjlo = x.derivative_lower_m_s2 + kjl,
           pjhi = x.derivative_upper_m_s2 + kju;
    if (!fin(pqlo) || !fin(pqhi) || !fin(pjlo) || !fin(pjhi))
      return INVALID;
    auto &z = c.transitions[c.transition_count++];
    z.struct_size = sizeof(z);
    z.abi_version = 32;
    z.partition_id = x.partition_id;
    z.from_cell_id = x.cell_id;
    z.to_cell_id = n.cell_id;
    z.sensor_id = x.sensor_id;
    z.contact_id = x.contact_id;
    z.propagated_q_lower_m_s = pqlo;
    z.propagated_q_upper_m_s = pqhi;
    z.declared_q_lower_m_s = n.residual_lower_m_s;
    z.declared_q_upper_m_s = n.residual_upper_m_s;
    z.propagated_j_lower_m_s2 = pjlo;
    z.propagated_j_upper_m_s2 = pjhi;
    z.declared_j_lower_m_s2 = n.derivative_lower_m_s2;
    z.declared_j_upper_m_s2 = n.derivative_upper_m_s2;
    z.consistent =
        n.residual_lower_m_s <= pqlo && n.residual_upper_m_s >= pqhi &&
        n.derivative_lower_m_s2 <= pjlo && n.derivative_upper_m_s2 >= pjhi;
    if (!z.consistent)
      return INVALID;
    ++good;
  }
  c.accepted = replay.accepted;
  wm_partition_consistency_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 32;
  s.accepted = c.accepted;
  s.transition_count = c.transition_count;
  s.consistent_count = good;
  s.proposal_only = 1;
  s.consistency_evidence_hash = r->consistency_evidence_hash;
  *out = c;
  if (c.accepted)
    memcpy(fused, temp, fi.contact_count * sizeof(*fused));
  *sum = s;
  return 0;
}
