#include "worldmodel_canonical_typed_action_intent.h"
#include <cmath>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, CAPACITY = 2;
thread_local unsigned char scratch[WM_MAX_CANONICAL_TYPED_ACTION_INTENT_BYTES];
thread_local wm_canonical_typed_action_intent_certificate decoded;
thread_local wm_typed_action_intent_certificate resolved;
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
bool unit(uint32_t mode, uint32_t x) {
  if (mode == WM_CONTROL_JOINT_POSITION)
    return x == WM_ACTION_UNIT_RADIAN || x == WM_ACTION_UNIT_METER;
  if (mode == WM_CONTROL_JOINT_VELOCITY)
    return x == WM_ACTION_UNIT_RADIAN_PER_SECOND ||
           x == WM_ACTION_UNIT_METER_PER_SECOND;
  if (mode == WM_CONTROL_JOINT_TORQUE)
    return x == WM_ACTION_UNIT_NEWTON_METER;
  return mode == WM_CONTROL_GRIPPER_NORMALIZED &&
         x == WM_ACTION_UNIT_NORMALIZED;
}
bool state(uint32_t status, uint32_t mat, uint32_t abst, uint32_t mode,
           uint32_t dim, uint64_t candidate, uint64_t embodiment,
           uint64_t schema, uint64_t provenance) {
  if (status == WM_ACTION_INTENT_MATERIALIZED)
    return mat == 1 && !abst && mode >= 1 && mode <= 4 && dim >= 1 &&
           dim <= 32 && candidate && embodiment && schema && provenance &&
           (mode != WM_CONTROL_GRIPPER_NORMALIZED || dim == 1);
  return status == WM_ACTION_INTENT_ABSTAINED && !mat && abst == 1 && !mode &&
         !dim && !candidate && !embodiment && !schema && !provenance;
}
bool axes(uint32_t mode, uint32_t dim, const uint32_t *u, const double *v,
          bool inactive) {
  for (uint32_t k = 0; k < dim; ++k)
    if (!unit(mode, u[k]) || !std::isfinite(v[k]))
      return false;
  if (inactive)
    for (uint32_t k = dim; k < 32; ++k)
      if (u[k] || bits(v[k]) != 0)
        return false;
  return true;
}
bool native(const wm_typed_action_intent_certificate &c, uint64_t &digest) {
  if (c.struct_size != sizeof(c) || c.abi_version != 55 || c.accepted != 1 ||
      !c.intent_evidence_hash || !c.catalog_id || !c.action_space_id ||
      !state(c.status, c.materialized, c.abstained, c.control_mode, c.dimension,
             c.candidate_id, c.embodiment_id, c.schema_id,
             c.catalog_provenance_hash) ||
      !axes(c.control_mode, c.dimension, c.axis_units, c.values, true) ||
      wm_digest_canonical_live_state_revalidation(&c.revalidation, &digest))
    return false;
  if (c.accepted != c.revalidation.accepted ||
      c.action_space_id != c.revalidation.action_space_id)
    return false;
  if (c.materialized)
    return c.revalidation.revalidated &&
           c.candidate_id == c.revalidation.candidate_id;
  return c.revalidation.abstained == 1;
}
bool portable(const wm_canonical_typed_action_intent_certificate &c) {
  return c.struct_size == sizeof(c) && c.abi_version == 75 && c.accepted == 1 &&
         !c.reserved0 &&
         c.child_kind == WM_CANONICAL_KIND_LIVE_STATE_REVALIDATION &&
         c.child_logical_abi == 54 && c.child_canonical_abi == 74 &&
         c.child_digest && c.intent_evidence_hash && c.catalog_id &&
         c.action_space_id &&
         state(c.status, c.materialized, c.abstained, c.control_mode,
               c.dimension, c.candidate_id, c.embodiment_id, c.schema_id,
               c.catalog_provenance_hash) &&
         axes(c.control_mode, c.dimension, c.axis_units, c.values, true);
}
size_t size(uint32_t d) {
  return WM_CANONICAL_TYPED_ACTION_INTENT_BASE_BYTES + (size_t)d * 12;
}
void encode(const wm_typed_action_intent_certificate &c, uint64_t child,
            unsigned char *out) {
  auto *p = out;
  size_t n = size(c.dimension);
  *p++ = 'W';
  *p++ = 'M';
  *p++ = 'T';
  *p++ = 'I';
  u32(p, 1);
  u32(p, WM_CANONICAL_BYTE_ORDER_MARKER);
  u32(p, (uint32_t)n);
  u32(p, c.accepted);
  u32(p, c.status);
  u32(p, c.materialized);
  u32(p, c.abstained);
  u32(p, c.control_mode);
  u32(p, c.dimension);
  u64(p, c.intent_evidence_hash);
  u64(p, c.catalog_id);
  u64(p, c.candidate_id);
  u64(p, c.action_space_id);
  u64(p, c.embodiment_id);
  u64(p, c.schema_id);
  u64(p, c.catalog_provenance_hash);
  u32(p, 5);
  u32(p, 54);
  u32(p, 74);
  u32(p, 0);
  u64(p, child);
  for (uint32_t k = 0; k < c.dimension; ++k) {
    u32(p, c.axis_units[k]);
    u64(p, bits(c.values[k]));
  }
}
} // namespace
extern "C" uint32_t wm_canonical_typed_action_intent_size(
    const wm_typed_action_intent_certificate *c, size_t *out) {
  uint64_t d = 0;
  if (!c || !out || !native(*c, d))
    return INVALID;
  *out = size(c->dimension);
  return 0;
}
extern "C" uint32_t wm_encode_canonical_typed_action_intent(
    const wm_typed_action_intent_certificate *c, unsigned char *out, size_t cap,
    size_t *written) {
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
extern "C" uint32_t wm_decode_canonical_typed_action_intent(
    const unsigned char *in, size_t n,
    wm_canonical_typed_action_intent_certificate *out) {
  if (!in || !out || n < 120 || n > 504)
    return INVALID;
  const auto *p = in, *e = in + n;
  if (*p++ != 'W' || *p++ != 'M' || *p++ != 'T' || *p++ != 'I')
    return INVALID;
  uint32_t schema = 0, order = 0, length = 0;
  if (!r32(p, e, schema) || !r32(p, e, order) || !r32(p, e, length) ||
      schema != 1 || order != WM_CANONICAL_BYTE_ORDER_MARKER || length != n)
    return INVALID;
  auto &c = decoded;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 75;
  if (!r32(p, e, c.accepted) || !r32(p, e, c.status) ||
      !r32(p, e, c.materialized) || !r32(p, e, c.abstained) ||
      !r32(p, e, c.control_mode) || !r32(p, e, c.dimension) ||
      !r64(p, e, c.intent_evidence_hash) || !r64(p, e, c.catalog_id) ||
      !r64(p, e, c.candidate_id) || !r64(p, e, c.action_space_id) ||
      !r64(p, e, c.embodiment_id) || !r64(p, e, c.schema_id) ||
      !r64(p, e, c.catalog_provenance_hash) || !r32(p, e, c.child_kind) ||
      !r32(p, e, c.child_logical_abi) || !r32(p, e, c.child_canonical_abi) ||
      !r32(p, e, c.reserved0) || !r64(p, e, c.child_digest) ||
      n != size(c.dimension))
    return INVALID;
  for (uint32_t k = 0; k < c.dimension; ++k) {
    uint64_t v = 0;
    if (!r32(p, e, c.axis_units[k]) || !r64(p, e, v))
      return INVALID;
    c.values[k] = dbl(v);
  }
  if (p != e || !portable(c))
    return INVALID;
  *out = c;
  return 0;
}
extern "C" uint32_t wm_digest_canonical_typed_action_intent(
    const wm_typed_action_intent_certificate *c, uint64_t *out) {
  uint64_t child = 0;
  if (!c || !out || !native(*c, child))
    return INVALID;
  size_t n = size(c->dimension);
  encode(*c, child, scratch);
  *out = wm_certificate_content_id(scratch, n);
  return 0;
}
extern "C" uint32_t wm_resolve_canonical_typed_action_intent(
    const wm_canonical_typed_action_intent_certificate *c,
    const wm_live_state_revalidation_certificate *child,
    wm_typed_action_intent_certificate *out) {
  if (!c || !child || !out || !portable(*c))
    return INVALID;
  uint64_t digest = 0;
  if (wm_digest_canonical_live_state_revalidation(child, &digest) ||
      digest != c->child_digest || c->accepted != child->accepted ||
      c->action_space_id != child->action_space_id)
    return INVALID;
  if (c->materialized) {
    if (!child->revalidated || c->candidate_id != child->candidate_id)
      return INVALID;
  } else if (!child->abstained)
    return INVALID;
  auto &r = resolved;
  std::memset(&r, 0, sizeof(r));
  r.struct_size = sizeof(r);
  r.abi_version = 55;
  r.accepted = c->accepted;
  r.status = c->status;
  r.materialized = c->materialized;
  r.abstained = c->abstained;
  r.control_mode = c->control_mode;
  r.dimension = c->dimension;
  r.intent_evidence_hash = c->intent_evidence_hash;
  r.catalog_id = c->catalog_id;
  r.candidate_id = c->candidate_id;
  r.action_space_id = c->action_space_id;
  r.embodiment_id = c->embodiment_id;
  r.schema_id = c->schema_id;
  r.catalog_provenance_hash = c->catalog_provenance_hash;
  std::memcpy(r.axis_units, c->axis_units, sizeof(r.axis_units));
  std::memcpy(r.values, c->values, sizeof(r.values));
  r.revalidation = *child;
  *out = r;
  return 0;
}
