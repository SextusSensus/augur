#include "worldmodel_evidence_bound_minimax_scenario_regime_coverage.h"
#include <cmath>
#include <cstring>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_evidence_bound_minimax_scenario_regime_coverage_certificate
    scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
uint64_t mag(int64_t x) {
  return x >= 0 ? static_cast<uint64_t>(x)
                : static_cast<uint64_t>(-(x + 1)) + 1;
}
bool zero(const void *p, size_t n) {
  const auto *b = static_cast<const unsigned char *>(p);
  for (size_t i = 0; i < n; ++i)
    if (b[i])
      return false;
  return true;
}
bool valid_matrix(const wm_exact_finite_scenario_loss_matrix &m) {
  if (m.struct_size != sizeof(m) || m.abi_version != 149 ||
      m.proposal_only != 1 || !m.matrix_revision || m.candidate_count < 2 ||
      m.candidate_count > WM_MAX_MINIMAX_CANDIDATES || m.scenario_count < 2 ||
      m.scenario_count > WM_MAX_MINIMAX_SCENARIOS || m.reserved0 ||
      m.reserved1 || !m.matrix_evidence_hash || !m.matrix_id ||
      !m.matrix_provenance_hash || !m.cost_semantics_id)
    return false;
  for (uint32_t i = 0; i < WM_MAX_MINIMAX_CANDIDATES; ++i)
    if (i < m.candidate_count) {
      if (!m.candidate_ids[i] ||
          (i && m.candidate_ids[i - 1] >= m.candidate_ids[i]))
        return false;
    } else if (m.candidate_ids[i])
      return false;
  for (uint32_t j = 0; j < WM_MAX_MINIMAX_SCENARIOS; ++j)
    if (j < m.scenario_count) {
      if (!m.scenario_ids[j] ||
          (j && m.scenario_ids[j - 1] >= m.scenario_ids[j]))
        return false;
    } else if (m.scenario_ids[j])
      return false;
  for (uint32_t i = 0; i < WM_MAX_MINIMAX_CANDIDATES; ++i)
    for (uint32_t j = 0; j < WM_MAX_MINIMAX_SCENARIOS; ++j) {
      uint32_t k = i * WM_MAX_MINIMAX_SCENARIOS + j;
      if (i < m.candidate_count && j < m.scenario_count) {
        uint64_t d = m.loss_denominators[k];
        if (!d || std::gcd(mag(m.loss_numerators[k]), d) != 1)
          return false;
      } else if (m.loss_numerators[k] || m.loss_denominators[k])
        return false;
    }
  return true;
}
bool valid_action(
    const wm_current_time_persistence_qualified_action_join_certificate &c,
    const wm_current_time_persistence_qualified_action_join_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 148 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.current + c.abstained != 1 ||
      !c.join_revision || c.abstention_reason > 4 ||
      !c.required_persistence_threshold || c.physical_context_match != 1 ||
      c.exact_age_verified != 1 || c.observation_authenticity_proven ||
      c.oscillator_truth_proven || c.minimax_optimality_proven ||
      c.safety_proven || c.reserved0 || c.reserved1 || !c.join_evidence_hash ||
      !c.join_id || !c.join_provenance_hash || !c.reconstruction_id ||
      !c.embodiment_id || !c.action_space_id || !c.clock_domain_id)
    return false;
  if (s.struct_size != sizeof(s) || s.abi_version != 148 ||
      s.status != c.status || s.accepted != 1 || s.current != c.current ||
      s.abstained != c.abstained || s.proposal_only != 1 ||
      s.abstention_reason != c.abstention_reason || s.join_id != c.join_id ||
      s.candidate_id != c.candidate_id || s.embodiment_id != c.embodiment_id ||
      s.action_space_id != c.action_space_id ||
      s.clock_domain_id != c.clock_domain_id ||
      s.control_mode != c.control_mode || s.channel_count != c.channel_count ||
      s.controller_authorized || s.runtime_active || s.hardware_approved ||
      s.execution_authorized || s.policy_authorized || s.safety_authorized)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i) {
    if (i < c.channel_count) {
      if (!c.axis_ids[i] || !c.axis_units[i] ||
          (i && c.axis_ids[i - 1] >= c.axis_ids[i]) ||
          !std::isfinite(c.values[i]) || !std::isfinite(c.lower_bounds[i]) ||
          !std::isfinite(c.upper_bounds[i]) ||
          c.lower_bounds[i] > c.values[i] || c.values[i] > c.upper_bounds[i])
        return false;
    } else if (c.axis_ids[i] || c.axis_units[i] || c.values[i] != 0 ||
               c.lower_bounds[i] != 0 || c.upper_bounds[i] != 0)
      return false;
  }
  return true;
}
bool valid_minimax(
    const wm_exact_finite_scenario_minimax_action_witness_certificate &c,
    const wm_exact_finite_scenario_minimax_action_witness_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 149 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.witnessed + c.abstained != 1 ||
      !c.witness_revision || c.abstention_reason > 3 || c.candidate_count < 2 ||
      c.candidate_count > WM_MAX_MINIMAX_CANDIDATES || c.scenario_count < 2 ||
      c.scenario_count > WM_MAX_MINIMAX_SCENARIOS ||
      c.exact_rational_comparison != 1 || !c.minimax_tie_count ||
      !c.finite_set_minimax_proven || c.scenario_completeness_proven ||
      c.loss_model_truth_proven || c.adversary_realizability_proven ||
      c.global_action_optimality_proven || c.safety_proven || c.reserved0 ||
      c.reserved1 || !c.witness_evidence_hash || !c.witness_id ||
      !c.witness_provenance_hash || !c.current_action_identity ||
      !c.matrix_identity || !c.matrix_id || !c.cost_semantics_id ||
      !c.minimax_candidate_id || !c.minimax_worst_loss_denominator ||
      !c.minimax_worst_scenario_id)
    return false;
  for (uint32_t i = 0; i < WM_MAX_MINIMAX_CANDIDATES; ++i)
    if (i < c.candidate_count) {
      if (!c.candidate_ids[i] ||
          (i && c.candidate_ids[i - 1] >= c.candidate_ids[i]) ||
          !c.candidate_worst_loss_denominators[i] ||
          !c.candidate_worst_scenario_ids[i])
        return false;
    } else if (c.candidate_ids[i] || c.candidate_worst_loss_numerators[i] ||
               c.candidate_worst_loss_denominators[i] ||
               c.candidate_worst_scenario_ids[i])
      return false;
  if (s.struct_size != sizeof(s) || s.abi_version != 149 ||
      s.status != c.status || s.accepted != 1 || s.witnessed != c.witnessed ||
      s.abstained != c.abstained || s.proposal_only != 1 ||
      s.abstention_reason != c.abstention_reason ||
      s.candidate_count != c.candidate_count ||
      s.scenario_count != c.scenario_count ||
      s.minimax_tie_count != c.minimax_tie_count ||
      s.finite_set_minimax_proven != 1 || s.witness_id != c.witness_id ||
      s.current_action_join_id != c.current_action_join_id ||
      s.matrix_id != c.matrix_id ||
      s.current_candidate_id != c.current_candidate_id ||
      s.minimax_candidate_id != c.minimax_candidate_id ||
      s.minimax_worst_scenario_id != c.minimax_worst_scenario_id ||
      s.minimax_worst_loss_numerator != c.minimax_worst_loss_numerator ||
      s.minimax_worst_loss_denominator != c.minimax_worst_loss_denominator ||
      s.controller_authorized || s.runtime_active || s.hardware_approved ||
      s.execution_authorized || s.policy_authorized || s.safety_authorized)
    return false;
  return true;
}
bool valid_context(
    const wm_persistent_evidence_physical_context_reconstruction_certificate &c,
    const wm_persistent_evidence_physical_context_reconstruction_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 146 || c.accepted != 1 ||
      c.status != 1 || c.complete != 1 || !c.reconstruction_revision ||
      !c.stratum_count || c.stratum_count > WM_MAX_PHYSICAL_REGIME_STRATA ||
      !c.physical_context_recovered || c.action_context_equivalence_proven ||
      c.minimax_optimality_proven || c.safety_proven ||
      c.controller_authority_proven || c.hardware_approval_proven ||
      c.execution_authority_proven || c.reserved0 ||
      !c.reconstruction_evidence_hash || !c.reconstruction_id ||
      !c.reconstruction_provenance_hash || !c.embodiment_id ||
      !c.action_space_id || !c.clock_domain_id || !c.calibration_identity ||
      !c.final_evaluation_partition_id)
    return false;
  if (s.struct_size != sizeof(s) || s.abi_version != 146 || s.status != 1 ||
      s.accepted != 1 || s.complete != 1 || s.proposal_only != 1 ||
      s.stratum_count != c.stratum_count ||
      s.physical_context_recovered != c.physical_context_recovered ||
      s.persistent_collection_at_any_threshold !=
          c.persistent_collection_at_any_threshold ||
      s.reconstruction_id != c.reconstruction_id ||
      s.embodiment_id != c.embodiment_id ||
      s.action_space_id != c.action_space_id ||
      s.clock_domain_id != c.clock_domain_id ||
      s.calibration_identity != c.calibration_identity ||
      s.final_evaluation_partition_id != c.final_evaluation_partition_id ||
      s.collection_authorized || s.scheduling_authorized ||
      s.data_write_authorized || s.controller_authorized || s.runtime_active ||
      s.hardware_approved || s.execution_authorized || s.policy_authorized ||
      s.safety_authorized)
    return false;
  for (uint32_t i = 0; i < WM_MAX_PHYSICAL_REGIME_STRATA; ++i)
    if (i < c.stratum_count) {
      if (!c.results[i].regime_key_identity)
        return false;
      for (uint32_t j = 0; j < i; ++j)
        if (c.results[j].regime_key_identity ==
            c.results[i].regime_key_identity)
          return false;
    } else if (!zero(&c.results[i], sizeof(c.results[i])))
      return false;
  return true;
}
bool valid_correspondence(
    const wm_minimax_scenario_regime_correspondence &x,
    const wm_exact_finite_scenario_loss_matrix &m,
    const wm_persistent_evidence_physical_context_reconstruction_certificate
        &c) {
  if (x.struct_size != sizeof(x) || x.abi_version != 150 ||
      x.proposal_only != 1 || !x.correspondence_revision || !x.mapping_count ||
      x.mapping_count > m.scenario_count || x.reserved0 || x.reserved1 ||
      x.reserved2 || !x.correspondence_evidence_hash || !x.correspondence_id ||
      !x.correspondence_provenance_hash || x.matrix_id != m.matrix_id)
    return false;
  for (uint32_t i = 0; i < WM_MAX_MINIMAX_SCENARIOS; ++i)
    if (i < x.mapping_count) {
      if (!x.scenario_ids[i] || !x.regime_key_identities[i] ||
          (i && x.scenario_ids[i - 1] >= x.scenario_ids[i]))
        return false;
      bool scenario = false, regime = false;
      for (uint32_t j = 0; j < m.scenario_count; ++j)
        scenario |= x.scenario_ids[i] == m.scenario_ids[j];
      for (uint32_t j = 0; j < c.stratum_count; ++j)
        regime |=
            x.regime_key_identities[i] == c.results[j].regime_key_identity;
      if (!scenario || !regime)
        return false;
    } else if (x.scenario_ids[i] || x.regime_key_identities[i])
      return false;
  return true;
}
} // namespace

extern "C" uint32_t wm_audit_evidence_bound_minimax_scenario_regime_coverage(
    const wm_evidence_bound_minimax_scenario_regime_coverage_request *q,
    wm_evidence_bound_minimax_scenario_regime_coverage_certificate *out,
    wm_evidence_bound_minimax_scenario_regime_coverage_summary *summary) {
  if (!q || !out || !summary || !q->minimax || !q->minimax_summary ||
      !q->action || !q->action_summary || !q->matrix || !q->context ||
      !q->context_summary || !q->correspondence)
    return INVALID;
  const void *inputs[] = {q,          q->minimax,         q->minimax_summary,
                          q->action,  q->action_summary,  q->matrix,
                          q->context, q->context_summary, q->correspondence};
  const size_t sizes[] = {sizeof(*q),
                          sizeof(*q->minimax),
                          sizeof(*q->minimax_summary),
                          sizeof(*q->action),
                          sizeof(*q->action_summary),
                          sizeof(*q->matrix),
                          sizeof(*q->context),
                          sizeof(*q->context_summary),
                          sizeof(*q->correspondence)};
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (size_t i = 0; i < 9; ++i)
    if (overlaps(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlaps(summary, sizeof(*summary), inputs[i], sizes[i]))
      return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 150 ||
      q->proposal_only != 1 || !q->audit_revision || q->reserved0 ||
      q->reserved1 || q->reserved2 || q->reserved3 || !q->audit_evidence_hash ||
      !q->audit_id || !q->audit_provenance_hash ||
      !q->expected_minimax_identity || !q->expected_action_identity ||
      !q->expected_matrix_identity || !q->expected_context_identity ||
      !q->expected_correspondence_identity ||
      !valid_minimax(*q->minimax, *q->minimax_summary) ||
      !valid_action(*q->action, *q->action_summary) ||
      !valid_matrix(*q->matrix) ||
      !valid_context(*q->context, *q->context_summary) ||
      !valid_correspondence(*q->correspondence, *q->matrix, *q->context))
    return INVALID;
  const auto &w = *q->minimax;
  const auto &a = *q->action;
  const auto &m = *q->matrix;
  const auto &c = *q->context;
  const auto &x = *q->correspondence;
  uint64_t wi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&w), sizeof(w)),
           ai = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&a), sizeof(a)),
           mi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&m), sizeof(m)),
           ci = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&c), sizeof(c)),
           xi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&x), sizeof(x));
  if (!wi || !ai || !mi || !ci || !xi || wi != q->expected_minimax_identity ||
      ai != q->expected_action_identity || mi != q->expected_matrix_identity ||
      ci != q->expected_context_identity ||
      xi != q->expected_correspondence_identity ||
      w.current_action_identity != ai || w.matrix_identity != mi ||
      w.matrix_id != m.matrix_id || w.candidate_count != m.candidate_count ||
      w.scenario_count != m.scenario_count ||
      w.cost_semantics_id != m.cost_semantics_id ||
      a.reconstruction_id != c.reconstruction_id ||
      a.embodiment_id != c.embodiment_id ||
      a.action_space_id != c.action_space_id ||
      a.clock_domain_id != c.clock_domain_id)
    return INVALID;
  for (uint32_t i = 0; i < m.candidate_count; ++i)
    if (w.candidate_ids[i] != m.candidate_ids[i])
      return INVALID;
  auto &o = scratch;
  std::memset(&o, 0, sizeof(o));
  o.struct_size = sizeof(o);
  o.abi_version = 150;
  o.accepted = 1;
  o.audit_revision = q->audit_revision;
  o.scenario_count = m.scenario_count;
  o.mapping_count = x.mapping_count;
  o.recovered_regime_count = c.stratum_count;
  o.mapped_scenario_count = x.mapping_count;
  o.action_lineage_match = 1;
  o.every_scenario_mapped = x.mapping_count == m.scenario_count;
  o.audit_evidence_hash = q->audit_evidence_hash;
  o.audit_id = q->audit_id;
  o.audit_provenance_hash = q->audit_provenance_hash;
  o.minimax_identity = wi;
  o.minimax_witness_id = w.witness_id;
  o.action_identity = ai;
  o.action_join_id = a.join_id;
  o.matrix_identity = mi;
  o.matrix_id = m.matrix_id;
  o.context_identity = ci;
  o.reconstruction_id = c.reconstruction_id;
  o.correspondence_identity = xi;
  o.correspondence_id = x.correspondence_id;
  o.embodiment_id = c.embodiment_id;
  o.action_space_id = c.action_space_id;
  o.clock_domain_id = c.clock_domain_id;
  o.calibration_identity = c.calibration_identity;
  o.final_evaluation_partition_id = c.final_evaluation_partition_id;
  o.minimax_candidate_id = w.minimax_candidate_id;
  o.minimax_worst_scenario_id = w.minimax_worst_scenario_id;
  o.minimax_worst_loss_numerator = w.minimax_worst_loss_numerator;
  o.minimax_worst_loss_denominator = w.minimax_worst_loss_denominator;
  for (uint32_t i = 0; i < x.mapping_count; ++i) {
    o.scenario_ids[i] = x.scenario_ids[i];
    o.scenario_regime_key_identities[i] = x.regime_key_identities[i];
  }
  for (uint32_t i = 0; i < c.stratum_count; ++i) {
    o.recovered_regime_key_identities[i] = c.results[i].regime_key_identity;
    for (uint32_t j = 0; j < x.mapping_count; ++j)
      o.recovered_regime_scenario_multiplicities[i] +=
          x.regime_key_identities[j] == c.results[i].regime_key_identity;
    o.covered_regime_count += o.recovered_regime_scenario_multiplicities[i] > 0;
  }
  o.every_regime_covered = o.covered_regime_count == o.recovered_regime_count;
  if (!w.witnessed)
    o.abstention_reason = 3;
  else if (!c.persistent_collection_at_any_threshold)
    o.abstention_reason = 4;
  else if (!o.every_scenario_mapped)
    o.abstention_reason = 1;
  else if (!o.every_regime_covered)
    o.abstention_reason = 2;
  if (o.abstention_reason) {
    o.status = 2;
    o.abstained = 1;
  } else {
    o.status = 1;
    o.covered = 1;
    o.finite_evidence_regime_coverage_proven = 1;
  }
  wm_evidence_bound_minimax_scenario_regime_coverage_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 150;
  s.status = o.status;
  s.accepted = 1;
  s.covered = o.covered;
  s.abstained = o.abstained;
  s.proposal_only = 1;
  s.abstention_reason = o.abstention_reason;
  s.scenario_count = o.scenario_count;
  s.mapping_count = o.mapping_count;
  s.recovered_regime_count = o.recovered_regime_count;
  s.covered_regime_count = o.covered_regime_count;
  s.finite_evidence_regime_coverage_proven =
      o.finite_evidence_regime_coverage_proven;
  s.audit_id = o.audit_id;
  s.minimax_witness_id = o.minimax_witness_id;
  s.action_join_id = o.action_join_id;
  s.matrix_id = o.matrix_id;
  s.reconstruction_id = o.reconstruction_id;
  s.correspondence_id = o.correspondence_id;
  s.minimax_candidate_id = o.minimax_candidate_id;
  *out = o;
  *summary = s;
  return 0;
}
