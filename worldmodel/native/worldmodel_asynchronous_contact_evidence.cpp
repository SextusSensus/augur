#include "worldmodel_asynchronous_contact_evidence.h"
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
void product(double al, double au, double bl, double bu, double &lo,
             double &hi) {
  double x[4] = {al * bl, al * bu, au * bl, au * bu};
  lo = hi = x[0];
  for (int k = 1; k < 4; ++k) {
    lo = std::fmin(lo, x[k]);
    hi = std::fmax(hi, x[k]);
  }
}
int model(const wm_contact_transport_model *m, uint32_t n,
          const wm_contact_sensor_interval &r) {
  for (uint32_t k = 0; k < n; ++k)
    if (m[k].sensor_id == r.sensor_id &&
        m[k].calibration_id == r.calibration_id &&
        m[k].contact_id == r.contact_id)
      return (int)k;
  return -1;
}
int calibration(const wm_contact_calibration_entry *c, uint32_t n, uint64_t id,
                uint64_t sid) {
  for (uint32_t k = 0; k < n; ++k)
    if (c[k].calibration_id == id && c[k].sensor_id == sid)
      return (int)k;
  return -1;
}
} // namespace
extern "C" uint32_t wm_transport_and_fuse_asynchronous_contact_evidence(
    const wm_asynchronous_contact_evidence_request *r,
    const wm_asynchronous_contact_evidence_inputs *i,
    wm_asynchronous_contact_evidence_certificate *out,
    wm_compliant_contact_input *fused, uint32_t cap,
    wm_asynchronous_contact_evidence_summary *sum) {
  if (!r || !i || !out || !fused || !sum || !r->fusion_request ||
      !i->fusion_inputs || !i->models)
    return INVALID;
  const auto &fi = *i->fusion_inputs;
  if (r->struct_size != sizeof(*r) || r->abi_version != 25 ||
      r->time_unit != 3 || r->proposal_only != 1 ||
      r->reject_out_of_order != 1 || !fin(r->common_epoch_s) ||
      !fin(r->request_timestamp_s) ||
      r->request_timestamp_s < r->common_epoch_s || !fin(r->maximum_age_s) ||
      r->maximum_age_s < 0 || i->struct_size != sizeof(*i) ||
      i->abi_version != 25 || !i->model_count ||
      i->model_count != fi.record_count ||
      i->model_count > WM_MAX_CONTACT_SENSOR_RECORDS)
    return INVALID;
  if (cap < fi.contact_count)
    return CAPACITY;
  if (r->fusion_request->horizon_timestamp_s != r->common_epoch_s ||
      fi.struct_size != sizeof(fi) || fi.abi_version != 24 || !fi.records ||
      !fi.calibrations)
    return INVALID;
  if (ov(out, sizeof(*out), fused, sizeof(*fused) * cap) ||
      ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(fused, sizeof(*fused) * cap, sum, sizeof(*sum)))
    return ALIAS;
  auto alias = [&](const void *x, size_t z) {
    return ov(out, sizeof(*out), x, z) ||
           ov(fused, sizeof(*fused) * cap, x, z) || ov(sum, sizeof(*sum), x, z);
  };
  if (alias(r, sizeof(*r)) || alias(i, sizeof(*i)) ||
      alias(r->fusion_request, sizeof(*r->fusion_request)) ||
      alias(&fi, sizeof(fi)) ||
      alias(fi.records, sizeof(*fi.records) * fi.record_count) ||
      alias(i->models, sizeof(*i->models) * i->model_count))
    return ALIAS;
  for (uint32_t a = 0; a < i->model_count; ++a) {
    const auto &m = i->models[a];
    if (m.struct_size != sizeof(m) || m.abi_version != 25 || !m.sensor_id ||
        !m.calibration_id || !m.contact_id || !m.contact_frame ||
        m.acceleration_unit != 11 || !fin(m.arrival_timestamp_s) ||
        !fin(m.clock_error_bound_s) || m.clock_error_bound_s < 0 ||
        !fin(m.minimum_capture_timestamp_s))
      return INVALID;
    for (int k = 0; k < 3; ++k)
      if (!fin(m.acceleration_lower_m_s2[k]) ||
          !fin(m.acceleration_upper_m_s2[k]) ||
          m.acceleration_lower_m_s2[k] > m.acceleration_upper_m_s2[k])
        return INVALID;
    for (uint32_t b = 0; b < a; ++b)
      if (i->models[b].sensor_id == m.sensor_id &&
          i->models[b].calibration_id == m.calibration_id &&
          i->models[b].contact_id == m.contact_id)
        return INVALID;
  }
  wm_contact_sensor_interval records[WM_MAX_CONTACT_SENSOR_RECORDS]{};
  wm_asynchronous_contact_evidence_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = 25;
  c.record_count = fi.record_count;
  c.common_epoch_s = r->common_epoch_s;
  uint32_t transported = 0;
  uint64_t limiting = 0;
  for (uint32_t a = 0; a < fi.record_count; ++a) {
    const auto &x = fi.records[a];
    int mi = model(i->models, i->model_count, x);
    if (mi < 0)
      return INVALID;
    const auto &m = i->models[mi];
    if (m.contact_frame != x.contact_frame)
      return INVALID;
    double dl = r->common_epoch_s - x.timestamp_s - m.clock_error_bound_s,
           du = r->common_epoch_s - x.timestamp_s + m.clock_error_bound_s;
    int ci = calibration(fi.calibrations, fi.calibration_count,
                         x.calibration_id, x.sensor_id);
    bool ok = ci >= 0 && dl >= 0 && du >= dl && du <= r->maximum_age_s &&
              x.timestamp_s - m.clock_error_bound_s >=
                  m.minimum_capture_timestamp_s &&
              m.arrival_timestamp_s >= x.timestamp_s + m.clock_error_bound_s &&
              m.arrival_timestamp_s <= r->request_timestamp_s;
    if (ok) {
      const auto &cal = fi.calibrations[ci];
      ok = x.timestamp_s - m.clock_error_bound_s >= cal.valid_from_s &&
           x.timestamp_s + m.clock_error_bound_s <= cal.valid_until_s;
    }
    auto &z = c.records[a];
    z.struct_size = sizeof(z);
    z.abi_version = 25;
    z.sensor_id = x.sensor_id;
    z.calibration_id = x.calibration_id;
    z.contact_id = x.contact_id;
    z.elapsed_lower_s = dl;
    z.elapsed_upper_s = du;
    z.horizon_record = x;
    z.horizon_record.timestamp_s = r->common_epoch_s;
    if (ok) {
      double d2l = dl * dl, d2u = du * du;
      for (int k = 0; k < 3; ++k) {
        double al, au;
        product(m.acceleration_lower_m_s2[k], m.acceleration_upper_m_s2[k], dl,
                du, al, au);
        z.horizon_record.velocity_lower_m_s[k] = x.velocity_lower_m_s[k] + al;
        z.horizon_record.velocity_upper_m_s[k] = x.velocity_upper_m_s[k] + au;
      }
      double vl, vu, al, au;
      product(x.velocity_lower_m_s[2], x.velocity_upper_m_s[2], dl, du, vl, vu);
      product(m.acceleration_lower_m_s2[2], m.acceleration_upper_m_s2[2], d2l,
              d2u, al, au);
      z.horizon_record.gap_lower_m = x.gap_lower_m + vl + .5 * al;
      z.horizon_record.gap_upper_m = x.gap_upper_m + vu + .5 * au;
      z.transported = 1;
      records[a] = z.horizon_record;
      ++transported;
    } else {
      records[a] = z.horizon_record;
      records[a].valid = 0;
      if (!limiting)
        limiting = x.sensor_id;
    }
  }
  wm_contact_sensor_evidence_inputs next = fi;
  next.records = records;
  wm_contact_sensor_evidence_certificate fc{};
  wm_contact_sensor_evidence_summary fs{};
  wm_compliant_contact_input tmp[WM_MAX_COUPLED_CONTACTS]{};
  uint32_t rc = wm_fuse_contact_sensor_evidence(r->fusion_request, &next, &fc,
                                                tmp, cap, &fs);
  if (rc)
    return rc;
  c.fusion = fc;
  c.accepted = transported == fi.record_count && fc.accepted;
  wm_asynchronous_contact_evidence_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 25;
  s.accepted = c.accepted;
  s.record_count = fi.record_count;
  s.transported_count = transported;
  s.proposal_only = 1;
  s.limiting_sensor_id = limiting ? limiting : fs.limiting_contact_id;
  *out = c;
  if (c.accepted)
    std::memcpy(fused, tmp, fi.contact_count * sizeof(*fused));
  *sum = s;
  return 0;
}
