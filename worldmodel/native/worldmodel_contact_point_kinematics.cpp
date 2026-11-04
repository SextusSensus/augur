#include "worldmodel_contact_point_kinematics.h"
#include <cmath>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1U, CAPACITY = 2U, ALIAS = 7U;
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
void cross(const double *wl, const double *wu, const double *rl,
           const double *ru, double *lo, double *hi) {
  int a[3] = {1, 2, 0}, b[3] = {2, 0, 1};
  for (int k = 0; k < 3; ++k) {
    double p0, p1, q0, q1;
    mul(wl[a[k]], wu[a[k]], rl[b[k]], ru[b[k]], p0, p1);
    mul(wl[b[k]], wu[b[k]], rl[a[k]], ru[a[k]], q0, q1);
    lo[k] = p0 - q1;
    hi[k] = p1 - q0;
  }
}
void dot(const double *al, const double *au, const double *bl, const double *bu,
         double &lo, double &hi) {
  lo = hi = 0;
  for (int k = 0; k < 3; ++k) {
    double a, b;
    mul(al[k], au[k], bl[k], bu[k], a, b);
    lo += a;
    hi += b;
  }
}
int find(const wm_contact_point_kinematic_box *x, uint32_t n, uint64_t sid,
         uint64_t cid, uint64_t contact) {
  for (uint32_t k = 0; k < n; ++k)
    if (x[k].sensor_id == sid && x[k].calibration_id == cid &&
        x[k].contact_id == contact)
      return (int)k;
  return -1;
}
} // namespace
extern "C" uint32_t
wm_apply_contact_point_kinematics(const wm_contact_point_kinematics_request *r,
                                  const wm_contact_point_kinematics_inputs *i,
                                  wm_contact_point_kinematics_certificate *out,
                                  wm_compliant_contact_input *fused,
                                  uint32_t cap,
                                  wm_contact_point_kinematics_summary *sum) {
  if (!r || !i || !out || !fused || !sum || !r->frame_request ||
      !i->frame_inputs || !i->kinematics)
    return INVALID;
  const auto &fr = *i->frame_inputs;
  if (!fr.asynchronous_inputs || !fr.asynchronous_inputs->fusion_inputs)
    return INVALID;
  const auto &ai = *fr.asynchronous_inputs;
  const auto &fi = *ai.fusion_inputs;
  if (r->struct_size != sizeof(*r) || r->abi_version != 27 ||
      r->proposal_only != 1 || !r->horizon_contact_frame ||
      r->frame_request->horizon_contact_frame != r->horizon_contact_frame ||
      !r->kinematic_evidence_hash || i->struct_size != sizeof(*i) ||
      i->abi_version != 27 || !i->kinematic_count ||
      i->kinematic_count != fi.record_count || i->kinematic_count > 32)
    return INVALID;
  if (cap < fi.contact_count)
    return CAPACITY;
  if (ov(out, sizeof(*out), fused, sizeof(*fused) * cap) ||
      ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(fused, sizeof(*fused) * cap, sum, sizeof(*sum)))
    return ALIAS;
  auto alias = [&](const void *x, size_t z) {
    return ov(out, sizeof(*out), x, z) ||
           ov(fused, sizeof(*fused) * cap, x, z) || ov(sum, sizeof(*sum), x, z);
  };
  if (alias(r, sizeof(*r)) || alias(i, sizeof(*i)) ||
      alias(r->frame_request, sizeof(*r->frame_request)) ||
      alias(&fr, sizeof(fr)) || alias(&ai, sizeof(ai)) ||
      alias(&fi, sizeof(fi)) ||
      alias(i->kinematics, sizeof(*i->kinematics) * i->kinematic_count) ||
      alias(fi.records, sizeof(*fi.records) * fi.record_count) ||
      alias(ai.models, sizeof(*ai.models) * ai.model_count))
    return ALIAS;
  wm_contact_sensor_interval rec[32]{};
  wm_contact_transport_model models[32]{};
  wm_contact_calibration_entry cal[32]{};
  wm_contact_mode_observation templ[8]{};
  wm_rotated_interval_result rotations[32]{};
  uint32_t rc = wm_enclose_contact_records_in_horizon_frame(
      r->frame_request, &fr, rec, 32, models, 32, cal, 32, templ, 8, rotations,
      32);
  if (rc)
    return rc;
  wm_contact_point_kinematics_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 27;
  c.record_count = fi.record_count;
  c.kinematic_evidence_hash = r->kinematic_evidence_hash;
  std::memcpy(c.rotations, rotations, fi.record_count * sizeof(*rotations));
  uint32_t composable = 0, gaps = 0;
  uint64_t limiting = 0;
  for (uint32_t a = 0; a < fi.record_count; ++a) {
    int z = find(i->kinematics, i->kinematic_count, rec[a].sensor_id,
                 rec[a].calibration_id, rec[a].contact_id);
    if (z < 0)
      return INVALID;
    const auto &k = i->kinematics[z];
    if (k.struct_size != sizeof(k) || k.abi_version != 27 || !k.kinematic_id ||
        k.contact_frame != r->horizon_contact_frame ||
        k.angular_velocity_unit != 12 || k.length_unit != 1 ||
        k.velocity_unit != 10 || k.same_physical_normal > 1 ||
        k.compute_gap_rate > 1 || k.lever_role != 1 ||
        k.origin_velocity_role != 1)
      return INVALID;
    for (uint32_t b = 0; b < a; ++b)
      if (i->kinematics[b].kinematic_id == k.kinematic_id)
        return INVALID;
    const double *lo[] = {k.omega_lower_rad_s,         k.lever_lower_m,
                          k.origin_velocity_lower_m_s, k.normal_lower,
                          k.normal_rate_lower_s_inv,   k.displacement_lower_m};
    const double *hi[] = {k.omega_upper_rad_s,         k.lever_upper_m,
                          k.origin_velocity_upper_m_s, k.normal_upper,
                          k.normal_rate_upper_s_inv,   k.displacement_upper_m};
    for (int d = 0; d < 6; ++d)
      for (int j = 0; j < 3; ++j)
        if (!fin(lo[d][j]) || !fin(hi[d][j]) || lo[d][j] > hi[d][j])
          return INVALID;
    auto &o = c.records[a];
    o.struct_size = sizeof(o);
    o.abi_version = 27;
    o.kinematic_id = k.kinematic_id;
    o.sensor_id = rec[a].sensor_id;
    o.contact_id = rec[a].contact_id;
    cross(lo[0], hi[0], lo[1], hi[1], o.cross_lower_m_s, o.cross_upper_m_s);
    for (int j = 0; j < 3; ++j) {
      o.point_velocity_lower_m_s[j] = rec[a].velocity_lower_m_s[j] +
                                      k.origin_velocity_lower_m_s[j] +
                                      o.cross_lower_m_s[j];
      o.point_velocity_upper_m_s[j] = rec[a].velocity_upper_m_s[j] +
                                      k.origin_velocity_upper_m_s[j] +
                                      o.cross_upper_m_s[j];
      rec[a].velocity_lower_m_s[j] = o.point_velocity_lower_m_s[j];
      rec[a].velocity_upper_m_s[j] = o.point_velocity_upper_m_s[j];
    }
    if (k.compute_gap_rate) {
      double a0, a1, b0, b1;
      dot(k.normal_lower, k.normal_upper, o.point_velocity_lower_m_s,
          o.point_velocity_upper_m_s, a0, a1);
      dot(k.normal_rate_lower_s_inv, k.normal_rate_upper_s_inv,
          k.displacement_lower_m, k.displacement_upper_m, b0, b1);
      o.gap_rate_lower_m_s = a0 + b0;
      o.gap_rate_upper_m_s = a1 + b1;
      o.gap_rate_certified = 1;
      ++gaps;
    }
    o.composable = k.same_physical_normal && !k.compute_gap_rate;
    if (o.composable)
      ++composable;
    else {
      rec[a].valid = 0;
      if (!limiting)
        limiting = k.kinematic_id;
    }
  }
  wm_contact_sensor_evidence_inputs fi2 = fi;
  fi2.records = rec;
  fi2.calibrations = cal;
  fi2.mode_templates = templ;
  wm_asynchronous_contact_evidence_inputs ai2 = ai;
  ai2.fusion_inputs = &fi2;
  ai2.models = models;
  wm_asynchronous_contact_evidence_certificate ac{};
  wm_asynchronous_contact_evidence_summary as{};
  wm_compliant_contact_input tmp[8]{};
  rc = wm_transport_and_fuse_asynchronous_contact_evidence(
      r->frame_request->asynchronous_request, &ai2, &ac, tmp, cap, &as);
  if (rc)
    return rc;
  c.asynchronous = ac;
  c.accepted = composable == fi.record_count && ac.accepted;
  wm_contact_point_kinematics_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 27;
  s.accepted = c.accepted;
  s.record_count = fi.record_count;
  s.composable_count = composable;
  s.gap_rate_count = gaps;
  s.proposal_only = 1;
  s.kinematic_evidence_hash = r->kinematic_evidence_hash;
  s.limiting_kinematic_id = limiting;
  *out = c;
  if (c.accepted)
    std::memcpy(fused, tmp, fi.contact_count * sizeof(*fused));
  *sum = s;
  return 0;
}
