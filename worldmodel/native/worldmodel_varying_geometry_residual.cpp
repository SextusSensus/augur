#include "worldmodel_varying_geometry_residual.h"
#include <cmath>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1U, CAPACITY = 2U, ALIAS = 7U;
bool fin(double x) { return std::isfinite(x) != 0; }
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = static_cast<const unsigned char *>(a),
       B = static_cast<const unsigned char *>(b);
  return A < B + bn && B < A + an;
}
void mul(double al, double au, double bl, double bu, double &lo, double &hi) {
  double x[4] = {al * bl, al * bu, au * bl, au * bu};
  lo = hi = x[0];
  for (uint32_t k = 1; k < 4; ++k) {
    lo = std::fmin(lo, x[k]);
    hi = std::fmax(hi, x[k]);
  }
}
int deriv(const wm_geometry_residual_derivative_contract *x, uint32_t n,
          uint64_t kid, uint64_t sid, uint64_t contact) {
  for (uint32_t k = 0; k < n; ++k)
    if (x[k].kinematic_id == kid && x[k].sensor_id == sid &&
        x[k].contact_id == contact)
      return static_cast<int>(k);
  return -1;
}
int trans(const wm_asynchronous_contact_evidence_certificate &c, uint64_t sid,
          uint64_t contact) {
  for (uint32_t k = 0; k < c.record_count; ++k)
    if (c.records[k].sensor_id == sid && c.records[k].contact_id == contact)
      return static_cast<int>(k);
  return -1;
}
int source(const wm_contact_sensor_evidence_inputs &f, uint64_t sid,
           uint64_t contact) {
  for (uint32_t k = 0; k < f.record_count; ++k)
    if (f.records[k].sensor_id == sid && f.records[k].contact_id == contact)
      return static_cast<int>(k);
  return -1;
}
} // namespace
extern "C" uint32_t wm_integrate_varying_geometry_residual(
    const wm_varying_geometry_residual_request *r,
    const wm_varying_geometry_residual_inputs *i,
    wm_varying_geometry_residual_certificate *out,
    wm_compliant_contact_input *fused, uint32_t cap,
    wm_varying_geometry_residual_summary *sum) {
  if (!r || !i || !out || !fused || !sum || !r->kinematic_request ||
      !i->kinematic_inputs || !i->kinematic_certificate || !i->derivatives)
    return INVALID;
  const auto &ki = *i->kinematic_inputs;
  if (!ki.frame_inputs || !ki.frame_inputs->asynchronous_inputs ||
      !ki.frame_inputs->asynchronous_inputs->fusion_inputs)
    return INVALID;
  const auto &fi = *ki.frame_inputs->asynchronous_inputs->fusion_inputs;
  if (r->struct_size != sizeof(*r) || r->abi_version != 29 ||
      r->proposal_only != 1 || !r->derivative_evidence_hash ||
      !fin(r->horizon_time_s) || i->struct_size != sizeof(*i) ||
      i->abi_version != 29 || !i->derivative_count ||
      i->derivative_count != fi.record_count || i->derivative_count > 32)
    return INVALID;
  if (cap < fi.contact_count)
    return CAPACITY;
  if (ov(out, sizeof(*out), fused, sizeof(*fused) * cap) ||
      ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(fused, sizeof(*fused) * cap, sum, sizeof(*sum)))
    return ALIAS;
  auto alias = [&](const void *x, size_t n) {
    return ov(out, sizeof(*out), x, n) ||
           ov(fused, sizeof(*fused) * cap, x, n) || ov(sum, sizeof(*sum), x, n);
  };
  if (alias(r, sizeof(*r)) || alias(i, sizeof(*i)) ||
      alias(r->kinematic_request, sizeof(*r->kinematic_request)) ||
      alias(&ki, sizeof(ki)) ||
      alias(i->kinematic_certificate, sizeof(*i->kinematic_certificate)) ||
      alias(i->derivatives, sizeof(*i->derivatives) * i->derivative_count) ||
      alias(fi.records, sizeof(*fi.records) * fi.record_count))
    return ALIAS;
  wm_contact_point_kinematics_certificate replay{};
  wm_contact_point_kinematics_summary rs{};
  wm_compliant_contact_input unused[WM_MAX_COUPLED_CONTACTS]{};
  uint32_t rc = wm_apply_contact_point_kinematics(r->kinematic_request, &ki,
                                                  &replay, unused, cap, &rs);
  if (rc ||
      std::memcmp(&replay, i->kinematic_certificate, sizeof(replay)) != 0 ||
      replay.accepted || replay.record_count != fi.record_count)
    return INVALID;
  for (uint32_t a = 0; a < i->derivative_count; ++a)
    for (uint32_t b = 0; b < a; ++b)
      if (i->derivatives[a].derivative_contract_id ==
          i->derivatives[b].derivative_contract_id)
        return INVALID;
  wm_contact_sensor_interval records[32]{};
  wm_contact_calibration_entry cal[32]{};
  wm_contact_mode_observation templ[WM_MAX_COUPLED_CONTACTS]{};
  std::memcpy(cal, fi.calibrations, fi.calibration_count * sizeof(*cal));
  std::memcpy(templ, fi.mode_templates, fi.template_count * sizeof(*templ));
  wm_varying_geometry_residual_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 29;
  c.record_count = replay.record_count;
  c.derivative_evidence_hash = r->derivative_evidence_hash;
  for (uint32_t a = 0; a < replay.record_count; ++a) {
    const auto &kp = replay.records[a];
    if (!kp.gap_rate_certified || kp.composable)
      return INVALID;
    int di = deriv(i->derivatives, i->derivative_count, kp.kinematic_id,
                   kp.sensor_id, kp.contact_id),
        ti = trans(replay.asynchronous, kp.sensor_id, kp.contact_id),
        si = source(fi, kp.sensor_id, kp.contact_id);
    if (di < 0 || ti < 0 || si < 0)
      return INVALID;
    const auto &d = i->derivatives[di];
    const auto &t = replay.asynchronous.records[ti];
    double clo = r->horizon_time_s - t.elapsed_upper_s,
           chi = r->horizon_time_s - t.elapsed_lower_s;
    if (d.struct_size != sizeof(d) || d.abi_version != 29 ||
        !d.derivative_contract_id || !d.geometry_contract_id ||
        !d.provenance_hash ||
        d.provenance_hash != r->derivative_evidence_hash ||
        d.calibration_id != fi.records[si].calibration_id ||
        d.contact_frame != r->kinematic_request->horizon_contact_frame ||
        d.time_unit != 3 || d.acceleration_unit != 11 ||
        d.capture_epoch_role != 1 || !fin(d.derivative_lower_m_s2) ||
        !fin(d.derivative_upper_m_s2) ||
        d.derivative_lower_m_s2 > d.derivative_upper_m_s2 ||
        !fin(d.valid_from_s) || !fin(d.valid_until_s) ||
        d.valid_from_s > d.valid_until_s || d.valid_from_s > clo ||
        d.valid_until_s < r->horizon_time_s || chi > r->horizon_time_s)
      return INVALID;
    const wm_contact_point_kinematic_box *kb = nullptr;
    for (uint32_t k = 0; k < ki.kinematic_count; ++k)
      if (ki.kinematics[k].kinematic_id == kp.kinematic_id) {
        kb = &ki.kinematics[k];
        break;
      }
    if (!kb)
      return INVALID;
    double qlo, qhi;
    bool ez = kb->normal_lower[0] == 0 && kb->normal_upper[0] == 0 &&
              kb->normal_lower[1] == 0 && kb->normal_upper[1] == 0 &&
              kb->normal_lower[2] == 1 && kb->normal_upper[2] == 1,
         nd0 = true;
    for (uint32_t k = 0; k < 3; ++k)
      nd0 = nd0 && kb->normal_rate_lower_s_inv[k] == 0 &&
            kb->normal_rate_upper_s_inv[k] == 0;
    if (ez && nd0)
      qlo = qhi = 0;
    else {
      qlo = kp.gap_rate_lower_m_s - kp.point_velocity_upper_m_s[2];
      qhi = kp.gap_rate_upper_m_s - kp.point_velocity_lower_m_s[2];
    }
    auto &z = c.records[a];
    z.struct_size = sizeof(z);
    z.abi_version = 29;
    z.corrected = 1;
    z.derivative_contract_id = d.derivative_contract_id;
    z.geometry_contract_id = d.geometry_contract_id;
    z.kinematic_id = kp.kinematic_id;
    z.sensor_id = kp.sensor_id;
    z.contact_id = kp.contact_id;
    z.elapsed_lower_s = t.elapsed_lower_s;
    z.elapsed_upper_s = t.elapsed_upper_s;
    z.derivative_lower_m_s2 = d.derivative_lower_m_s2;
    z.derivative_upper_m_s2 = d.derivative_upper_m_s2;
    double qglo, qghi;
    mul(qlo, qhi, t.elapsed_lower_s, t.elapsed_upper_s, qglo, qghi);
    z.tangent_gap_lower_m = t.horizon_record.gap_lower_m + qglo;
    z.tangent_gap_upper_m = t.horizon_record.gap_upper_m + qghi;
    double d2lo = t.elapsed_lower_s * t.elapsed_lower_s,
           d2hi = t.elapsed_upper_s * t.elapsed_upper_s;
    mul(d.derivative_lower_m_s2, d.derivative_upper_m_s2, d2lo, d2hi,
        z.remainder_lower_m, z.remainder_upper_m);
    z.remainder_lower_m *= .5;
    z.remainder_upper_m *= .5;
    z.corrected_gap_lower_m = z.tangent_gap_lower_m + z.remainder_lower_m;
    z.corrected_gap_upper_m = z.tangent_gap_upper_m + z.remainder_upper_m;
    records[a] = t.horizon_record;
    records[a].valid = 1;
    records[a].gap_lower_m = z.corrected_gap_lower_m;
    records[a].gap_upper_m = z.corrected_gap_upper_m;
    for (uint32_t k = 0; k < fi.calibration_count; ++k)
      if (cal[k].sensor_id == d.sensor_id &&
          cal[k].calibration_id == d.calibration_id)
        cal[k].contact_frame = d.contact_frame;
    for (uint32_t k = 0; k < fi.template_count; ++k)
      if (templ[k].contact_id == d.contact_id)
        templ[k].contact_frame = d.contact_frame;
  }
  wm_contact_sensor_evidence_inputs next = fi;
  next.records = records;
  next.calibrations = cal;
  next.mode_templates = templ;
  wm_contact_sensor_evidence_certificate fc{};
  wm_contact_sensor_evidence_summary fs{};
  wm_compliant_contact_input tmp[WM_MAX_COUPLED_CONTACTS]{};
  rc = wm_fuse_contact_sensor_evidence(
      r->kinematic_request->frame_request->asynchronous_request->fusion_request,
      &next, &fc, tmp, cap, &fs);
  if (rc)
    return rc;
  c.fusion = fc;
  c.accepted = fc.accepted;
  wm_varying_geometry_residual_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 29;
  s.accepted = c.accepted;
  s.record_count = c.record_count;
  s.corrected_count = c.record_count;
  s.proposal_only = 1;
  s.derivative_evidence_hash = r->derivative_evidence_hash;
  *out = c;
  if (c.accepted)
    std::memcpy(fused, tmp, fi.contact_count * sizeof(*fused));
  *sum = s;
  return 0;
}
