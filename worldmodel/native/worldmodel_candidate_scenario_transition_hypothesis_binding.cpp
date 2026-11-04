#include "worldmodel_candidate_scenario_transition_hypothesis_binding.h"
#include <cmath>
#include <cstring>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_candidate_scenario_transition_hypothesis_binding_certificate
    scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool zero(const void *p, size_t n) {
  const auto *b = static_cast<const unsigned char *>(p);
  for (size_t i = 0; i < n; ++i)
    if (b[i])
      return false;
  return true;
}
uint64_t mag(int64_t x) {
  return x >= 0 ? static_cast<uint64_t>(x)
                : static_cast<uint64_t>(-(x + 1)) + 1;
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
      !c.required_persistence_threshold || !c.physical_context_match ||
      !c.exact_age_verified || c.reserved0 || c.reserved1 || !c.join_id ||
      !c.reconstruction_id || !c.embodiment_id || !c.action_space_id ||
      !c.clock_domain_id)
    return false;
  if (s.struct_size != sizeof(s) || s.abi_version != 148 ||
      s.status != c.status || s.accepted != 1 || s.current != c.current ||
      s.abstained != c.abstained || s.proposal_only != 1 ||
      s.abstention_reason != c.abstention_reason || s.join_id != c.join_id ||
      s.candidate_id != c.candidate_id || s.embodiment_id != c.embodiment_id ||
      s.action_space_id != c.action_space_id ||
      s.live_state_identity != c.live_state_identity ||
      s.clock_domain_id != c.clock_domain_id ||
      s.control_mode != c.control_mode || s.channel_count != c.channel_count ||
      s.controller_authorized || s.runtime_active || s.hardware_approved ||
      s.execution_authorized || s.policy_authorized || s.safety_authorized)
    return false;
  return true;
}
bool valid_coverage(
    const wm_evidence_bound_minimax_scenario_regime_coverage_certificate &c,
    const wm_evidence_bound_minimax_scenario_regime_coverage_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 150 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.covered + c.abstained != 1 ||
      !c.audit_revision || c.abstention_reason > 4 || c.scenario_count < 2 ||
      c.scenario_count > WM_MAX_MINIMAX_SCENARIOS ||
      c.mapping_count > c.scenario_count || !c.recovered_regime_count ||
      c.recovered_regime_count > WM_MAX_PHYSICAL_REGIME_STRATA ||
      !c.action_lineage_match || c.physical_regime_completeness_proven ||
      c.scenario_dynamics_fidelity_proven || c.loss_model_truth_proven ||
      c.causal_identification_proven || c.safety_proven || c.reserved0 ||
      !c.audit_id || !c.minimax_identity || !c.action_identity ||
      !c.matrix_identity || !c.matrix_id || !c.context_identity ||
      !c.correspondence_identity || !c.embodiment_id || !c.action_space_id ||
      !c.clock_domain_id)
    return false;
  if (c.covered && (!c.every_scenario_mapped || !c.every_regime_covered ||
                    !c.finite_evidence_regime_coverage_proven ||
                    c.mapping_count != c.scenario_count))
    return false;
  if (s.struct_size != sizeof(s) || s.abi_version != 150 ||
      s.status != c.status || s.accepted != 1 || s.covered != c.covered ||
      s.abstained != c.abstained || s.proposal_only != 1 ||
      s.abstention_reason != c.abstention_reason ||
      s.scenario_count != c.scenario_count ||
      s.mapping_count != c.mapping_count ||
      s.recovered_regime_count != c.recovered_regime_count ||
      s.covered_regime_count != c.covered_regime_count ||
      s.finite_evidence_regime_coverage_proven !=
          c.finite_evidence_regime_coverage_proven ||
      s.audit_id != c.audit_id || s.matrix_id != c.matrix_id ||
      s.controller_authorized || s.runtime_active || s.hardware_approved ||
      s.execution_authorized || s.policy_authorized || s.safety_authorized)
    return false;
  return true;
}
bool valid_state(const wm_physical_state_snapshot_binding_certificate &c,
                 const wm_physical_state_snapshot_binding_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 127 || c.accepted != 1 ||
      c.status < 1 || c.status > 3 || !c.bound ||
      c.current + c.expired + c.abstained != 1 || !c.binding_revision ||
      !c.state_channel_count ||
      c.state_channel_count > WM_MAX_PHYSICAL_STATE_CHANNELS ||
      !c.canonical_order || !c.interval_consistent ||
      !c.dimensional_consistency || c.sensor_calibration_proven ||
      c.estimator_correctness_proven || c.environment_complete ||
      c.causality_proven || c.reserved0 || !c.binding_id ||
      !c.live_state_identity || !c.embodiment_id || !c.action_space_id ||
      !c.clock_domain_id)
    return false;
  if (s.struct_size != sizeof(s) || s.abi_version != 127 ||
      s.status != c.status || s.accepted != 1 || s.bound != c.bound ||
      s.current != c.current || s.expired != c.expired ||
      s.abstained != c.abstained || s.proposal_only != 1 ||
      s.action_channel_count != c.action_channel_count ||
      s.state_channel_count != c.state_channel_count ||
      s.binding_id != c.binding_id || s.candidate_id != c.candidate_id ||
      s.live_state_identity != c.live_state_identity ||
      s.embodiment_id != c.embodiment_id ||
      s.action_space_id != c.action_space_id ||
      s.clock_domain_id != c.clock_domain_id || s.controller_authorized ||
      s.runtime_active || s.hardware_approved || s.execution_authorized ||
      s.policy_authorized || s.safety_authorized)
    return false;
  for (uint32_t i = 0; i < WM_MAX_PHYSICAL_STATE_CHANNELS; ++i) {
    const auto &x = c.state_channels[i];
    if (i < c.state_channel_count) {
      if (!x.entity_id || !x.entity_kind || !x.quantity_kind || !x.unit ||
          x.reserved0 || x.reserved1 || !std::isfinite(x.nominal_value) ||
          !std::isfinite(x.lower_bound) || !std::isfinite(x.upper_bound) ||
          x.lower_bound > x.nominal_value || x.nominal_value > x.upper_bound)
        return false;
    } else if (!zero(&x, sizeof(x)))
      return false;
  }
  return true;
}
bool valid_descriptor(const wm_transition_candidate_action_descriptor &a,
                      uint64_t candidate,
                      const wm_physical_state_snapshot_binding_certificate &s,
                      bool &compatible) {
  if (a.struct_size != sizeof(a) || a.abi_version != 151 ||
      a.proposal_only != 1 || !a.descriptor_revision || a.control_mode < 1 ||
      a.control_mode > 4 || !a.channel_count ||
      a.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS || a.reserved0 ||
      a.reserved1 || !a.descriptor_evidence_hash || !a.descriptor_id ||
      !a.descriptor_provenance_hash || a.candidate_id != candidate ||
      a.embodiment_id != s.embodiment_id ||
      a.action_space_id != s.action_space_id ||
      a.live_state_identity != s.live_state_identity)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (i < a.channel_count) {
      if (!a.axis_ids[i] || !a.axis_units[i] ||
          (i && a.axis_ids[i - 1] >= a.axis_ids[i]) ||
          !std::isfinite(a.values[i]) || !std::isfinite(a.lower_bounds[i]) ||
          !std::isfinite(a.upper_bounds[i]) ||
          a.lower_bounds[i] > a.values[i] || a.values[i] > a.upper_bounds[i])
        return false;
    } else if (a.axis_ids[i] || a.axis_units[i] || a.values[i] != 0 ||
               a.lower_bounds[i] != 0 || a.upper_bounds[i] != 0)
      return false;
  compatible &= a.control_mode == 4 ? a.channel_count == 1
                                    : a.channel_count <= s.joint_channel_count;
  return true;
}
bool valid_catalog(const wm_transition_candidate_action_catalog &c,
                   const wm_exact_finite_scenario_loss_matrix &m,
                   const wm_physical_state_snapshot_binding_certificate &s,
                   bool &compatible) {
  if (c.struct_size != sizeof(c) || c.abi_version != 151 ||
      c.proposal_only != 1 || !c.catalog_revision ||
      c.candidate_count != m.candidate_count || c.reserved0 || c.reserved1 ||
      c.reserved2 || !c.catalog_evidence_hash || !c.catalog_id ||
      !c.catalog_provenance_hash)
    return false;
  for (uint32_t i = 0; i < WM_MAX_MINIMAX_CANDIDATES; ++i)
    if (i < c.candidate_count) {
      if (!valid_descriptor(c.entries[i], m.candidate_ids[i], s, compatible))
        return false;
    } else if (!zero(&c.entries[i], sizeof(c.entries[i])))
      return false;
  return true;
}
int find_candidate(const wm_exact_finite_scenario_loss_matrix &m, uint64_t id) {
  for (uint32_t i = 0; i < m.candidate_count; ++i)
    if (m.candidate_ids[i] == id)
      return static_cast<int>(i);
  return -1;
}
int find_scenario(const wm_exact_finite_scenario_loss_matrix &m, uint64_t id) {
  for (uint32_t i = 0; i < m.scenario_count; ++i)
    if (m.scenario_ids[i] == id)
      return static_cast<int>(i);
  return -1;
}
bool valid_hypothesis(const wm_candidate_scenario_transition_hypothesis &h,
                      const wm_physical_state_snapshot_binding_certificate &s) {
  if (h.struct_size != sizeof(h) || h.abi_version != 151 ||
      h.proposal_only != 1 || !h.hypothesis_revision ||
      h.predicted_channel_count != s.state_channel_count || h.reserved0 ||
      h.reserved1 || h.reserved2 || !h.hypothesis_evidence_hash ||
      !h.hypothesis_id || !h.hypothesis_provenance_hash || !h.candidate_id ||
      !h.scenario_id || !h.regime_key_identity || !h.initial_state_identity ||
      !h.action_descriptor_identity || h.embodiment_id != s.embodiment_id ||
      h.action_space_id != s.action_space_id || !h.dynamics_model_id ||
      !h.dynamics_model_provenance_hash || !h.horizon_numerator ||
      !h.horizon_denominator ||
      std::gcd(h.horizon_numerator, h.horizon_denominator) != 1)
    return false;
  for (uint32_t i = 0; i < WM_MAX_PHYSICAL_STATE_CHANNELS; ++i) {
    const auto &x = h.predicted_channels[i];
    if (i < h.predicted_channel_count) {
      const auto &z = s.state_channels[i];
      if (x.entity_id != z.entity_id || x.entity_kind != z.entity_kind ||
          x.quantity_kind != z.quantity_kind ||
          x.component_index != z.component_index || x.unit != z.unit ||
          x.reserved0 || x.reserved1 || !std::isfinite(x.nominal_value) ||
          !std::isfinite(x.lower_bound) || !std::isfinite(x.upper_bound) ||
          x.lower_bound > x.nominal_value || x.nominal_value > x.upper_bound)
        return false;
    } else if (!zero(&x, sizeof(x)))
      return false;
  }
  return true;
}
} // namespace

extern "C" uint32_t wm_bind_candidate_scenario_transition_hypotheses(
    const wm_candidate_scenario_transition_hypothesis_binding_request *q,
    wm_candidate_scenario_transition_hypothesis_binding_certificate *out,
    wm_candidate_scenario_transition_hypothesis_binding_summary *summary) {
  if (!q || !out || !summary || !q->coverage || !q->coverage_summary ||
      !q->current_action || !q->current_action_summary || !q->matrix ||
      !q->state || !q->state_summary || !q->action_catalog)
    return INVALID;
  if (q->struct_size != sizeof(*q) || q->abi_version != 151 ||
      q->proposal_only != 1 || !q->binding_revision ||
      q->hypothesis_count >
          WM_MAX_MINIMAX_CANDIDATES * WM_MAX_MINIMAX_SCENARIOS ||
      q->reserved0 || q->reserved1 || q->reserved2 ||
      !q->binding_evidence_hash || !q->binding_id ||
      !q->binding_provenance_hash || !q->expected_coverage_identity ||
      !q->expected_current_action_identity || !q->expected_matrix_identity ||
      !q->expected_state_identity || !q->expected_catalog_identity ||
      (!q->hypotheses && q->hypothesis_count))
    return INVALID;
  const void *inputs[] = {q,
                          q->coverage,
                          q->coverage_summary,
                          q->current_action,
                          q->current_action_summary,
                          q->matrix,
                          q->state,
                          q->state_summary,
                          q->action_catalog};
  const size_t sizes[] = {sizeof(*q),
                          sizeof(*q->coverage),
                          sizeof(*q->coverage_summary),
                          sizeof(*q->current_action),
                          sizeof(*q->current_action_summary),
                          sizeof(*q->matrix),
                          sizeof(*q->state),
                          sizeof(*q->state_summary),
                          sizeof(*q->action_catalog)};
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (size_t i = 0; i < 9; ++i)
    if (overlaps(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlaps(summary, sizeof(*summary), inputs[i], sizes[i]))
      return ALIAS;
  if (q->hypothesis_count &&
      (overlaps(out, sizeof(*out), q->hypotheses,
                q->hypothesis_count * sizeof(*q->hypotheses)) ||
       overlaps(summary, sizeof(*summary), q->hypotheses,
                q->hypothesis_count * sizeof(*q->hypotheses))))
    return ALIAS;
  const auto &v = *q->coverage;
  const auto &a = *q->current_action;
  const auto &m = *q->matrix;
  const auto &s = *q->state;
  const auto &g = *q->action_catalog;
  if (!valid_coverage(v, *q->coverage_summary) ||
      !valid_action(a, *q->current_action_summary) || !valid_matrix(m) ||
      !valid_state(s, *q->state_summary))
    return INVALID;
  bool compatible = true;
  if (!valid_catalog(g, m, s, compatible))
    return INVALID;
  uint64_t vi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&v), sizeof(v)),
           ai = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&a), sizeof(a)),
           mi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&m), sizeof(m)),
           si = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&s), sizeof(s)),
           gi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&g), sizeof(g));
  if (!vi || !ai || !mi || !si || !gi || vi != q->expected_coverage_identity ||
      ai != q->expected_current_action_identity ||
      mi != q->expected_matrix_identity || si != q->expected_state_identity ||
      gi != q->expected_catalog_identity || v.action_identity != ai ||
      v.matrix_identity != mi || v.matrix_id != m.matrix_id ||
      a.live_state_identity != s.live_state_identity ||
      a.embodiment_id != s.embodiment_id ||
      a.action_space_id != s.action_space_id ||
      a.clock_domain_id != s.clock_domain_id ||
      v.embodiment_id != s.embodiment_id ||
      v.action_space_id != s.action_space_id ||
      v.clock_domain_id != s.clock_domain_id)
    return INVALID;
  for (uint32_t i = 0; i < m.candidate_count; ++i)
    if (v.covered && v.scenario_count == m.scenario_count &&
        v.matrix_id == m.matrix_id && v.minimax_candidate_id &&
        g.entries[i].candidate_id == a.candidate_id) {
      const auto &d = g.entries[i];
      if (d.control_mode != a.control_mode ||
          d.channel_count != a.channel_count ||
          std::memcmp(d.axis_ids, a.axis_ids, sizeof(d.axis_ids)) ||
          std::memcmp(d.axis_units, a.axis_units, sizeof(d.axis_units)) ||
          std::memcmp(d.values, a.values, sizeof(d.values)) ||
          std::memcmp(d.lower_bounds, a.lower_bounds, sizeof(d.lower_bounds)) ||
          std::memcmp(d.upper_bounds, a.upper_bounds, sizeof(d.upper_bounds)))
        return INVALID;
    }
  auto &o = scratch;
  std::memset(&o, 0, sizeof(o));
  o.struct_size = sizeof(o);
  o.abi_version = 151;
  o.accepted = 1;
  o.binding_revision = q->binding_revision;
  o.candidate_count = m.candidate_count;
  o.scenario_count = m.scenario_count;
  o.required_cell_count = m.candidate_count * m.scenario_count;
  o.supplied_cell_count = q->hypothesis_count;
  o.state_channel_count = s.state_channel_count;
  o.action_state_dimensions_compatible = compatible;
  o.binding_evidence_hash = q->binding_evidence_hash;
  o.binding_id = q->binding_id;
  o.binding_provenance_hash = q->binding_provenance_hash;
  o.coverage_identity = vi;
  o.coverage_audit_id = v.audit_id;
  o.current_action_identity = ai;
  o.current_action_join_id = a.join_id;
  o.matrix_identity = mi;
  o.matrix_id = m.matrix_id;
  o.state_identity = si;
  o.state_binding_id = s.binding_id;
  o.action_catalog_identity = gi;
  o.action_catalog_id = g.catalog_id;
  o.live_state_identity = s.live_state_identity;
  o.embodiment_id = s.embodiment_id;
  o.action_space_id = s.action_space_id;
  o.clock_domain_id = s.clock_domain_id;
  for (uint32_t i = 0; i < m.candidate_count; ++i) {
    o.candidate_ids[i] = m.candidate_ids[i];
    o.candidate_action_descriptor_identities[i] = wm_certificate_content_id(
        reinterpret_cast<const unsigned char *>(&g.entries[i]),
        sizeof(g.entries[i]));
    if (!o.candidate_action_descriptor_identities[i])
      return INVALID;
  }
  for (uint32_t j = 0; j < m.scenario_count; ++j) {
    o.scenario_ids[j] = m.scenario_ids[j];
    if (v.covered) {
      if (v.scenario_ids[j] != m.scenario_ids[j] ||
          !v.scenario_regime_key_identities[j])
        return INVALID;
      o.scenario_regime_key_identities[j] = v.scenario_regime_key_identities[j];
    }
  }
  uint32_t previous = 0;
  for (uint32_t n = 0; n < q->hypothesis_count; ++n) {
    const auto &h = q->hypotheses[n];
    if (!valid_hypothesis(h, s))
      return INVALID;
    int ci = find_candidate(m, h.candidate_id),
        sj = find_scenario(m, h.scenario_id);
    if (ci < 0 || sj < 0)
      return INVALID;
    uint32_t k = static_cast<uint32_t>(ci) * WM_MAX_MINIMAX_SCENARIOS +
                 static_cast<uint32_t>(sj);
    if (n && k <= previous)
      return INVALID;
    previous = k;
    if (!v.covered ||
        h.regime_key_identity != o.scenario_regime_key_identities[sj] ||
        h.initial_state_identity != si ||
        h.action_descriptor_identity !=
            o.candidate_action_descriptor_identities[ci])
      return INVALID;
    uint64_t hi = wm_certificate_content_id(
        reinterpret_cast<const unsigned char *>(&h), sizeof(h));
    if (!hi)
      return INVALID;
    o.transition_hypothesis_identities[k] = hi;
    ++o.validated_cell_count;
  }
  o.every_cell_bound = o.validated_cell_count == o.required_cell_count;
  if (!v.covered)
    o.abstention_reason = 2;
  else if (!s.current)
    o.abstention_reason = 3;
  else if (!compatible)
    o.abstention_reason = 4;
  else if (!o.every_cell_bound)
    o.abstention_reason = 1;
  if (o.abstention_reason) {
    o.status = 2;
    o.abstained = 1;
  } else {
    o.status = 1;
    o.bound = 1;
    o.finite_transition_semantics_proven = 1;
  }
  wm_candidate_scenario_transition_hypothesis_binding_summary z{};
  z.struct_size = sizeof(z);
  z.abi_version = 151;
  z.status = o.status;
  z.accepted = 1;
  z.bound = o.bound;
  z.abstained = o.abstained;
  z.proposal_only = 1;
  z.abstention_reason = o.abstention_reason;
  z.candidate_count = o.candidate_count;
  z.scenario_count = o.scenario_count;
  z.required_cell_count = o.required_cell_count;
  z.supplied_cell_count = o.supplied_cell_count;
  z.validated_cell_count = o.validated_cell_count;
  z.state_channel_count = o.state_channel_count;
  z.finite_transition_semantics_proven = o.finite_transition_semantics_proven;
  z.binding_id = o.binding_id;
  z.coverage_audit_id = o.coverage_audit_id;
  z.matrix_id = o.matrix_id;
  z.state_binding_id = o.state_binding_id;
  z.action_catalog_id = o.action_catalog_id;
  *out = o;
  *summary = z;
  return 0;
}
