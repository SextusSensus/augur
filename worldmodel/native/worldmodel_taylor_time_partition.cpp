#include "worldmodel_taylor_time_partition.h"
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
double clamp(double x, double lo, double hi) {
  return std::fmax(lo, std::fmin(x, hi));
}
int trans(const wm_asynchronous_contact_evidence_certificate &c, uint64_t sid,
          uint64_t contact) {
  for (uint32_t k = 0; k < c.record_count; ++k)
    if (c.records[k].sensor_id == sid && c.records[k].contact_id == contact)
      return (int)k;
  return -1;
}
int source(const wm_contact_sensor_evidence_inputs &f, uint64_t sid,
           uint64_t contact) {
  for (uint32_t k = 0; k < f.record_count; ++k)
    if (f.records[k].sensor_id == sid && f.records[k].contact_id == contact)
      return (int)k;
  return -1;
}
} // namespace
extern "C" uint32_t
wm_integrate_taylor_time_partition(const wm_taylor_time_partition_request *r,
                                   const wm_taylor_time_partition_inputs *i,
                                   wm_taylor_time_partition_certificate *out,
                                   wm_compliant_contact_input *fused,
                                   uint32_t cap,
                                   wm_taylor_time_partition_summary *sum) {
  if (!r || !i || !out || !fused || !sum || !r->kinematic_request ||
      !i->kinematic_inputs || !i->kinematic_certificate || !i->cells)
    return INVALID;
  const auto &ki = *i->kinematic_inputs;
  if (!ki.frame_inputs || !ki.frame_inputs->asynchronous_inputs ||
      !ki.frame_inputs->asynchronous_inputs->fusion_inputs)
    return INVALID;
  const auto &fi = *ki.frame_inputs->asynchronous_inputs->fusion_inputs;
  if (r->struct_size != sizeof(*r) || r->abi_version != 31 ||
      r->proposal_only != 1 || !r->partition_evidence_hash ||
      !fin(r->horizon_time_s) || i->struct_size != sizeof(*i) ||
      i->abi_version != 31 || !i->cell_count ||
      i->cell_count > WM_MAX_TAYLOR_TIME_CELLS)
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
      alias(i->cells, sizeof(*i->cells) * i->cell_count) ||
      alias(fi.records, sizeof(*fi.records) * fi.record_count))
    return ALIAS;
  wm_contact_point_kinematics_certificate replay{};
  wm_contact_point_kinematics_summary rs{};
  wm_compliant_contact_input unused[WM_MAX_COUPLED_CONTACTS]{};
  uint32_t rc = wm_apply_contact_point_kinematics(r->kinematic_request, &ki,
                                                  &replay, unused, cap, &rs);
  if (rc || memcmp(&replay, i->kinematic_certificate, sizeof(replay)) ||
      replay.accepted || replay.record_count != fi.record_count)
    return INVALID;
  for (uint32_t a = 0; a < i->cell_count; ++a)
    for (uint32_t b = 0; b < a; ++b)
      if (i->cells[a].cell_id == i->cells[b].cell_id)
        return INVALID;
  wm_contact_sensor_interval records[32]{};
  wm_contact_calibration_entry cal[32]{};
  wm_contact_mode_observation templ[WM_MAX_COUPLED_CONTACTS]{};
  memcpy(cal, fi.calibrations, fi.calibration_count * sizeof(*cal));
  memcpy(templ, fi.mode_templates, fi.template_count * sizeof(*templ));
  wm_taylor_time_partition_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 31;
  c.record_count = replay.record_count;
  c.partition_evidence_hash = r->partition_evidence_hash;
  for (uint32_t a = 0; a < replay.record_count; ++a) {
    const auto &kp = replay.records[a];
    if (!kp.gap_rate_certified || kp.composable)
      return INVALID;
    int ti = trans(replay.asynchronous, kp.sensor_id, kp.contact_id),
        si = source(fi, kp.sensor_id, kp.contact_id);
    if (ti < 0 || si < 0)
      return INVALID;
    const auto &t = replay.asynchronous.records[ti];
    double cursor = 0, ilo = 0, ihi = 0;
    uint32_t count = 0;
    uint64_t pid = 0;
    for (uint32_t order = 0;; ++order) {
      int found = -1;
      for (uint32_t k = 0; k < i->cell_count; ++k)
        if (i->cells[k].kinematic_id == kp.kinematic_id &&
            i->cells[k].sensor_id == kp.sensor_id &&
            i->cells[k].contact_id == kp.contact_id &&
            i->cells[k].cell_order == order) {
          if (found >= 0)
            return INVALID;
          found = (int)k;
        }
      if (found < 0)
        break;
      const auto &x = i->cells[found];
      if (!count)
        pid = x.partition_id;
      if (x.struct_size != sizeof(x) || x.abi_version != 31 || !x.cell_id ||
          !x.partition_id || x.partition_id != pid ||
          x.provenance_hash != r->partition_evidence_hash ||
          x.calibration_id != fi.records[si].calibration_id ||
          x.contact_frame != r->kinematic_request->horizon_contact_frame ||
          x.time_unit != 3 || x.velocity_unit != 10 ||
          x.acceleration_unit != 11 || x.jerk_unit != 13 ||
          !fin(x.age_start_s) || !fin(x.age_end_s) || x.age_start_s != cursor ||
          x.age_end_s <= x.age_start_s || !fin(x.residual_lower_m_s) ||
          !fin(x.residual_upper_m_s) || !fin(x.derivative_lower_m_s2) ||
          !fin(x.derivative_upper_m_s2) || !fin(x.curvature_lower_m_s3) ||
          !fin(x.curvature_upper_m_s3) ||
          x.residual_lower_m_s > x.residual_upper_m_s ||
          x.derivative_lower_m_s2 > x.derivative_upper_m_s2 ||
          x.curvature_lower_m_s3 > x.curvature_upper_m_s3 ||
          !fin(x.valid_from_s) || !fin(x.valid_until_s) ||
          x.valid_from_s > x.valid_until_s ||
          x.valid_from_s >
              r->horizon_time_s - t.elapsed_upper_s + x.age_start_s ||
          x.valid_until_s < r->horizon_time_s - t.elapsed_lower_s)
        return INVALID;
      double w = x.age_end_s - x.age_start_s,
             hlo = clamp(t.elapsed_lower_s - x.age_start_s, 0, w),
             hhi = clamp(t.elapsed_upper_s - x.age_start_s, 0, w), ql, qu, jl,
             ju, kl, ku;
      mul(x.residual_lower_m_s, x.residual_upper_m_s, hlo, hhi, ql, qu);
      mul(x.derivative_lower_m_s2, x.derivative_upper_m_s2, hlo * hlo,
          hhi * hhi, jl, ju);
      mul(x.curvature_lower_m_s3, x.curvature_upper_m_s3, hlo * hlo * hlo,
          hhi * hhi * hhi, kl, ku);
      ilo += ql + jl / 2 + kl / 6;
      ihi += qu + ju / 2 + ku / 6;
      cursor = x.age_end_s;
      ++count;
    }
    if (!count || cursor < t.elapsed_upper_s)
      return INVALID;
    for (uint32_t k = 0; k < i->cell_count; ++k)
      if (i->cells[k].kinematic_id == kp.kinematic_id &&
          i->cells[k].sensor_id == kp.sensor_id &&
          i->cells[k].contact_id == kp.contact_id &&
          i->cells[k].cell_order >= count)
        return INVALID;
    auto &z = c.records[a];
    z.struct_size = sizeof(z);
    z.abi_version = 31;
    z.corrected = 1;
    z.cell_count = count;
    z.partition_id = pid;
    z.kinematic_id = kp.kinematic_id;
    z.sensor_id = kp.sensor_id;
    z.contact_id = kp.contact_id;
    z.elapsed_lower_s = t.elapsed_lower_s;
    z.elapsed_upper_s = t.elapsed_upper_s;
    z.increment_lower_m = ilo;
    z.increment_upper_m = ihi;
    z.baseline_gap_lower_m = t.horizon_record.gap_lower_m;
    z.baseline_gap_upper_m = t.horizon_record.gap_upper_m;
    z.corrected_gap_lower_m = z.baseline_gap_lower_m + ilo;
    z.corrected_gap_upper_m = z.baseline_gap_upper_m + ihi;
    records[a] = t.horizon_record;
    records[a].valid = 1;
    records[a].gap_lower_m = z.corrected_gap_lower_m;
    records[a].gap_upper_m = z.corrected_gap_upper_m;
    for (uint32_t k = 0; k < fi.calibration_count; ++k)
      if (cal[k].sensor_id == kp.sensor_id &&
          cal[k].calibration_id == fi.records[si].calibration_id)
        cal[k].contact_frame = r->kinematic_request->horizon_contact_frame;
    for (uint32_t k = 0; k < fi.template_count; ++k)
      if (templ[k].contact_id == kp.contact_id)
        templ[k].contact_frame = r->kinematic_request->horizon_contact_frame;
  }
  for (uint32_t k = 0; k < i->cell_count; ++k) {
    bool used = false;
    for (uint32_t a = 0; a < replay.record_count; ++a)
      used =
          used || (i->cells[k].kinematic_id == replay.records[a].kinematic_id &&
                   i->cells[k].sensor_id == replay.records[a].sensor_id &&
                   i->cells[k].contact_id == replay.records[a].contact_id);
    if (!used)
      return INVALID;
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
  wm_taylor_time_partition_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 31;
  s.accepted = c.accepted;
  s.record_count = c.record_count;
  s.cell_count = i->cell_count;
  s.proposal_only = 1;
  s.partition_evidence_hash = r->partition_evidence_hash;
  *out = c;
  if (c.accepted)
    memcpy(fused, tmp, fi.contact_count * sizeof(*fused));
  *sum = s;
  return 0;
}
