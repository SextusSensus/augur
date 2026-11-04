#include "worldmodel_exact_finite_scenario_minimax_action_witness.h"
#include <cmath>
#include <cstring>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_exact_finite_scenario_minimax_action_witness_certificate
    scratch;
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
bool valid_summary(
    const wm_current_time_persistence_qualified_action_join_certificate &c,
    const wm_current_time_persistence_qualified_action_join_summary &s) {
  return s.struct_size == sizeof(s) && s.abi_version == 148 &&
         s.status == c.status && s.accepted == 1 && s.current == c.current &&
         s.abstained == c.abstained && s.proposal_only == 1 &&
         s.abstention_reason == c.abstention_reason &&
         s.required_persistence_threshold == c.required_persistence_threshold &&
         s.action_match == c.action_match &&
         s.physical_context_match == c.physical_context_match &&
         s.clock_match == c.clock_match &&
         s.exact_age_verified == c.exact_age_verified &&
         s.control_mode == c.control_mode &&
         s.channel_count == c.channel_count &&
         !s.observation_authenticity_proven && !s.oscillator_truth_proven &&
         !s.minimax_optimality_proven && !s.safety_proven &&
         !s.controller_authorized && !s.runtime_active &&
         !s.hardware_approved && !s.execution_authorized &&
         !s.policy_authorized && !s.safety_authorized &&
         s.join_id == c.join_id && s.action_join_id == c.action_join_id &&
         s.freshness_id == c.freshness_id && s.candidate_id == c.candidate_id &&
         s.embodiment_id == c.embodiment_id &&
         s.action_space_id == c.action_space_id &&
         s.live_state_identity == c.live_state_identity &&
         s.clock_domain_id == c.clock_domain_id &&
         s.live_sample_time == c.live_sample_time &&
         s.current_tick == c.current_tick &&
         s.age_seconds_numerator == c.age_seconds_numerator &&
         s.age_seconds_denominator == c.age_seconds_denominator;
}
bool valid_action(
    const wm_current_time_persistence_qualified_action_join_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 148 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.current + c.abstained != 1 ||
      c.status != (c.current ? 1u : 2u) || !c.join_revision ||
      c.abstention_reason > 4 || !c.required_persistence_threshold ||
      c.physical_context_match != 1 || c.exact_age_verified != 1 ||
      c.observation_authenticity_proven || c.oscillator_truth_proven ||
      c.minimax_optimality_proven || c.safety_proven || c.reserved0 ||
      c.reserved1 || !c.join_evidence_hash || !c.join_id ||
      !c.join_provenance_hash || !c.action_join_identity || !c.action_join_id ||
      !c.reconstruction_id || !c.freshness_identity || !c.freshness_id ||
      !c.freshness_proposal_identity || !c.observation_identity ||
      !c.observation_id || !c.maximum_age_policy_identity ||
      !c.maximum_age_policy_id || !c.action_context_identity ||
      !c.live_state_identity || !c.embodiment_id || !c.action_space_id ||
      !c.clock_domain_id || !c.age_seconds_denominator ||
      !c.maximum_age_denominator)
    return false;
  if (c.current) {
    if (c.abstention_reason || c.action_match != 1 || c.clock_match != 1 ||
        !c.candidate_id || !c.control_mode || !c.channel_count ||
        c.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS)
      return false;
  } else if (!c.abstention_reason || c.candidate_id || c.control_mode ||
             c.channel_count)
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
} // namespace

extern "C" uint32_t wm_witness_exact_finite_scenario_minimax_action(
    const wm_exact_finite_scenario_minimax_action_witness_request *q,
    wm_exact_finite_scenario_minimax_action_witness_certificate *out,
    wm_exact_finite_scenario_minimax_action_witness_summary *summary) {
  if (!q || !out || !summary || !q->current_action ||
      !q->current_action_summary || !q->matrix)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->current_action,
               sizeof(*q->current_action)) ||
      overlaps(summary, sizeof(*summary), q->current_action,
               sizeof(*q->current_action)) ||
      overlaps(out, sizeof(*out), q->current_action_summary,
               sizeof(*q->current_action_summary)) ||
      overlaps(summary, sizeof(*summary), q->current_action_summary,
               sizeof(*q->current_action_summary)) ||
      overlaps(out, sizeof(*out), q->matrix, sizeof(*q->matrix)) ||
      overlaps(summary, sizeof(*summary), q->matrix, sizeof(*q->matrix)))
    return ALIAS;
  if (q->struct_size != sizeof(*q) || q->abi_version != 149 ||
      q->proposal_only != 1 || !q->witness_revision || q->reserved0 ||
      q->reserved1 || q->reserved2 || q->reserved3 ||
      !q->witness_evidence_hash || !q->witness_id ||
      !q->witness_provenance_hash || !q->expected_current_action_identity ||
      !q->expected_matrix_identity || !valid_action(*q->current_action) ||
      !valid_summary(*q->current_action, *q->current_action_summary) ||
      !valid_matrix(*q->matrix))
    return INVALID;
  const auto &a = *q->current_action;
  const auto &m = *q->matrix;
  uint64_t ai = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&a), sizeof(a)),
           mi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&m), sizeof(m));
  if (!ai || !mi || ai != q->expected_current_action_identity ||
      mi != q->expected_matrix_identity)
    return INVALID;
  uint32_t current_matches = 0;
  for (uint32_t i = 0; i < m.candidate_count; ++i)
    current_matches += a.current && m.candidate_ids[i] == a.candidate_id;
  if (a.current && current_matches != 1)
    return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 149;
  c.accepted = 1;
  c.witness_revision = q->witness_revision;
  c.candidate_count = m.candidate_count;
  c.scenario_count = m.scenario_count;
  c.current_candidate_present = current_matches;
  c.exact_rational_comparison = 1;
  c.witness_evidence_hash = q->witness_evidence_hash;
  c.witness_id = q->witness_id;
  c.witness_provenance_hash = q->witness_provenance_hash;
  c.current_action_identity = ai;
  c.current_action_join_id = a.join_id;
  c.matrix_identity = mi;
  c.matrix_id = m.matrix_id;
  c.cost_semantics_id = m.cost_semantics_id;
  c.current_candidate_id = a.candidate_id;
  for (uint32_t i = 0; i < m.candidate_count; ++i) {
    c.candidate_ids[i] = m.candidate_ids[i];
    uint32_t wk = i * WM_MAX_MINIMAX_SCENARIOS;
    for (uint32_t j = 1; j < m.scenario_count; ++j) {
      uint32_t k = i * WM_MAX_MINIMAX_SCENARIOS + j;
      if (cmp(m.loss_numerators[k], m.loss_denominators[k],
              m.loss_numerators[wk], m.loss_denominators[wk]) > 0)
        wk = k;
    }
    c.candidate_worst_loss_numerators[i] = m.loss_numerators[wk];
    c.candidate_worst_loss_denominators[i] = m.loss_denominators[wk];
    c.candidate_worst_scenario_ids[i] =
        m.scenario_ids[wk % WM_MAX_MINIMAX_SCENARIOS];
  }
  uint32_t best = 0;
  for (uint32_t i = 1; i < m.candidate_count; ++i)
    if (cmp(c.candidate_worst_loss_numerators[i],
            c.candidate_worst_loss_denominators[i],
            c.candidate_worst_loss_numerators[best],
            c.candidate_worst_loss_denominators[best]) < 0)
      best = i;
  for (uint32_t i = 0; i < m.candidate_count; ++i)
    c.minimax_tie_count += cmp(c.candidate_worst_loss_numerators[i],
                               c.candidate_worst_loss_denominators[i],
                               c.candidate_worst_loss_numerators[best],
                               c.candidate_worst_loss_denominators[best]) == 0;
  c.minimax_candidate_id = m.candidate_ids[best];
  c.minimax_worst_loss_numerator = c.candidate_worst_loss_numerators[best];
  c.minimax_worst_loss_denominator = c.candidate_worst_loss_denominators[best];
  c.minimax_worst_scenario_id = c.candidate_worst_scenario_ids[best];
  c.finite_set_minimax_proven = 1;
  if (!a.current)
    c.abstention_reason = 3;
  else if (c.minimax_tie_count > 1)
    c.abstention_reason = 2;
  else if (a.candidate_id != c.minimax_candidate_id)
    c.abstention_reason = 1;
  if (c.abstention_reason) {
    c.status = 2;
    c.abstained = 1;
  } else {
    c.status = 1;
    c.witnessed = 1;
    c.control_mode = a.control_mode;
    c.channel_count = a.channel_count;
    std::memcpy(c.axis_ids, a.axis_ids, sizeof(c.axis_ids));
    std::memcpy(c.axis_units, a.axis_units, sizeof(c.axis_units));
    std::memcpy(c.values, a.values, sizeof(c.values));
    std::memcpy(c.lower_bounds, a.lower_bounds, sizeof(c.lower_bounds));
    std::memcpy(c.upper_bounds, a.upper_bounds, sizeof(c.upper_bounds));
  }
  wm_exact_finite_scenario_minimax_action_witness_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 149;
  s.status = c.status;
  s.accepted = 1;
  s.witnessed = c.witnessed;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.candidate_count = c.candidate_count;
  s.scenario_count = c.scenario_count;
  s.minimax_tie_count = c.minimax_tie_count;
  s.control_mode = c.control_mode;
  s.channel_count = c.channel_count;
  s.finite_set_minimax_proven = 1;
  s.witness_id = c.witness_id;
  s.current_action_join_id = c.current_action_join_id;
  s.matrix_id = c.matrix_id;
  s.current_candidate_id = c.current_candidate_id;
  s.minimax_candidate_id = c.minimax_candidate_id;
  s.minimax_worst_scenario_id = c.minimax_worst_scenario_id;
  s.minimax_worst_loss_numerator = c.minimax_worst_loss_numerator;
  s.minimax_worst_loss_denominator = c.minimax_worst_loss_denominator;
  *out = c;
  *summary = s;
  return 0;
}
