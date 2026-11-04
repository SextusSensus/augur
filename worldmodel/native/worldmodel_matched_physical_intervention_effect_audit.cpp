#include "worldmodel_matched_physical_intervention_effect_audit.h"
#include <cmath>
#include <cstring>
#include <limits>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
constexpr uint64_t EXACT_LIMIT = UINT64_C(9007199254740992);
thread_local wm_matched_physical_intervention_effect_audit_certificate scratch;
bool zero(const void *p, size_t n) {
  const auto *b = static_cast<const unsigned char *>(p);
  for (size_t i = 0; i < n; ++i)
    if (b[i])
      return false;
  return true;
}
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
uint64_t mag(int64_t x) {
  return x >= 0 ? static_cast<uint64_t>(x)
                : static_cast<uint64_t>(-(x + 1)) + 1;
}
bool exact_int(int64_t x) { return mag(x) <= EXACT_LIMIT; }
bool add_signed(int64_t a, int64_t b, int64_t &z) {
  if ((b > 0 && a > std::numeric_limits<int64_t>::max() - b) ||
      (b < 0 && a < std::numeric_limits<int64_t>::min() - b))
    return false;
  z = a + b;
  return true;
}
bool mul_signed(int64_t a, uint64_t b, int64_t &z) {
  if (!b) {
    z = 0;
    return true;
  }
  if (a > 0 &&
      static_cast<uint64_t>(a) >
          static_cast<uint64_t>(std::numeric_limits<int64_t>::max()) / b)
    return false;
  if (a < 0 && mag(a) > UINT64_C(9223372036854775808) / b)
    return false;
  if (a == std::numeric_limits<int64_t>::min()) {
    if (b != 1)
      return false;
    z = a;
    return true;
  }
  z = a * static_cast<int64_t>(b);
  return true;
}
bool sub_signed(int64_t a, int64_t b, int64_t &z) {
  if (b == std::numeric_limits<int64_t>::min()) {
    if (a >= 0)
      return false;
    z = a - b;
    return true;
  }
  return add_signed(a, -b, z);
}
bool valid_proposal(
    const wm_transition_grounded_minimax_proposal_join_certificate &c,
    const wm_transition_grounded_minimax_proposal_join_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 154 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.proposed + c.abstained != 1 ||
      !c.join_revision || c.abstention_reason > 3 || c.candidate_count < 2 ||
      c.scenario_count < 2 || !c.exact_rational_comparison ||
      !c.matrix_cells_equal || !c.candidate_worst_losses_equal ||
      !c.minimax_witness_equal || !c.winning_transition_set_complete ||
      c.objective_validity_proven || c.preference_correctness_proven ||
      c.dynamics_model_truth_proven || c.causal_identification_proven ||
      c.scenario_completeness_proven || c.global_action_optimality_proven ||
      c.safety_proven || c.controller_authorized || c.runtime_active ||
      c.hardware_approved || c.execution_authorized || c.policy_authorized ||
      c.safety_authorized || c.reserved0 || !c.join_id ||
      !c.winning_candidate_id || !c.winning_action_descriptor_identity)
    return false;
  if (s.struct_size != sizeof(s) || s.abi_version != 154 ||
      s.status != c.status || s.accepted != 1 || s.proposed != c.proposed ||
      s.abstained != c.abstained || s.proposal_only != 1 ||
      s.abstention_reason != c.abstention_reason || s.join_id != c.join_id ||
      s.winning_candidate_id != c.winning_candidate_id ||
      s.controller_authorized || s.runtime_active || s.hardware_approved ||
      s.execution_authorized || s.policy_authorized || s.safety_authorized)
    return false;
  return true;
}
bool valid_descriptor(const wm_transition_candidate_action_descriptor &a) {
  if (a.struct_size != sizeof(a) || a.abi_version != 151 ||
      a.proposal_only != 1 || !a.descriptor_revision || !a.control_mode ||
      !a.channel_count || a.channel_count > WM_MAX_ROBUST_ACTION_CHANNELS ||
      a.reserved0 || a.reserved1 || !a.descriptor_evidence_hash ||
      !a.descriptor_id || !a.descriptor_provenance_hash || !a.candidate_id ||
      !a.embodiment_id || !a.action_space_id || !a.live_state_identity)
    return false;
  for (uint32_t i = 0; i < WM_MAX_ROBUST_ACTION_CHANNELS; ++i)
    if (i < a.channel_count) {
      if (!a.axis_ids[i] || !a.axis_units[i] ||
          (i && a.axis_ids[i - 1] >= a.axis_ids[i]) ||
          !std::isfinite(a.values[i]) || !std::isfinite(a.lower_bounds[i]) ||
          !std::isfinite(a.upper_bounds[i]) ||
          a.lower_bounds[i] > a.values[i] || a.values[i] > a.upper_bounds[i])
        return false;
    } else if (a.axis_ids[i] || a.axis_units[i] || a.values[i] ||
               a.lower_bounds[i] || a.upper_bounds[i])
      return false;
  return true;
}
bool valid_schema(const wm_intervention_outcome_schema &s) {
  if (s.struct_size != sizeof(s) || s.abi_version != 155 ||
      s.proposal_only != 1 || !s.schema_revision || !s.channel_count ||
      s.channel_count > WM_MAX_INTERVENTION_OUTCOME_CHANNELS || s.reserved0 ||
      s.reserved1 || s.reserved2 || !s.schema_evidence_hash || !s.schema_id ||
      !s.schema_provenance_hash)
    return false;
  for (uint32_t i = 0; i < WM_MAX_INTERVENTION_OUTCOME_CHANNELS; ++i)
    if (i < s.channel_count) {
      const auto &x = s.channels[i];
      if (!x.entity_id || !x.entity_kind || !x.quantity_kind || !x.unit ||
          x.fraction_bits > 52 || x.reserved0)
        return false;
      for (uint32_t j = 0; j < i; ++j) {
        const auto &y = s.channels[j];
        if (x.entity_id == y.entity_id && x.entity_kind == y.entity_kind &&
            x.quantity_kind == y.quantity_kind &&
            x.component_index == y.component_index && x.unit == y.unit)
          return false;
      }
    } else if (!zero(&s.channels[i], sizeof(s.channels[i])))
      return false;
  return true;
}
bool valid_design(const wm_intervention_design &d) {
  if (d.struct_size != sizeof(d) || d.abi_version != 155 ||
      d.proposal_only != 1 || !d.design_revision || !d.stratum_count ||
      d.stratum_count > WM_MAX_INTERVENTION_STRATA || d.reserved0 ||
      d.reserved1 || d.reserved2 || !d.design_evidence_hash || !d.design_id ||
      !d.design_provenance_hash || !d.horizon_numerator ||
      !d.horizon_denominator ||
      std::gcd(d.horizon_numerator, d.horizon_denominator) != 1)
    return false;
  for (uint32_t i = 0; i < WM_MAX_INTERVENTION_STRATA; ++i)
    if (i < d.stratum_count) {
      const auto &s = d.strata[i];
      if (!s.stratum_id || !s.matching_schema_id || !s.balance_evidence_id ||
          s.assignment_mechanism < 1 || s.assignment_mechanism > 3 ||
          s.matching_variables_pre_treatment != 1 || !s.minimum_action_count ||
          !s.minimum_reference_count || s.reserved0 || s.reserved1 ||
          (i && d.strata[i - 1].stratum_id >= s.stratum_id))
        return false;
    } else if (!zero(&d.strata[i], sizeof(d.strata[i])))
      return false;
  return true;
}
int stratum_index(const wm_intervention_design &d, uint64_t id) {
  for (uint32_t i = 0; i < d.stratum_count; ++i)
    if (d.strata[i].stratum_id == id)
      return static_cast<int>(i);
  return -1;
}
bool valid_observation(const wm_physical_intervention_observation &o,
                       uint32_t channels) {
  if (o.struct_size != sizeof(o) || o.abi_version != 155 ||
      o.proposal_only != 1 || !o.observation_revision ||
      o.assignment_group < 1 || o.assignment_group > 2 ||
      o.assignment_mechanism < 1 || o.assignment_mechanism > 3 ||
      o.evidence_domain < 1 || o.evidence_domain > 3 ||
      o.outcome_count != channels || o.reserved0 || o.reserved1 ||
      o.reserved2 || o.reserved3 || !o.observation_evidence_hash ||
      !o.observation_id || !o.observation_provenance_hash || !o.episode_id ||
      !o.source_id || !o.evaluation_partition_id || !o.fitting_partition_id ||
      !o.calibration_partition_id ||
      o.evaluation_partition_id == o.fitting_partition_id ||
      o.evaluation_partition_id == o.calibration_partition_id ||
      o.fitting_partition_id == o.calibration_partition_id ||
      !o.initial_state_identity || !o.action_descriptor_identity ||
      !o.stratum_id || !o.embodiment_id || !o.action_space_id ||
      !o.horizon_numerator || !o.horizon_denominator ||
      std::gcd(o.horizon_numerator, o.horizon_denominator) != 1)
    return false;
  for (uint32_t i = 0; i < WM_MAX_INTERVENTION_OUTCOME_CHANNELS; ++i)
    if (i < channels) {
      if (!exact_int(o.outcome_fixed[i]))
        return false;
    } else if (o.outcome_fixed[i])
      return false;
  return true;
}
} // namespace

extern "C" uint32_t wm_audit_matched_physical_intervention_effect(
    const wm_matched_physical_intervention_effect_audit_request *q,
    wm_matched_physical_intervention_effect_audit_certificate *out,
    wm_matched_physical_intervention_effect_audit_summary *summary) {
  if (!q || !out || !summary || !q->proposal || !q->proposal_summary ||
      !q->action_descriptor || !q->reference_descriptor || !q->outcome_schema ||
      !q->design || (!q->observations && q->observation_count))
    return INVALID;
  if (q->struct_size != sizeof(*q) || q->abi_version != 155 ||
      q->proposal_only != 1 || !q->audit_revision || !q->observation_count ||
      q->observation_count > WM_MAX_INTERVENTION_OBSERVATIONS || q->reserved0 ||
      q->reserved1 || q->reserved2 || !q->audit_evidence_hash || !q->audit_id ||
      !q->audit_provenance_hash || !q->expected_proposal_identity ||
      !q->expected_action_descriptor_identity ||
      !q->expected_reference_descriptor_identity ||
      !q->expected_schema_identity || !q->expected_design_identity)
    return INVALID;
  const void *in[] = {q,
                      q->proposal,
                      q->proposal_summary,
                      q->action_descriptor,
                      q->reference_descriptor,
                      q->outcome_schema,
                      q->design};
  const size_t sz[] = {sizeof(*q),
                       sizeof(*q->proposal),
                       sizeof(*q->proposal_summary),
                       sizeof(*q->action_descriptor),
                       sizeof(*q->reference_descriptor),
                       sizeof(*q->outcome_schema),
                       sizeof(*q->design)};
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (size_t i = 0; i < 7; ++i)
    if (overlaps(out, sizeof(*out), in[i], sz[i]) ||
        overlaps(summary, sizeof(*summary), in[i], sz[i]))
      return ALIAS;
  if (overlaps(out, sizeof(*out), q->observations,
               q->observation_count * sizeof(*q->observations)) ||
      overlaps(summary, sizeof(*summary), q->observations,
               q->observation_count * sizeof(*q->observations)))
    return ALIAS;
  const auto &p = *q->proposal;
  const auto &a = *q->action_descriptor;
  const auto &r = *q->reference_descriptor;
  const auto &sc = *q->outcome_schema;
  const auto &d = *q->design;
  if (!valid_proposal(p, *q->proposal_summary) || !valid_descriptor(a) ||
      !valid_descriptor(r) || !valid_schema(sc) || !valid_design(d) ||
      a.candidate_id != p.winning_candidate_id ||
      a.candidate_id == r.candidate_id || a.embodiment_id != r.embodiment_id ||
      a.action_space_id != r.action_space_id ||
      a.control_mode != r.control_mode || a.channel_count != r.channel_count)
    return INVALID;
  for (uint32_t i = 0; i < a.channel_count; ++i)
    if (a.axis_ids[i] != r.axis_ids[i] || a.axis_units[i] != r.axis_units[i])
      return INVALID;
  uint64_t pi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&p), sizeof(p)),
           ai = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&a), sizeof(a)),
           ri = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&r), sizeof(r)),
           si = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&sc), sizeof(sc)),
           di = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&d), sizeof(d));
  if (!pi || !ai || !ri || !si || !di || pi != q->expected_proposal_identity ||
      ai != q->expected_action_descriptor_identity ||
      ri != q->expected_reference_descriptor_identity ||
      si != q->expected_schema_identity || di != q->expected_design_identity ||
      p.winning_action_descriptor_identity != ai)
    return INVALID;
  auto &o = scratch;
  std::memset(&o, 0, sizeof(o));
  o.struct_size = sizeof(o);
  o.abi_version = 155;
  o.accepted = 1;
  o.audit_revision = q->audit_revision;
  o.observation_count = q->observation_count;
  o.stratum_count = d.stratum_count;
  o.channel_count = sc.channel_count;
  o.result_count = d.stratum_count * sc.channel_count;
  o.unique_lineage_verified = 1;
  o.partition_nonreuse_verified = 1;
  o.pre_treatment_matching_verified = 1;
  o.exact_checked_arithmetic = 1;
  o.audit_evidence_hash = q->audit_evidence_hash;
  o.audit_id = q->audit_id;
  o.audit_provenance_hash = q->audit_provenance_hash;
  o.proposal_identity = pi;
  o.proposal_id = p.join_id;
  o.action_descriptor_identity = ai;
  o.action_descriptor_id = a.descriptor_id;
  o.reference_descriptor_identity = ri;
  o.reference_descriptor_id = r.descriptor_id;
  o.schema_identity = si;
  o.schema_id = sc.schema_id;
  o.design_identity = di;
  o.design_id = d.design_id;
  o.embodiment_id = a.embodiment_id;
  o.action_space_id = a.action_space_id;
  o.horizon_numerator = d.horizon_numerator;
  o.horizon_denominator = d.horizon_denominator;
  uint32_t domains[WM_MAX_INTERVENTION_STRATA]{};
  for (uint32_t n = 0; n < q->observation_count; ++n) {
    const auto &x = q->observations[n];
    if (!valid_observation(x, sc.channel_count))
      return INVALID;
    uint64_t xi = wm_certificate_content_id(
        reinterpret_cast<const unsigned char *>(&x), sizeof(x));
    if (!xi)
      return INVALID;
    o.observation_identities[n] = xi;
    int g = stratum_index(d, x.stratum_id);
    if (g < 0 || x.assignment_mechanism != d.strata[g].assignment_mechanism ||
        x.embodiment_id != a.embodiment_id ||
        x.action_space_id != a.action_space_id ||
        x.horizon_numerator != d.horizon_numerator ||
        x.horizon_denominator != d.horizon_denominator ||
        x.action_descriptor_identity != (x.assignment_group == 1 ? ai : ri))
      return INVALID;
    if (domains[g] && domains[g] != x.evidence_domain)
      return INVALID;
    domains[g] = x.evidence_domain;
    if (x.evidence_domain == 1)
      ++o.real_observation_count;
    else if (x.evidence_domain == 2)
      ++o.simulator_observation_count;
    else
      ++o.virtual_observation_count;
    for (uint32_t z = 0; z < n; ++z) {
      const auto &y = q->observations[z];
      if (x.observation_id == y.observation_id ||
          x.episode_id == y.episode_id || x.source_id == y.source_id ||
          x.evaluation_partition_id == y.evaluation_partition_id ||
          x.initial_state_identity == y.initial_state_identity ||
          xi == o.observation_identities[z])
        return INVALID;
    }
    for (uint32_t k = 0; k < sc.channel_count; ++k) {
      auto &v = o.results[g * sc.channel_count + k];
      int64_t sum = 0;
      if (x.assignment_group == 1) {
        if (!add_signed(v.action_sum_fixed, x.outcome_fixed[k], sum))
          return INVALID;
        v.action_sum_fixed = sum;
        ++v.action_count;
      } else {
        if (!add_signed(v.reference_sum_fixed, x.outcome_fixed[k], sum))
          return INVALID;
        v.reference_sum_fixed = sum;
        ++v.reference_count;
      }
    }
  }
  o.every_count_sufficient = o.every_assignment_qualified = 1;
  for (uint32_t g = 0; g < d.stratum_count; ++g)
    for (uint32_t k = 0; k < sc.channel_count; ++k) {
      auto &v = o.results[g * sc.channel_count + k];
      const auto &ch = sc.channels[k];
      v.stratum_id = d.strata[g].stratum_id;
      v.entity_id = ch.entity_id;
      v.entity_kind = ch.entity_kind;
      v.quantity_kind = ch.quantity_kind;
      v.component_index = ch.component_index;
      v.unit = ch.unit;
      v.fraction_bits = ch.fraction_bits;
      v.assignment_mechanism = d.strata[g].assignment_mechanism;
      v.evidence_domain = domains[g];
      v.count_sufficient =
          v.action_count >= d.strata[g].minimum_action_count &&
          v.reference_count >= d.strata[g].minimum_reference_count;
      v.assignment_qualified =
          v.assignment_mechanism == 1 || v.assignment_mechanism == 2;
      o.every_count_sufficient &= v.count_sufficient;
      o.every_assignment_qualified &= v.assignment_qualified;
      if (v.action_count && v.reference_count) {
        int64_t left = 0, right = 0, num = 0;
        uint64_t den =
            static_cast<uint64_t>(v.action_count) * v.reference_count;
        if (!mul_signed(v.action_sum_fixed, v.reference_count, left) ||
            !mul_signed(v.reference_sum_fixed, v.action_count, right) ||
            !sub_signed(left, right, num))
          return INVALID;
        uint64_t gg = std::gcd(mag(num), den);
        v.effect_numerator = num / static_cast<int64_t>(gg);
        v.effect_denominator = den / gg;
        v.effect_sign = (v.effect_numerator > 0) - (v.effect_numerator < 0);
      }
    }
  if (!p.proposed)
    o.abstention_reason = 3;
  else if (!o.every_count_sufficient)
    o.abstention_reason = 1;
  else if (!o.every_assignment_qualified)
    o.abstention_reason = 2;
  if (o.abstention_reason) {
    o.status = 2;
    o.abstained = 1;
  } else {
    o.status = 1;
    o.proven = 1;
    o.finite_matched_intervention_effect_proven = 1;
    o.real_world_effect_proven =
        o.real_observation_count == o.observation_count;
    o.simulator_effect_proven =
        o.simulator_observation_count == o.observation_count;
    o.virtual_effect_proven =
        o.virtual_observation_count == o.observation_count;
  }
  wm_matched_physical_intervention_effect_audit_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 155;
  s.status = o.status;
  s.accepted = 1;
  s.proven = o.proven;
  s.abstained = o.abstained;
  s.proposal_only = 1;
  s.abstention_reason = o.abstention_reason;
  s.observation_count = o.observation_count;
  s.stratum_count = o.stratum_count;
  s.channel_count = o.channel_count;
  s.result_count = o.result_count;
  s.unique_lineage_verified = o.unique_lineage_verified;
  s.partition_nonreuse_verified = o.partition_nonreuse_verified;
  s.pre_treatment_matching_verified = o.pre_treatment_matching_verified;
  s.exact_checked_arithmetic = o.exact_checked_arithmetic;
  s.every_count_sufficient = o.every_count_sufficient;
  s.every_assignment_qualified = o.every_assignment_qualified;
  s.real_observation_count = o.real_observation_count;
  s.simulator_observation_count = o.simulator_observation_count;
  s.virtual_observation_count = o.virtual_observation_count;
  s.finite_matched_intervention_effect_proven =
      o.finite_matched_intervention_effect_proven;
  s.real_world_effect_proven = o.real_world_effect_proven;
  s.simulator_effect_proven = o.simulator_effect_proven;
  s.virtual_effect_proven = o.virtual_effect_proven;
  s.audit_id = o.audit_id;
  s.proposal_id = o.proposal_id;
  s.action_descriptor_id = o.action_descriptor_id;
  s.reference_descriptor_id = o.reference_descriptor_id;
  s.schema_id = o.schema_id;
  s.design_id = o.design_id;
  *out = o;
  *summary = s;
  return 0;
}
