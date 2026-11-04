#include "worldmodel_held_out_conformal_coverage_audit.h"

#include <cmath>
#include <cstddef>
#include <cstring>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_held_out_conformal_coverage_audit_certificate cert_scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}
bool valid_bound(const wm_split_conformal_measurement_bound_certificate &b) {
  if (b.struct_size != sizeof(b) || b.abi_version != 116 || b.accepted != 1 ||
      (b.status != WM_CONFORMAL_BOUND_CALIBRATED &&
       b.status != WM_CONFORMAL_BOUND_ABSTAINED) ||
      !b.calibration_revision || b.source_type < 1 || b.source_type > 3 ||
      !b.sample_count || b.sample_count > WM_MAX_CONFORMAL_CALIBRATION_SCORES ||
      !b.axis_unit || b.split_disjoint != 1 || b.scores_canonical != 1 ||
      b.reserved0 || !b.calibration_id || !b.dataset_id || !b.split_id ||
      !b.training_partition_id || !b.calibration_partition_id ||
      b.training_partition_id == b.calibration_partition_id || !b.sensor_id ||
      !b.embodiment_id || !b.action_space_id || !b.axis_id || !b.selected_rank)
    return false;
  if (b.calibrated) {
    if (b.status != WM_CONFORMAL_BOUND_CALIBRATED || b.abstained ||
        b.rank_supported != 1 || b.selected_rank > b.sample_count ||
        !std::isfinite(b.symmetric_error_bound) || b.symmetric_error_bound < 0)
      return false;
  } else if (b.status != WM_CONFORMAL_BOUND_ABSTAINED || b.abstained != 1 ||
             b.rank_supported || b.selected_rank <= b.sample_count ||
             b.symmetric_error_bound != 0)
    return false;
  return true;
}
} // namespace
extern "C" uint32_t wm_audit_held_out_conformal_coverage(
    const wm_held_out_conformal_coverage_audit_request *q,
    wm_held_out_conformal_coverage_audit_certificate *out,
    wm_held_out_conformal_coverage_audit_summary *summary) {
  if (!q || !out || !summary || !q->bound)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->bound, sizeof(*q->bound)) ||
      overlaps(summary, sizeof(*summary), q->bound, sizeof(*q->bound)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 118 ||
      q->proposal_only != 1 || !q->audit_revision ||
      q->audit_count > WM_MAX_CONFORMAL_CALIBRATION_SCORES ||
      q->source_type < 1 || q->source_type > 3 || !q->axis_unit ||
      q->reserved0 || q->reserved1 || q->reserved2 || !q->audit_evidence_hash ||
      !q->audit_id || !q->audit_provenance_hash || !q->audit_dataset_id ||
      !q->audit_split_id || !q->audit_partition_id || !q->sensor_id ||
      !q->embodiment_id || !q->action_space_id || !q->axis_id ||
      !q->expected_bound_identity || !valid_bound(*q->bound))
    return INVALID;
  const auto &b = *q->bound;
  const uint64_t bi = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&b), sizeof(b));
  if (!bi || bi != q->expected_bound_identity ||
      q->audit_dataset_id != b.dataset_id || q->audit_split_id != b.split_id ||
      q->audit_partition_id == b.training_partition_id ||
      q->audit_partition_id == b.calibration_partition_id ||
      q->source_type != b.source_type || q->axis_unit != b.axis_unit ||
      q->sensor_id != b.sensor_id || q->embodiment_id != b.embodiment_id ||
      q->action_space_id != b.action_space_id || q->axis_id != b.axis_id)
    return INVALID;
  if (b.calibrated) {
    if (!q->audit_count)
      return INVALID;
  } else if (q->audit_count)
    return INVALID;
  uint64_t covered = 0;
  for (uint32_t i = 0; i < WM_MAX_CONFORMAL_CALIBRATION_SCORES; ++i)
    if (i < q->audit_count) {
      if (!std::isfinite(q->audit_absolute_errors[i]) ||
          q->audit_absolute_errors[i] < 0)
        return INVALID;
      if (q->audit_absolute_errors[i] <= b.symmetric_error_bound)
        ++covered;
    } else if (q->audit_absolute_errors[i] != 0)
      return INVALID;
  const bool audited = b.calibrated != 0;
  uint64_t num = 0, den = 0;
  if (audited) {
    const uint64_t g = std::gcd(covered, static_cast<uint64_t>(q->audit_count));
    num = covered / g;
    den = q->audit_count / g;
  }
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 118;
  c.accepted = 1;
  c.status =
      audited ? WM_CONFORMAL_COVERAGE_AUDITED : WM_CONFORMAL_COVERAGE_ABSTAINED;
  c.audited = audited ? 1U : 0U;
  c.abstained = audited ? 0U : 1U;
  c.audit_revision = q->audit_revision;
  c.audit_count = q->audit_count;
  c.source_type = q->source_type;
  c.axis_unit = q->axis_unit;
  c.partitions_disjoint = c.context_match = 1;
  c.audit_evidence_hash = q->audit_evidence_hash;
  c.audit_id = q->audit_id;
  c.audit_provenance_hash = q->audit_provenance_hash;
  c.audit_dataset_id = q->audit_dataset_id;
  c.audit_split_id = q->audit_split_id;
  c.audit_partition_id = q->audit_partition_id;
  c.bound_identity = bi;
  c.bound_id = b.calibration_id;
  c.calibration_partition_id = b.calibration_partition_id;
  c.training_partition_id = b.training_partition_id;
  c.sensor_id = q->sensor_id;
  c.embodiment_id = q->embodiment_id;
  c.action_space_id = q->action_space_id;
  c.axis_id = q->axis_id;
  c.covered_count = covered;
  c.trial_count = q->audit_count;
  c.coverage_numerator = num;
  c.coverage_denominator = den;
  c.tested_bound = b.symmetric_error_bound;
  std::memcpy(c.audit_absolute_errors, q->audit_absolute_errors,
              sizeof(c.audit_absolute_errors));
  wm_held_out_conformal_coverage_audit_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 118;
  s.status = c.status;
  s.accepted = 1;
  s.audited = c.audited;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.audit_count = c.audit_count;
  s.source_type = c.source_type;
  s.axis_unit = c.axis_unit;
  s.audit_id = c.audit_id;
  s.bound_id = c.bound_id;
  s.covered_count = c.covered_count;
  s.trial_count = c.trial_count;
  s.coverage_numerator = c.coverage_numerator;
  s.coverage_denominator = c.coverage_denominator;
  *out = c;
  *summary = s;
  return 0;
}
