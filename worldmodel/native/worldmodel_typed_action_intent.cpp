#include "worldmodel_typed_action_intent.h"
#include <cmath>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
bool unit_ok(uint32_t mode, uint32_t u) {
  if (mode == WM_CONTROL_JOINT_POSITION)
    return u == WM_ACTION_UNIT_RADIAN || u == WM_ACTION_UNIT_METER;
  if (mode == WM_CONTROL_JOINT_VELOCITY)
    return u == WM_ACTION_UNIT_RADIAN_PER_SECOND ||
           u == WM_ACTION_UNIT_METER_PER_SECOND;
  if (mode == WM_CONTROL_JOINT_TORQUE)
    return u == WM_ACTION_UNIT_NEWTON_METER;
  return mode == WM_CONTROL_GRIPPER_NORMALIZED &&
         u == WM_ACTION_UNIT_NORMALIZED;
}
thread_local wm_live_state_revalidation_certificate revalidation_scratch;
thread_local wm_typed_action_intent_certificate certificate_scratch;
} // namespace
extern "C" uint32_t
wm_materialize_typed_action_intent(const wm_typed_action_intent_request *r,
                                   const wm_typed_action_intent_inputs *i,
                                   wm_typed_action_intent_certificate *out,
                                   wm_typed_action_intent_summary *sum) {
  if (!r || !i || !out || !sum || !r->revalidation_request ||
      !i->revalidation_inputs || !i->revalidation_certificate ||
      (!i->catalog && i->catalog_count))
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(out, sizeof(*out), r, sizeof(*r)) ||
      ov(out, sizeof(*out), i, sizeof(*i)) ||
      ov(out, sizeof(*out), r->revalidation_request,
         sizeof(*r->revalidation_request)) ||
      ov(out, sizeof(*out), i->revalidation_inputs,
         sizeof(*i->revalidation_inputs)) ||
      ov(out, sizeof(*out), i->revalidation_certificate,
         sizeof(*i->revalidation_certificate)) ||
      ov(out, sizeof(*out), i->catalog, sizeof(*i->catalog) * i->catalog_count))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 55 ||
      r->proposal_only != 1 || !r->intent_evidence_hash || !r->catalog_id ||
      i->struct_size != sizeof(*i) || i->abi_version != 55 ||
      i->catalog_count > WM_MAX_ACTION_CATALOG_ENTRIES)
    return INVALID;
  auto &base = revalidation_scratch;
  std::memset(&base, 0, sizeof(base));
  wm_live_state_revalidation_summary rs{};
  uint32_t rc = wm_revalidate_live_state(r->revalidation_request,
                                         i->revalidation_inputs, &base, &rs);
  if (rc || std::memcmp(&base, i->revalidation_certificate, sizeof(base)))
    return INVALID;
  auto &c = certificate_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 55;
  c.accepted = base.accepted;
  c.intent_evidence_hash = r->intent_evidence_hash;
  c.catalog_id = r->catalog_id;
  c.action_space_id = base.action_space_id;
  c.revalidation = base;
  wm_typed_action_intent_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 55;
  s.accepted = c.accepted;
  s.proposal_only = 1;
  s.intent_evidence_hash = c.intent_evidence_hash;
  s.catalog_id = c.catalog_id;
  s.action_space_id = c.action_space_id;
  if (!base.revalidated) {
    c.status = WM_ACTION_INTENT_ABSTAINED;
    c.abstained = 1;
    s.status = c.status;
    s.abstained = 1;
    *out = c;
    *sum = s;
    return 0;
  }
  const wm_action_catalog_entry *selected = nullptr;
  for (uint32_t a = 0; a < i->catalog_count; ++a) {
    const auto &z = i->catalog[a];
    if (z.struct_size != sizeof(z) || z.abi_version != 55 || !z.candidate_id ||
        !z.action_space_id || !z.embodiment_id || !z.schema_id ||
        !z.catalog_provenance_hash || z.dimension == 0 ||
        z.dimension > WM_MAX_ACTION_INTENT_AXES ||
        z.control_mode < WM_CONTROL_JOINT_POSITION ||
        z.control_mode > WM_CONTROL_GRIPPER_NORMALIZED)
      return INVALID;
    if (z.action_space_id != base.action_space_id)
      return INVALID;
    if (z.control_mode == WM_CONTROL_GRIPPER_NORMALIZED && z.dimension != 1)
      return INVALID;
    for (uint32_t k = 0; k < z.dimension; ++k)
      if (!unit_ok(z.control_mode, z.axis_units[k]) ||
          !std::isfinite(z.values[k]))
        return INVALID;
    for (uint32_t k = z.dimension; k < WM_MAX_ACTION_INTENT_AXES; ++k)
      if (z.axis_units[k] != 0 || z.values[k] != 0.0)
        return INVALID;
    for (uint32_t b = 0; b < a; ++b)
      if (i->catalog[b].candidate_id == z.candidate_id)
        return INVALID;
    if (z.candidate_id == base.candidate_id)
      selected = &z;
  }
  if (!selected)
    return INVALID;
  c.status = WM_ACTION_INTENT_MATERIALIZED;
  c.materialized = 1;
  c.control_mode = selected->control_mode;
  c.dimension = selected->dimension;
  c.candidate_id = selected->candidate_id;
  c.embodiment_id = selected->embodiment_id;
  c.schema_id = selected->schema_id;
  c.catalog_provenance_hash = selected->catalog_provenance_hash;
  std::memcpy(c.axis_units, selected->axis_units, sizeof(c.axis_units));
  std::memcpy(c.values, selected->values, sizeof(c.values));
  s.status = c.status;
  s.materialized = 1;
  s.control_mode = c.control_mode;
  s.dimension = c.dimension;
  s.candidate_id = c.candidate_id;
  s.embodiment_id = c.embodiment_id;
  s.schema_id = c.schema_id;
  s.catalog_provenance_hash = c.catalog_provenance_hash;
  *out = c;
  *sum = s;
  return 0;
}
