#include "worldmodel_rotating_contact_frame_evidence.h"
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
int tf(const wm_contact_frame_transport *t, uint32_t n,
       const wm_contact_sensor_interval &r) {
  for (uint32_t k = 0; k < n; ++k)
    if (t[k].sensor_id == r.sensor_id &&
        t[k].calibration_id == r.calibration_id &&
        t[k].contact_id == r.contact_id)
      return (int)k;
  return -1;
}
bool rot(const double *R, double tol) {
  double e = 0, det = R[0] * (R[4] * R[8] - R[5] * R[7]) -
                      R[1] * (R[3] * R[8] - R[5] * R[6]) +
                      R[2] * (R[3] * R[7] - R[4] * R[6]);
  for (int i = 0; i < 3; ++i)
    for (int j = 0; j < 3; ++j) {
      double x = 0;
      for (int k = 0; k < 3; ++k)
        x += R[3 * k + i] * R[3 * k + j];
      e = std::fmax(e, std::fabs(x - (i == j)));
    }
  return e <= tol && std::fabs(det - 1) <= tol;
}
void box(const double *R, double theta, const double *lo, const double *hi,
         double *outlo, double *outhi, double &rem) {
  double c[3], rad[3], M2 = 0;
  for (int j = 0; j < 3; ++j) {
    c[j] = .5 * (lo[j] + hi[j]);
    rad[j] = .5 * (hi[j] - lo[j]);
    double m = std::fmax(std::fabs(lo[j]), std::fabs(hi[j]));
    M2 += m * m;
  }
  rem = 2 * std::sin(.5 * theta) * std::sqrt(M2);
  for (int a = 0; a < 3; ++a) {
    double z = 0, q = 0;
    for (int b = 0; b < 3; ++b) {
      z += R[3 * a + b] * c[b];
      q += std::fabs(R[3 * a + b]) * rad[b];
    }
    outlo[a] = z - q - rem;
    outhi[a] = z + q + rem;
  }
}
} // namespace
extern "C" uint32_t wm_enclose_contact_records_in_horizon_frame(
    const wm_rotating_contact_frame_request *r,
    const wm_rotating_contact_frame_inputs *i, wm_contact_sensor_interval *rec,
    uint32_t rec_cap, wm_contact_transport_model *models, uint32_t model_cap,
    wm_contact_calibration_entry *cal, uint32_t cal_cap,
    wm_contact_mode_observation *templ, uint32_t templ_cap,
    wm_rotated_interval_result *results, uint32_t result_cap) {
  if (!r || !i || !rec || !models || !cal || !templ || !results ||
      !i->asynchronous_inputs || !i->transforms)
    return INVALID;
  const auto &ai = *i->asynchronous_inputs;
  if (!ai.fusion_inputs || !ai.models)
    return INVALID;
  const auto &fi = *ai.fusion_inputs;
  if (r->struct_size != sizeof(*r) || r->abi_version != 26 ||
      !r->horizon_contact_frame || i->struct_size != sizeof(*i) ||
      i->abi_version != 26 || i->transform_count != fi.record_count)
    return INVALID;
  if (rec_cap < fi.record_count || model_cap < ai.model_count ||
      cal_cap < fi.calibration_count || templ_cap < fi.template_count ||
      result_cap < fi.record_count)
    return CAPACITY;
  wm_contact_sensor_interval tr[32]{};
  wm_contact_transport_model tm[32]{};
  wm_contact_calibration_entry tc[32]{};
  wm_contact_mode_observation tt[8]{};
  wm_rotated_interval_result to[32]{};
  std::memcpy(tm, ai.models, ai.model_count * sizeof(*tm));
  std::memcpy(tc, fi.calibrations, fi.calibration_count * sizeof(*tc));
  std::memcpy(tt, fi.mode_templates, fi.template_count * sizeof(*tt));
  for (uint32_t a = 0; a < fi.record_count; ++a) {
    const auto &x = fi.records[a];
    int z = tf(i->transforms, i->transform_count, x);
    if (z < 0)
      return INVALID;
    const auto &T = i->transforms[z];
    if (T.capture_frame != x.contact_frame ||
        T.horizon_frame != r->horizon_contact_frame ||
        !rot(T.nominal_capture_to_horizon, T.rotation_tolerance))
      return INVALID;
    tr[a] = x;
    double rem = 0;
    box(T.nominal_capture_to_horizon, T.angular_error_bound_rad,
        x.velocity_lower_m_s, x.velocity_upper_m_s, tr[a].velocity_lower_m_s,
        tr[a].velocity_upper_m_s, rem);
    tr[a].contact_frame = T.horizon_frame;
    for (uint32_t k = 0; k < ai.model_count; ++k)
      if (tm[k].sensor_id == x.sensor_id &&
          tm[k].calibration_id == x.calibration_id &&
          tm[k].contact_id == x.contact_id)
        tm[k].contact_frame = T.horizon_frame;
    for (uint32_t k = 0; k < fi.calibration_count; ++k)
      if (tc[k].sensor_id == x.sensor_id &&
          tc[k].calibration_id == x.calibration_id)
        tc[k].contact_frame = T.horizon_frame;
    for (uint32_t k = 0; k < fi.template_count; ++k)
      if (tt[k].contact_id == x.contact_id)
        tt[k].contact_frame = T.horizon_frame;
    to[a].struct_size = sizeof(to[a]);
    to[a].abi_version = 26;
    to[a].rotated = 1;
    to[a].transform_id = T.transform_id;
    to[a].sensor_id = x.sensor_id;
    to[a].contact_id = x.contact_id;
    to[a].angular_remainder_m_s = rem;
    to[a].horizon_frame_record = tr[a];
  }
  std::memcpy(rec, tr, fi.record_count * sizeof(*rec));
  std::memcpy(models, tm, ai.model_count * sizeof(*models));
  std::memcpy(cal, tc, fi.calibration_count * sizeof(*cal));
  std::memcpy(templ, tt, fi.template_count * sizeof(*templ));
  std::memcpy(results, to, fi.record_count * sizeof(*results));
  return 0;
}
extern "C" uint32_t wm_rotate_transport_and_fuse_contact_evidence(
    const wm_rotating_contact_frame_request *r,
    const wm_rotating_contact_frame_inputs *i,
    wm_rotating_contact_frame_certificate *out,
    wm_compliant_contact_input *fused, uint32_t cap,
    wm_rotating_contact_frame_summary *sum) {
  if (!r || !i || !out || !fused || !sum || !r->asynchronous_request ||
      !i->asynchronous_inputs || !i->transforms)
    return INVALID;
  const auto &ai = *i->asynchronous_inputs;
  if (!ai.fusion_inputs)
    return INVALID;
  const auto &fi = *ai.fusion_inputs;
  if (r->struct_size != sizeof(*r) || r->abi_version != 26 ||
      r->proposal_only != 1 || !r->horizon_contact_frame ||
      !r->frame_evidence_hash || i->struct_size != sizeof(*i) ||
      i->abi_version != 26 || !i->transform_count ||
      i->transform_count != fi.record_count || i->transform_count > 32)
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
      alias(r->asynchronous_request, sizeof(*r->asynchronous_request)) ||
      alias(&ai, sizeof(ai)) || alias(&fi, sizeof(fi)) ||
      alias(i->transforms, sizeof(*i->transforms) * i->transform_count) ||
      alias(fi.records, sizeof(*fi.records) * fi.record_count) ||
      alias(ai.models, sizeof(*ai.models) * ai.model_count) ||
      alias(fi.calibrations, sizeof(*fi.calibrations) * fi.calibration_count) ||
      alias(fi.mode_templates, sizeof(*fi.mode_templates) * fi.template_count))
    return ALIAS;
  wm_contact_sensor_interval rec[32]{};
  wm_contact_transport_model models[32]{};
  wm_contact_calibration_entry cal[32]{};
  wm_contact_mode_observation templ[8]{};
  std::memcpy(models, ai.models, ai.model_count * sizeof(*models));
  std::memcpy(cal, fi.calibrations, fi.calibration_count * sizeof(*cal));
  std::memcpy(templ, fi.mode_templates, fi.template_count * sizeof(*templ));
  wm_rotating_contact_frame_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 26;
  c.record_count = fi.record_count;
  c.frame_evidence_hash = r->frame_evidence_hash;
  uint32_t nr = 0;
  for (uint32_t a = 0; a < i->transform_count; ++a)
    if (i->transforms[a].horizon_frame != r->horizon_contact_frame)
      return INVALID;
  for (uint32_t a = 0; a < fi.record_count; ++a) {
    const auto &x = fi.records[a];
    int z = tf(i->transforms, i->transform_count, x);
    if (z < 0)
      return INVALID;
    const auto &T = i->transforms[z];
    if (T.struct_size != sizeof(T) || T.abi_version != 26 || !T.transform_id ||
        T.capture_frame != x.contact_frame || !T.horizon_frame ||
        T.same_physical_normal != 1 || T.angle_unit != 2 ||
        !fin(T.angular_error_bound_rad) || T.angular_error_bound_rad < 0 ||
        T.angular_error_bound_rad > 3.14159265358979323846 ||
        !fin(T.rotation_tolerance) || T.rotation_tolerance <= 0 ||
        !rot(T.nominal_capture_to_horizon, T.rotation_tolerance))
      return INVALID;
    for (uint32_t b = 0; b < a; ++b)
      if (i->transforms[b].transform_id == T.transform_id)
        return INVALID;
    rec[a] = x;
    double rem = 0;
    box(T.nominal_capture_to_horizon, T.angular_error_bound_rad,
        x.velocity_lower_m_s, x.velocity_upper_m_s, rec[a].velocity_lower_m_s,
        rec[a].velocity_upper_m_s, rem);
    rec[a].contact_frame = T.horizon_frame;
    for (uint32_t k = 0; k < ai.model_count; ++k)
      if (models[k].sensor_id == x.sensor_id &&
          models[k].calibration_id == x.calibration_id &&
          models[k].contact_id == x.contact_id)
        models[k].contact_frame = T.horizon_frame;
    for (uint32_t k = 0; k < fi.calibration_count; ++k)
      if (cal[k].sensor_id == x.sensor_id &&
          cal[k].calibration_id == x.calibration_id)
        cal[k].contact_frame = T.horizon_frame;
    for (uint32_t k = 0; k < fi.template_count; ++k)
      if (templ[k].contact_id == x.contact_id)
        templ[k].contact_frame = T.horizon_frame;
    auto &o = c.records[a];
    o.struct_size = sizeof(o);
    o.abi_version = 26;
    o.rotated = 1;
    o.transform_id = T.transform_id;
    o.sensor_id = x.sensor_id;
    o.contact_id = x.contact_id;
    o.angular_remainder_m_s = rem;
    o.horizon_frame_record = rec[a];
    ++nr;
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
  uint32_t rc = wm_transport_and_fuse_asynchronous_contact_evidence(
      r->asynchronous_request, &ai2, &ac, tmp, cap, &as);
  if (rc)
    return rc;
  c.asynchronous = ac;
  c.accepted = ac.accepted;
  wm_rotating_contact_frame_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 26;
  s.accepted = c.accepted;
  s.record_count = fi.record_count;
  s.rotated_count = nr;
  s.proposal_only = 1;
  s.frame_evidence_hash = r->frame_evidence_hash;
  *out = c;
  if (c.accepted)
    std::memcpy(fused, tmp, fi.contact_count * sizeof(*fused));
  *sum = s;
  return 0;
}
