#include "worldmodel_calibrated_axis_transform.h"
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>
#include <limits>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
double down(double x) {
  return std::nextafter(x, -std::numeric_limits<double>::infinity());
}
double up(double x) {
  return std::nextafter(x, std::numeric_limits<double>::infinity());
}
thread_local wm_embodiment_axis_mapping_certificate mapping_scratch;
thread_local wm_calibrated_axis_transform_certificate certificate_scratch;
} // namespace
extern "C" uint32_t wm_validate_calibrated_axis_transform(
    const wm_calibrated_axis_transform_request *r,
    const wm_calibrated_axis_transform_inputs *i,
    wm_calibrated_axis_transform_certificate *out,
    wm_calibrated_axis_transform_summary *sum) {
  if (!r || !i || !out || !sum || !r->mapping_request || !i->mapping_inputs ||
      !i->mapping_certificate || (!i->calibrations && i->calibration_count))
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(out, sizeof(*out), r, sizeof(*r)) ||
      ov(out, sizeof(*out), i, sizeof(*i)) ||
      ov(out, sizeof(*out), r->mapping_request, sizeof(*r->mapping_request)) ||
      ov(out, sizeof(*out), i->mapping_inputs, sizeof(*i->mapping_inputs)) ||
      ov(out, sizeof(*out), i->mapping_certificate,
         sizeof(*i->mapping_certificate)) ||
      ov(out, sizeof(*out), i->calibrations,
         sizeof(*i->calibrations) * i->calibration_count))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 57 ||
      r->proposal_only != 1 || !r->calibration_revision ||
      !r->calibration_evidence_hash || !r->calibration_set_id ||
      !r->calibration_provenance_hash || !r->embodiment_id || !r->schema_id ||
      i->struct_size != sizeof(*i) || i->abi_version != 57 ||
      i->calibration_count > WM_MAX_ACTION_INTENT_AXES)
    return INVALID;
  auto &base = mapping_scratch;
  std::memset(&base, 0, sizeof(base));
  wm_embodiment_axis_mapping_summary ms{};
  uint32_t rc = wm_validate_embodiment_axis_mapping(
      r->mapping_request, i->mapping_inputs, &base, &ms);
  if (rc || std::memcmp(&base, i->mapping_certificate, sizeof(base)))
    return INVALID;
  auto &c = certificate_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 57;
  c.accepted = base.accepted;
  c.dimension = base.dimension;
  c.calibration_revision = r->calibration_revision;
  c.calibration_evidence_hash = r->calibration_evidence_hash;
  c.calibration_set_id = r->calibration_set_id;
  c.calibration_provenance_hash = r->calibration_provenance_hash;
  c.embodiment_id = r->embodiment_id;
  c.schema_id = r->schema_id;
  c.candidate_id = base.candidate_id;
  c.action_space_id = base.action_space_id;
  c.mapping = base;
  wm_calibrated_axis_transform_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 57;
  s.accepted = c.accepted;
  s.proposal_only = 1;
  s.dimension = c.dimension;
  s.calibration_revision = c.calibration_revision;
  s.calibration_evidence_hash = c.calibration_evidence_hash;
  s.calibration_set_id = c.calibration_set_id;
  s.calibration_provenance_hash = c.calibration_provenance_hash;
  s.embodiment_id = c.embodiment_id;
  s.schema_id = c.schema_id;
  s.candidate_id = c.candidate_id;
  s.action_space_id = c.action_space_id;
  if (!base.valid) {
    if (i->calibration_count)
      return INVALID;
    c.status = WM_CALIBRATED_AXIS_ABSTAINED;
    c.abstained = 1;
    s.status = c.status;
    s.abstained = 1;
    *out = c;
    *sum = s;
    return 0;
  }
  if (r->embodiment_id != base.embodiment_id ||
      r->schema_id != base.schema_id || i->calibration_count != base.dimension)
    return INVALID;
  bool contained = true;
  for (uint32_t a = 0; a < i->calibration_count; ++a) {
    const auto &z = i->calibrations[a];
    if (z.struct_size != sizeof(z) || z.abi_version != 57 || !z.channel_id ||
        !std::isfinite(z.scale_lower) || !std::isfinite(z.scale_upper) ||
        !std::isfinite(z.offset_lower) || !std::isfinite(z.offset_upper) ||
        z.scale_lower > z.scale_upper || z.offset_lower > z.offset_upper)
      return INVALID;
    uint32_t k = base.dimension;
    for (uint32_t q = 0; q < base.dimension; ++q)
      if (base.channel_ids[q] == z.channel_id) {
        k = q;
        break;
      }
    if (k == base.dimension)
      return INVALID;
    for (uint32_t b = 0; b < a; ++b)
      if (i->calibrations[b].channel_id == z.channel_id)
        return INVALID;
    double x = base.values[k], p0 = z.scale_lower * x, p1 = z.scale_upper * x;
    if (!std::isfinite(p0) || !std::isfinite(p1))
      return INVALID;
    double lo = std::min(p0, p1) + z.offset_lower,
           hi = std::max(p0, p1) + z.offset_upper;
    if (!std::isfinite(lo) || !std::isfinite(hi))
      return INVALID;
    c.channel_ids[k] = z.channel_id;
    c.calibrated_lower[k] = down(lo);
    c.calibrated_upper[k] = up(hi);
    c.channel_lower_limits[k] = base.lower_limits[k];
    c.channel_upper_limits[k] = base.upper_limits[k];
    if (c.calibrated_lower[k] < c.channel_lower_limits[k] ||
        c.calibrated_upper[k] > c.channel_upper_limits[k])
      contained = false;
  }
  if (contained) {
    c.status = WM_CALIBRATED_AXIS_VALID;
    c.valid = 1;
    s.status = c.status;
    s.valid = 1;
  } else {
    c.status = WM_CALIBRATED_AXIS_ABSTAINED;
    c.abstained = 1;
    c.candidate_id = 0;
    s.status = c.status;
    s.abstained = 1;
    s.candidate_id = 0;
  }
  *out = c;
  *sum = s;
  return 0;
}
