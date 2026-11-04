#include "worldmodel_transition_grounded_minimax_proposal_join.h"
#include <cmath>
#include <cstring>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_transition_grounded_minimax_proposal_join_certificate scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
uint64_t mag(int64_t x) {
  return x >= 0 ? static_cast<uint64_t>(x)
                : static_cast<uint64_t>(-(x + 1)) + 1;
}
int cmpu(uint64_t an, uint64_t ad, uint64_t bn, uint64_t bd) {
  bool rev = false;
  for (;;) {
    uint64_t aq = an / ad, bq = bn / bd;
    if (aq != bq) {
      int z = aq < bq ? -1 : 1;
      return rev ? -z : z;
    }
    uint64_t ar = an % ad, br = bn % bd;
    if (!ar || !br) {
      int z = !ar && !br ? 0 : (!ar ? -1 : 1);
      return rev ? -z : z;
    }
    an = ad;
    ad = ar;
    bn = bd;
    bd = br;
    rev = !rev;
  }
}
int cmp(int64_t an, uint64_t ad, int64_t bn, uint64_t bd) {
  if (an < 0 && bn >= 0)
    return -1;
  if (an >= 0 && bn < 0)
    return 1;
  int z = cmpu(mag(an), ad, mag(bn), bd);
  return an < 0 ? -z : z;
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
        if (!m.loss_denominators[k] ||
            std::gcd(mag(m.loss_numerators[k]), m.loss_denominators[k]) != 1)
          return false;
      } else if (m.loss_numerators[k] || m.loss_denominators[k])
        return false;
    }
  return true;
}
bool valid_binding(
    const wm_candidate_scenario_transition_hypothesis_binding_certificate &c,
    const wm_candidate_scenario_transition_hypothesis_binding_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 151 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.bound + c.abstained != 1 ||
      !c.binding_revision || c.candidate_count < 2 ||
      c.candidate_count > WM_MAX_MINIMAX_CANDIDATES || c.scenario_count < 2 ||
      c.scenario_count > WM_MAX_MINIMAX_SCENARIOS ||
      c.required_cell_count != c.candidate_count * c.scenario_count ||
      c.validated_cell_count != c.supplied_cell_count ||
      c.validated_cell_count > c.required_cell_count ||
      c.dynamics_model_truth_proven || c.loss_correctness_proven ||
      c.causal_identification_proven || c.physical_regime_completeness_proven ||
      c.safety_proven || c.reserved0 || !c.binding_id || !c.matrix_identity ||
      !c.matrix_id)
    return false;
  if (s.struct_size != sizeof(s) || s.abi_version != 151 ||
      s.status != c.status || s.accepted != 1 || s.bound != c.bound ||
      s.abstained != c.abstained || s.proposal_only != 1 ||
      s.binding_id != c.binding_id || s.matrix_id != c.matrix_id ||
      s.validated_cell_count != c.validated_cell_count ||
      s.controller_authorized || s.runtime_active || s.hardware_approved ||
      s.execution_authorized || s.policy_authorized || s.safety_authorized)
    return false;
  return true;
}
bool valid_reconstruction(
    const wm_exact_transition_derived_loss_reconstruction_certificate &c,
    const wm_exact_transition_derived_loss_reconstruction_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 153 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.reconstructed + c.abstained != 1 ||
      !c.reconstruction_revision || c.abstention_reason > 3 ||
      c.candidate_count < 2 || c.scenario_count < 2 ||
      c.required_cell_count != c.candidate_count * c.scenario_count ||
      c.reconstructed_cell_count != c.supplied_cell_count ||
      c.equal_cell_count > c.reconstructed_cell_count || !c.channel_count ||
      !c.exact_endpoint_roundtrip || !c.checked_integer_arithmetic ||
      c.objective_validity_proven || c.preference_correctness_proven ||
      c.dynamics_model_truth_proven || c.causal_identification_proven ||
      c.physical_regime_completeness_proven || c.safety_proven ||
      c.controller_authorized || c.runtime_active || c.hardware_approved ||
      c.execution_authorized || c.policy_authorized || c.safety_authorized ||
      c.reserved0 || !c.reconstruction_id || !c.transition_binding_identity ||
      !c.transition_binding_id || !c.matrix_identity || !c.matrix_id ||
      !c.cost_semantics_id)
    return false;
  if (c.reconstructed &&
      (!c.every_cell_equal || !c.finite_transition_derived_loss_proven ||
       c.equal_cell_count != c.required_cell_count))
    return false;
  if (s.struct_size != sizeof(s) || s.abi_version != 153 ||
      s.status != c.status || s.accepted != 1 ||
      s.reconstructed != c.reconstructed || s.abstained != c.abstained ||
      s.proposal_only != 1 || s.abstention_reason != c.abstention_reason ||
      s.candidate_count != c.candidate_count ||
      s.scenario_count != c.scenario_count ||
      s.required_cell_count != c.required_cell_count ||
      s.reconstructed_cell_count != c.reconstructed_cell_count ||
      s.equal_cell_count != c.equal_cell_count ||
      s.finite_transition_derived_loss_proven !=
          c.finite_transition_derived_loss_proven ||
      s.reconstruction_id != c.reconstruction_id ||
      s.transition_binding_id != c.transition_binding_id ||
      s.matrix_id != c.matrix_id || s.controller_authorized ||
      s.runtime_active || s.hardware_approved || s.execution_authorized ||
      s.policy_authorized || s.safety_authorized)
    return false;
  return true;
}
bool valid_witness(
    const wm_exact_finite_scenario_minimax_action_witness_certificate &c,
    const wm_exact_finite_scenario_minimax_action_witness_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 149 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.witnessed + c.abstained != 1 ||
      !c.witness_revision || c.abstention_reason > 3 || c.candidate_count < 2 ||
      c.candidate_count > WM_MAX_MINIMAX_CANDIDATES || c.scenario_count < 2 ||
      c.scenario_count > WM_MAX_MINIMAX_SCENARIOS ||
      !c.exact_rational_comparison || !c.minimax_tie_count ||
      !c.finite_set_minimax_proven || c.scenario_completeness_proven ||
      c.loss_model_truth_proven || c.adversary_realizability_proven ||
      c.global_action_optimality_proven || c.safety_proven || c.reserved0 ||
      c.reserved1 || !c.witness_id || !c.matrix_identity || !c.matrix_id ||
      !c.cost_semantics_id || !c.minimax_candidate_id ||
      !c.minimax_worst_loss_denominator || !c.minimax_worst_scenario_id)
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
  if (c.witnessed &&
      (!c.current_candidate_present || c.minimax_tie_count != 1 ||
       c.current_candidate_id != c.minimax_candidate_id || !c.control_mode ||
       !c.channel_count))
    return false;
  if (s.struct_size != sizeof(s) || s.abi_version != 149 ||
      s.status != c.status || s.accepted != 1 || s.witnessed != c.witnessed ||
      s.abstained != c.abstained || s.proposal_only != 1 ||
      s.abstention_reason != c.abstention_reason ||
      s.candidate_count != c.candidate_count ||
      s.scenario_count != c.scenario_count ||
      s.minimax_tie_count != c.minimax_tie_count ||
      s.finite_set_minimax_proven != 1 || s.witness_id != c.witness_id ||
      s.matrix_id != c.matrix_id ||
      s.current_candidate_id != c.current_candidate_id ||
      s.minimax_candidate_id != c.minimax_candidate_id ||
      s.minimax_worst_scenario_id != c.minimax_worst_scenario_id ||
      s.minimax_worst_loss_numerator != c.minimax_worst_loss_numerator ||
      s.minimax_worst_loss_denominator != c.minimax_worst_loss_denominator ||
      s.controller_authorized || s.runtime_active || s.hardware_approved ||
      s.execution_authorized || s.policy_authorized || s.safety_authorized)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (i < c.channel_count) {
      if (!c.axis_ids[i] || !c.axis_units[i] || !std::isfinite(c.values[i]) ||
          !std::isfinite(c.lower_bounds[i]) ||
          !std::isfinite(c.upper_bounds[i]) ||
          c.lower_bounds[i] > c.values[i] || c.values[i] > c.upper_bounds[i])
        return false;
    } else if (c.axis_ids[i] || c.axis_units[i] || c.values[i] ||
               c.lower_bounds[i] || c.upper_bounds[i])
      return false;
  return true;
}
} // namespace

extern "C" uint32_t wm_join_transition_grounded_minimax_proposal(
    const wm_transition_grounded_minimax_proposal_join_request *q,
    wm_transition_grounded_minimax_proposal_join_certificate *out,
    wm_transition_grounded_minimax_proposal_join_summary *summary) {
  if (!q || !out || !summary || !q->reconstruction ||
      !q->reconstruction_summary || !q->minimax_witness ||
      !q->minimax_witness_summary || !q->transition_binding ||
      !q->transition_binding_summary || !q->matrix)
    return INVALID;
  if (q->struct_size != sizeof(*q) || q->abi_version != 154 ||
      q->proposal_only != 1 || !q->join_revision || q->reserved0 ||
      q->reserved1 || q->reserved2 || q->reserved3 || !q->join_evidence_hash ||
      !q->join_id || !q->join_provenance_hash ||
      !q->expected_reconstruction_identity || !q->expected_witness_identity ||
      !q->expected_transition_binding_identity || !q->expected_matrix_identity)
    return INVALID;
  const void *in[] = {q,
                      q->reconstruction,
                      q->reconstruction_summary,
                      q->minimax_witness,
                      q->minimax_witness_summary,
                      q->transition_binding,
                      q->transition_binding_summary,
                      q->matrix};
  const size_t sz[] = {sizeof(*q),
                       sizeof(*q->reconstruction),
                       sizeof(*q->reconstruction_summary),
                       sizeof(*q->minimax_witness),
                       sizeof(*q->minimax_witness_summary),
                       sizeof(*q->transition_binding),
                       sizeof(*q->transition_binding_summary),
                       sizeof(*q->matrix)};
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (size_t i = 0; i < 8; ++i)
    if (overlaps(out, sizeof(*out), in[i], sz[i]) ||
        overlaps(summary, sizeof(*summary), in[i], sz[i]))
      return ALIAS;
  const auto &r = *q->reconstruction;
  const auto &w = *q->minimax_witness;
  const auto &b = *q->transition_binding;
  const auto &m = *q->matrix;
  if (!valid_reconstruction(r, *q->reconstruction_summary) ||
      !valid_witness(w, *q->minimax_witness_summary) ||
      !valid_binding(b, *q->transition_binding_summary) || !valid_matrix(m))
    return INVALID;
  uint64_t ri = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&r), sizeof(r)),
           wi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&w), sizeof(w)),
           bi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&b), sizeof(b)),
           mi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&m), sizeof(m));
  if (!ri || !wi || !bi || !mi || ri != q->expected_reconstruction_identity ||
      wi != q->expected_witness_identity ||
      bi != q->expected_transition_binding_identity ||
      mi != q->expected_matrix_identity)
    return INVALID;
  if (r.transition_binding_identity != bi ||
      r.transition_binding_id != b.binding_id || r.matrix_identity != mi ||
      w.matrix_identity != mi || b.matrix_identity != mi ||
      r.matrix_id != m.matrix_id || w.matrix_id != m.matrix_id ||
      b.matrix_id != m.matrix_id ||
      r.cost_semantics_id != m.cost_semantics_id ||
      w.cost_semantics_id != m.cost_semantics_id ||
      r.candidate_count != m.candidate_count ||
      w.candidate_count != m.candidate_count ||
      b.candidate_count != m.candidate_count ||
      r.scenario_count != m.scenario_count ||
      w.scenario_count != m.scenario_count ||
      b.scenario_count != m.scenario_count)
    return INVALID;
  auto &o = scratch;
  std::memset(&o, 0, sizeof(o));
  o.struct_size = sizeof(o);
  o.abi_version = 154;
  o.accepted = 1;
  o.join_revision = q->join_revision;
  o.candidate_count = m.candidate_count;
  o.scenario_count = m.scenario_count;
  o.reconstructed_cell_count = r.reconstructed_cell_count;
  o.independently_recomputed_cell_count = m.candidate_count * m.scenario_count;
  o.exact_rational_comparison = 1;
  o.join_evidence_hash = q->join_evidence_hash;
  o.join_id = q->join_id;
  o.join_provenance_hash = q->join_provenance_hash;
  o.reconstruction_identity = ri;
  o.reconstruction_id = r.reconstruction_id;
  o.minimax_witness_identity = wi;
  o.minimax_witness_id = w.witness_id;
  o.transition_binding_identity = bi;
  o.transition_binding_id = b.binding_id;
  o.matrix_identity = mi;
  o.matrix_id = m.matrix_id;
  o.cost_semantics_id = m.cost_semantics_id;
  o.matrix_cells_equal =
      r.reconstructed &&
      r.reconstructed_cell_count == o.independently_recomputed_cell_count;
  for (uint32_t i = 0; i < m.candidate_count; ++i) {
    if (b.candidate_ids[i] != m.candidate_ids[i] ||
        w.candidate_ids[i] != m.candidate_ids[i])
      return INVALID;
    o.candidate_ids[i] = m.candidate_ids[i];
    uint32_t worst = i * WM_MAX_MINIMAX_SCENARIOS;
    for (uint32_t j = 0; j < m.scenario_count; ++j) {
      uint32_t k = i * WM_MAX_MINIMAX_SCENARIOS + j;
      if (b.scenario_ids[j] != m.scenario_ids[j])
        return INVALID;
      if (r.reconstructed &&
          (r.reconstructed_loss_numerators[k] != m.loss_numerators[k] ||
           r.reconstructed_loss_denominators[k] != m.loss_denominators[k] ||
           r.exact_equality[k] != 1))
        o.matrix_cells_equal = 0;
      if (j && cmp(m.loss_numerators[k], m.loss_denominators[k],
                   m.loss_numerators[worst], m.loss_denominators[worst]) > 0)
        worst = k;
    }
    o.candidate_worst_loss_numerators[i] = m.loss_numerators[worst];
    o.candidate_worst_loss_denominators[i] = m.loss_denominators[worst];
    o.candidate_worst_scenario_ids[i] =
        m.scenario_ids[worst % WM_MAX_MINIMAX_SCENARIOS];
  }
  uint32_t best = 0;
  for (uint32_t i = 1; i < m.candidate_count; ++i)
    if (cmp(o.candidate_worst_loss_numerators[i],
            o.candidate_worst_loss_denominators[i],
            o.candidate_worst_loss_numerators[best],
            o.candidate_worst_loss_denominators[best]) < 0)
      best = i;
  for (uint32_t i = 0; i < m.candidate_count; ++i)
    o.minimax_tie_count += cmp(o.candidate_worst_loss_numerators[i],
                               o.candidate_worst_loss_denominators[i],
                               o.candidate_worst_loss_numerators[best],
                               o.candidate_worst_loss_denominators[best]) == 0;
  o.winning_candidate_id = m.candidate_ids[best];
  o.minimax_worst_loss_numerator = o.candidate_worst_loss_numerators[best];
  o.minimax_worst_loss_denominator = o.candidate_worst_loss_denominators[best];
  o.minimax_worst_scenario_id = o.candidate_worst_scenario_ids[best];
  o.winning_action_descriptor_identity =
      b.candidate_action_descriptor_identities[best];
  if (!o.winning_action_descriptor_identity)
    return INVALID;
  o.candidate_worst_losses_equal = 1;
  for (uint32_t i = 0; i < m.candidate_count; ++i)
    if (w.candidate_worst_loss_numerators[i] !=
            o.candidate_worst_loss_numerators[i] ||
        w.candidate_worst_loss_denominators[i] !=
            o.candidate_worst_loss_denominators[i] ||
        w.candidate_worst_scenario_ids[i] != o.candidate_worst_scenario_ids[i])
      o.candidate_worst_losses_equal = 0;
  o.minimax_witness_equal =
      o.candidate_worst_losses_equal &&
      w.minimax_tie_count == o.minimax_tie_count &&
      w.minimax_candidate_id == o.winning_candidate_id &&
      w.minimax_worst_loss_numerator == o.minimax_worst_loss_numerator &&
      w.minimax_worst_loss_denominator == o.minimax_worst_loss_denominator &&
      w.minimax_worst_scenario_id == o.minimax_worst_scenario_id;
  if (!o.candidate_worst_losses_equal || !o.minimax_witness_equal)
    return INVALID;
  o.winning_transition_set_complete = 1;
  for (uint32_t j = 0; j < m.scenario_count; ++j) {
    uint32_t k = best * WM_MAX_MINIMAX_SCENARIOS + j;
    uint64_t x = b.transition_hypothesis_identities[k];
    if (!x || r.transition_hypothesis_identities[k] != x)
      o.winning_transition_set_complete = 0;
    o.winning_transition_hypothesis_identities[j] = x;
  }
  if (!o.winning_transition_set_complete)
    return INVALID;
  if (!r.reconstructed || !r.finite_transition_derived_loss_proven)
    o.abstention_reason = 1;
  else if (o.minimax_tie_count > 1)
    o.abstention_reason = 3;
  else if (!w.witnessed)
    o.abstention_reason = 2;
  if (o.abstention_reason) {
    o.status = 2;
    o.abstained = 1;
  } else {
    o.status = 1;
    o.proposed = 1;
    o.finite_transition_grounded_minimax_proven = 1;
    o.control_mode = w.control_mode;
    o.channel_count = w.channel_count;
    std::memcpy(o.axis_ids, w.axis_ids, sizeof(o.axis_ids));
    std::memcpy(o.axis_units, w.axis_units, sizeof(o.axis_units));
    std::memcpy(o.values, w.values, sizeof(o.values));
    std::memcpy(o.lower_bounds, w.lower_bounds, sizeof(o.lower_bounds));
    std::memcpy(o.upper_bounds, w.upper_bounds, sizeof(o.upper_bounds));
  }
  wm_transition_grounded_minimax_proposal_join_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 154;
  s.status = o.status;
  s.accepted = 1;
  s.proposed = o.proposed;
  s.abstained = o.abstained;
  s.proposal_only = 1;
  s.abstention_reason = o.abstention_reason;
  s.candidate_count = o.candidate_count;
  s.scenario_count = o.scenario_count;
  s.reconstructed_cell_count = o.reconstructed_cell_count;
  s.independently_recomputed_cell_count = o.independently_recomputed_cell_count;
  s.minimax_tie_count = o.minimax_tie_count;
  s.exact_rational_comparison = o.exact_rational_comparison;
  s.matrix_cells_equal = o.matrix_cells_equal;
  s.candidate_worst_losses_equal = o.candidate_worst_losses_equal;
  s.minimax_witness_equal = o.minimax_witness_equal;
  s.winning_transition_set_complete = o.winning_transition_set_complete;
  s.finite_transition_grounded_minimax_proven =
      o.finite_transition_grounded_minimax_proven;
  s.join_id = o.join_id;
  s.reconstruction_id = o.reconstruction_id;
  s.minimax_witness_id = o.minimax_witness_id;
  s.transition_binding_id = o.transition_binding_id;
  s.matrix_id = o.matrix_id;
  s.winning_candidate_id = o.winning_candidate_id;
  s.minimax_worst_scenario_id = o.minimax_worst_scenario_id;
  s.minimax_worst_loss_numerator = o.minimax_worst_loss_numerator;
  s.minimax_worst_loss_denominator = o.minimax_worst_loss_denominator;
  *out = o;
  *summary = s;
  return 0;
}
