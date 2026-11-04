#include "worldmodel_coverage_qualified_calibrated_proposal.h"

#include <cmath>
#include <cstddef>
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_coverage_qualified_calibrated_proposal_certificate cert_scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto *pa = static_cast<const unsigned char *>(a);
  const auto *pb = static_cast<const unsigned char *>(b);
  return pa < pb + bn && pb < pa + an;
}
bool unit_ok(uint32_t mode, uint32_t unit) {
  if (mode == WM_ROBUST_CONTROL_JOINT_POSITION)
    return unit == WM_ROBUST_ACTION_UNIT_RADIAN ||
           unit == WM_ROBUST_ACTION_UNIT_METER;
  if (mode == WM_ROBUST_CONTROL_JOINT_VELOCITY)
    return unit == WM_ROBUST_ACTION_UNIT_RADIAN_PER_SECOND ||
           unit == WM_ROBUST_ACTION_UNIT_METER_PER_SECOND;
  if (mode == WM_ROBUST_CONTROL_JOINT_TORQUE)
    return unit == WM_ROBUST_ACTION_UNIT_NEWTON_METER;
  return mode == WM_ROBUST_CONTROL_GRIPPER_NORMALIZED &&
         unit == WM_ROBUST_ACTION_UNIT_NORMALIZED;
}
bool valid_context(
    const wm_coverage_gate_context_reconstruction_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 122 || c.accepted != 1 ||
      c.status < WM_COVERAGE_CONTEXT_SUFFICIENT ||
      c.status > WM_COVERAGE_CONTEXT_ABSTAINED || c.reconstructed != 1 ||
      !c.reconstruction_revision || !c.axis_count ||
      c.axis_count > WM_MAX_ROBUST_ACTION_CHANNELS || c.source_type < 1 ||
      c.source_type > 3 || c.complete_identity_chain != 1 ||
      c.complete_physical_context != 1 || c.iid_proven || c.reserved0 ||
      !c.reconstruction_id || !c.gate_identity || !c.gate_id ||
      !c.bound_identity || !c.bound_id || !c.audit_join_identity ||
      !c.audit_join_id || !c.audit_dataset_id || !c.audit_split_id ||
      !c.audit_partition_id || !c.sensor_id || !c.embodiment_id ||
      !c.action_space_id || !c.assumption_declaration_id ||
      !c.family_delta_numerator || !c.family_delta_denominator ||
      !c.threshold_numerator || !c.threshold_denominator)
    return false;
  if (c.status == WM_COVERAGE_CONTEXT_SUFFICIENT) {
    if (c.abstained || c.evidence_sufficient != 1 || !c.limiting_axis_id ||
        !std::isfinite(c.weakest_lower_bound) ||
        !std::isfinite(c.signed_margin) ||
        c.signed_margin < -WM_COVERAGE_THRESHOLD_COMPARISON_TOLERANCE)
      return false;
  } else if (c.status == WM_COVERAGE_CONTEXT_INSUFFICIENT) {
    if (c.abstained || c.evidence_sufficient || !c.limiting_axis_id ||
        !std::isfinite(c.weakest_lower_bound) ||
        !std::isfinite(c.signed_margin) ||
        c.signed_margin >= -WM_COVERAGE_THRESHOLD_COMPARISON_TOLERANCE)
      return false;
  } else if (c.abstained != 1 || c.evidence_sufficient || c.limiting_axis_id ||
             c.weakest_lower_bound != 0 || c.signed_margin != 0)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (i < c.axis_count) {
      if (!c.axis_ids[i] || !c.axis_units[i] ||
          (i && c.axis_ids[i - 1] >= c.axis_ids[i]))
        return false;
    } else if (c.axis_ids[i] || c.axis_units[i])
      return false;
  return true;
}
bool valid_proposal(const wm_robust_calibrated_axis_transform_certificate &p) {
  if (p.struct_size != sizeof(p) || p.abi_version != 107 || p.accepted != 1 ||
      (p.status != WM_ROBUST_CALIBRATION_VALID &&
       p.status != WM_ROBUST_CALIBRATION_ABSTAINED) ||
      !p.calibration_revision || p.reserved0 || !p.calibration_id ||
      !p.mapping_identity || !p.mapping_id || !p.context_identity ||
      !p.embodiment_id || !p.action_space_id || !p.live_state_identity ||
      p.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS)
    return false;
  if (p.valid) {
    if (p.status != WM_ROBUST_CALIBRATION_VALID || p.abstained ||
        !p.candidate_id || p.control_mode < 1 || p.control_mode > 4 ||
        !p.channel_count)
      return false;
  } else if (p.status != WM_ROBUST_CALIBRATION_ABSTAINED || p.abstained != 1 ||
             p.candidate_id || p.control_mode || p.channel_count)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (i < p.channel_count) {
      if (!p.target_axis_ids[i] ||
          (i && p.target_axis_ids[i - 1] >= p.target_axis_ids[i]) ||
          !p.source_units[i] || !unit_ok(p.control_mode, p.target_units[i]) ||
          !std::isfinite(p.gains[i]) || p.gains[i] <= 0 ||
          !std::isfinite(p.offsets[i]) || !std::isfinite(p.values[i]) ||
          !std::isfinite(p.lower_bounds[i]) ||
          !std::isfinite(p.upper_bounds[i]) ||
          p.lower_bounds[i] > p.values[i] || p.values[i] > p.upper_bounds[i])
        return false;
    } else if (p.target_axis_ids[i] || p.source_units[i] || p.target_units[i] ||
               p.gains[i] != 0 || p.offsets[i] != 0 || p.values[i] != 0 ||
               p.lower_bounds[i] != 0 || p.upper_bounds[i] != 0)
      return false;
  return true;
}
} // namespace
extern "C" uint32_t wm_qualify_calibrated_proposal_by_coverage(
    const wm_coverage_qualified_calibrated_proposal_request *q,
    wm_coverage_qualified_calibrated_proposal_certificate *out,
    wm_coverage_qualified_calibrated_proposal_summary *summary) {
  if (!q || !out || !summary || !q->context || !q->proposal)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->context, sizeof(*q->context)) ||
      overlaps(summary, sizeof(*summary), q->context, sizeof(*q->context)) ||
      overlaps(out, sizeof(*out), q->proposal, sizeof(*q->proposal)) ||
      overlaps(summary, sizeof(*summary), q->proposal, sizeof(*q->proposal)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 123 ||
      q->proposal_only != 1 || !q->qualification_revision || q->reserved0 ||
      q->reserved1 || q->reserved2 || q->reserved3 ||
      !q->qualification_evidence_hash || !q->qualification_id ||
      !q->qualification_provenance_hash || !q->expected_context_identity ||
      !q->expected_proposal_identity || !valid_context(*q->context) ||
      !valid_proposal(*q->proposal))
    return INVALID;
  const auto &x = *q->context;
  const auto &p = *q->proposal;
  const uint64_t xi = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&x), sizeof(x)),
                 pi = wm_certificate_content_id(
                     reinterpret_cast<const unsigned char *>(&p), sizeof(p));
  if (!xi || !pi || xi != q->expected_context_identity ||
      pi != q->expected_proposal_identity ||
      x.embodiment_id != p.embodiment_id ||
      x.action_space_id != p.action_space_id)
    return INVALID;
  if (p.valid) {
    if (x.axis_count != p.channel_count)
      return INVALID;
    for (uint32_t i = 0; i < x.axis_count; ++i)
      if (x.axis_ids[i] != p.target_axis_ids[i] ||
          x.axis_units[i] != p.target_units[i])
        return INVALID;
  }
  const bool qualified = x.evidence_sufficient && p.valid;
  uint32_t reason = 0;
  if (!qualified)
    reason = !x.evidence_sufficient
                 ? (x.status == WM_COVERAGE_CONTEXT_INSUFFICIENT
                        ? WM_COVERAGE_ABSTAIN_EVIDENCE_INSUFFICIENT
                        : WM_COVERAGE_ABSTAIN_EVIDENCE_UNAVAILABLE)
                 : WM_COVERAGE_ABSTAIN_PROPOSAL_UNAVAILABLE;
  auto &c = cert_scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 123;
  c.accepted = 1;
  c.status = qualified ? WM_COVERAGE_QUALIFIED_PROPOSAL_VALID
                       : WM_COVERAGE_QUALIFIED_PROPOSAL_ABSTAINED;
  c.qualified = qualified ? 1U : 0U;
  c.abstained = qualified ? 0U : 1U;
  c.qualification_revision = q->qualification_revision;
  c.abstention_reason = reason;
  c.evidence_sufficient = x.evidence_sufficient;
  c.physical_context_match = 1;
  c.qualification_evidence_hash = q->qualification_evidence_hash;
  c.qualification_id = q->qualification_id;
  c.qualification_provenance_hash = q->qualification_provenance_hash;
  c.context_identity = xi;
  c.context_reconstruction_id = x.reconstruction_id;
  c.proposal_identity = pi;
  c.calibration_id = p.calibration_id;
  c.robust_context_identity = p.context_identity;
  c.embodiment_id = x.embodiment_id;
  c.action_space_id = x.action_space_id;
  c.live_state_identity = p.live_state_identity;
  c.audit_dataset_id = x.audit_dataset_id;
  c.audit_split_id = x.audit_split_id;
  c.audit_partition_id = x.audit_partition_id;
  c.sensor_id = x.sensor_id;
  c.assumption_declaration_id = x.assumption_declaration_id;
  c.family_delta_numerator = x.family_delta_numerator;
  c.family_delta_denominator = x.family_delta_denominator;
  c.threshold_numerator = x.threshold_numerator;
  c.threshold_denominator = x.threshold_denominator;
  c.limiting_axis_id = x.limiting_axis_id;
  c.weakest_lower_bound = x.weakest_lower_bound;
  c.evidence_margin = x.signed_margin;
  if (qualified) {
    c.control_mode = p.control_mode;
    c.channel_count = p.channel_count;
    c.candidate_id = p.candidate_id;
    std::memcpy(c.axis_ids, p.target_axis_ids, sizeof(c.axis_ids));
    std::memcpy(c.axis_units, p.target_units, sizeof(c.axis_units));
    std::memcpy(c.values, p.values, sizeof(c.values));
    std::memcpy(c.lower_bounds, p.lower_bounds, sizeof(c.lower_bounds));
    std::memcpy(c.upper_bounds, p.upper_bounds, sizeof(c.upper_bounds));
  }
  wm_coverage_qualified_calibrated_proposal_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 123;
  s.status = c.status;
  s.accepted = 1;
  s.qualified = c.qualified;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.control_mode = c.control_mode;
  s.channel_count = c.channel_count;
  s.evidence_sufficient = c.evidence_sufficient;
  s.physical_context_match = 1;
  s.qualification_id = c.qualification_id;
  s.candidate_id = c.candidate_id;
  s.embodiment_id = c.embodiment_id;
  s.action_space_id = c.action_space_id;
  s.live_state_identity = c.live_state_identity;
  s.limiting_axis_id = c.limiting_axis_id;
  *out = c;
  *summary = s;
  return 0;
}
