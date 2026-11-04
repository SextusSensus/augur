#include "worldmodel_presealed_acceptance_boundary_attainment_join.h"
#include <algorithm>
#include <cstring>
#include <limits>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1;
constexpr uint32_t ALIAS = 7;
constexpr uint32_t MAX_LIMBS = WM_EXACT_BINOMIAL_MAX_LIMBS;
thread_local wm_presealed_acceptance_boundary_attainment_join_certificate
    scratch;

struct Big {
  uint32_t count = 1;
  uint32_t limbs[MAX_LIMBS]{};
};
void normalize(Big &x) {
  while (x.count > 1 && !x.limbs[x.count - 1])
    --x.count;
}
Big one() {
  Big x;
  x.limbs[0] = 1;
  return x;
}
bool multiply_small(Big &x, uint32_t y, uint32_t cap) {
  uint64_t carry = 0;
  for (uint32_t i = 0; i < x.count; ++i) {
    uint64_t z = uint64_t(x.limbs[i]) * y + carry;
    x.limbs[i] = uint32_t(z);
    carry = z >> 32;
  }
  if (carry) {
    if (x.count >= cap)
      return false;
    x.limbs[x.count++] = uint32_t(carry);
  }
  return true;
}
bool divide_small(Big &x, uint32_t y) {
  uint64_t remainder = 0;
  for (uint32_t i = x.count; i-- > 0;) {
    uint64_t z = (remainder << 32) | x.limbs[i];
    x.limbs[i] = uint32_t(z / y);
    remainder = z % y;
  }
  normalize(x);
  return remainder == 0;
}
bool add(Big &x, const Big &y, uint32_t cap) {
  uint32_t count = std::max(x.count, y.count);
  if (count > cap)
    return false;
  uint64_t carry = 0;
  for (uint32_t i = 0; i < count; ++i) {
    uint64_t z =
        carry + (i < x.count ? x.limbs[i] : 0) + (i < y.count ? y.limbs[i] : 0);
    x.limbs[i] = uint32_t(z);
    carry = z >> 32;
  }
  x.count = count;
  if (carry) {
    if (x.count >= cap)
      return false;
    x.limbs[x.count++] = uint32_t(carry);
  }
  return true;
}
bool multiply(const Big &x, const Big &y, Big &out, uint32_t cap) {
  out = Big{};
  std::memset(out.limbs, 0, sizeof(out.limbs));
  for (uint32_t i = 0; i < x.count; ++i) {
    uint64_t carry = 0;
    for (uint32_t j = 0; j < y.count; ++j) {
      uint32_t k = i + j;
      if (k >= cap)
        return false;
      uint64_t z = uint64_t(x.limbs[i]) * y.limbs[j] + out.limbs[k] + carry;
      out.limbs[k] = uint32_t(z);
      carry = z >> 32;
    }
    uint32_t k = i + y.count;
    while (carry) {
      if (k >= cap)
        return false;
      uint64_t z = uint64_t(out.limbs[k]) + carry;
      out.limbs[k] = uint32_t(z);
      carry = z >> 32;
      ++k;
    }
  }
  out.count = std::min(cap, x.count + y.count);
  normalize(out);
  return true;
}
bool power(uint32_t base, uint32_t exponent, Big &out, uint32_t cap) {
  out = one();
  for (uint32_t i = 0; i < exponent; ++i)
    if (!multiply_small(out, base, cap))
      return false;
  return true;
}
bool choose(uint32_t n, uint32_t k, Big &out, uint32_t cap) {
  k = std::min(k, n - k);
  out = one();
  for (uint32_t i = 1; i <= k; ++i)
    if (!multiply_small(out, n - k + i, cap) || !divide_small(out, i))
      return false;
  return true;
}
int compare(const Big &x, const Big &y) {
  if (x.count != y.count)
    return x.count < y.count ? -1 : 1;
  for (uint32_t i = x.count; i-- > 0;)
    if (x.limbs[i] != y.limbs[i])
      return x.limbs[i] < y.limbs[i] ? -1 : 1;
  return 0;
}
void store(const Big &x, wm_exact_binomial_big_uint &out) {
  out.limb_count = x.count;
  for (uint32_t i = 0; i < x.count; ++i)
    out.limbs[i] = x.limbs[i];
}
bool tail(uint32_t covered, uint32_t trials, uint32_t floor_num,
          uint32_t floor_den, uint32_t delta_num, uint32_t delta_den,
          uint32_t cap, Big &numerator, Big &denominator, bool &passes) {
  numerator = Big{};
  std::memset(numerator.limbs, 0, sizeof(numerator.limbs));
  for (uint32_t j = covered; j <= trials; ++j) {
    Big coefficient, successes, failures, partial, term;
    if (!choose(trials, j, coefficient, cap) ||
        !power(floor_num, j, successes, cap) ||
        !power(floor_den - floor_num, trials - j, failures, cap) ||
        !multiply(coefficient, successes, partial, cap) ||
        !multiply(partial, failures, term, cap) || !add(numerator, term, cap))
      return false;
  }
  if (!power(floor_den, trials, denominator, cap))
    return false;
  Big left = numerator, right = denominator;
  if (!multiply_small(left, delta_den, cap) ||
      !multiply_small(right, delta_num, cap))
    return false;
  passes = compare(left, right) <= 0;
  return true;
}
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool valid_plan(const wm_presealed_acceptance_boundary_plan &p) {
  if (p.struct_size != sizeof(p) || p.abi_version != 162 ||
      p.proposal_only != 1 || !p.plan_revision || p.role != 1 ||
      !p.trial_count_count || p.trial_count_count > 16 ||
      p.test_direction != 1 || p.equality_policy != 1 || p.reserved0 ||
      p.reserved1 || p.reserved2 || p.reserved3 || !p.plan_evidence_hash ||
      !p.plan_id || !p.plan_provenance_hash || !p.sealing_identity ||
      !p.floor_numerator || !p.floor_denominator ||
      p.floor_numerator >= p.floor_denominator || !p.delta_numerator ||
      !p.delta_denominator || p.delta_numerator >= p.delta_denominator ||
      p.floor_numerator > UINT32_MAX || p.floor_denominator > UINT32_MAX ||
      p.delta_numerator > UINT32_MAX || p.delta_denominator > UINT32_MAX ||
      std::gcd(p.floor_numerator, p.floor_denominator) != 1 ||
      std::gcd(p.delta_numerator, p.delta_denominator) != 1)
    return false;
  for (uint32_t i = 0; i < 16; ++i) {
    if (i < p.trial_count_count) {
      if (!p.trial_counts[i] || p.trial_counts[i] > 4096 ||
          (i && p.trial_counts[i] <= p.trial_counts[i - 1]))
        return false;
    } else if (p.trial_counts[i])
      return false;
  }
  return true;
}
bool valid_planning_summary(
    const wm_exact_acceptance_boundary_planning_certificate &c,
    const wm_exact_acceptance_boundary_planning_summary &s) {
  return s.struct_size == sizeof(s) && s.abi_version == 162 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.row_count == c.row_count &&
         s.attainable_row_count == c.attainable_row_count &&
         s.unattainable_row_count == c.unattainable_row_count &&
         s.exact_integer_arithmetic == c.exact_integer_arithmetic &&
         s.every_row_evaluated == c.every_row_evaluated &&
         s.every_attainable_minimality_verified ==
             c.every_attainable_minimality_verified &&
         s.finite_acceptance_boundaries_proven ==
             c.finite_acceptance_boundaries_proven &&
         !s.observed_outcomes_consumed && !s.achieved_coverage_proven &&
         !s.statistical_power_proven && !s.execution_authorized &&
         s.evaluation_id == c.evaluation_id && s.plan_id == c.plan_id &&
         s.floor_numerator == c.floor_numerator &&
         s.floor_denominator == c.floor_denominator &&
         s.delta_numerator == c.delta_numerator &&
         s.delta_denominator == c.delta_denominator;
}
bool valid_planning(const wm_exact_acceptance_boundary_planning_certificate &c,
                    const wm_exact_acceptance_boundary_planning_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 162 &&
         c.accepted == 1 &&
         ((c.complete && c.status == 1 && !c.abstained &&
           !c.abstention_reason) ||
          (c.abstained && c.status == 2 && !c.complete &&
           c.abstention_reason == 1)) &&
         c.evaluation_revision && c.row_count && c.row_count <= 16 &&
         c.attainable_row_count + c.unattainable_row_count == c.row_count &&
         c.exact_integer_arithmetic && c.every_row_evaluated &&
         c.every_attainable_minimality_verified &&
         !c.observed_outcomes_consumed && !c.achieved_coverage_proven &&
         !c.statistical_power_proven && !c.bernoulli_sampling_proven &&
         !c.independence_proven && !c.identically_distributed_proven &&
         !c.population_representativeness_proven && !c.future_coverage_proven &&
         !c.population_transport_proven &&
         !c.universal_causal_identification_proven &&
         !c.dynamics_model_truth_proven && !c.objective_validity_proven &&
         !c.safety_proven && !c.controller_authorized && !c.runtime_active &&
         !c.hardware_approved && !c.execution_authorized &&
         !c.policy_authorized && !c.safety_authorized && !c.reserved0 &&
         !c.reserved1 && c.evaluation_id && c.plan_identity && c.plan_id &&
         valid_planning_summary(c, s);
}
bool valid_rep_summary(
    const wm_independent_interventional_coverage_replication_audit_certificate
        &c,
    const wm_independent_interventional_coverage_replication_audit_summary &s) {
  return s.struct_size == sizeof(s) && s.abi_version == 158 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.audited == c.audited && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.batch_count == c.batch_count && s.stratum_count == c.stratum_count &&
         s.contribution_count == c.contribution_count &&
         s.every_stratum_replicated == c.every_stratum_replicated &&
         s.every_batch_meets_coverage_floor ==
             c.every_batch_meets_coverage_floor &&
         s.finite_replication_audit_proven ==
             c.finite_replication_audit_proven &&
         s.audit_id == c.audit_id &&
         s.coverage_floor_numerator == c.coverage_floor_numerator &&
         s.coverage_floor_denominator == c.coverage_floor_denominator &&
         s.canonical_batch_collection_identity ==
             c.canonical_batch_collection_identity;
}
bool valid_rep(
    const wm_independent_interventional_coverage_replication_audit_certificate
        &c,
    const wm_independent_interventional_coverage_replication_audit_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 158 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.audited + c.abstained == 1 && c.audit_revision && c.stratum_count &&
         c.stratum_count <= 16 && c.canonical_input_order &&
         c.unique_embedded_lineage_verified &&
         c.exact_checked_count_arithmetic && c.audit_id &&
         c.canonical_batch_collection_identity &&
         !c.source_independence_proven &&
         !c.population_representativeness_proven && !c.future_coverage_proven &&
         !c.guaranteed_coverage_proven && !c.population_transport_proven &&
         !c.universal_causal_identification_proven &&
         !c.dynamics_model_truth_proven && !c.objective_validity_proven &&
         !c.safety_proven && !c.controller_authorized && !c.runtime_active &&
         !c.hardware_approved && !c.execution_authorized &&
         !c.policy_authorized && !c.safety_authorized && !c.reserved0 &&
         !c.reserved1 && valid_rep_summary(c, s);
}
void fill_summary(
    const wm_presealed_acceptance_boundary_attainment_join_certificate &c,
    wm_presealed_acceptance_boundary_attainment_join_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 163;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.plan_row_index = c.plan_row_index;
  s.replication_stratum_index = c.replication_stratum_index;
  s.planned_trial_count = c.planned_trial_count;
  s.minimum_covered_count = c.minimum_covered_count;
  s.observed_trial_count = c.observed_trial_count;
  s.observed_covered_count = c.observed_covered_count;
  s.trial_count_match = c.trial_count_match;
  s.boundary_attained = c.boundary_attained;
  s.exact_test_passed = c.exact_test_passed;
  s.boundary_and_test_agree = c.boundary_and_test_agree;
  s.valid_positive_result = c.valid_positive_result;
  s.valid_negative_result = c.valid_negative_result;
  s.exact_integer_arithmetic = c.exact_integer_arithmetic;
  s.execution_authorized = c.execution_authorized;
  s.join_id = c.join_id;
  s.plan_id = c.plan_id;
  s.planning_evaluation_id = c.planning_evaluation_id;
  s.replication_id = c.replication_id;
  s.floor_numerator = c.floor_numerator;
  s.floor_denominator = c.floor_denominator;
  s.delta_numerator = c.delta_numerator;
  s.delta_denominator = c.delta_denominator;
}
} // namespace

extern "C" uint32_t wm_join_presealed_acceptance_boundary_attainment(
    const wm_presealed_acceptance_boundary_attainment_join_request *q,
    wm_presealed_acceptance_boundary_attainment_join_certificate *output,
    wm_presealed_acceptance_boundary_attainment_join_summary *summary) {
  if (!q || !output || !summary || !q->plan || !q->planning_certificate ||
      !q->planning_summary || !q->replication || !q->replication_summary)
    return INVALID;
  if (q->struct_size != sizeof(*q) || q->abi_version != 163 ||
      q->proposal_only != 1 || !q->join_revision ||
      q->arithmetic_limb_limit > MAX_LIMBS || q->reserved0 || q->reserved1 ||
      q->reserved2 || !q->join_evidence_hash || !q->join_id ||
      !q->join_provenance_hash || !q->sealing_identity ||
      !q->expected_plan_identity ||
      !q->expected_planning_certificate_identity ||
      !q->expected_planning_summary_identity ||
      !q->expected_replication_identity ||
      !q->expected_replication_summary_identity)
    return INVALID;
  const void *inputs[] = {q,
                          q->plan,
                          q->planning_certificate,
                          q->planning_summary,
                          q->replication,
                          q->replication_summary};
  const size_t sizes[] = {sizeof(*q),
                          sizeof(*q->plan),
                          sizeof(*q->planning_certificate),
                          sizeof(*q->planning_summary),
                          sizeof(*q->replication),
                          sizeof(*q->replication_summary)};
  if (overlaps(output, sizeof(*output), summary, sizeof(*summary)))
    return ALIAS;
  for (uint32_t i = 0; i < 6; ++i)
    if (overlaps(output, sizeof(*output), inputs[i], sizes[i]) ||
        overlaps(summary, sizeof(*summary), inputs[i], sizes[i]))
      return ALIAS;

  const auto &plan = *q->plan;
  const auto &planning = *q->planning_certificate;
  const auto &planning_summary = *q->planning_summary;
  const auto &rep = *q->replication;
  const auto &rep_summary = *q->replication_summary;
  if (!valid_plan(plan) || !valid_planning(planning, planning_summary) ||
      !valid_rep(rep, rep_summary) ||
      q->plan_row_index >= plan.trial_count_count ||
      q->plan_row_index >= planning.row_count ||
      q->replication_stratum_index >= rep.stratum_count)
    return INVALID;
  uint64_t plan_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&plan), sizeof(plan));
  uint64_t planning_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&planning), sizeof(planning));
  uint64_t planning_summary_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&planning_summary),
      sizeof(planning_summary));
  uint64_t rep_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&rep), sizeof(rep));
  uint64_t rep_summary_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&rep_summary),
      sizeof(rep_summary));
  if (!plan_identity || !planning_identity || !planning_summary_identity ||
      !rep_identity || !rep_summary_identity ||
      plan_identity != q->expected_plan_identity ||
      planning_identity != q->expected_planning_certificate_identity ||
      planning_summary_identity != q->expected_planning_summary_identity ||
      rep_identity != q->expected_replication_identity ||
      rep_summary_identity != q->expected_replication_summary_identity ||
      planning.plan_identity != plan_identity ||
      planning.plan_id != plan.plan_id ||
      planning.row_count != plan.trial_count_count ||
      planning.floor_numerator != plan.floor_numerator ||
      planning.floor_denominator != plan.floor_denominator ||
      planning.delta_numerator != plan.delta_numerator ||
      planning.delta_denominator != plan.delta_denominator ||
      rep.coverage_floor_numerator != plan.floor_numerator ||
      rep.coverage_floor_denominator != plan.floor_denominator)
    return INVALID;

  const auto &row = planning.rows[q->plan_row_index];
  const auto &stratum = rep.strata[q->replication_stratum_index];
  if (row.schedule_index != q->plan_row_index ||
      row.trial_count != plan.trial_counts[q->plan_row_index] ||
      stratum.pooled_covered_count > stratum.pooled_held_out_count ||
      stratum.pooled_held_out_count > 4096)
    return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 163;
  c.accepted = 1;
  c.join_revision = q->join_revision;
  c.plan_row_index = q->plan_row_index;
  c.replication_stratum_index = q->replication_stratum_index;
  c.planned_trial_count = row.trial_count;
  c.minimum_covered_count = row.minimum_covered_count;
  c.observed_trial_count = uint32_t(stratum.pooled_held_out_count);
  c.observed_covered_count = uint32_t(stratum.pooled_covered_count);
  c.join_evidence_hash = q->join_evidence_hash;
  c.join_id = q->join_id;
  c.join_provenance_hash = q->join_provenance_hash;
  c.sealing_identity = q->sealing_identity;
  c.plan_identity = plan_identity;
  c.plan_id = plan.plan_id;
  c.planning_certificate_identity = planning_identity;
  c.planning_evaluation_id = planning.evaluation_id;
  c.planning_summary_identity = planning_summary_identity;
  c.replication_identity = rep_identity;
  c.replication_id = rep.audit_id;
  c.replication_summary_identity = rep_summary_identity;
  c.floor_numerator = plan.floor_numerator;
  c.floor_denominator = plan.floor_denominator;
  c.delta_numerator = plan.delta_numerator;
  c.delta_denominator = plan.delta_denominator;
  if (!row.attainable)
    c.abstention_reason = 1;
  else if (!row.minimality_verified || !row.passing_tail_computed ||
           !row.predecessor_defined || !row.predecessor_tail_computed)
    return INVALID;
  else if (!rep.audited || !rep.finite_replication_audit_proven)
    c.abstention_reason = 2;
  else if (c.observed_trial_count != c.planned_trial_count)
    return INVALID;
  else {
    c.trial_count_match = 1;
    c.boundary_attained = c.observed_covered_count >= c.minimum_covered_count;
    Big numerator, denominator;
    bool passes = false;
    uint32_t cap =
        q->arithmetic_limb_limit ? q->arithmetic_limb_limit : MAX_LIMBS;
    if (!tail(c.observed_covered_count, c.observed_trial_count,
              uint32_t(c.floor_numerator), uint32_t(c.floor_denominator),
              uint32_t(c.delta_numerator), uint32_t(c.delta_denominator), cap,
              numerator, denominator, passes))
      c.abstention_reason = 3;
    else {
      c.exact_tail_computed = 1;
      c.exact_test_passed = passes;
      store(numerator, c.observed_tail_numerator);
      store(denominator, c.observed_tail_denominator);
      if (c.boundary_attained != c.exact_test_passed)
        return INVALID;
      c.boundary_and_test_agree = 1;
      c.exact_integer_arithmetic = 1;
      c.valid_positive_result = c.boundary_attained;
      c.valid_negative_result = !c.boundary_attained;
    }
  }
  if (c.abstention_reason) {
    c.status = 2;
    c.abstained = 1;
  } else {
    c.status = 1;
    c.complete = 1;
  }
  wm_presealed_acceptance_boundary_attainment_join_summary local{};
  fill_summary(c, local);
  *output = c;
  *summary = local;
  return 0;
}
