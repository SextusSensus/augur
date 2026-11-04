#include "worldmodel_geometry_gap_integration.h"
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
int contract(const wm_geometry_gap_contract *x, uint32_t n, uint64_t kid,
             uint64_t sid, uint64_t contact) {
  for (uint32_t k = 0; k < n; ++k)
    if (x[k].kinematic_id == kid && x[k].sensor_id == sid &&
        x[k].contact_id == contact)
      return (int)k;
  return -1;
}
int transported(const wm_asynchronous_contact_evidence_certificate &c,
                uint64_t sid, uint64_t contact) {
  for (uint32_t k = 0; k < c.record_count; ++k)
    if (c.records[k].sensor_id == sid && c.records[k].contact_id == contact)
      return (int)k;
  return -1;
}
int source_record(const wm_contact_sensor_evidence_inputs &f, uint64_t sid,
                  uint64_t contact) {
  for (uint32_t k = 0; k < f.record_count; ++k)
    if (f.records[k].sensor_id == sid && f.records[k].contact_id == contact)
      return (int)k;
  return -1;
}
} // namespace
extern "C" uint32_t
wm_integrate_geometry_gap_residual(const wm_geometry_gap_integration_request *r,
                                   const wm_geometry_gap_integration_inputs *i,
                                   wm_geometry_gap_integration_certificate *out,
                                   wm_compliant_contact_input *fused,
                                   uint32_t cap,
                                   wm_geometry_gap_integration_summary *sum) {
  if (!r || !i || !out || !fused || !sum || !r->kinematic_request ||
      !i->kinematic_inputs || !i->kinematic_certificate || !i->contracts)
    return INVALID;
  const auto &ki = *i->kinematic_inputs;
  if (!ki.frame_inputs || !ki.frame_inputs->asynchronous_inputs ||
      !ki.frame_inputs->asynchronous_inputs->fusion_inputs)
    return INVALID;
  const auto &fi = *ki.frame_inputs->asynchronous_inputs->fusion_inputs;
  if (r->struct_size != sizeof(*r) || r->abi_version != 28 ||
      r->proposal_only != 1 || !r->geometry_evidence_hash ||
      i->struct_size != sizeof(*i) || i->abi_version != 28 ||
      !i->contract_count || i->contract_count != fi.record_count ||
      i->contract_count > 32 || !fin(0.0))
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
      alias(r->kinematic_request, sizeof(*r->kinematic_request)) ||
      alias(&ki, sizeof(ki)) ||
      alias(i->kinematic_certificate, sizeof(*i->kinematic_certificate)) ||
      alias(i->contracts, sizeof(*i->contracts) * i->contract_count) ||
      alias(fi.records, sizeof(*fi.records) * fi.record_count))
    return ALIAS;
  wm_contact_point_kinematics_certificate replay{};
  wm_contact_point_kinematics_summary rs{};
  wm_compliant_contact_input unused[8]{};
  uint32_t rc = wm_apply_contact_point_kinematics(r->kinematic_request, &ki,
                                                  &replay, unused, cap, &rs);
  if (rc ||
      std::memcmp(&replay, i->kinematic_certificate, sizeof(replay)) != 0 ||
      replay.accepted || replay.record_count != fi.record_count)
    return INVALID;
  wm_contact_sensor_interval records[32]{};
  wm_contact_calibration_entry cal[32]{};
  wm_contact_mode_observation templ[8]{};
  std::memcpy(cal, fi.calibrations, fi.calibration_count * sizeof(*cal));
  std::memcpy(templ, fi.mode_templates, fi.template_count * sizeof(*templ));
  wm_geometry_gap_integration_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 28;
  c.record_count = fi.record_count;
  c.geometry_evidence_hash = r->geometry_evidence_hash;
  uint32_t corrected = 0;
  uint64_t limiting = 0;
  for (uint32_t a = 0; a < i->contract_count; ++a)
    for (uint32_t b = 0; b < a; ++b)
      if (i->contracts[a].contract_id == i->contracts[b].contract_id)
        return INVALID;
  for (uint32_t a = 0; a < replay.record_count; ++a) {
    const auto &kp = replay.records[a];
    if (!kp.gap_rate_certified || kp.composable)
      return INVALID;
    int ci = contract(i->contracts, i->contract_count, kp.kinematic_id,
                      kp.sensor_id, kp.contact_id),
        ti = transported(replay.asynchronous, kp.sensor_id, kp.contact_id),
        si = source_record(fi, kp.sensor_id, kp.contact_id);
    if (ci < 0 || ti < 0 || si < 0)
      return INVALID;
    const wm_contact_point_kinematic_box *kb = nullptr;
    for (uint32_t k = 0; k < ki.kinematic_count; ++k)
      if (ki.kinematics[k].kinematic_id == kp.kinematic_id) {
        kb = &ki.kinematics[k];
        break;
      }
    if (!kb)
      return INVALID;
    const auto &g = i->contracts[ci];
    if (g.struct_size != sizeof(g) || g.abi_version != 28 || !g.contract_id ||
        g.constant_residual_rate != 1 ||
        g.contact_frame != r->kinematic_request->horizon_contact_frame ||
        g.time_unit != 3 || g.velocity_unit != 10 ||
        g.calibration_id != fi.records[si].calibration_id)
      return INVALID;
    const auto &t = replay.asynchronous.records[ti];
    auto &z = c.records[a];
    z.struct_size = sizeof(z);
    z.abi_version = 28;
    z.corrected = 1;
    z.contract_id = g.contract_id;
    z.kinematic_id = kp.kinematic_id;
    z.sensor_id = kp.sensor_id;
    z.contact_id = kp.contact_id;
    z.elapsed_lower_s = t.elapsed_lower_s;
    z.elapsed_upper_s = t.elapsed_upper_s;
    const bool exact_ez =
        kb->normal_lower[0] == 0.0 && kb->normal_upper[0] == 0.0 &&
        kb->normal_lower[1] == 0.0 && kb->normal_upper[1] == 0.0 &&
        kb->normal_lower[2] == 1.0 && kb->normal_upper[2] == 1.0;
    bool zero_nd = true;
    for (uint32_t d = 0; d < 3; ++d)
      zero_nd = zero_nd && kb->normal_rate_lower_s_inv[d] == 0.0 &&
                kb->normal_rate_upper_s_inv[d] == 0.0;
    if (exact_ez && zero_nd) {
      z.residual_rate_lower_m_s = 0.0;
      z.residual_rate_upper_m_s = 0.0;
    } else {
      z.residual_rate_lower_m_s =
          kp.gap_rate_lower_m_s - kp.point_velocity_upper_m_s[2];
      z.residual_rate_upper_m_s =
          kp.gap_rate_upper_m_s - kp.point_velocity_lower_m_s[2];
    }
    mul(z.residual_rate_lower_m_s, z.residual_rate_upper_m_s, z.elapsed_lower_s,
        z.elapsed_upper_s, z.residual_gap_lower_m, z.residual_gap_upper_m);
    z.baseline_gap_lower_m = t.horizon_record.gap_lower_m;
    z.baseline_gap_upper_m = t.horizon_record.gap_upper_m;
    z.corrected_gap_lower_m = z.baseline_gap_lower_m + z.residual_gap_lower_m;
    z.corrected_gap_upper_m = z.baseline_gap_upper_m + z.residual_gap_upper_m;
    records[a] = t.horizon_record;
    records[a].valid = 1;
    records[a].gap_lower_m = z.corrected_gap_lower_m;
    records[a].gap_upper_m = z.corrected_gap_upper_m;
    ++corrected;
  }
  for (uint32_t a = 0; a < replay.record_count; ++a) {
    const auto &kp = replay.records[a];
    int ci = contract(i->contracts, i->contract_count, kp.kinematic_id,
                      kp.sensor_id, kp.contact_id);
    const auto &g = i->contracts[ci];
    for (uint32_t k = 0; k < fi.calibration_count; ++k)
      if (cal[k].sensor_id == kp.sensor_id &&
          cal[k].calibration_id == g.calibration_id)
        cal[k].contact_frame = g.contact_frame;
    for (uint32_t k = 0; k < fi.template_count; ++k)
      if (templ[k].contact_id == kp.contact_id)
        templ[k].contact_frame = g.contact_frame;
  }
  wm_contact_sensor_evidence_inputs next = fi;
  next.records = records;
  next.calibrations = cal;
  next.mode_templates = templ;
  wm_contact_sensor_evidence_certificate fc{};
  wm_contact_sensor_evidence_summary fs{};
  wm_compliant_contact_input tmp[8]{};
  rc = wm_fuse_contact_sensor_evidence(
      r->kinematic_request->frame_request->asynchronous_request->fusion_request,
      &next, &fc, tmp, cap, &fs);
  if (rc)
    return rc;
  c.fusion = fc;
  c.accepted = fc.accepted;
  wm_geometry_gap_integration_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 28;
  s.accepted = c.accepted;
  s.record_count = fi.record_count;
  s.corrected_count = corrected;
  s.proposal_only = 1;
  s.geometry_evidence_hash = r->geometry_evidence_hash;
  s.limiting_contract_id = limiting;
  *out = c;
  if (c.accepted)
    std::memcpy(fused, tmp, fi.contact_count * sizeof(*fused));
  *sum = s;
  return 0;
}
