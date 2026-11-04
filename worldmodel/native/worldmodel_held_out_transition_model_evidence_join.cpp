#include "worldmodel_held_out_transition_model_evidence_join.h"
#include <cmath>
#include <cstring>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_held_out_transition_model_evidence_join_certificate scratch;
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
bool valid_binding(
    const wm_candidate_scenario_transition_hypothesis_binding_certificate &c,
    const wm_candidate_scenario_transition_hypothesis_binding_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 151 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.bound + c.abstained != 1 ||
      !c.binding_revision || c.abstention_reason > 4 || c.candidate_count < 2 ||
      c.candidate_count > WM_MAX_MINIMAX_CANDIDATES || c.scenario_count < 2 ||
      c.scenario_count > WM_MAX_MINIMAX_SCENARIOS ||
      c.required_cell_count != c.candidate_count * c.scenario_count ||
      c.supplied_cell_count > c.required_cell_count ||
      c.validated_cell_count != c.supplied_cell_count ||
      !c.state_channel_count ||
      c.state_channel_count > WM_MAX_PHYSICAL_STATE_CHANNELS ||
      c.dynamics_model_truth_proven || c.rollout_calibration_proven ||
      c.loss_correctness_proven || c.causal_identification_proven ||
      c.physical_regime_completeness_proven || c.safety_proven || c.reserved0 ||
      !c.binding_id || !c.coverage_identity || !c.current_action_identity ||
      !c.matrix_identity || !c.state_identity || !c.action_catalog_identity ||
      !c.live_state_identity || !c.embodiment_id || !c.action_space_id ||
      !c.clock_domain_id)
    return false;
  if (c.bound &&
      (!c.every_cell_bound || !c.finite_transition_semantics_proven ||
       !c.action_state_dimensions_compatible ||
       c.validated_cell_count != c.required_cell_count))
    return false;
  if (s.struct_size != sizeof(s) || s.abi_version != 151 ||
      s.status != c.status || s.accepted != 1 || s.bound != c.bound ||
      s.abstained != c.abstained || s.proposal_only != 1 ||
      s.abstention_reason != c.abstention_reason ||
      s.candidate_count != c.candidate_count ||
      s.scenario_count != c.scenario_count ||
      s.required_cell_count != c.required_cell_count ||
      s.supplied_cell_count != c.supplied_cell_count ||
      s.validated_cell_count != c.validated_cell_count ||
      s.state_channel_count != c.state_channel_count ||
      s.finite_transition_semantics_proven !=
          c.finite_transition_semantics_proven ||
      s.binding_id != c.binding_id || s.controller_authorized ||
      s.runtime_active || s.hardware_approved || s.execution_authorized ||
      s.policy_authorized || s.safety_authorized)
    return false;
  return true;
}
bool key_less(uint64_t am, uint64_t ac, uint64_t ar, uint64_t bm, uint64_t bc,
              uint64_t br) {
  return am != bm ? am < bm : ac != bc ? ac < bc : ar < br;
}
bool valid_correspondence(const wm_transition_model_evidence_correspondence &c,
                          uint32_t audit_count) {
  if (c.struct_size != sizeof(c) || c.abi_version != 152 ||
      c.proposal_only != 1 || !c.correspondence_revision ||
      c.key_count > WM_MAX_TRANSITION_MODEL_KEYS ||
      c.audit_count != audit_count || !c.minimum_audit_count ||
      c.minimum_audit_count > WM_MAX_MODEL_AUDITS_PER_KEY || c.reserved0 ||
      !c.correspondence_evidence_hash || !c.correspondence_id ||
      !c.correspondence_provenance_hash ||
      !c.minimum_simultaneous_containment_denominator ||
      c.minimum_simultaneous_containment_numerator >
          c.minimum_simultaneous_containment_denominator ||
      std::gcd(c.minimum_simultaneous_containment_numerator,
               c.minimum_simultaneous_containment_denominator) != 1)
    return false;
  for (uint32_t i = 0; i < WM_MAX_TRANSITION_MODEL_KEYS; ++i)
    if (i < c.key_count) {
      const auto &r = c.rows[i];
      if (!r.dynamics_model_id || !r.candidate_id || !r.regime_key_identity ||
          !r.audit_reference_count ||
          r.audit_reference_count > WM_MAX_MODEL_AUDITS_PER_KEY ||
          r.reserved0 || r.reserved1 || r.reserved2 ||
          (i && !key_less(
                    c.rows[i - 1].dynamics_model_id, c.rows[i - 1].candidate_id,
                    c.rows[i - 1].regime_key_identity, r.dynamics_model_id,
                    r.candidate_id, r.regime_key_identity)))
        return false;
      for (uint32_t j = 0; j < WM_MAX_MODEL_AUDITS_PER_KEY; ++j)
        if (j < r.audit_reference_count) {
          if (r.audit_indices[j] >= audit_count ||
              (j && r.audit_indices[j - 1] >= r.audit_indices[j]))
            return false;
        } else if (r.audit_indices[j])
          return false;
    } else if (!zero(&c.rows[i], sizeof(c.rows[i])))
      return false;
  return true;
}
bool valid_audit(
    const wm_final_partition_conformal_dynamics_audit_certificate &a,
    const wm_final_partition_conformal_dynamics_audit_summary &s) {
  if (a.struct_size != sizeof(a) || a.abi_version != 133 || a.accepted != 1 ||
      a.status != 1 || a.complete != 1 || !a.audit_revision ||
      !a.channel_count || a.channel_count > WM_MAX_PHYSICAL_STATE_CHANNELS ||
      a.continuous_channel_count + a.discrete_channel_count !=
          a.channel_count ||
      a.contained_count + a.partial_overlap_count + a.disjoint_count !=
          a.continuous_channel_count ||
      a.discrete_match_count + a.discrete_mismatch_count !=
          a.discrete_channel_count ||
      !a.schema_match || !a.exact_timing_match || !a.final_partition_match ||
      !a.calibration_nonreuse_verified || !a.calibration_collection_match ||
      !a.exchangeability_assumed || a.exchangeability_observed ||
      a.exchangeability_proven || a.repeated_future_coverage_proven ||
      a.simultaneous_coverage_proven || a.causal_identification_proven ||
      a.model_adequacy_proven || a.reserved0 || !a.audit_id ||
      !a.prediction_id || !a.observation_identity ||
      a.final_evaluation_partition_id == a.fitting_partition_id ||
      a.final_evaluation_partition_id == a.calibration_partition_id ||
      !a.embodiment_id || !a.action_space_id || !a.clock_domain_id ||
      !a.horizon_seconds_numerator || !a.horizon_seconds_denominator ||
      std::gcd(a.horizon_seconds_numerator, a.horizon_seconds_denominator) !=
          1 ||
      !a.containment_denominator ||
      std::gcd(a.containment_numerator, a.containment_denominator) != 1)
    return false;
  uint64_t g = std::gcd(static_cast<uint64_t>(a.contained_count),
                        static_cast<uint64_t>(a.continuous_channel_count));
  if (a.containment_numerator != a.contained_count / g ||
      a.containment_denominator != a.continuous_channel_count / g)
    return false;
  if (s.struct_size != sizeof(s) || s.abi_version != 133 || s.status != 1 ||
      s.accepted != 1 || s.complete != 1 || s.proposal_only != 1 ||
      s.channel_count != a.channel_count ||
      s.continuous_channel_count != a.continuous_channel_count ||
      s.discrete_channel_count != a.discrete_channel_count ||
      s.contained_count != a.contained_count ||
      s.partial_overlap_count != a.partial_overlap_count ||
      s.disjoint_count != a.disjoint_count ||
      s.discrete_match_count != a.discrete_match_count ||
      s.discrete_mismatch_count != a.discrete_mismatch_count ||
      s.audit_id != a.audit_id ||
      s.final_evaluation_partition_id != a.final_evaluation_partition_id ||
      s.containment_numerator != a.containment_numerator ||
      s.containment_denominator != a.containment_denominator ||
      s.controller_authorized || s.runtime_active || s.hardware_approved ||
      s.execution_authorized || s.policy_authorized || s.safety_authorized)
    return false;
  for (uint32_t i = 0; i < WM_MAX_PHYSICAL_STATE_CHANNELS; ++i)
    if (i < a.channel_count) {
      const auto &x = a.channels[i];
      if (!x.entity_id || !x.entity_kind || !x.quantity_kind || !x.unit ||
          x.dynamics_kind < 1 || x.dynamics_kind > 2 || x.relation < 1 ||
          x.relation > 5 || x.reserved0 || x.reserved1)
        return false;
    } else if (!zero(&a.channels[i], sizeof(a.channels[i])))
      return false;
  return true;
}
int find_row(const wm_transition_model_evidence_correspondence &c, uint64_t m,
             uint64_t candidate, uint64_t regime) {
  for (uint32_t i = 0; i < c.key_count; ++i)
    if (c.rows[i].dynamics_model_id == m &&
        c.rows[i].candidate_id == candidate &&
        c.rows[i].regime_key_identity == regime)
      return static_cast<int>(i);
  return -1;
}
bool hypothesis_matches_binding(
    const wm_candidate_scenario_transition_hypothesis_binding_certificate &b,
    const wm_candidate_scenario_transition_hypothesis &h, uint64_t identity,
    uint32_t &cell) {
  int ci = -1, sj = -1;
  for (uint32_t i = 0; i < b.candidate_count; ++i)
    if (b.candidate_ids[i] == h.candidate_id)
      ci = static_cast<int>(i);
  for (uint32_t j = 0; j < b.scenario_count; ++j)
    if (b.scenario_ids[j] == h.scenario_id)
      sj = static_cast<int>(j);
  if (ci < 0 || sj < 0)
    return false;
  cell = static_cast<uint32_t>(ci) * WM_MAX_MINIMAX_SCENARIOS +
         static_cast<uint32_t>(sj);
  return b.transition_hypothesis_identities[cell] == identity &&
         h.regime_key_identity == b.scenario_regime_key_identities[sj] &&
         h.embodiment_id == b.embodiment_id &&
         h.action_space_id == b.action_space_id &&
         h.initial_state_identity == b.state_identity &&
         h.predicted_channel_count == b.state_channel_count &&
         h.horizon_numerator && h.horizon_denominator;
}
} // namespace

extern "C" uint32_t wm_join_held_out_transition_model_evidence(
    const wm_held_out_transition_model_evidence_join_request *q,
    wm_held_out_transition_model_evidence_join_certificate *out,
    wm_held_out_transition_model_evidence_join_summary *summary) {
  if (!q || !out || !summary || !q->transition_binding ||
      !q->transition_binding_summary || !q->correspondence ||
      (!q->hypotheses && q->hypothesis_count) ||
      (!q->final_audits && q->audit_count) ||
      (!q->final_audit_summaries && q->audit_count))
    return INVALID;
  if (q->struct_size != sizeof(*q) || q->abi_version != 152 ||
      q->proposal_only != 1 || !q->join_revision ||
      q->hypothesis_count >
          WM_MAX_MINIMAX_CANDIDATES * WM_MAX_MINIMAX_SCENARIOS ||
      !q->audit_count || q->audit_count > WM_MAX_DYNAMICS_AUDIT_SAMPLES ||
      q->reserved0 || q->reserved1 || !q->join_evidence_hash || !q->join_id ||
      !q->join_provenance_hash || !q->expected_transition_binding_identity ||
      !q->expected_correspondence_identity)
    return INVALID;
  for (uint32_t i = q->audit_count; i < WM_MAX_DYNAMICS_AUDIT_SAMPLES; ++i)
    if (q->expected_final_audit_identities[i])
      return INVALID;
  const void *inputs[] = {q, q->transition_binding,
                          q->transition_binding_summary, q->correspondence};
  const size_t sizes[] = {sizeof(*q), sizeof(*q->transition_binding),
                          sizeof(*q->transition_binding_summary),
                          sizeof(*q->correspondence)};
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (size_t i = 0; i < 4; ++i)
    if (overlaps(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlaps(summary, sizeof(*summary), inputs[i], sizes[i]))
      return ALIAS;
  if (q->hypothesis_count &&
      (overlaps(out, sizeof(*out), q->hypotheses,
                q->hypothesis_count * sizeof(*q->hypotheses)) ||
       overlaps(summary, sizeof(*summary), q->hypotheses,
                q->hypothesis_count * sizeof(*q->hypotheses))))
    return ALIAS;
  if (overlaps(out, sizeof(*out), q->final_audits,
               q->audit_count * sizeof(*q->final_audits)) ||
      overlaps(summary, sizeof(*summary), q->final_audits,
               q->audit_count * sizeof(*q->final_audits)) ||
      overlaps(out, sizeof(*out), q->final_audit_summaries,
               q->audit_count * sizeof(*q->final_audit_summaries)) ||
      overlaps(summary, sizeof(*summary), q->final_audit_summaries,
               q->audit_count * sizeof(*q->final_audit_summaries)))
    return ALIAS;
  const auto &b = *q->transition_binding;
  const auto &c = *q->correspondence;
  if (!valid_binding(b, *q->transition_binding_summary) ||
      !valid_correspondence(c, q->audit_count) ||
      q->hypothesis_count != b.validated_cell_count)
    return INVALID;
  uint64_t bi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&b), sizeof(b)),
           ci = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&c), sizeof(c));
  if (!bi || !ci || bi != q->expected_transition_binding_identity ||
      ci != q->expected_correspondence_identity)
    return INVALID;
  uint64_t audit_ids[WM_MAX_DYNAMICS_AUDIT_SAMPLES]{};
  for (uint32_t i = 0; i < q->audit_count; ++i) {
    if (!valid_audit(q->final_audits[i], q->final_audit_summaries[i]))
      return INVALID;
    audit_ids[i] = wm_certificate_content_id(
        reinterpret_cast<const unsigned char *>(&q->final_audits[i]),
        sizeof(q->final_audits[i]));
    if (!audit_ids[i] ||
        audit_ids[i] != q->expected_final_audit_identities[i] ||
        (i && audit_ids[i - 1] >= audit_ids[i]))
      return INVALID;
  }
  auto &o = scratch;
  std::memset(&o, 0, sizeof(o));
  o.struct_size = sizeof(o);
  o.abi_version = 152;
  o.accepted = 1;
  o.join_revision = q->join_revision;
  o.hypothesis_count = q->hypothesis_count;
  o.audit_count = q->audit_count;
  o.correspondence_key_count = c.key_count;
  o.exact_simultaneous_arithmetic = 1;
  o.join_evidence_hash = q->join_evidence_hash;
  o.join_id = q->join_id;
  o.join_provenance_hash = q->join_provenance_hash;
  o.transition_binding_identity = bi;
  o.transition_binding_id = b.binding_id;
  o.correspondence_identity = ci;
  o.correspondence_id = c.correspondence_id;
  o.embodiment_id = b.embodiment_id;
  o.action_space_id = b.action_space_id;
  o.live_state_identity = b.live_state_identity;
  o.minimum_simultaneous_containment_numerator =
      c.minimum_simultaneous_containment_numerator;
  o.minimum_simultaneous_containment_denominator =
      c.minimum_simultaneous_containment_denominator;
  uint32_t row_uses[WM_MAX_TRANSITION_MODEL_KEYS]{};
  for (uint32_t i = 0; i < q->hypothesis_count; ++i) {
    const auto &h = q->hypotheses[i];
    uint64_t hi = wm_certificate_content_id(
        reinterpret_cast<const unsigned char *>(&h), sizeof(h));
    uint32_t cell = 0;
    if (!hi || !hypothesis_matches_binding(b, h, hi, cell))
      return INVALID;
    int row =
        find_row(c, h.dynamics_model_id, h.candidate_id, h.regime_key_identity);
    if (row >= 0)
      ++row_uses[row];
  }
  for (uint32_t i = 0; i < c.key_count; ++i)
    if (!row_uses[i])
      return INVALID;
  uint32_t unique_keys = 0;
  for (uint32_t i = 0; i < q->hypothesis_count; ++i) {
    const auto &h = q->hypotheses[i];
    bool first = true;
    for (uint32_t j = 0; j < i; ++j)
      if (q->hypotheses[j].dynamics_model_id == h.dynamics_model_id &&
          q->hypotheses[j].candidate_id == h.candidate_id &&
          q->hypotheses[j].regime_key_identity == h.regime_key_identity)
        first = false;
    if (first)
      ++unique_keys;
  }
  o.required_key_count = unique_keys;
  o.every_hypothesis_supported = unique_keys == c.key_count;
  o.every_row_used = 1;
  for (uint32_t i = 0; i < c.key_count; ++i) {
    const auto &r = c.rows[i];
    auto &z = o.results[i];
    z.dynamics_model_id = r.dynamics_model_id;
    z.candidate_id = r.candidate_id;
    z.regime_key_identity = r.regime_key_identity;
    z.supporting_hypothesis_count = row_uses[i];
    z.audit_count = r.audit_reference_count;
    const wm_candidate_scenario_transition_hypothesis *representative = nullptr;
    for (uint32_t h = 0; h < q->hypothesis_count; ++h)
      if (q->hypotheses[h].dynamics_model_id == r.dynamics_model_id &&
          q->hypotheses[h].candidate_id == r.candidate_id &&
          q->hypotheses[h].regime_key_identity == r.regime_key_identity) {
        representative = &q->hypotheses[h];
        break;
      }
    if (!representative)
      return INVALID;
    uint64_t observations[WM_MAX_MODEL_AUDITS_PER_KEY]{};
    for (uint32_t j = 0; j < r.audit_reference_count; ++j) {
      const auto &a = q->final_audits[r.audit_indices[j]];
      if (a.embodiment_id != b.embodiment_id ||
          a.action_space_id != b.action_space_id ||
          a.channel_count != representative->predicted_channel_count ||
          a.horizon_seconds_numerator != representative->horizon_numerator ||
          a.horizon_seconds_denominator != representative->horizon_denominator)
        return INVALID;
      for (uint32_t k = 0; k < a.channel_count; ++k) {
        const auto &x = a.channels[k];
        const auto &p = representative->predicted_channels[k];
        if (x.entity_id != p.entity_id || x.entity_kind != p.entity_kind ||
            x.quantity_kind != p.quantity_kind ||
            x.component_index != p.component_index || x.unit != p.unit)
          return INVALID;
      }
      observations[j] = a.observation_identity;
      for (uint32_t k = 0; k < j; ++k)
        if (observations[k] == observations[j])
          return INVALID;
      z.simultaneous_success_count +=
          a.contained_count == a.continuous_channel_count &&
          a.discrete_match_count == a.discrete_channel_count;
    }
    uint64_t g0 = std::gcd(static_cast<uint64_t>(z.simultaneous_success_count),
                           static_cast<uint64_t>(z.audit_count));
    z.simultaneous_containment_numerator = z.simultaneous_success_count / g0;
    z.simultaneous_containment_denominator = z.audit_count / g0;
    z.audit_count_sufficient = z.audit_count >= c.minimum_audit_count;
    z.simultaneous_containment_sufficient =
        cmpu(z.simultaneous_containment_numerator,
             z.simultaneous_containment_denominator,
             c.minimum_simultaneous_containment_numerator,
             c.minimum_simultaneous_containment_denominator) >= 0;
    z.qualified =
        z.audit_count_sufficient && z.simultaneous_containment_sufficient;
    o.qualified_key_count += z.qualified;
  }
  if (!b.bound)
    o.abstention_reason = 4;
  else if (!o.every_hypothesis_supported)
    o.abstention_reason = 1;
  else {
    for (uint32_t i = 0; i < c.key_count && !o.abstention_reason; ++i)
      if (!o.results[i].audit_count_sufficient)
        o.abstention_reason = 2;
    for (uint32_t i = 0; i < c.key_count && !o.abstention_reason; ++i)
      if (!o.results[i].simultaneous_containment_sufficient)
        o.abstention_reason = 3;
  }
  if (o.abstention_reason) {
    o.status = 2;
    o.abstained = 1;
  } else {
    o.status = 1;
    o.qualified = 1;
    o.finite_transition_model_evidence_proven = 1;
  }
  wm_held_out_transition_model_evidence_join_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 152;
  s.status = o.status;
  s.accepted = 1;
  s.qualified = o.qualified;
  s.abstained = o.abstained;
  s.proposal_only = 1;
  s.abstention_reason = o.abstention_reason;
  s.hypothesis_count = o.hypothesis_count;
  s.audit_count = o.audit_count;
  s.required_key_count = o.required_key_count;
  s.qualified_key_count = o.qualified_key_count;
  s.finite_transition_model_evidence_proven =
      o.finite_transition_model_evidence_proven;
  s.join_id = o.join_id;
  s.transition_binding_id = o.transition_binding_id;
  s.correspondence_id = o.correspondence_id;
  *out = o;
  *summary = s;
  return 0;
}
