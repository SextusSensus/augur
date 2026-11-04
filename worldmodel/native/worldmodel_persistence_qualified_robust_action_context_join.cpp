#include "worldmodel_persistence_qualified_robust_action_context_join.h"
#include <cmath>
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_persistence_qualified_robust_action_context_join_certificate
    scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
template <class T> bool zero(const T &x) {
  T z{};
  return std::memcmp(&x, &z, sizeof(x)) == 0;
}
bool unit_ok(uint32_t m, uint32_t u) {
  if (m == 1)
    return u == 1 || u == 2;
  if (m == 2)
    return u == 3 || u == 4;
  if (m == 3)
    return u == 5;
  return m == 4 && u == 6;
}
bool valid_context_summary(
    const wm_persistent_evidence_physical_context_reconstruction_certificate &c,
    const wm_persistent_evidence_physical_context_reconstruction_summary &s) {
  return s.struct_size == sizeof(s) && s.abi_version == 146 && s.status == 1 &&
         s.accepted == 1 && s.complete == 1 && s.proposal_only == 1 &&
         s.cycle_count == c.cycle_count && s.stratum_count == c.stratum_count &&
         s.evaluated_threshold_count == c.evaluated_threshold_count &&
         s.minimum_threshold == c.minimum_threshold &&
         s.maximum_threshold == c.maximum_threshold &&
         s.physical_context_recovered == c.physical_context_recovered &&
         s.persistent_collection_at_any_threshold ==
             c.persistent_collection_at_any_threshold &&
         !s.action_context_equivalence_proven && !s.minimax_optimality_proven &&
         !s.safety_proven && !s.collection_authorized &&
         !s.scheduling_authorized && !s.data_write_authorized &&
         !s.controller_authorized && !s.runtime_active &&
         !s.hardware_approved && !s.execution_authorized &&
         !s.policy_authorized && !s.safety_authorized &&
         s.reconstruction_id == c.reconstruction_id &&
         s.sensitivity_audit_id == c.sensitivity_audit_id &&
         s.trajectory_audit_id == c.trajectory_audit_id &&
         s.latest_gate_id == c.latest_gate_id &&
         s.source_audit_id == c.source_audit_id &&
         s.embodiment_id == c.embodiment_id &&
         s.action_space_id == c.action_space_id &&
         s.clock_domain_id == c.clock_domain_id &&
         s.calibration_identity == c.calibration_identity &&
         s.final_evaluation_partition_id == c.final_evaluation_partition_id;
}
bool valid_context(
    const wm_persistent_evidence_physical_context_reconstruction_certificate
        &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 146 || c.accepted != 1 ||
      c.status != 1 || c.complete != 1 || !c.reconstruction_revision ||
      c.cycle_count < 3 || c.cycle_count > WM_MAX_DEFICIT_AUDIT_CYCLES ||
      !c.stratum_count || c.stratum_count > WM_MAX_PHYSICAL_REGIME_STRATA ||
      !c.evaluated_threshold_count ||
      c.evaluated_threshold_count > WM_MAX_PERSISTENCE_THRESHOLDS ||
      c.minimum_threshold < 2 || c.maximum_threshold < c.minimum_threshold ||
      c.maximum_threshold - c.minimum_threshold + 1 !=
          c.evaluated_threshold_count ||
      c.sensitivity_replayed != 1 || c.sensitivity_summary_match != 1 ||
      c.trajectory_identity_match != 1 || c.latest_gate_replayed != 1 ||
      c.latest_gate_is_final != 1 || c.source_audit_identity_match != 1 ||
      c.inherited_strata_match != 1 || c.physical_context_recovered != 1 ||
      c.action_context_equivalence_proven || c.minimax_optimality_proven ||
      c.safety_proven || c.controller_authority_proven ||
      c.hardware_approval_proven || c.execution_authority_proven ||
      c.reserved0 || !c.reconstruction_evidence_hash || !c.reconstruction_id ||
      !c.reconstruction_provenance_hash || !c.sensitivity_identity ||
      !c.sensitivity_audit_id || !c.trajectory_identity ||
      !c.trajectory_audit_id || !c.latest_gate_identity || !c.latest_gate_id ||
      !c.source_audit_identity || !c.source_audit_id || !c.embodiment_id ||
      !c.action_space_id || !c.clock_domain_id || !c.calibration_identity ||
      !c.final_evaluation_partition_id || !c.source_diversity_policy_identity ||
      !c.source_diversity_policy_id)
    return false;
  bool any = false;
  for (uint32_t j = 0; j < WM_MAX_PERSISTENCE_THRESHOLDS; ++j) {
    if (j < c.evaluated_threshold_count) {
      if (c.evaluated_thresholds[j] != c.minimum_threshold + j ||
          c.collection_qualified_by_threshold[j] > 1)
        return false;
      any = any || c.collection_qualified_by_threshold[j] != 0;
    } else if (c.evaluated_thresholds[j] ||
               c.collection_qualified_by_threshold[j])
      return false;
  }
  if (c.persistent_collection_at_any_threshold != static_cast<uint32_t>(any))
    return false;
  for (uint32_t i = 0; i < WM_MAX_PHYSICAL_REGIME_STRATA; ++i) {
    const auto &r = c.results[i];
    if (i >= c.stratum_count) {
      if (!zero(r))
        return false;
      continue;
    }
    if (!r.regime_key_identity ||
        r.evaluated_threshold_count != c.evaluated_threshold_count ||
        r.passing_threshold_count > c.evaluated_threshold_count ||
        r.strictest_passing_threshold > c.maximum_threshold ||
        r.qualification_change_count > c.evaluated_threshold_count - 1 ||
        r.observed_qualified_suffix_cycles > c.cycle_count ||
        r.source_trajectory_class < 1 || r.source_trajectory_class > 6 ||
        r.reserved0 || r.reserved1)
      return false;
    for (uint32_t k = 0; k < i; ++k)
      if (c.results[k].regime_key_identity == r.regime_key_identity)
        return false;
    uint32_t pass = 0, strictest = 0, changes = 0;
    for (uint32_t j = 0; j < WM_MAX_PERSISTENCE_THRESHOLDS; ++j) {
      if (j < c.evaluated_threshold_count) {
        if (r.qualification_by_threshold[j] > 1 ||
            r.disposition_by_threshold[j] > 5)
          return false;
        pass += r.qualification_by_threshold[j];
        if (r.qualification_by_threshold[j])
          strictest = c.evaluated_thresholds[j];
        if (j && r.qualification_by_threshold[j] !=
                     r.qualification_by_threshold[j - 1])
          ++changes;
        if (j && r.qualification_by_threshold[j] >
                     r.qualification_by_threshold[j - 1])
          return false;
      } else if (r.qualification_by_threshold[j] ||
                 r.disposition_by_threshold[j])
        return false;
    }
    if (pass != r.passing_threshold_count ||
        strictest != r.strictest_passing_threshold ||
        changes != r.qualification_change_count)
      return false;
  }
  for (uint32_t j = 0; j < c.evaluated_threshold_count; ++j) {
    uint32_t all = 1;
    for (uint32_t i = 0; i < c.stratum_count; ++i)
      all &= c.results[i].qualification_by_threshold[j];
    if (all != c.collection_qualified_by_threshold[j])
      return false;
  }
  return true;
}
bool valid_action_summary(const wm_robust_typed_action_proposal_certificate &c,
                          const wm_robust_typed_action_proposal_summary &s) {
  return s.struct_size == sizeof(s) && s.abi_version == 105 &&
         s.status == c.status && s.accepted == 1 &&
         s.materialized == c.materialized && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.control_mode == c.control_mode &&
         s.channel_count == c.channel_count && !s.controller_authorized &&
         !s.runtime_active && !s.hardware_approved && !s.execution_authorized &&
         !s.policy_authorized && !s.safety_authorized &&
         s.action_id == c.action_id && s.candidate_id == c.candidate_id &&
         s.embodiment_id == c.embodiment_id &&
         s.action_space_id == c.action_space_id &&
         s.live_state_identity == c.live_state_identity;
}
bool valid_action(const wm_robust_typed_action_proposal_certificate &a) {
  if (a.struct_size != sizeof(a) || a.abi_version != 105 || a.accepted != 1 ||
      (a.status != 1 && a.status != 2) || a.materialized + a.abstained != 1 ||
      a.status != (a.materialized ? 1u : 2u) || !a.action_revision ||
      a.reserved0 || !a.action_evidence_hash || !a.action_id ||
      !a.action_provenance_hash || !a.action_schema_id ||
      !a.revalidation_identity || !a.revalidation_id || !a.context_identity ||
      !a.embodiment_id || !a.action_space_id || !a.live_state_identity)
    return false;
  if (a.materialized) {
    if (!a.candidate_id || a.control_mode < 1 || a.control_mode > 4 ||
        !a.channel_count || a.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS ||
        (a.control_mode == 4 && a.channel_count != 1))
      return false;
  } else if (a.candidate_id || a.control_mode || a.channel_count)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i) {
    if (i < a.channel_count) {
      if (!a.axis_ids[i] || (i && a.axis_ids[i - 1] >= a.axis_ids[i]) ||
          !unit_ok(a.control_mode, a.axis_units[i]) ||
          !std::isfinite(a.values[i]) || !std::isfinite(a.lower_bounds[i]) ||
          !std::isfinite(a.upper_bounds[i]) ||
          a.lower_bounds[i] > a.values[i] || a.values[i] > a.upper_bounds[i] ||
          (a.control_mode == 4 &&
           (a.lower_bounds[i] < 0 || a.upper_bounds[i] > 1)))
        return false;
    } else if (a.axis_ids[i] || a.axis_units[i] || a.values[i] != 0 ||
               a.lower_bounds[i] != 0 || a.upper_bounds[i] != 0)
      return false;
  }
  return true;
}
} // namespace

extern "C" uint32_t wm_join_persistence_qualified_robust_action_context(
    const wm_persistence_qualified_robust_action_context_join_request *q,
    wm_persistence_qualified_robust_action_context_join_certificate *out,
    wm_persistence_qualified_robust_action_context_join_summary *summary) {
  if (!q || !out || !summary || !q->context || !q->context_summary ||
      !q->action || !q->action_summary)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->context, sizeof(*q->context)) ||
      overlaps(summary, sizeof(*summary), q->context, sizeof(*q->context)) ||
      overlaps(out, sizeof(*out), q->context_summary,
               sizeof(*q->context_summary)) ||
      overlaps(summary, sizeof(*summary), q->context_summary,
               sizeof(*q->context_summary)) ||
      overlaps(out, sizeof(*out), q->action, sizeof(*q->action)) ||
      overlaps(summary, sizeof(*summary), q->action, sizeof(*q->action)) ||
      overlaps(out, sizeof(*out), q->action_summary,
               sizeof(*q->action_summary)) ||
      overlaps(summary, sizeof(*summary), q->action_summary,
               sizeof(*q->action_summary)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 147 ||
      q->proposal_only != 1 || !q->join_revision || q->reserved0 ||
      q->reserved1 || q->reserved2 || !q->required_persistence_threshold ||
      !q->join_evidence_hash || !q->join_id || !q->join_provenance_hash ||
      !q->expected_context_identity || !q->expected_action_identity ||
      !valid_context(*q->context) ||
      !valid_context_summary(*q->context, *q->context_summary) ||
      !valid_action(*q->action) ||
      !valid_action_summary(*q->action, *q->action_summary))
    return INVALID;
  const auto &ctx = *q->context;
  const auto &a = *q->action;
  uint64_t ci = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&ctx), sizeof(ctx)),
           ai = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&a), sizeof(a));
  if (!ci || !ai || ci != q->expected_context_identity ||
      ai != q->expected_action_identity)
    return INVALID;
  uint32_t found = 0, index = 0;
  for (uint32_t j = 0; j < ctx.evaluated_threshold_count; ++j)
    if (ctx.evaluated_thresholds[j] == q->required_persistence_threshold) {
      ++found;
      index = j;
    }
  if (found != 1)
    return INVALID;
  uint32_t all = 1;
  for (uint32_t i = 0; i < ctx.stratum_count; ++i)
    all &= ctx.results[i].qualification_by_threshold[index];
  if (all != ctx.collection_qualified_by_threshold[index])
    return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 147;
  c.accepted = 1;
  c.join_revision = q->join_revision;
  c.required_persistence_threshold = q->required_persistence_threshold;
  c.threshold_index = index;
  c.context_match = a.embodiment_id == ctx.embodiment_id &&
                    a.action_space_id == ctx.action_space_id;
  c.persistence_match = ctx.collection_qualified_by_threshold[index];
  c.action_available = a.materialized;
  c.all_regimes_qualified = all;
  c.join_evidence_hash = q->join_evidence_hash;
  c.join_id = q->join_id;
  c.join_provenance_hash = q->join_provenance_hash;
  c.context_identity = ci;
  c.reconstruction_id = ctx.reconstruction_id;
  c.sensitivity_audit_id = ctx.sensitivity_audit_id;
  c.action_identity = ai;
  c.action_id = a.action_id;
  c.action_schema_id = a.action_schema_id;
  c.action_context_identity = a.context_identity;
  c.live_state_identity = a.live_state_identity;
  c.embodiment_id = ctx.embodiment_id;
  c.action_space_id = ctx.action_space_id;
  c.clock_domain_id = ctx.clock_domain_id;
  c.calibration_identity = ctx.calibration_identity;
  c.final_evaluation_partition_id = ctx.final_evaluation_partition_id;
  if (!c.action_available)
    c.abstention_reason = 3;
  else if (!c.context_match)
    c.abstention_reason = 1;
  else if (!c.persistence_match)
    c.abstention_reason = 2;
  if (c.abstention_reason) {
    c.status = 2;
    c.abstained = 1;
  } else {
    c.status = 1;
    c.admitted = 1;
    c.candidate_id = a.candidate_id;
    c.control_mode = a.control_mode;
    c.channel_count = a.channel_count;
    std::memcpy(c.axis_ids, a.axis_ids, sizeof(c.axis_ids));
    std::memcpy(c.axis_units, a.axis_units, sizeof(c.axis_units));
    std::memcpy(c.values, a.values, sizeof(c.values));
    std::memcpy(c.lower_bounds, a.lower_bounds, sizeof(c.lower_bounds));
    std::memcpy(c.upper_bounds, a.upper_bounds, sizeof(c.upper_bounds));
  }
  wm_persistence_qualified_robust_action_context_join_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 147;
  s.status = c.status;
  s.accepted = 1;
  s.admitted = c.admitted;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.required_persistence_threshold = c.required_persistence_threshold;
  s.context_match = c.context_match;
  s.persistence_match = c.persistence_match;
  s.action_available = c.action_available;
  s.control_mode = c.control_mode;
  s.channel_count = c.channel_count;
  s.join_id = c.join_id;
  s.reconstruction_id = c.reconstruction_id;
  s.action_id = c.action_id;
  s.candidate_id = c.candidate_id;
  s.embodiment_id = c.embodiment_id;
  s.action_space_id = c.action_space_id;
  s.live_state_identity = c.live_state_identity;
  *out = c;
  *summary = s;
  return 0;
}
