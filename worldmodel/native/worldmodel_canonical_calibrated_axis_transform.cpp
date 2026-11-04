#include "worldmodel_canonical_calibrated_axis_transform.h"
#include <cmath>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, CAPACITY = 2;
thread_local unsigned char
    scratch[WM_MAX_CANONICAL_CALIBRATED_AXIS_TRANSFORM_BYTES];
thread_local wm_canonical_calibrated_axis_transform_certificate decoded;
thread_local wm_calibrated_axis_transform_certificate resolved;
uint64_t bits(double x) {
  uint64_t v;
  std::memcpy(&v, &x, 8);
  return v;
}
double dbl(uint64_t v) {
  double x;
  std::memcpy(&x, &v, 8);
  return x;
}
void u32(unsigned char *&p, uint32_t v) {
  for (unsigned k = 0; k < 4; ++k)
    *p++ = (unsigned char)(v >> (8 * k));
}
void u64(unsigned char *&p, uint64_t v) {
  for (unsigned k = 0; k < 8; ++k)
    *p++ = (unsigned char)(v >> (8 * k));
}
bool r32(const unsigned char *&p, const unsigned char *e, uint32_t &v) {
  if ((size_t)(e - p) < 4)
    return false;
  v = 0;
  for (unsigned k = 0; k < 4; ++k)
    v |= (uint32_t)*p++ << (8 * k);
  return true;
}
bool r64(const unsigned char *&p, const unsigned char *e, uint64_t &v) {
  if ((size_t)(e - p) < 8)
    return false;
  v = 0;
  for (unsigned k = 0; k < 8; ++k)
    v |= (uint64_t)*p++ << (8 * k);
  return true;
}
size_t size(uint32_t d) { return 120 + (size_t)d * 40; }
bool arrays(uint32_t d, const uint64_t *ch, const double *lo, const double *hi,
            const double *ll, const double *ul, bool inactive,
            bool &contained) {
  contained = true;
  for (uint32_t k = 0; k < d; ++k) {
    if (!ch[k] || !std::isfinite(lo[k]) || !std::isfinite(hi[k]) ||
        !std::isfinite(ll[k]) || !std::isfinite(ul[k]) || lo[k] > hi[k] ||
        ll[k] > ul[k])
      return false;
    for (uint32_t j = 0; j < k; ++j)
      if (ch[j] == ch[k])
        return false;
    if (lo[k] < ll[k] || hi[k] > ul[k])
      contained = false;
  }
  if (inactive)
    for (uint32_t k = d; k < 32; ++k)
      if (ch[k] || bits(lo[k]) || bits(hi[k]) || bits(ll[k]) || bits(ul[k]))
        return false;
  return true;
}
bool state(uint32_t s, uint32_t valid, uint32_t abst, uint32_t d,
           uint64_t candidate, bool contained, bool childvalid) {
  if (s == WM_CALIBRATED_AXIS_VALID)
    return valid == 1 && !abst && d && candidate && contained && childvalid;
  if (s == WM_CALIBRATED_AXIS_ABSTAINED) {
    if (valid || abst != 1 || candidate)
      return false;
    return childvalid ? d && !contained : d == 0;
  }
  return false;
}
bool native(const wm_calibrated_axis_transform_certificate &c,
            uint64_t &digest) {
  bool contained = false;
  if (c.struct_size != sizeof(c) || c.abi_version != 57 || c.accepted != 1 ||
      !c.calibration_revision || !c.calibration_evidence_hash ||
      !c.calibration_set_id || !c.calibration_provenance_hash ||
      !c.embodiment_id || !c.schema_id || !c.action_space_id ||
      c.dimension > 32 ||
      !arrays(c.dimension, c.channel_ids, c.calibrated_lower,
              c.calibrated_upper, c.channel_lower_limits,
              c.channel_upper_limits, true, contained) ||
      wm_digest_canonical_embodiment_axis_mapping(&c.mapping, &digest))
    return false;
  if (c.accepted != c.mapping.accepted || c.dimension != c.mapping.dimension ||
      c.embodiment_id != c.mapping.embodiment_id ||
      c.schema_id != c.mapping.schema_id ||
      c.action_space_id != c.mapping.action_space_id)
    return false;
  for (uint32_t k = 0; k < c.dimension; ++k)
    if (c.channel_ids[k] != c.mapping.channel_ids[k] ||
        bits(c.channel_lower_limits[k]) != bits(c.mapping.lower_limits[k]) ||
        bits(c.channel_upper_limits[k]) != bits(c.mapping.upper_limits[k]))
      return false;
  return state(c.status, c.valid, c.abstained, c.dimension, c.candidate_id,
               contained, c.mapping.valid != 0) &&
         (!c.valid || c.candidate_id == c.mapping.candidate_id);
}
bool portable(const wm_canonical_calibrated_axis_transform_certificate &c) {
  bool contained = false;
  if (c.struct_size != sizeof(c) || c.abi_version != 77 || c.accepted != 1 ||
      !c.calibration_revision || c.reserved0 || c.child_kind != 7 ||
      c.child_logical_abi != 56 || c.child_canonical_abi != 76 ||
      !c.child_digest || !c.calibration_evidence_hash ||
      !c.calibration_set_id || !c.calibration_provenance_hash ||
      !c.embodiment_id || !c.schema_id || !c.action_space_id ||
      c.dimension > 32 ||
      !arrays(c.dimension, c.channel_ids, c.calibrated_lower,
              c.calibrated_upper, c.channel_lower_limits,
              c.channel_upper_limits, true, contained))
    return false;
  return c.status == WM_CALIBRATED_AXIS_VALID
             ? c.valid == 1 && !c.abstained && c.dimension && c.candidate_id &&
                   contained
             : c.status == WM_CALIBRATED_AXIS_ABSTAINED && !c.valid &&
                   c.abstained == 1 && !c.candidate_id;
}
void encode(const wm_calibrated_axis_transform_certificate &c, uint64_t child,
            unsigned char *out) {
  auto *p = out;
  *p++ = 'W';
  *p++ = 'M';
  *p++ = 'C';
  *p++ = 'T';
  u32(p, 1);
  u32(p, WM_CANONICAL_BYTE_ORDER_MARKER);
  u32(p, (uint32_t)size(c.dimension));
  u32(p, c.accepted);
  u32(p, c.status);
  u32(p, c.valid);
  u32(p, c.abstained);
  u32(p, c.dimension);
  u32(p, c.calibration_revision);
  u64(p, c.calibration_evidence_hash);
  u64(p, c.calibration_set_id);
  u64(p, c.calibration_provenance_hash);
  u64(p, c.embodiment_id);
  u64(p, c.schema_id);
  u64(p, c.candidate_id);
  u64(p, c.action_space_id);
  u32(p, 7);
  u32(p, 56);
  u32(p, 76);
  u32(p, 0);
  u64(p, child);
  for (uint32_t k = 0; k < c.dimension; ++k) {
    u64(p, c.channel_ids[k]);
    u64(p, bits(c.calibrated_lower[k]));
    u64(p, bits(c.calibrated_upper[k]));
    u64(p, bits(c.channel_lower_limits[k]));
    u64(p, bits(c.channel_upper_limits[k]));
  }
}
} // namespace
extern "C" uint32_t wm_canonical_calibrated_axis_transform_size(
    const wm_calibrated_axis_transform_certificate *c, size_t *out) {
  uint64_t d = 0;
  if (!c || !out || !native(*c, d))
    return INVALID;
  *out = size(c->dimension);
  return 0;
}
extern "C" uint32_t wm_encode_canonical_calibrated_axis_transform(
    const wm_calibrated_axis_transform_certificate *c, unsigned char *out,
    size_t cap, size_t *written) {
  uint64_t child = 0;
  if (!c || !out || !written || !native(*c, child))
    return INVALID;
  size_t n = size(c->dimension);
  if (cap < n)
    return CAPACITY;
  encode(*c, child, scratch);
  std::memcpy(out, scratch, n);
  *written = n;
  return 0;
}
extern "C" uint32_t wm_decode_canonical_calibrated_axis_transform(
    const unsigned char *in, size_t n,
    wm_canonical_calibrated_axis_transform_certificate *out) {
  if (!in || !out || n < 120 || n > 1400)
    return INVALID;
  const auto *p = in, *e = in + n;
  if (*p++ != 'W' || *p++ != 'M' || *p++ != 'C' || *p++ != 'T')
    return INVALID;
  uint32_t schema = 0, order = 0, length = 0;
  if (!r32(p, e, schema) || !r32(p, e, order) || !r32(p, e, length) ||
      schema != 1 || order != WM_CANONICAL_BYTE_ORDER_MARKER || length != n)
    return INVALID;
  auto &c = decoded;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 77;
  if (!r32(p, e, c.accepted) || !r32(p, e, c.status) || !r32(p, e, c.valid) ||
      !r32(p, e, c.abstained) || !r32(p, e, c.dimension) ||
      !r32(p, e, c.calibration_revision) ||
      !r64(p, e, c.calibration_evidence_hash) ||
      !r64(p, e, c.calibration_set_id) ||
      !r64(p, e, c.calibration_provenance_hash) ||
      !r64(p, e, c.embodiment_id) || !r64(p, e, c.schema_id) ||
      !r64(p, e, c.candidate_id) || !r64(p, e, c.action_space_id) ||
      !r32(p, e, c.child_kind) || !r32(p, e, c.child_logical_abi) ||
      !r32(p, e, c.child_canonical_abi) || !r32(p, e, c.reserved0) ||
      !r64(p, e, c.child_digest) || n != size(c.dimension))
    return INVALID;
  for (uint32_t k = 0; k < c.dimension; ++k) {
    uint64_t lo = 0, hi = 0, ll = 0, ul = 0;
    if (!r64(p, e, c.channel_ids[k]) || !r64(p, e, lo) || !r64(p, e, hi) ||
        !r64(p, e, ll) || !r64(p, e, ul))
      return INVALID;
    c.calibrated_lower[k] = dbl(lo);
    c.calibrated_upper[k] = dbl(hi);
    c.channel_lower_limits[k] = dbl(ll);
    c.channel_upper_limits[k] = dbl(ul);
  }
  if (p != e || !portable(c))
    return INVALID;
  *out = c;
  return 0;
}
extern "C" uint32_t wm_digest_canonical_calibrated_axis_transform(
    const wm_calibrated_axis_transform_certificate *c, uint64_t *out) {
  uint64_t child = 0;
  if (!c || !out || !native(*c, child))
    return INVALID;
  size_t n = size(c->dimension);
  encode(*c, child, scratch);
  *out = wm_certificate_content_id(scratch, n);
  return 0;
}
extern "C" uint32_t wm_resolve_canonical_calibrated_axis_transform(
    const wm_canonical_calibrated_axis_transform_certificate *c,
    const wm_embodiment_axis_mapping_certificate *child,
    wm_calibrated_axis_transform_certificate *out) {
  if (!c || !child || !out || !portable(*c))
    return INVALID;
  uint64_t digest = 0;
  if (wm_digest_canonical_embodiment_axis_mapping(child, &digest) ||
      digest != c->child_digest || c->accepted != child->accepted ||
      c->dimension != child->dimension ||
      c->embodiment_id != child->embodiment_id ||
      c->schema_id != child->schema_id ||
      c->action_space_id != child->action_space_id)
    return INVALID;
  for (uint32_t k = 0; k < c->dimension; ++k)
    if (c->channel_ids[k] != child->channel_ids[k] ||
        bits(c->channel_lower_limits[k]) != bits(child->lower_limits[k]) ||
        bits(c->channel_upper_limits[k]) != bits(child->upper_limits[k]))
      return INVALID;
  bool contained = false;
  if (!arrays(c->dimension, c->channel_ids, c->calibrated_lower,
              c->calibrated_upper, c->channel_lower_limits,
              c->channel_upper_limits, true, contained) ||
      !state(c->status, c->valid, c->abstained, c->dimension, c->candidate_id,
             contained, child->valid != 0) ||
      ((c->valid && c->candidate_id != child->candidate_id)))
    return INVALID;
  auto &r = resolved;
  std::memset(&r, 0, sizeof(r));
  r.struct_size = sizeof(r);
  r.abi_version = 57;
  r.accepted = c->accepted;
  r.status = c->status;
  r.valid = c->valid;
  r.abstained = c->abstained;
  r.dimension = c->dimension;
  r.calibration_revision = c->calibration_revision;
  r.calibration_evidence_hash = c->calibration_evidence_hash;
  r.calibration_set_id = c->calibration_set_id;
  r.calibration_provenance_hash = c->calibration_provenance_hash;
  r.embodiment_id = c->embodiment_id;
  r.schema_id = c->schema_id;
  r.candidate_id = c->candidate_id;
  r.action_space_id = c->action_space_id;
  std::memcpy(r.channel_ids, c->channel_ids, sizeof(r.channel_ids));
  std::memcpy(r.calibrated_lower, c->calibrated_lower,
              sizeof(r.calibrated_lower));
  std::memcpy(r.calibrated_upper, c->calibrated_upper,
              sizeof(r.calibrated_upper));
  std::memcpy(r.channel_lower_limits, c->channel_lower_limits,
              sizeof(r.channel_lower_limits));
  std::memcpy(r.channel_upper_limits, c->channel_upper_limits,
              sizeof(r.channel_upper_limits));
  r.mapping = *child;
  *out = r;
  return 0;
}
