#include "worldmodel_exact_binomial_replication_coverage_test.h"
#include <algorithm>
#include <cstring>
#include <limits>
#include <numeric>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7, MAXL = WM_EXACT_BINOMIAL_MAX_LIMBS;
thread_local wm_exact_binomial_replication_coverage_test_certificate scratch;
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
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
struct Big {
  uint32_t n = 1, v[MAXL]{};
};
void norm(Big &a) {
  while (a.n > 1 && !a.v[a.n - 1])
    --a.n;
}
Big one() {
  Big a;
  a.v[0] = 1;
  return a;
}
bool muls(Big &a, uint32_t b, uint32_t cap) {
  uint64_t carry = 0;
  for (uint32_t i = 0; i < a.n; ++i) {
    uint64_t z = uint64_t(a.v[i]) * b + carry;
    a.v[i] = uint32_t(z);
    carry = z >> 32;
  }
  if (carry) {
    if (a.n >= cap)
      return false;
    a.v[a.n++] = uint32_t(carry);
  }
  return true;
}
bool divs(Big &a, uint32_t b) {
  uint64_t rem = 0;
  for (uint32_t i = a.n; i-- > 0;) {
    uint64_t z = (rem << 32) | a.v[i];
    a.v[i] = uint32_t(z / b);
    rem = z % b;
  }
  norm(a);
  return rem == 0;
}
bool add(Big &a, const Big &b, uint32_t cap) {
  uint64_t carry = 0;
  uint32_t n = std::max(a.n, b.n);
  if (n > cap)
    return false;
  for (uint32_t i = 0; i < n; ++i) {
    uint64_t z = carry + (i < a.n ? a.v[i] : 0) + (i < b.n ? b.v[i] : 0);
    a.v[i] = uint32_t(z);
    carry = z >> 32;
  }
  a.n = n;
  if (carry) {
    if (a.n >= cap)
      return false;
    a.v[a.n++] = uint32_t(carry);
  }
  return true;
}
bool mul(const Big &a, const Big &b, Big &z, uint32_t cap) {
  z = Big{};
  std::memset(z.v, 0, sizeof(z.v));
  z.n = 1;
  if (a.n + b.n > cap + 1)
    return false;
  for (uint32_t i = 0; i < a.n; ++i) {
    uint64_t carry = 0;
    for (uint32_t j = 0; j < b.n; ++j) {
      uint32_t k = i + j;
      if (k >= cap)
        return false;
      uint64_t t = uint64_t(a.v[i]) * b.v[j] + z.v[k] + carry;
      z.v[k] = uint32_t(t);
      carry = t >> 32;
    }
    uint32_t k = i + b.n;
    while (carry) {
      if (k >= cap)
        return false;
      uint64_t t = uint64_t(z.v[k]) + carry;
      z.v[k] = uint32_t(t);
      carry = t >> 32;
      ++k;
    }
  }
  z.n = std::min(cap, a.n + b.n);
  norm(z);
  return true;
}
bool powu(uint32_t b, uint32_t e, Big &z, uint32_t cap) {
  z = one();
  for (uint32_t i = 0; i < e; ++i)
    if (!muls(z, b, cap))
      return false;
  return true;
}
bool choose(uint32_t n, uint32_t k, Big &z, uint32_t cap) {
  k = std::min(k, n - k);
  z = one();
  for (uint32_t i = 1; i <= k; ++i)
    if (!muls(z, n - k + i, cap) || !divs(z, i))
      return false;
  return true;
}
int cmp(const Big &a, const Big &b) {
  if (a.n != b.n)
    return a.n < b.n ? -1 : 1;
  for (uint32_t i = a.n; i-- > 0;)
    if (a.v[i] != b.v[i])
      return a.v[i] < b.v[i] ? -1 : 1;
  return 0;
}
void put(const Big &a, wm_exact_binomial_big_uint &z) {
  z.limb_count = a.n;
  for (uint32_t i = 0; i < a.n; ++i)
    z.limbs[i] = a.v[i];
}
bool valid_summary(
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
             c.canonical_batch_collection_identity &&
         !s.source_independence_proven &&
         !s.population_representativeness_proven && !s.future_coverage_proven &&
         !s.guaranteed_coverage_proven && !s.population_transport_proven &&
         !s.universal_causal_identification_proven &&
         !s.dynamics_model_truth_proven && !s.objective_validity_proven &&
         !s.safety_proven && !s.controller_authorized && !s.runtime_active &&
         !s.hardware_approved && !s.execution_authorized &&
         !s.policy_authorized && !s.safety_authorized;
}
bool valid_rep(
    const wm_independent_interventional_coverage_replication_audit_certificate
        &c,
    const wm_independent_interventional_coverage_replication_audit_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 158 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.audited + c.abstained == 1 && c.audit_revision && c.batch_count &&
         c.batch_count <= 16 && c.stratum_count && c.stratum_count <= 16 &&
         c.contribution_count && c.canonical_input_order &&
         c.unique_embedded_lineage_verified &&
         c.exact_checked_count_arithmetic && c.audit_evidence_hash &&
         c.audit_id && c.audit_provenance_hash &&
         c.coverage_floor_denominator &&
         c.coverage_floor_numerator <= c.coverage_floor_denominator &&
         std::gcd(c.coverage_floor_numerator, c.coverage_floor_denominator) ==
             1 &&
         c.canonical_batch_collection_identity &&
         !c.source_independence_proven &&
         !c.population_representativeness_proven && !c.future_coverage_proven &&
         !c.guaranteed_coverage_proven && !c.population_transport_proven &&
         !c.universal_causal_identification_proven &&
         !c.dynamics_model_truth_proven && !c.objective_validity_proven &&
         !c.safety_proven && !c.controller_authorized && !c.runtime_active &&
         !c.hardware_approved && !c.execution_authorized &&
         !c.policy_authorized && !c.safety_authorized && !c.reserved0 &&
         !c.reserved1 && valid_summary(c, s);
}
} // namespace
extern "C" uint32_t wm_test_exact_binomial_replication_coverage(
    const wm_exact_binomial_replication_coverage_test_request *q,
    wm_exact_binomial_replication_coverage_test_certificate *out,
    wm_exact_binomial_replication_coverage_test_summary *summary) {
  if (!q || !out || !summary || !q->replication || !q->replication_summary)
    return INVALID;
  if (q->struct_size != sizeof(*q) || q->abi_version != 159 ||
      q->proposal_only != 1 || !q->test_revision || !q->minimum_trial_count ||
      q->test_direction != 1 || q->equality_policy != 1 ||
      q->arithmetic_limb_limit > MAXL || q->reserved0 || q->reserved1 ||
      q->reserved2 || !q->test_evidence_hash || !q->test_id ||
      !q->test_provenance_hash || !q->null_floor_numerator ||
      !q->null_floor_denominator ||
      q->null_floor_numerator >= q->null_floor_denominator ||
      std::gcd(q->null_floor_numerator, q->null_floor_denominator) != 1 ||
      !q->delta_numerator || !q->delta_denominator ||
      q->delta_numerator >= q->delta_denominator ||
      std::gcd(q->delta_numerator, q->delta_denominator) != 1 ||
      q->null_floor_numerator > UINT32_MAX ||
      q->null_floor_denominator > UINT32_MAX ||
      q->delta_numerator > UINT32_MAX || q->delta_denominator > UINT32_MAX ||
      !q->sealed_analysis_identity || !q->expected_replication_identity)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->replication, sizeof(*q->replication)) ||
      overlaps(summary, sizeof(*summary), q->replication,
               sizeof(*q->replication)) ||
      overlaps(out, sizeof(*out), q->replication_summary,
               sizeof(*q->replication_summary)) ||
      overlaps(summary, sizeof(*summary), q->replication_summary,
               sizeof(*q->replication_summary)))
    return ALIAS;
  const auto &r = *q->replication;
  if (!valid_rep(r, *q->replication_summary) ||
      q->stratum_index >= r.stratum_count ||
      q->null_floor_numerator != r.coverage_floor_numerator ||
      q->null_floor_denominator != r.coverage_floor_denominator)
    return INVALID;
  uint64_t ri = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&r), sizeof(r));
  if (!ri || ri != q->expected_replication_identity)
    return INVALID;
  const auto &z = r.strata[q->stratum_index];
  if (z.pooled_covered_count > z.pooled_held_out_count ||
      z.pooled_held_out_count > UINT32_MAX)
    return INVALID;
  auto &o = scratch;
  std::memset(&o, 0, sizeof(o));
  o.struct_size = sizeof(o);
  o.abi_version = 159;
  o.accepted = 1;
  o.test_revision = q->test_revision;
  o.stratum_index = q->stratum_index;
  o.test_direction = 1;
  o.equality_policy = 1;
  o.covered_count = uint32_t(z.pooled_covered_count);
  o.trial_count = uint32_t(z.pooled_held_out_count);
  o.minimum_trial_count = q->minimum_trial_count;
  o.arithmetic_limb_limit =
      q->arithmetic_limb_limit ? q->arithmetic_limb_limit : MAXL;
  o.test_evidence_hash = q->test_evidence_hash;
  o.test_id = q->test_id;
  o.test_provenance_hash = q->test_provenance_hash;
  o.sealed_analysis_identity = q->sealed_analysis_identity;
  o.replication_identity = ri;
  o.replication_id = r.audit_id;
  o.null_floor_numerator = q->null_floor_numerator;
  o.null_floor_denominator = q->null_floor_denominator;
  o.delta_numerator = q->delta_numerator;
  o.delta_denominator = q->delta_denominator;
  o.empirical_at_or_above_floor =
      cmpu(z.pooled_covered_count, z.pooled_held_out_count,
           q->null_floor_numerator, q->null_floor_denominator) >= 0;
  if (!r.audited || !r.finite_replication_audit_proven)
    o.abstention_reason = 1;
  else if (o.trial_count < o.minimum_trial_count)
    o.abstention_reason = 2;
  else if (!o.empirical_at_or_above_floor)
    o.abstention_reason = 3;
  else {
    uint32_t cap = o.arithmetic_limb_limit;
    Big sum{};
    std::memset(sum.v, 0, sizeof(sum.v));
    sum.n = 1;
    bool ok = true;
    for (uint32_t j = o.covered_count; j <= o.trial_count && ok; ++j) {
      Big ch, pa, pb, t, u;
      ok = choose(o.trial_count, j, ch, cap) &&
           powu(uint32_t(q->null_floor_numerator), j, pa, cap) &&
           powu(uint32_t(q->null_floor_denominator - q->null_floor_numerator),
                o.trial_count - j, pb, cap) &&
           mul(ch, pa, t, cap) && mul(t, pb, u, cap) && add(sum, u, cap);
    }
    Big den, left, right;
    if (ok)
      ok = powu(uint32_t(q->null_floor_denominator), o.trial_count, den, cap);
    left = sum;
    right = den;
    if (ok)
      ok = muls(left, uint32_t(q->delta_denominator), cap) &&
           muls(right, uint32_t(q->delta_numerator), cap);
    if (!ok)
      o.abstention_reason = 4;
    else {
      o.exact_integer_arithmetic = 1;
      o.tail_computed = 1;
      o.significant_against_floor = cmp(left, right) <= 0;
      o.valid_negative_result = !o.significant_against_floor;
      put(sum, o.tail_numerator);
      put(den, o.tail_denominator);
      put(left, o.comparison_left);
      put(right, o.comparison_right);
    }
  }
  if (o.abstention_reason) {
    o.status = 2;
    o.abstained = 1;
  } else {
    o.status = 1;
    o.complete = 1;
  }
  wm_exact_binomial_replication_coverage_test_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 159;
  s.status = o.status;
  s.accepted = 1;
  s.complete = o.complete;
  s.abstained = o.abstained;
  s.proposal_only = 1;
  s.abstention_reason = o.abstention_reason;
  s.stratum_index = o.stratum_index;
  s.covered_count = o.covered_count;
  s.trial_count = o.trial_count;
  s.significant_against_floor = o.significant_against_floor;
  s.valid_negative_result = o.valid_negative_result;
  s.exact_integer_arithmetic = o.exact_integer_arithmetic;
  s.test_id = o.test_id;
  s.replication_id = o.replication_id;
  s.null_floor_numerator = o.null_floor_numerator;
  s.null_floor_denominator = o.null_floor_denominator;
  s.delta_numerator = o.delta_numerator;
  s.delta_denominator = o.delta_denominator;
  *out = o;
  *summary = s;
  return 0;
}
