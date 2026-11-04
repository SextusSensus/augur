#include "worldmodel_linear_embodiment_action_adapter.h"

#include <algorithm>
#include <cmath>
#include <cstring>

namespace {
constexpr uint32_t kInvalid = 1, kAlias = 7;
uint64_t content_id(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool zero(double value) { return value == 0.0 && !std::signbit(value); }
bool full_rank(const wm_linear_embodiment_action_specification &s) {
  double a[WM_LINEAR_ADAPTER_MAX_TARGET][WM_LINEAR_ADAPTER_MAX_CANONICAL]{};
  for (uint32_t i = 0; i < s.target_dimension; ++i)
    for (uint32_t j = 0; j < s.canonical_dimension; ++j)
      a[i][j] = s.matrix[i][j];
  uint32_t row = 0;
  for (uint32_t column = 0; column < s.canonical_dimension; ++column) {
    uint32_t pivot = row;
    for (uint32_t i = row + 1; i < s.target_dimension; ++i)
      if (std::fabs(a[i][column]) > std::fabs(a[pivot][column])) pivot = i;
    if (std::fabs(a[pivot][column]) <= s.rank_tolerance) continue;
    for (uint32_t j = 0; j < s.canonical_dimension; ++j)
      std::swap(a[row][j], a[pivot][j]);
    const double divisor = a[row][column];
    for (uint32_t j = column; j < s.canonical_dimension; ++j)
      a[row][j] /= divisor;
    for (uint32_t i = 0; i < s.target_dimension; ++i) {
      if (i == row) continue;
      const double factor = a[i][column];
      for (uint32_t j = column; j < s.canonical_dimension; ++j)
        a[i][j] -= factor * a[row][j];
    }
    ++row;
  }
  return row == s.canonical_dimension;
}
void summarize(const wm_linear_embodiment_action_certificate &c,
               wm_linear_embodiment_action_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s); s.abi_version = 236; s.status = c.status;
  s.accepted = c.accepted; s.complete = c.complete; s.abstained = c.abstained;
  s.abstention_reason = c.abstention_reason; s.proposal_only = 1;
  s.target_class = c.target_class; s.canonical_dimension = c.canonical_dimension;
  s.target_dimension = c.target_dimension; s.full_column_rank = c.full_column_rank;
  s.bounds_respected = c.bounds_respected; s.materialization_id = c.materialization_id;
  s.action_id = c.action_id; s.adapter_id = c.adapter_id;
  s.embodiment_id = c.embodiment_id; s.action_space_id = c.action_space_id;
}
} // namespace

extern "C" uint32_t wm_apply_linear_embodiment_action_adapter(
    const wm_linear_embodiment_action_request *r,
    wm_linear_embodiment_action_certificate *out,
    wm_linear_embodiment_action_summary *out_summary) {
  if (!r || !out || !out_summary || !r->specification) return kInvalid;
  if (overlap(out, sizeof(*out), out_summary, sizeof(*out_summary)) ||
      overlap(out, sizeof(*out), r, sizeof(*r)) ||
      overlap(out_summary, sizeof(*out_summary), r, sizeof(*r)) ||
      overlap(out, sizeof(*out), r->specification, sizeof(*r->specification)) ||
      overlap(out_summary, sizeof(*out_summary), r->specification,
              sizeof(*r->specification))) return kAlias;
  const auto &s = *r->specification;
  if (r->struct_size != sizeof(*r) || r->abi_version != 236 ||
      r->proposal_only != 1 || !r->revision || r->reserved0 || r->reserved1 ||
      r->reserved2 || !r->evidence_hash || !r->materialization_id ||
      !r->provenance_hash || !r->action_id || !r->canonical_action_schema_identity ||
      !r->expected_specification_identity ||
      r->expected_specification_identity != content_id(&s, sizeof(s)) ||
      s.struct_size != sizeof(s) || s.abi_version != 236 || s.proposal_only != 1 ||
      !s.revision || s.reserved0 || s.target_class < WM_ADAPTER_TARGET_ROBOT ||
      s.target_class > WM_ADAPTER_TARGET_HARDWARE_IN_LOOP ||
      !s.canonical_dimension || s.canonical_dimension > WM_LINEAR_ADAPTER_MAX_CANONICAL ||
      !s.target_dimension || s.target_dimension > WM_LINEAR_ADAPTER_MAX_TARGET ||
      s.target_dimension < s.canonical_dimension ||
      r->canonical_dimension != s.canonical_dimension ||
      !s.evidence_hash || !s.specification_id || !s.provenance_hash ||
      !s.sealing_identity || !s.adapter_id || !s.embodiment_id || !s.action_space_id ||
      !s.canonical_action_schema_identity || !s.target_action_schema_identity ||
      r->canonical_action_schema_identity != s.canonical_action_schema_identity ||
      !std::isfinite(s.rank_tolerance) || !(s.rank_tolerance > 0)) return kInvalid;
  bool columns[WM_LINEAR_ADAPTER_MAX_CANONICAL]{};
  for (uint32_t i = 0; i < WM_LINEAR_ADAPTER_MAX_TARGET; ++i) {
    if (i < s.target_dimension) {
      if (!s.target_channel_ids[i] || !s.target_units[i] ||
          !std::isfinite(s.target_lower_limits[i]) ||
          !std::isfinite(s.target_upper_limits[i]) ||
          s.target_lower_limits[i] > s.target_upper_limits[i]) return kInvalid;
      for (uint32_t k = 0; k < i; ++k)
        if (s.target_channel_ids[i] == s.target_channel_ids[k]) return kInvalid;
    } else if (s.target_channel_ids[i] || s.target_units[i] ||
               !zero(s.target_lower_limits[i]) || !zero(s.target_upper_limits[i]))
      return kInvalid;
    bool row = false;
    for (uint32_t j = 0; j < WM_LINEAR_ADAPTER_MAX_CANONICAL; ++j) {
      const double coefficient = s.matrix[i][j];
      if (!std::isfinite(coefficient)) return kInvalid;
      if (i >= s.target_dimension || j >= s.canonical_dimension) {
        if (!zero(coefficient)) return kInvalid;
      } else if (!zero(coefficient)) { row = true; columns[j] = true; }
    }
    if (i < s.target_dimension && !row) return kInvalid;
  }
  for (uint32_t j = 0; j < WM_LINEAR_ADAPTER_MAX_CANONICAL; ++j) {
    if (j < s.canonical_dimension) {
      if (!columns[j] || !std::isfinite(r->values[j]) ||
          !std::isfinite(r->lower_bounds[j]) || !std::isfinite(r->upper_bounds[j]) ||
          r->lower_bounds[j] > r->values[j] || r->values[j] > r->upper_bounds[j])
        return kInvalid;
    } else if (!zero(r->values[j]) || !zero(r->lower_bounds[j]) ||
               !zero(r->upper_bounds[j])) return kInvalid;
  }
  if (!full_rank(s)) return kInvalid;
  wm_linear_embodiment_action_certificate c{};
  c.struct_size = sizeof(c); c.abi_version = 236; c.accepted = 1;
  c.revision = r->revision; c.target_class = s.target_class;
  c.canonical_dimension = s.canonical_dimension; c.target_dimension = s.target_dimension;
  c.finite_mapping = c.complete_mapping = c.full_column_rank = 1;
  c.proposal_only = 1; c.evidence_hash = r->evidence_hash;
  c.materialization_id = r->materialization_id; c.provenance_hash = r->provenance_hash;
  c.action_id = r->action_id; c.specification_identity = r->expected_specification_identity;
  c.specification_id = s.specification_id; c.adapter_id = s.adapter_id;
  c.embodiment_id = s.embodiment_id; c.action_space_id = s.action_space_id;
  c.canonical_action_schema_identity = s.canonical_action_schema_identity;
  c.target_action_schema_identity = s.target_action_schema_identity;
  bool bounded = true;
  for (uint32_t i = 0; i < s.target_dimension; ++i) {
    c.target_channel_ids[i] = s.target_channel_ids[i];
    c.target_units[i] = s.target_units[i];
    double value = 0, lower = 0, upper = 0;
    for (uint32_t j = 0; j < s.canonical_dimension; ++j) {
      const double coefficient = s.matrix[i][j];
      value += coefficient * r->values[j];
      const double a = coefficient * r->lower_bounds[j];
      const double b = coefficient * r->upper_bounds[j];
      lower += std::min(a, b); upper += std::max(a, b);
    }
    if (!std::isfinite(value) || !std::isfinite(lower) || !std::isfinite(upper))
      return kInvalid;
    if (lower < s.target_lower_limits[i] || upper > s.target_upper_limits[i])
      bounded = false;
    if (bounded) { c.values[i] = value; c.lower_bounds[i] = lower; c.upper_bounds[i] = upper; }
  }
  c.bounds_respected = bounded;
  if (bounded) { c.status = WM_LINEAR_ADAPTER_COMPLETE; c.complete = 1; }
  else {
    c.status = WM_LINEAR_ADAPTER_ABSTAINED; c.abstained = 1;
    c.abstention_reason = WM_LINEAR_ADAPTER_ABSTAIN_BOUNDS;
    std::memset(c.values, 0, sizeof(c.values));
    std::memset(c.lower_bounds, 0, sizeof(c.lower_bounds));
    std::memset(c.upper_bounds, 0, sizeof(c.upper_bounds));
  }
  wm_linear_embodiment_action_summary summary{};
  summarize(c, summary);
  std::memcpy(out, &c, sizeof(c));
  std::memcpy(out_summary, &summary, sizeof(summary));
  return 0;
}
