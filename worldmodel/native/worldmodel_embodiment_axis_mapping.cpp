#include "worldmodel_embodiment_axis_mapping.h"
#include <cmath>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
bool ov(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
thread_local wm_typed_action_intent_certificate intent_scratch;
thread_local wm_embodiment_axis_mapping_certificate certificate_scratch;
} // namespace
extern "C" uint32_t
wm_validate_embodiment_axis_mapping(const wm_embodiment_axis_mapping_request *r,
                                    const wm_embodiment_axis_mapping_inputs *i,
                                    wm_embodiment_axis_mapping_certificate *out,
                                    wm_embodiment_axis_mapping_summary *sum) {
  if (!r || !i || !out || !sum || !r->intent_request || !i->intent_inputs ||
      !i->intent_certificate || (!i->axes && i->axis_count))
    return INVALID;
  if (ov(out, sizeof(*out), sum, sizeof(*sum)) ||
      ov(out, sizeof(*out), r, sizeof(*r)) ||
      ov(out, sizeof(*out), i, sizeof(*i)) ||
      ov(out, sizeof(*out), r->intent_request, sizeof(*r->intent_request)) ||
      ov(out, sizeof(*out), i->intent_inputs, sizeof(*i->intent_inputs)) ||
      ov(out, sizeof(*out), i->intent_certificate,
         sizeof(*i->intent_certificate)) ||
      ov(out, sizeof(*out), i->axes, sizeof(*i->axes) * i->axis_count))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 56 ||
      r->proposal_only != 1 || r->interface_revision == 0 ||
      !r->mapping_evidence_hash || !r->manifest_id ||
      !r->manifest_provenance_hash || !r->embodiment_id || !r->schema_id ||
      i->struct_size != sizeof(*i) || i->abi_version != 56 ||
      i->axis_count > WM_MAX_ACTION_INTENT_AXES)
    return INVALID;
  auto &base = intent_scratch;
  std::memset(&base, 0, sizeof(base));
  wm_typed_action_intent_summary ts{};
  uint32_t rc = wm_materialize_typed_action_intent(
      r->intent_request, i->intent_inputs, &base, &ts);
  if (rc || std::memcmp(&base, i->intent_certificate, sizeof(base)))
    return INVALID;
  auto &c = certificate_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 56;
  c.accepted = base.accepted;
  c.dimension = base.dimension;
  c.interface_revision = r->interface_revision;
  c.mapping_evidence_hash = r->mapping_evidence_hash;
  c.manifest_id = r->manifest_id;
  c.manifest_provenance_hash = r->manifest_provenance_hash;
  c.embodiment_id = r->embodiment_id;
  c.schema_id = r->schema_id;
  c.candidate_id = base.candidate_id;
  c.action_space_id = base.action_space_id;
  c.intent = base;
  wm_embodiment_axis_mapping_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 56;
  s.accepted = c.accepted;
  s.proposal_only = 1;
  s.dimension = c.dimension;
  s.interface_revision = c.interface_revision;
  s.mapping_evidence_hash = c.mapping_evidence_hash;
  s.manifest_id = c.manifest_id;
  s.manifest_provenance_hash = c.manifest_provenance_hash;
  s.embodiment_id = c.embodiment_id;
  s.schema_id = c.schema_id;
  s.candidate_id = c.candidate_id;
  s.action_space_id = c.action_space_id;
  if (!base.materialized) {
    if (i->axis_count)
      return INVALID;
    c.status = WM_AXIS_MAPPING_ABSTAINED;
    c.abstained = 1;
    s.status = c.status;
    s.abstained = 1;
    *out = c;
    *sum = s;
    return 0;
  }
  if (r->embodiment_id != base.embodiment_id ||
      r->schema_id != base.schema_id || i->axis_count != base.dimension)
    return INVALID;
  bool within = true;
  for (uint32_t a = 0; a < i->axis_count; ++a) {
    const auto &z = i->axes[a];
    if (z.struct_size != sizeof(z) || z.abi_version != 56 ||
        z.logical_axis >= base.dimension ||
        z.control_mode != base.control_mode ||
        z.native_unit != base.axis_units[z.logical_axis] || !z.channel_id ||
        !std::isfinite(z.lower_limit) || !std::isfinite(z.upper_limit) ||
        z.lower_limit > z.upper_limit)
      return INVALID;
    for (uint32_t b = 0; b < a; ++b)
      if (i->axes[b].logical_axis == z.logical_axis ||
          i->axes[b].channel_id == z.channel_id)
        return INVALID;
    c.channel_ids[z.logical_axis] = z.channel_id;
    c.axis_units[z.logical_axis] = z.native_unit;
    c.values[z.logical_axis] = base.values[z.logical_axis];
    c.lower_limits[z.logical_axis] = z.lower_limit;
    c.upper_limits[z.logical_axis] = z.upper_limit;
    if (c.values[z.logical_axis] < z.lower_limit ||
        c.values[z.logical_axis] > z.upper_limit)
      within = false;
  }
  if (within) {
    c.status = WM_AXIS_MAPPING_VALID;
    c.valid = 1;
    s.status = c.status;
    s.valid = 1;
  } else {
    c.status = WM_AXIS_MAPPING_ABSTAINED;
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
