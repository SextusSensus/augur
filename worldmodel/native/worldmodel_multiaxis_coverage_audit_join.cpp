#include "worldmodel_multiaxis_coverage_audit_join.h"

#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_multiaxis_coverage_audit_join_certificate cert_scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}
bool valid_join(const wm_conformal_uncertainty_join_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 117 || c.accepted != 1 ||
      c.status < WM_CONFORMAL_JOIN_ROBUST_WITHIN ||
      c.status > WM_CONFORMAL_JOIN_ABSTAINED || !c.join_revision ||
      c.source_type < 1 || c.source_type > 3 ||
      c.bound_count > WM_MAX_ROBUST_ACTION_CHANNELS ||
      c.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS || !c.join_id ||
      !c.dataset_id || !c.split_id || !c.sensor_id || !c.embodiment_id ||
      !c.action_space_id || c.reserved0)
    return false;
  if (c.evaluated) {
    if (c.abstained || c.status == WM_CONFORMAL_JOIN_ABSTAINED ||
        !c.channel_count || c.channel_count != c.bound_count ||
        c.complete_axis_join != 1 || c.common_calibration_context != 1)
      return false;
  } else if (c.status != WM_CONFORMAL_JOIN_ABSTAINED || c.abstained != 1 ||
             c.channel_count || c.candidate_id)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (i < c.bound_count) {
      if (!c.bound_identities[i] || !c.bound_ids[i])
        return false;
      if (c.evaluated && (!c.axis_ids[i] || !c.axis_units[i]))
        return false;
    } else if (c.bound_identities[i] || c.bound_ids[i] || c.axis_ids[i] ||
               c.axis_units[i])
      return false;
  return true;
}
bool valid_audit(const wm_held_out_conformal_coverage_audit_certificate &a) {
  if (a.struct_size != sizeof(a) || a.abi_version != 118 || a.accepted != 1 ||
      (a.status != WM_CONFORMAL_COVERAGE_AUDITED &&
       a.status != WM_CONFORMAL_COVERAGE_ABSTAINED) ||
      !a.audit_revision ||
      a.audit_count > WM_MAX_CONFORMAL_CALIBRATION_SCORES ||
      a.source_type < 1 || a.source_type > 3 || !a.axis_unit ||
      a.partitions_disjoint != 1 || a.context_match != 1 || a.reserved0 ||
      a.reserved1 || !a.audit_id || !a.audit_dataset_id || !a.audit_split_id ||
      !a.audit_partition_id || !a.bound_identity || !a.bound_id ||
      !a.sensor_id || !a.embodiment_id || !a.action_space_id || !a.axis_id)
    return false;
  uint64_t recomputed = 0;
  for (uint32_t i = 0; i < WM_MAX_CONFORMAL_CALIBRATION_SCORES; ++i)
    if (i < a.audit_count) {
      if (!std::isfinite(a.audit_absolute_errors[i]) ||
          a.audit_absolute_errors[i] < 0)
        return false;
      if (a.audit_absolute_errors[i] <= a.tested_bound)
        ++recomputed;
    } else if (a.audit_absolute_errors[i] != 0)
      return false;
  if (a.audited) {
    if (a.status != WM_CONFORMAL_COVERAGE_AUDITED || a.abstained ||
        !a.audit_count || a.trial_count != a.audit_count ||
        a.covered_count != recomputed || a.covered_count > a.trial_count ||
        !a.coverage_denominator || !std::isfinite(a.tested_bound) ||
        a.tested_bound < 0)
      return false;
    const uint64_t g = std::gcd(a.covered_count, a.trial_count);
    if (a.coverage_numerator != a.covered_count / g ||
        a.coverage_denominator != a.trial_count / g)
      return false;
  } else if (a.status != WM_CONFORMAL_COVERAGE_ABSTAINED || a.abstained != 1 ||
             a.audit_count || a.covered_count || a.trial_count ||
             a.coverage_numerator || a.coverage_denominator ||
             a.tested_bound != 0)
    return false;
  return true;
}
bool mul(uint64_t a, uint64_t b, uint64_t &v) {
  if (a && b > std::numeric_limits<uint64_t>::max() / a)
    return false;
  v = a * b;
  return true;
}
} // namespace
extern "C" uint32_t wm_join_multiaxis_coverage_audits(
    const wm_multiaxis_coverage_audit_join_request *q,
    wm_multiaxis_coverage_audit_join_certificate *out,
    wm_multiaxis_coverage_audit_join_summary *summary) {
  if (!q || !out || !summary || !q->conformal_join ||
      (q->audit_count && !q->audits))
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->conformal_join,
               sizeof(*q->conformal_join)) ||
      overlaps(summary, sizeof(*summary), q->conformal_join,
               sizeof(*q->conformal_join)))
    return ALIAS;
  if (q->audit_count && (overlaps(out, sizeof(*out), q->audits,
                                  sizeof(*q->audits) * q->audit_count) ||
                         overlaps(summary, sizeof(*summary), q->audits,
                                  sizeof(*q->audits) * q->audit_count)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 119 ||
      q->proposal_only != 1 || !q->join_revision ||
      q->audit_count > WM_MAX_ROBUST_ACTION_CHANNELS || q->reserved0 ||
      q->reserved1 || q->reserved2 || !q->join_evidence_hash || !q->join_id ||
      !q->join_provenance_hash || !q->expected_conformal_join_identity ||
      !valid_join(*q->conformal_join))
    return INVALID;
  const auto &j = *q->conformal_join;
  const uint64_t ji = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&j), sizeof(j));
  if (!ji || ji != q->expected_conformal_join_identity ||
      q->audit_count != j.bound_count)
    return INVALID;
  for (uint32_t i = q->audit_count; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (q->expected_audit_identities[i])
      return INVALID;
  uint64_t ais[WM_MAX_ROBUST_ACTION_CHANNELS]{},
      aids[WM_MAX_ROBUST_ACTION_CHANNELS]{},
      bis[WM_MAX_ROBUST_ACTION_CHANNELS]{},
      axes[WM_MAX_ROBUST_ACTION_CHANNELS]{},
      covered[WM_MAX_ROBUST_ACTION_CHANNELS]{},
      trials[WM_MAX_ROBUST_ACTION_CHANNELS]{},
      nums[WM_MAX_ROBUST_ACTION_CHANNELS]{},
      dens[WM_MAX_ROBUST_ACTION_CHANNELS]{};
  uint32_t units[WM_MAX_ROBUST_ACTION_CHANNELS]{};
  bool seen[WM_MAX_ROBUST_ACTION_CHANNELS]{}, supported = j.evaluated != 0;
  uint64_t dataset = 0, split = 0, partition = 0, sensor = 0, embodiment = 0,
           space = 0;
  for (uint32_t k = 0; k < q->audit_count; ++k) {
    const auto &a = q->audits[k];
    if (!valid_audit(a))
      return INVALID;
    const uint64_t ai = wm_certificate_content_id(
        reinterpret_cast<const unsigned char *>(&a), sizeof(a));
    if (!ai || ai != q->expected_audit_identities[k])
      return INVALID;
    uint32_t pos = q->audit_count;
    for (uint32_t i = 0; i < j.bound_count; ++i)
      if (a.bound_identity == j.bound_identities[i]) {
        pos = i;
        break;
      }
    if (pos == q->audit_count || seen[pos] || a.bound_id != j.bound_ids[pos])
      return INVALID;
    seen[pos] = true;
    if (k) {
      if (a.audit_dataset_id != dataset || a.audit_split_id != split ||
          a.audit_partition_id != partition || a.sensor_id != sensor ||
          a.embodiment_id != embodiment || a.action_space_id != space)
        return INVALID;
    } else {
      dataset = a.audit_dataset_id;
      split = a.audit_split_id;
      partition = a.audit_partition_id;
      sensor = a.sensor_id;
      embodiment = a.embodiment_id;
      space = a.action_space_id;
    }
    if (dataset != j.dataset_id || split != j.split_id ||
        sensor != j.sensor_id || embodiment != j.embodiment_id ||
        space != j.action_space_id || a.source_type != j.source_type)
      return INVALID;
    if (j.evaluated &&
        (a.axis_id != j.axis_ids[pos] || a.axis_unit != j.axis_units[pos]))
      return INVALID;
    ais[pos] = ai;
    aids[pos] = a.audit_id;
    bis[pos] = a.bound_identity;
    axes[pos] = a.axis_id;
    units[pos] = a.axis_unit;
    covered[pos] = a.covered_count;
    trials[pos] = a.trial_count;
    nums[pos] = a.coverage_numerator;
    dens[pos] = a.coverage_denominator;
    if (!a.audited)
      supported = false;
  }
  for (uint32_t i = 0; i < q->audit_count; ++i)
    if (!seen[i])
      return INVALID;
  uint32_t weakest = 0;
  if (supported) {
    for (uint32_t i = 1; i < q->audit_count; ++i) {
      uint64_t left = 0, right = 0;
      if (!mul(nums[i], dens[weakest], left) ||
          !mul(nums[weakest], dens[i], right))
        return INVALID;
      if (left < right || (left == right && axes[i] < axes[weakest]))
        weakest = i;
    }
  }
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 119;
  c.accepted = 1;
  c.status = supported ? WM_MULTIAXIS_COVERAGE_JOINED
                       : WM_MULTIAXIS_COVERAGE_ABSTAINED;
  c.joined = supported ? 1U : 0U;
  c.abstained = supported ? 0U : 1U;
  c.join_revision = q->join_revision;
  c.axis_count = q->audit_count;
  c.source_type = j.source_type;
  c.complete_axis_join = 1;
  c.common_audit_context = q->audit_count ? 1U : 0U;
  c.weakest_axis_defined = supported ? 1U : 0U;
  c.join_evidence_hash = q->join_evidence_hash;
  c.join_id = q->join_id;
  c.join_provenance_hash = q->join_provenance_hash;
  c.conformal_join_identity = ji;
  c.conformal_join_id = j.join_id;
  c.audit_dataset_id = dataset;
  c.audit_split_id = split;
  c.audit_partition_id = partition;
  c.sensor_id = sensor;
  c.embodiment_id = embodiment;
  c.action_space_id = space;
  if (supported) {
    c.weakest_axis_id = axes[weakest];
    c.weakest_audit_id = aids[weakest];
    c.weakest_coverage_numerator = nums[weakest];
    c.weakest_coverage_denominator = dens[weakest];
  }
  std::memcpy(c.audit_identities, ais, sizeof(ais));
  std::memcpy(c.audit_ids, aids, sizeof(aids));
  std::memcpy(c.bound_identities, bis, sizeof(bis));
  std::memcpy(c.axis_ids, axes, sizeof(axes));
  std::memcpy(c.axis_units, units, sizeof(units));
  std::memcpy(c.covered_counts, covered, sizeof(covered));
  std::memcpy(c.trial_counts, trials, sizeof(trials));
  std::memcpy(c.coverage_numerators, nums, sizeof(nums));
  std::memcpy(c.coverage_denominators, dens, sizeof(dens));
  wm_multiaxis_coverage_audit_join_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 119;
  s.status = c.status;
  s.accepted = 1;
  s.joined = c.joined;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.axis_count = c.axis_count;
  s.source_type = c.source_type;
  s.weakest_axis_defined = c.weakest_axis_defined;
  s.join_id = c.join_id;
  s.conformal_join_id = c.conformal_join_id;
  s.weakest_axis_id = c.weakest_axis_id;
  s.weakest_coverage_numerator = c.weakest_coverage_numerator;
  s.weakest_coverage_denominator = c.weakest_coverage_denominator;
  *out = c;
  *summary = s;
  return 0;
}
