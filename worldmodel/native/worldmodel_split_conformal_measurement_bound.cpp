#include "worldmodel_split_conformal_measurement_bound.h"

#include <cmath>
#include <cstddef>
#include <cstring>
#include <limits>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_split_conformal_measurement_bound_certificate cert_scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}
} // namespace
extern "C" uint32_t wm_calibrate_split_conformal_measurement_bound(
    const wm_split_conformal_measurement_bound_request *q,
    wm_split_conformal_measurement_bound_certificate *out,
    wm_split_conformal_measurement_bound_summary *summary) {
  if (!q || !out || !summary)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 116 ||
      q->proposal_only != 1 || !q->calibration_revision ||
      q->source_type < WM_TELEMETRY_SOURCE_HARDWARE ||
      q->source_type > WM_TELEMETRY_SOURCE_VIRTUAL_EXPERIENCE ||
      !q->sample_count ||
      q->sample_count > WM_MAX_CONFORMAL_CALIBRATION_SCORES || !q->axis_unit ||
      q->reserved0 || q->reserved1 || q->reserved2 ||
      !q->calibration_evidence_hash || !q->calibration_id ||
      !q->calibration_provenance_hash || !q->dataset_id || !q->split_id ||
      !q->training_partition_id || !q->calibration_partition_id ||
      q->training_partition_id == q->calibration_partition_id ||
      !q->sensor_id || !q->embodiment_id || !q->action_space_id ||
      !q->axis_id || !q->alpha_numerator || !q->alpha_denominator ||
      q->alpha_numerator >= q->alpha_denominator ||
      std::gcd(q->alpha_numerator, q->alpha_denominator) != 1)
    return INVALID;
  for (uint32_t i = 0; i < WM_MAX_CONFORMAL_CALIBRATION_SCORES; ++i)
    if (i < q->sample_count) {
      if (!std::isfinite(q->sorted_absolute_errors[i]) ||
          q->sorted_absolute_errors[i] < 0 ||
          (i &&
           q->sorted_absolute_errors[i] < q->sorted_absolute_errors[i - 1]))
        return INVALID;
    } else if (q->sorted_absolute_errors[i] != 0)
      return INVALID;
  const uint64_t a = static_cast<uint64_t>(q->sample_count) + 1,
                 b = q->alpha_denominator - q->alpha_numerator;
  if (a > std::numeric_limits<uint64_t>::max() / b)
    return INVALID;
  const uint64_t product = a * b;
  const uint64_t rank = product / q->alpha_denominator +
                        (product % q->alpha_denominator ? 1U : 0U);
  if (!rank)
    return INVALID;
  const bool supported = rank <= q->sample_count;
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 116;
  c.accepted = 1;
  c.status =
      supported ? WM_CONFORMAL_BOUND_CALIBRATED : WM_CONFORMAL_BOUND_ABSTAINED;
  c.calibrated = supported ? 1U : 0U;
  c.abstained = supported ? 0U : 1U;
  c.calibration_revision = q->calibration_revision;
  c.source_type = q->source_type;
  c.sample_count = q->sample_count;
  c.axis_unit = q->axis_unit;
  c.split_disjoint = c.scores_canonical = 1;
  c.rank_supported = supported ? 1U : 0U;
  c.calibration_evidence_hash = q->calibration_evidence_hash;
  c.calibration_id = q->calibration_id;
  c.calibration_provenance_hash = q->calibration_provenance_hash;
  c.dataset_id = q->dataset_id;
  c.split_id = q->split_id;
  c.training_partition_id = q->training_partition_id;
  c.calibration_partition_id = q->calibration_partition_id;
  c.sensor_id = q->sensor_id;
  c.embodiment_id = q->embodiment_id;
  c.action_space_id = q->action_space_id;
  c.axis_id = q->axis_id;
  c.alpha_numerator = q->alpha_numerator;
  c.alpha_denominator = q->alpha_denominator;
  c.selected_rank = rank;
  if (supported)
    c.symmetric_error_bound = q->sorted_absolute_errors[rank - 1];
  std::memcpy(c.sorted_absolute_errors, q->sorted_absolute_errors,
              sizeof(c.sorted_absolute_errors));
  wm_split_conformal_measurement_bound_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 116;
  s.status = c.status;
  s.accepted = 1;
  s.calibrated = c.calibrated;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.source_type = c.source_type;
  s.sample_count = c.sample_count;
  s.axis_unit = c.axis_unit;
  s.calibration_id = c.calibration_id;
  s.dataset_id = c.dataset_id;
  s.split_id = c.split_id;
  s.sensor_id = c.sensor_id;
  s.axis_id = c.axis_id;
  s.selected_rank = c.selected_rank;
  *out = c;
  *summary = s;
  return 0;
}
