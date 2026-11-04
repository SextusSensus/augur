#include "worldmodel_presealed_novelty_stratified_replication_audit.h"
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_presealed_novelty_stratified_replication_audit_certificate
    scratch;
bool zero(const void *p, size_t n) {
  auto *b = static_cast<const unsigned char *>(p);
  for (size_t i = 0; i < n; ++i)
    if (b[i])
      return false;
  return true;
}
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool challenge_ok(
    const wm_presealed_out_of_design_generalization_challenge_certificate &c,
    const wm_presealed_out_of_design_generalization_challenge_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 166 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.complete + c.abstained != 1 ||
      !c.audit_revision || !c.endpoint_count || c.endpoint_count > 16 ||
      !c.audit_id || !c.design_identity || !c.design_id ||
      !c.coverage_certificate_identity || !c.challenge_manifest_identity ||
      !c.challenge_id || !c.challenge_suite_manifest_identity ||
      !c.challenge_suite_certificate_identity ||
      !c.challenge_suite_summary_identity || !c.sealing_identity ||
      c.distribution_generalization_proven ||
      c.representative_challenges_proven ||
      c.environmental_sufficiency_proven ||
      c.general_robotics_competence_proven || c.safety_proven ||
      c.controller_authorized || c.runtime_active || c.hardware_approved ||
      c.execution_authorized || c.policy_authorized || c.safety_authorized ||
      c.reserved0 || c.reserved1)
    return false;
  if (s.struct_size != sizeof(s) || s.abi_version != 166 ||
      s.status != c.status || s.accepted != c.accepted ||
      s.complete != c.complete || s.abstained != c.abstained ||
      s.proposal_only != 1 || s.abstention_reason != c.abstention_reason ||
      s.endpoint_count != c.endpoint_count ||
      s.evaluated_endpoint_count != c.evaluated_endpoint_count ||
      s.positive_count != c.positive_count ||
      s.negative_count != c.negative_count ||
      s.failure_count != c.failure_count ||
      s.disjoint_from_factorial_design != c.disjoint_from_factorial_design ||
      s.novelty_labels_exact != c.novelty_labels_exact ||
      s.held_out_attained != c.held_out_attained ||
      s.valid_positive_challenge != c.valid_positive_challenge ||
      s.valid_negative_challenge != c.valid_negative_challenge ||
      s.distribution_generalization_proven ||
      s.representative_challenges_proven ||
      s.environmental_sufficiency_proven ||
      s.general_robotics_competence_proven || s.safety_proven ||
      s.execution_authorized || s.audit_id != c.audit_id ||
      s.design_id != c.design_id || s.challenge_id != c.challenge_id)
    return false;
  if (c.abstained)
    return c.status == 2 && c.abstention_reason >= 1 &&
           c.abstention_reason <= 2;
  if (c.status != 1 || c.abstention_reason ||
      !c.disjoint_from_factorial_design || !c.novelty_labels_exact ||
      c.evaluated_endpoint_count != c.endpoint_count ||
      c.positive_count + c.negative_count != c.endpoint_count ||
      c.failure_count != c.negative_count ||
      c.valid_positive_challenge + c.valid_negative_challenge != 1 ||
      c.held_out_attained != c.valid_positive_challenge)
    return false;
  for (uint32_t i = 0; i < c.endpoint_count; ++i) {
    const auto &x = c.results[i];
    if (x.canonical_index != i || !x.novelty_mask || (x.novelty_mask & ~7u) ||
        x.valid_positive_result + x.valid_negative_result != 1 ||
        !x.endpoint_id || !x.task_id || !x.physical_regime_identity ||
        !x.embodiment_identity)
      return false;
  }
  return true;
}
bool plan_ok(const wm_presealed_novelty_stratified_replication_plan &p) {
  if (p.struct_size != sizeof(p) || p.abi_version != 167 ||
      p.proposal_only != 1 || !p.plan_revision || p.role != 1 ||
      !p.stratum_count || p.stratum_count > 7 || p.reserved0 || p.reserved1 ||
      !p.plan_evidence_hash || !p.plan_id || !p.plan_provenance_hash ||
      !p.sealing_identity || !p.family_delta_numerator ||
      !p.family_delta_denominator ||
      p.family_delta_numerator >= p.family_delta_denominator)
    return false;
  for (uint32_t i = 0; i < 7; ++i) {
    const auto &x = p.strata[i];
    if (i >= p.stratum_count) {
      if (!zero(&x, sizeof(x)))
        return false;
      continue;
    }
    if (x.canonical_index != i || !x.novelty_mask || x.novelty_mask > 7 ||
        !x.minimum_replication_count || x.reserved0 ||
        !x.expected_boundary_plan_identity ||
        !x.expected_boundary_certificate_identity ||
        !x.expected_boundary_summary_identity ||
        (i && x.novelty_mask <= p.strata[i - 1].novelty_mask))
      return false;
  }
  return true;
}
bool boundary_ok(const wm_presealed_acceptance_boundary_plan &p,
                 const wm_exact_acceptance_boundary_planning_certificate &c,
                 const wm_exact_acceptance_boundary_planning_summary &s) {
  if (p.struct_size != sizeof(p) || p.abi_version != 162 ||
      p.proposal_only != 1 || !p.plan_revision || p.role != 1 ||
      p.trial_count_count != 1 || p.test_direction != 1 ||
      p.equality_policy != 1 || p.reserved0 || p.reserved1 || p.reserved2 ||
      p.reserved3 || !p.plan_evidence_hash || !p.plan_id ||
      !p.plan_provenance_hash || !p.sealing_identity || !p.floor_numerator ||
      !p.floor_denominator || p.floor_numerator >= p.floor_denominator ||
      !p.delta_numerator || !p.delta_denominator ||
      p.delta_numerator >= p.delta_denominator || !p.trial_counts[0])
    return false;
  for (uint32_t i = 1; i < 16; ++i)
    if (p.trial_counts[i])
      return false;
  if (c.struct_size != sizeof(c) || c.abi_version != 162 || c.accepted != 1 ||
      c.status != 1 || !c.complete || c.abstained || c.abstention_reason ||
      c.row_count != 1 || c.attainable_row_count != 1 ||
      c.unattainable_row_count || !c.exact_integer_arithmetic ||
      !c.every_row_evaluated || !c.every_attainable_minimality_verified ||
      !c.finite_acceptance_boundaries_proven || c.observed_outcomes_consumed ||
      c.achieved_coverage_proven || c.statistical_power_proven ||
      c.bernoulli_sampling_proven || c.independence_proven ||
      c.identically_distributed_proven ||
      c.population_representativeness_proven || c.future_coverage_proven ||
      c.population_transport_proven ||
      c.universal_causal_identification_proven ||
      c.dynamics_model_truth_proven || c.objective_validity_proven ||
      c.safety_proven || c.controller_authorized || c.runtime_active ||
      c.hardware_approved || c.execution_authorized || c.policy_authorized ||
      c.safety_authorized || c.reserved0 || c.reserved1 || !c.plan_identity ||
      c.plan_id != p.plan_id || c.floor_numerator != p.floor_numerator ||
      c.floor_denominator != p.floor_denominator ||
      c.delta_numerator != p.delta_numerator ||
      c.delta_denominator != p.delta_denominator)
    return false;
  const auto &r = c.rows[0];
  if (r.schedule_index || r.trial_count != p.trial_counts[0] || !r.attainable ||
      !r.passing_tail_computed || !r.predecessor_defined ||
      !r.predecessor_tail_computed || !r.minimality_verified ||
      !r.minimum_covered_count)
    return false;
  if (s.struct_size != sizeof(s) || s.abi_version != 162 ||
      s.status != c.status || s.accepted != c.accepted ||
      s.complete != c.complete || s.abstained != c.abstained ||
      s.proposal_only != 1 || s.abstention_reason || s.row_count != 1 ||
      s.attainable_row_count != 1 || s.unattainable_row_count ||
      !s.exact_integer_arithmetic || !s.every_row_evaluated ||
      !s.every_attainable_minimality_verified ||
      !s.finite_acceptance_boundaries_proven || s.observed_outcomes_consumed ||
      s.achieved_coverage_proven || s.statistical_power_proven ||
      s.execution_authorized || s.evaluation_id != c.evaluation_id ||
      s.plan_id != c.plan_id || s.floor_numerator != c.floor_numerator ||
      s.floor_denominator != c.floor_denominator ||
      s.delta_numerator != c.delta_numerator ||
      s.delta_denominator != c.delta_denominator)
    return false;
  return true;
}
void fill(
    const wm_presealed_novelty_stratified_replication_audit_certificate &c,
    wm_presealed_novelty_stratified_replication_audit_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 167;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.stratum_count = c.stratum_count;
  s.evaluated_stratum_count = c.evaluated_stratum_count;
  s.attained_stratum_count = c.attained_stratum_count;
  s.failed_stratum_count = c.failed_stratum_count;
  s.every_endpoint_stratified = c.every_endpoint_stratified;
  s.replication_requirements_met = c.replication_requirements_met;
  s.exact_integer_boundaries_bound = c.exact_integer_boundaries_bound;
  s.family_error_budget_valid = c.family_error_budget_valid;
  s.family_attained = c.family_attained;
  s.valid_positive_family = c.valid_positive_family;
  s.valid_negative_family = c.valid_negative_family;
  s.bernoulli_sampling_proven = c.bernoulli_sampling_proven;
  s.independence_proven = c.independence_proven;
  s.identically_distributed_proven = c.identically_distributed_proven;
  s.novelty_population_representativeness_proven =
      c.novelty_population_representativeness_proven;
  s.arbitrary_environment_generalization_proven =
      c.arbitrary_environment_generalization_proven;
  s.general_robotics_competence_proven = c.general_robotics_competence_proven;
  s.safety_proven = c.safety_proven;
  s.execution_authorized = c.execution_authorized;
  s.audit_id = c.audit_id;
  s.challenge_id = c.challenge_id;
  s.plan_id = c.plan_id;
  s.family_delta_numerator = c.family_delta_numerator;
  s.family_delta_denominator = c.family_delta_denominator;
}
} // namespace
extern "C" uint32_t wm_audit_presealed_novelty_stratified_replication(
    const wm_presealed_novelty_stratified_replication_audit_request *r,
    wm_presealed_novelty_stratified_replication_audit_certificate *out,
    wm_presealed_novelty_stratified_replication_audit_summary *summary) {
  if (!r || !out || !summary || !r->challenge_certificate ||
      !r->challenge_summary || !r->plan || !r->bindings)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 167 ||
      r->proposal_only != 1 || !r->audit_revision || !r->binding_count ||
      r->binding_count > 7 || !r->certificate_stratum_capacity ||
      r->certificate_stratum_capacity > 7 || r->reserved0 || r->reserved1 ||
      !r->audit_evidence_hash || !r->audit_id || !r->audit_provenance_hash ||
      !r->expected_challenge_certificate_identity ||
      !r->expected_challenge_summary_identity || !r->expected_plan_identity)
    return INVALID;
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  const void *base[] = {r, r->challenge_certificate, r->challenge_summary,
                        r->plan, r->bindings};
  const size_t sizes[] = {sizeof(*r), sizeof(*r->challenge_certificate),
                          sizeof(*r->challenge_summary), sizeof(*r->plan),
                          sizeof(*r->bindings) * r->binding_count};
  for (uint32_t i = 0; i < 5; ++i)
    if (overlap(out, sizeof(*out), base[i], sizes[i]) ||
        overlap(summary, sizeof(*summary), base[i], sizes[i]))
      return ALIAS;
  const auto &ch = *r->challenge_certificate;
  const auto &chs = *r->challenge_summary;
  const auto &p = *r->plan;
  if (!challenge_ok(ch, chs) || !plan_ok(p) ||
      r->binding_count != p.stratum_count)
    return INVALID;
  auto id = [](const auto &v) {
    return wm_certificate_content_id(
        reinterpret_cast<const unsigned char *>(&v), sizeof(v));
  };
  const uint64_t chid = id(ch), chsid = id(chs), pid = id(p);
  if (!chid || !chsid || !pid ||
      chid != r->expected_challenge_certificate_identity ||
      chsid != r->expected_challenge_summary_identity ||
      pid != r->expected_plan_identity)
    return INVALID;
  uint64_t delta_sum = 0;
  for (uint32_t i = 0; i < p.stratum_count; ++i) {
    const auto &b = r->bindings[i];
    if (!b.plan || !b.certificate || !b.summary)
      return INVALID;
    if (overlap(out, sizeof(*out), b.plan, sizeof(*b.plan)) ||
        overlap(out, sizeof(*out), b.certificate, sizeof(*b.certificate)) ||
        overlap(out, sizeof(*out), b.summary, sizeof(*b.summary)) ||
        overlap(summary, sizeof(*summary), b.plan, sizeof(*b.plan)) ||
        overlap(summary, sizeof(*summary), b.certificate,
                sizeof(*b.certificate)) ||
        overlap(summary, sizeof(*summary), b.summary, sizeof(*b.summary)))
      return ALIAS;
    if (!boundary_ok(*b.plan, *b.certificate, *b.summary) ||
        id(*b.plan) != p.strata[i].expected_boundary_plan_identity ||
        id(*b.certificate) !=
            p.strata[i].expected_boundary_certificate_identity ||
        id(*b.summary) != p.strata[i].expected_boundary_summary_identity ||
        b.certificate->plan_identity != id(*b.plan) ||
        b.plan->delta_denominator != p.family_delta_denominator ||
        UINT64_MAX - delta_sum < b.plan->delta_numerator)
      return INVALID;
    delta_sum += b.plan->delta_numerator;
  }
  if (delta_sum > p.family_delta_numerator)
    return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 167;
  c.accepted = 1;
  c.audit_revision = r->audit_revision;
  c.stratum_count = p.stratum_count;
  c.audit_evidence_hash = r->audit_evidence_hash;
  c.audit_id = r->audit_id;
  c.audit_provenance_hash = r->audit_provenance_hash;
  c.challenge_certificate_identity = chid;
  c.challenge_id = ch.challenge_id;
  c.plan_identity = pid;
  c.plan_id = p.plan_id;
  c.sealing_identity = p.sealing_identity;
  c.family_delta_numerator = p.family_delta_numerator;
  c.family_delta_denominator = p.family_delta_denominator;
  if (p.stratum_count > r->certificate_stratum_capacity)
    c.abstention_reason = 2;
  else if (ch.abstained)
    c.abstention_reason = 1;
  else {
    uint32_t assigned = 0;
    for (uint32_t i = 0; i < p.stratum_count; ++i) {
      const auto &pr = p.strata[i];
      const auto &b = r->bindings[i];
      auto &x = c.results[i];
      x.canonical_index = i;
      x.novelty_mask = pr.novelty_mask;
      x.minimum_replication_count = pr.minimum_replication_count;
      x.minimum_positive_boundary =
          b.certificate->rows[0].minimum_covered_count;
      x.boundary_plan_id = b.plan->plan_id;
      x.floor_numerator = b.plan->floor_numerator;
      x.floor_denominator = b.plan->floor_denominator;
      x.delta_numerator = b.plan->delta_numerator;
      x.delta_denominator = b.plan->delta_denominator;
      for (uint32_t j = 0; j < ch.endpoint_count; ++j)
        if (ch.results[j].novelty_mask == pr.novelty_mask) {
          ++x.observed_count;
          ++assigned;
          x.positive_count += ch.results[j].valid_positive_result;
          x.negative_count += ch.results[j].valid_negative_result;
        }
      if (x.observed_count < pr.minimum_replication_count ||
          x.observed_count != b.plan->trial_counts[0])
        return INVALID;
      x.attained = x.positive_count >= x.minimum_positive_boundary;
      ++c.evaluated_stratum_count;
      if (x.attained)
        ++c.attained_stratum_count;
      else
        c.failure_indices[c.failed_stratum_count++] = i;
    }
    if (assigned != ch.endpoint_count)
      return INVALID;
    c.every_endpoint_stratified = 1;
    c.replication_requirements_met = 1;
    c.exact_integer_boundaries_bound = 1;
    c.family_error_budget_valid = 1;
    c.family_attained = c.failed_stratum_count == 0;
    c.valid_positive_family = c.family_attained;
    c.valid_negative_family = !c.family_attained;
  }
  if (c.abstention_reason) {
    c.status = 2;
    c.abstained = 1;
  } else {
    c.status = 1;
    c.complete = 1;
  }
  wm_presealed_novelty_stratified_replication_audit_summary local{};
  fill(c, local);
  *out = c;
  *summary = local;
  return 0;
}
