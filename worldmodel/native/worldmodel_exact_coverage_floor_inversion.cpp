#include "worldmodel_exact_coverage_floor_inversion.h"
#include <algorithm>
#include <cstring>
#include <numeric>
#define __int64 uint64_t
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7, MAXL = WM_EXACT_BINOMIAL_MAX_LIMBS;
thread_local wm_exact_coverage_floor_inversion_certificate scratch;
bool zero(const void *p, size_t n) {
  auto *b = static_cast<const unsigned char *>(p);
  for (size_t i = 0; i < n; ++i)
    if (b[i])
      return false;
  return true;
}
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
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
  uint64_t c = 0;
  for (uint32_t i = 0; i < a.n; ++i) {
    uint64_t z = uint64_t(a.v[i]) * b + c;
    a.v[i] = uint32_t(z);
    c = z >> 32;
  }
  if (c) {
    if (a.n >= cap)
      return false;
    a.v[a.n++] = uint32_t(c);
  }
  return true;
}
bool divs(Big &a, uint32_t b) {
  uint64_t r = 0;
  for (uint32_t i = a.n; i-- > 0;) {
    uint64_t z = (r << 32) | a.v[i];
    a.v[i] = uint32_t(z / b);
    r = z % b;
  }
  norm(a);
  return r == 0;
}
bool add(Big &a, const Big &b, uint32_t cap) {
  uint64_t c = 0;
  uint32_t n = std::max(a.n, b.n);
  if (n > cap)
    return false;
  for (uint32_t i = 0; i < n; ++i) {
    uint64_t z = c + (i < a.n ? a.v[i] : 0) + (i < b.n ? b.v[i] : 0);
    a.v[i] = uint32_t(z);
    c = z >> 32;
  }
  a.n = n;
  if (c) {
    if (a.n >= cap)
      return false;
    a.v[a.n++] = uint32_t(c);
  }
  return true;
}
bool mul(const Big &a, const Big &b, Big &z, uint32_t cap) {
  z = Big{};
  std::memset(z.v, 0, sizeof(z.v));
  for (uint32_t i = 0; i < a.n; ++i) {
    uint64_t c = 0;
    for (uint32_t j = 0; j < b.n; ++j) {
      uint32_t k = i + j;
      if (k >= cap)
        return false;
      uint64_t t = uint64_t(a.v[i]) * b.v[j] + z.v[k] + c;
      z.v[k] = uint32_t(t);
      c = t >> 32;
    }
    uint32_t k = i + b.n;
    while (c) {
      if (k >= cap)
        return false;
      uint64_t t = uint64_t(z.v[k]) + c;
      z.v[k] = uint32_t(t);
      c = t >> 32;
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
bool tail(uint32_t c, uint32_t n, uint32_t a, uint32_t b, uint32_t dn,
          uint32_t dd, uint32_t cap, Big &sum, Big &den, bool &pass) {
  sum = Big{};
  std::memset(sum.v, 0, sizeof(sum.v));
  for (uint32_t j = c; j <= n; ++j) {
    Big ch, pa, pb, t, u;
    if (!choose(n, j, ch, cap) || !powu(a, j, pa, cap) ||
        !powu(b - a, n - j, pb, cap) || !mul(ch, pa, t, cap) ||
        !mul(t, pb, u, cap) || !add(sum, u, cap))
      return false;
  }
  if (!powu(b, n, den, cap))
    return false;
  Big l = sum, r = den;
  if (!muls(l, dd, cap) || !muls(r, dn, cap))
    return false;
  pass = cmp(l, r) <= 0;
  return true;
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
         !c.reserved1 && valid_summary(c, s);
}
} // namespace
extern "C" uint32_t wm_invert_exact_coverage_floor(
    const wm_exact_coverage_floor_inversion_request *q,
    wm_exact_coverage_floor_inversion_certificate *out,
    wm_exact_coverage_floor_inversion_summary *summary) {
  if (!q || !out || !summary || !q->replication || !q->replication_summary ||
      !q->grid)
    return INVALID;
  if (q->struct_size != sizeof(*q) || q->abi_version != 160 ||
      q->proposal_only != 1 || !q->inversion_revision ||
      !q->minimum_trial_count || q->test_direction != 1 ||
      q->equality_policy != 1 || q->arithmetic_limb_limit > MAXL ||
      q->reserved0 || q->reserved1 || q->reserved2 ||
      !q->inversion_evidence_hash || !q->inversion_id ||
      !q->inversion_provenance_hash || !q->delta_numerator ||
      !q->delta_denominator || q->delta_numerator >= q->delta_denominator ||
      std::gcd(q->delta_numerator, q->delta_denominator) != 1 ||
      q->delta_numerator > UINT32_MAX || q->delta_denominator > UINT32_MAX ||
      !q->expected_replication_identity || !q->expected_grid_identity)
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
               sizeof(*q->replication_summary)) ||
      overlaps(out, sizeof(*out), q->grid, sizeof(*q->grid)) ||
      overlaps(summary, sizeof(*summary), q->grid, sizeof(*q->grid)))
    return ALIAS;
  const auto &r = *q->replication;
  const auto &g = *q->grid;
  if (!valid_rep(r, *q->replication_summary) ||
      q->stratum_index >= r.stratum_count || g.struct_size != sizeof(g) ||
      g.abi_version != 160 || g.proposal_only != 1 || !g.grid_revision ||
      g.role != 1 || !g.point_count || g.point_count > 16 || g.reserved0 ||
      g.reserved1 || !g.grid_evidence_hash || !g.grid_id ||
      !g.grid_provenance_hash || !g.sealing_identity)
    return INVALID;
  for (uint32_t i = 0; i < 16; ++i)
    if (i < g.point_count) {
      auto p = g.points[i];
      if (!p.numerator || !p.denominator || p.numerator >= p.denominator ||
          p.numerator > UINT32_MAX || p.denominator > UINT32_MAX ||
          std::gcd(p.numerator, p.denominator) != 1 ||
          (i && (__int64(p.numerator) * g.points[i - 1].denominator <=
                 __int64(g.points[i - 1].numerator) * p.denominator)))
        return INVALID;
    } else if (!zero(&g.points[i], sizeof(g.points[i])))
      return INVALID;
  uint64_t ri = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&r), sizeof(r)),
           gi = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&g), sizeof(g));
  if (!ri || !gi || ri != q->expected_replication_identity ||
      gi != q->expected_grid_identity)
    return INVALID;
  const auto &z = r.strata[q->stratum_index];
  if (z.pooled_covered_count > z.pooled_held_out_count ||
      z.pooled_held_out_count > 4096)
    return INVALID;
  auto &o = scratch;
  std::memset(&o, 0, sizeof(o));
  o.struct_size = sizeof(o);
  o.abi_version = 160;
  o.accepted = 1;
  o.inversion_revision = q->inversion_revision;
  o.stratum_index = q->stratum_index;
  o.point_count = g.point_count;
  o.selected_point_index = UINT32_MAX;
  o.covered_count = uint32_t(z.pooled_covered_count);
  o.trial_count = uint32_t(z.pooled_held_out_count);
  o.minimum_trial_count = q->minimum_trial_count;
  o.arithmetic_limb_limit =
      q->arithmetic_limb_limit ? q->arithmetic_limb_limit : MAXL;
  o.inversion_evidence_hash = q->inversion_evidence_hash;
  o.inversion_id = q->inversion_id;
  o.inversion_provenance_hash = q->inversion_provenance_hash;
  o.replication_identity = ri;
  o.replication_id = r.audit_id;
  o.grid_identity = gi;
  o.grid_id = g.grid_id;
  o.sealing_identity = g.sealing_identity;
  o.delta_numerator = q->delta_numerator;
  o.delta_denominator = q->delta_denominator;
  if (!r.audited || !r.finite_replication_audit_proven)
    o.abstention_reason = 1;
  else if (o.trial_count < o.minimum_trial_count)
    o.abstention_reason = 2;
  else {
    bool failed = false, seen_failure = false;
    for (uint32_t i = 0; i < g.point_count; ++i) {
      Big tn, td;
      bool pass = false;
      auto &p = o.results[i];
      p.point_index = i;
      p.floor_numerator = g.points[i].numerator;
      p.floor_denominator = g.points[i].denominator;
      if (!tail(o.covered_count, o.trial_count, uint32_t(p.floor_numerator),
                uint32_t(p.floor_denominator), uint32_t(q->delta_numerator),
                uint32_t(q->delta_denominator), o.arithmetic_limb_limit, tn, td,
                pass)) {
        failed = true;
        break;
      }
      p.tail_computed = 1;
      p.passes = pass;
      put(tn, p.tail_numerator);
      put(td, p.tail_denominator);
      if (pass) {
        if (seen_failure)
          return INVALID;
        ++o.passing_point_count;
        o.selected_point_index = i;
        o.selected_floor_numerator = p.floor_numerator;
        o.selected_floor_denominator = p.floor_denominator;
      } else
        seen_failure = true;
    }
    if (failed)
      o.abstention_reason = 4;
    else {
      o.every_point_evaluated = 1;
      o.monotone_decisions = 1;
      o.exact_integer_arithmetic = 1;
      if (!o.passing_point_count)
        o.abstention_reason = 3;
      else
        o.finite_grid_floor_proven = 1;
    }
  }
  if (o.abstention_reason) {
    o.status = 2;
    o.abstained = 1;
  } else {
    o.status = 1;
    o.complete = 1;
  }
  wm_exact_coverage_floor_inversion_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 160;
  s.status = o.status;
  s.accepted = 1;
  s.complete = o.complete;
  s.abstained = o.abstained;
  s.proposal_only = 1;
  s.abstention_reason = o.abstention_reason;
  s.stratum_index = o.stratum_index;
  s.point_count = o.point_count;
  s.passing_point_count = o.passing_point_count;
  s.selected_point_index = o.selected_point_index;
  s.exact_integer_arithmetic = o.exact_integer_arithmetic;
  s.every_point_evaluated = o.every_point_evaluated;
  s.monotone_decisions = o.monotone_decisions;
  s.finite_grid_floor_proven = o.finite_grid_floor_proven;
  s.inversion_id = o.inversion_id;
  s.replication_id = o.replication_id;
  s.grid_id = o.grid_id;
  s.delta_numerator = o.delta_numerator;
  s.delta_denominator = o.delta_denominator;
  s.selected_floor_numerator = o.selected_floor_numerator;
  s.selected_floor_denominator = o.selected_floor_denominator;
  *out = o;
  *summary = s;
  return 0;
}
