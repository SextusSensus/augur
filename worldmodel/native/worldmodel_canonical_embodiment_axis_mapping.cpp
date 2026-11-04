#include "worldmodel_canonical_embodiment_axis_mapping.h"
#include <cmath>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, CAPACITY = 2;
thread_local unsigned char
    scratch[WM_MAX_CANONICAL_EMBODIMENT_AXIS_MAPPING_BYTES];
thread_local wm_canonical_embodiment_axis_mapping_certificate decoded;
thread_local wm_embodiment_axis_mapping_certificate resolved;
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
size_t size(uint32_t d) { return 120 + (size_t)d * 36; }
bool state(uint32_t s, uint32_t valid, uint32_t abst, uint32_t d,
           uint64_t candidate, bool within, bool childmat) {
  if (s == WM_AXIS_MAPPING_VALID)
    return valid == 1 && !abst && d && candidate && within && childmat;
  if (s == WM_AXIS_MAPPING_ABSTAINED) {
    if (valid || abst != 1 || candidate)
      return false;
    return childmat ? d && !within : d == 0;
  }
  return false;
}
bool arrays(uint32_t d, const uint64_t *ch, const uint32_t *u, const double *v,
            const double *lo, const double *hi, bool inactive, bool &within) {
  within = true;
  for (uint32_t k = 0; k < d; ++k) {
    if (!ch[k] || !u[k] || !std::isfinite(v[k]) || !std::isfinite(lo[k]) ||
        !std::isfinite(hi[k]) || lo[k] > hi[k])
      return false;
    for (uint32_t j = 0; j < k; ++j)
      if (ch[j] == ch[k])
        return false;
    if (v[k] < lo[k] || v[k] > hi[k])
      within = false;
  }
  if (inactive)
    for (uint32_t k = d; k < 32; ++k)
      if (ch[k] || u[k] || bits(v[k]) || bits(lo[k]) || bits(hi[k]))
        return false;
  return true;
}
bool native(const wm_embodiment_axis_mapping_certificate &c, uint64_t &digest) {
  bool within = false;
  if (c.struct_size != sizeof(c) || c.abi_version != 56 || c.accepted != 1 ||
      !c.interface_revision || !c.mapping_evidence_hash || !c.manifest_id ||
      !c.manifest_provenance_hash || !c.embodiment_id || !c.schema_id ||
      !c.action_space_id || c.dimension > 32 ||
      !arrays(c.dimension, c.channel_ids, c.axis_units, c.values,
              c.lower_limits, c.upper_limits, true, within) ||
      wm_digest_canonical_typed_action_intent(&c.intent, &digest))
    return false;
  if (c.accepted != c.intent.accepted || c.dimension != c.intent.dimension ||
      c.embodiment_id !=
          (c.intent.materialized ? c.intent.embodiment_id : c.embodiment_id) ||
      c.schema_id !=
          (c.intent.materialized ? c.intent.schema_id : c.schema_id) ||
      c.action_space_id != c.intent.action_space_id)
    return false;
  for (uint32_t k = 0; k < c.dimension; ++k)
    if (c.axis_units[k] != c.intent.axis_units[k] ||
        bits(c.values[k]) != bits(c.intent.values[k]))
      return false;
  return state(c.status, c.valid, c.abstained, c.dimension, c.candidate_id,
               within, c.intent.materialized != 0) &&
         (!c.valid || c.candidate_id == c.intent.candidate_id);
}
bool portable(const wm_canonical_embodiment_axis_mapping_certificate &c) {
  bool within = false;
  if (c.struct_size != sizeof(c) || c.abi_version != 76 || c.accepted != 1 ||
      !c.interface_revision || c.reserved0 || c.child_kind != 6 ||
      c.child_logical_abi != 55 || c.child_canonical_abi != 75 ||
      !c.child_digest || !c.mapping_evidence_hash || !c.manifest_id ||
      !c.manifest_provenance_hash || !c.embodiment_id || !c.schema_id ||
      !c.action_space_id || c.dimension > 32 ||
      !arrays(c.dimension, c.channel_ids, c.axis_units, c.values,
              c.lower_limits, c.upper_limits, true, within))
    return false;
  return c.status == WM_AXIS_MAPPING_VALID
             ? c.valid == 1 && !c.abstained && c.dimension && c.candidate_id &&
                   within
             : c.status == WM_AXIS_MAPPING_ABSTAINED && !c.valid &&
                   c.abstained == 1 && !c.candidate_id;
}
void encode(const wm_embodiment_axis_mapping_certificate &c, uint64_t child,
            unsigned char *out) {
  auto *p = out;
  *p++ = 'W';
  *p++ = 'M';
  *p++ = 'E';
  *p++ = 'M';
  u32(p, 1);
  u32(p, WM_CANONICAL_BYTE_ORDER_MARKER);
  u32(p, (uint32_t)size(c.dimension));
  u32(p, c.accepted);
  u32(p, c.status);
  u32(p, c.valid);
  u32(p, c.abstained);
  u32(p, c.dimension);
  u32(p, c.interface_revision);
  u64(p, c.mapping_evidence_hash);
  u64(p, c.manifest_id);
  u64(p, c.manifest_provenance_hash);
  u64(p, c.embodiment_id);
  u64(p, c.schema_id);
  u64(p, c.candidate_id);
  u64(p, c.action_space_id);
  u32(p, 6);
  u32(p, 55);
  u32(p, 75);
  u32(p, 0);
  u64(p, child);
  for (uint32_t k = 0; k < c.dimension; ++k) {
    u64(p, c.channel_ids[k]);
    u32(p, c.axis_units[k]);
    u64(p, bits(c.values[k]));
    u64(p, bits(c.lower_limits[k]));
    u64(p, bits(c.upper_limits[k]));
  }
}
} // namespace
extern "C" uint32_t wm_canonical_embodiment_axis_mapping_size(
    const wm_embodiment_axis_mapping_certificate *c, size_t *out) {
  uint64_t d = 0;
  if (!c || !out || !native(*c, d))
    return INVALID;
  *out = size(c->dimension);
  return 0;
}
extern "C" uint32_t wm_encode_canonical_embodiment_axis_mapping(
    const wm_embodiment_axis_mapping_certificate *c, unsigned char *out,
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
extern "C" uint32_t wm_decode_canonical_embodiment_axis_mapping(
    const unsigned char *in, size_t n,
    wm_canonical_embodiment_axis_mapping_certificate *out) {
  if (!in || !out || n < 120 || n > 1272)
    return INVALID;
  const auto *p = in, *e = in + n;
  if (*p++ != 'W' || *p++ != 'M' || *p++ != 'E' || *p++ != 'M')
    return INVALID;
  uint32_t schema = 0, order = 0, length = 0;
  if (!r32(p, e, schema) || !r32(p, e, order) || !r32(p, e, length) ||
      schema != 1 || order != WM_CANONICAL_BYTE_ORDER_MARKER || length != n)
    return INVALID;
  auto &c = decoded;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 76;
  if (!r32(p, e, c.accepted) || !r32(p, e, c.status) || !r32(p, e, c.valid) ||
      !r32(p, e, c.abstained) || !r32(p, e, c.dimension) ||
      !r32(p, e, c.interface_revision) || !r64(p, e, c.mapping_evidence_hash) ||
      !r64(p, e, c.manifest_id) || !r64(p, e, c.manifest_provenance_hash) ||
      !r64(p, e, c.embodiment_id) || !r64(p, e, c.schema_id) ||
      !r64(p, e, c.candidate_id) || !r64(p, e, c.action_space_id) ||
      !r32(p, e, c.child_kind) || !r32(p, e, c.child_logical_abi) ||
      !r32(p, e, c.child_canonical_abi) || !r32(p, e, c.reserved0) ||
      !r64(p, e, c.child_digest) || n != size(c.dimension))
    return INVALID;
  for (uint32_t k = 0; k < c.dimension; ++k) {
    uint64_t v = 0, lo = 0, hi = 0;
    if (!r64(p, e, c.channel_ids[k]) || !r32(p, e, c.axis_units[k]) ||
        !r64(p, e, v) || !r64(p, e, lo) || !r64(p, e, hi))
      return INVALID;
    c.values[k] = dbl(v);
    c.lower_limits[k] = dbl(lo);
    c.upper_limits[k] = dbl(hi);
  }
  if (p != e || !portable(c))
    return INVALID;
  *out = c;
  return 0;
}
extern "C" uint32_t wm_digest_canonical_embodiment_axis_mapping(
    const wm_embodiment_axis_mapping_certificate *c, uint64_t *out) {
  uint64_t child = 0;
  if (!c || !out || !native(*c, child))
    return INVALID;
  size_t n = size(c->dimension);
  encode(*c, child, scratch);
  *out = wm_certificate_content_id(scratch, n);
  return 0;
}
extern "C" uint32_t wm_resolve_canonical_embodiment_axis_mapping(
    const wm_canonical_embodiment_axis_mapping_certificate *c,
    const wm_typed_action_intent_certificate *child,
    wm_embodiment_axis_mapping_certificate *out) {
  if (!c || !child || !out || !portable(*c))
    return INVALID;
  uint64_t digest = 0;
  if (wm_digest_canonical_typed_action_intent(child, &digest) ||
      digest != c->child_digest || c->accepted != child->accepted ||
      c->dimension != child->dimension ||
      c->action_space_id != child->action_space_id)
    return INVALID;
  if (child->materialized) {
    if (c->embodiment_id != child->embodiment_id ||
        c->schema_id != child->schema_id)
      return INVALID;
    for (uint32_t k = 0; k < c->dimension; ++k)
      if (c->axis_units[k] != child->axis_units[k] ||
          bits(c->values[k]) != bits(child->values[k]))
        return INVALID;
  } else if (c->dimension)
    return INVALID;
  bool within = false;
  if (!arrays(c->dimension, c->channel_ids, c->axis_units, c->values,
              c->lower_limits, c->upper_limits, true, within) ||
      !state(c->status, c->valid, c->abstained, c->dimension, c->candidate_id,
             within, child->materialized != 0) ||
      ((c->valid && c->candidate_id != child->candidate_id)))
    return INVALID;
  auto &r = resolved;
  std::memset(&r, 0, sizeof(r));
  r.struct_size = sizeof(r);
  r.abi_version = 56;
  r.accepted = c->accepted;
  r.status = c->status;
  r.valid = c->valid;
  r.abstained = c->abstained;
  r.dimension = c->dimension;
  r.interface_revision = c->interface_revision;
  r.mapping_evidence_hash = c->mapping_evidence_hash;
  r.manifest_id = c->manifest_id;
  r.manifest_provenance_hash = c->manifest_provenance_hash;
  r.embodiment_id = c->embodiment_id;
  r.schema_id = c->schema_id;
  r.candidate_id = c->candidate_id;
  r.action_space_id = c->action_space_id;
  std::memcpy(r.channel_ids, c->channel_ids, sizeof(r.channel_ids));
  std::memcpy(r.axis_units, c->axis_units, sizeof(r.axis_units));
  std::memcpy(r.values, c->values, sizeof(r.values));
  std::memcpy(r.lower_limits, c->lower_limits, sizeof(r.lower_limits));
  std::memcpy(r.upper_limits, c->upper_limits, sizeof(r.upper_limits));
  r.intent = *child;
  *out = r;
  return 0;
}
