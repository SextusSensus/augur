#include "worldmodel_independent_interventional_coverage_replication_audit.h"
#include <algorithm>
#include <cstring>
#include <limits>
#include <numeric>
#include <tuple>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_independent_interventional_coverage_replication_audit_certificate
    scratch;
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
bool valid_summary(
    const wm_held_out_interventional_residual_coverage_audit_certificate &c,
    const wm_held_out_interventional_residual_coverage_audit_summary &s) {
  return s.struct_size == sizeof(s) && s.abi_version == 157 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.audited == c.audited && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.sample_count == c.sample_count &&
         s.stratum_count == c.stratum_count &&
         s.every_stratum_complete == c.every_stratum_complete &&
         s.finite_held_out_coverage_audited ==
             c.finite_held_out_coverage_audited &&
         s.audit_id == c.audit_id && s.alpha_numerator == c.alpha_numerator &&
         s.alpha_denominator == c.alpha_denominator &&
         s.canonical_sample_collection_identity ==
             c.canonical_sample_collection_identity &&
         !s.exchangeability_proven && !s.guaranteed_conformal_coverage_proven &&
         !s.future_calibration_proven && !s.population_transport_proven &&
         !s.universal_causal_identification_proven &&
         !s.dynamics_model_truth_proven && !s.objective_validity_proven &&
         !s.safety_proven && !s.controller_authorized && !s.runtime_active &&
         !s.hardware_approved && !s.execution_authorized &&
         !s.policy_authorized && !s.safety_authorized;
}
bool valid_coverage(
    const wm_held_out_interventional_residual_coverage_audit_certificate &c,
    const wm_held_out_interventional_residual_coverage_audit_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 157 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.audited + c.abstained != 1 ||
      !c.audit_revision || !c.sample_count ||
      c.sample_count > WM_MAX_INTERVENTIONAL_COVERAGE_SAMPLES ||
      !c.stratum_count ||
      c.stratum_count > WM_MAX_INTERVENTIONAL_COVERAGE_STRATA ||
      !c.minimum_calibration_count || !c.minimum_held_out_count ||
      !c.canonical_input_order || !c.unique_lineage_verified ||
      !c.exact_checked_rational_arithmetic || !c.audit_evidence_hash ||
      !c.audit_id || !c.audit_provenance_hash || !c.alpha_numerator ||
      !c.alpha_denominator || c.alpha_numerator >= c.alpha_denominator ||
      std::gcd(c.alpha_numerator, c.alpha_denominator) != 1 ||
      !c.canonical_sample_collection_identity || c.exchangeability_proven ||
      c.iid_sampling_proven || c.guaranteed_conformal_coverage_proven ||
      c.future_calibration_proven || c.population_transport_proven ||
      c.universal_causal_identification_proven ||
      c.dynamics_model_truth_proven || c.objective_validity_proven ||
      c.safety_proven || c.controller_authorized || c.runtime_active ||
      c.hardware_approved || c.execution_authorized || c.policy_authorized ||
      c.safety_authorized || c.reserved0 || c.reserved1 || !valid_summary(c, s))
    return false;
  if (c.audited &&
      (!c.partition_isolation_verified || !c.every_stratum_complete ||
       !c.finite_held_out_coverage_audited))
    return false;
  for (uint32_t i = 0; i < WM_MAX_INTERVENTIONAL_COVERAGE_SAMPLES; ++i)
    if (i < c.sample_count) {
      const auto &x = c.samples[i];
      if (x.canonical_index != i || x.input_index || x.role < 1 || x.role > 2 ||
          !x.episode_id || !x.intervention_source_id || !x.observation_id ||
          !x.state_identity || !x.calibration_identity ||
          !x.intervention_audit_identity || !x.action_transition_identity ||
          !x.reference_transition_identity || !x.residual_denominator ||
          !x.absolute_residual_denominator ||
          std::gcd(x.absolute_residual_numerator,
                   x.absolute_residual_denominator) != 1)
        return false;
    } else if (!zero(&c.samples[i], sizeof(c.samples[i])))
      return false;
  for (uint32_t i = 0; i < WM_MAX_INTERVENTIONAL_COVERAGE_STRATA; ++i)
    if (i < c.stratum_count) {
      const auto &z = c.strata[i];
      if (z.evidence_domain < 1 || z.evidence_domain > 3 ||
          z.assignment_mechanism < 1 || z.assignment_mechanism > 3 ||
          !z.entity_kind || !z.quantity_kind || !z.unit ||
          !z.calibration_count || !z.held_out_count || !z.dynamics_model_id ||
          !z.regime_key_identity || !z.embodiment_id || !z.action_space_id ||
          !z.horizon_numerator || !z.horizon_denominator ||
          std::gcd(z.horizon_numerator, z.horizon_denominator) != 1 ||
          !z.entity_id || !z.bound_denominator ||
          z.covered_count > z.held_out_count || !z.coverage_denominator ||
          std::gcd(z.coverage_numerator, z.coverage_denominator) != 1 ||
          z.coverage_numerator * z.held_out_count !=
              z.covered_count * z.coverage_denominator ||
          !z.complete || z.reserved0)
        return false;
    } else if (!zero(&c.strata[i], sizeof(c.strata[i])))
      return false;
  return true;
}
struct Key {
  uint32_t domain, assignment, kind, quantity, component, unit;
  uint64_t model, regime, embodiment, space, hn, hd, entity;
};
bool less_key(const Key &a, const Key &b) {
  return std::tie(a.domain, a.assignment, a.kind, a.quantity, a.component,
                  a.unit, a.model, a.regime, a.embodiment, a.space, a.hn, a.hd,
                  a.entity) < std::tie(b.domain, b.assignment, b.kind,
                                       b.quantity, b.component, b.unit, b.model,
                                       b.regime, b.embodiment, b.space, b.hn,
                                       b.hd, b.entity);
}
bool equal_key(const Key &a, const Key &b) {
  return !less_key(a, b) && !less_key(b, a);
}
struct Item {
  Key key;
  uint64_t batch, source, audit, boundn, boundd, covered, total, covn, covd;
};
bool less_item(const Item &a, const Item &b) {
  if (less_key(a.key, b.key))
    return true;
  if (less_key(b.key, a.key))
    return false;
  return a.batch < b.batch;
}
} // namespace

extern "C" uint32_t wm_audit_independent_interventional_coverage_replication(
    const wm_independent_interventional_coverage_replication_audit_request *q,
    wm_independent_interventional_coverage_replication_audit_certificate *out,
    wm_independent_interventional_coverage_replication_audit_summary *summary) {
  if (!q || !out || !summary || !q->batches)
    return INVALID;
  if (q->struct_size != sizeof(*q) || q->abi_version != 158 ||
      q->proposal_only != 1 || !q->audit_revision || !q->batch_count ||
      q->batch_count > WM_MAX_INTERVENTIONAL_REPLICATION_BATCHES ||
      q->minimum_batch_count < 2 ||
      q->minimum_batch_count > WM_MAX_INTERVENTIONAL_REPLICATION_BATCHES ||
      !q->minimum_source_family_count ||
      q->minimum_source_family_count >
          WM_MAX_INTERVENTIONAL_REPLICATION_BATCHES ||
      q->reserved0 || !q->audit_evidence_hash || !q->audit_id ||
      !q->audit_provenance_hash || !q->coverage_floor_denominator ||
      q->coverage_floor_numerator > q->coverage_floor_denominator ||
      std::gcd(q->coverage_floor_numerator, q->coverage_floor_denominator) != 1)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->batches,
               q->batch_count * sizeof(*q->batches)) ||
      overlaps(summary, sizeof(*summary), q->batches,
               q->batch_count * sizeof(*q->batches)))
    return ALIAS;
  Item items[WM_MAX_INTERVENTIONAL_REPLICATION_CONTRIBUTIONS]{};
  uint32_t ni = 0;
  bool unavailable = false, contaminated = false;
  uint64_t alpha_n = 0, alpha_d = 0;
  for (uint32_t b = 0; b < q->batch_count; ++b) {
    const auto &x = q->batches[b];
    if (!x.batch_revision || x.reserved0 || x.reserved1 || x.reserved2 ||
        !x.batch_id || !x.site_id || !x.acquisition_session_id ||
        !x.source_family_id || !x.time_block_id || !x.sealing_identity ||
        !x.acquisition_partition_id || !x.fitting_partition_id ||
        !x.calibration_partition_id || !x.held_out_partition_id ||
        x.fitting_partition_id == x.calibration_partition_id ||
        x.fitting_partition_id == x.held_out_partition_id ||
        x.calibration_partition_id == x.held_out_partition_id ||
        !x.expected_coverage_audit_identity || !x.coverage_audit ||
        !x.coverage_summary)
      return INVALID;
    if (overlaps(out, sizeof(*out), x.coverage_audit,
                 sizeof(*x.coverage_audit)) ||
        overlaps(summary, sizeof(*summary), x.coverage_audit,
                 sizeof(*x.coverage_audit)) ||
        overlaps(out, sizeof(*out), x.coverage_summary,
                 sizeof(*x.coverage_summary)) ||
        overlaps(summary, sizeof(*summary), x.coverage_summary,
                 sizeof(*x.coverage_summary)))
      return ALIAS;
    const auto &c = *x.coverage_audit;
    if (!valid_coverage(c, *x.coverage_summary))
      return INVALID;
    uint64_t ci = wm_certificate_content_id(
        reinterpret_cast<const unsigned char *>(&c), sizeof(c));
    if (!ci || ci != x.expected_coverage_audit_identity)
      return INVALID;
    if (!b) {
      alpha_n = c.alpha_numerator;
      alpha_d = c.alpha_denominator;
    } else if (c.alpha_numerator != alpha_n || c.alpha_denominator != alpha_d)
      return INVALID;
    unavailable |= !c.audited || !c.finite_held_out_coverage_audited;
    for (uint32_t j = 0; j < b; ++j) {
      const auto &y = q->batches[j];
      if (x.batch_id == y.batch_id || ci == y.expected_coverage_audit_identity)
        return INVALID;
      if (x.acquisition_session_id == y.acquisition_session_id ||
          x.time_block_id == y.time_block_id ||
          x.sealing_identity == y.sealing_identity ||
          x.acquisition_partition_id == y.acquisition_partition_id ||
          x.fitting_partition_id == y.fitting_partition_id ||
          x.fitting_partition_id == y.calibration_partition_id ||
          x.fitting_partition_id == y.held_out_partition_id ||
          x.calibration_partition_id == y.fitting_partition_id ||
          x.calibration_partition_id == y.calibration_partition_id ||
          x.calibration_partition_id == y.held_out_partition_id ||
          x.held_out_partition_id == y.fitting_partition_id ||
          x.held_out_partition_id == y.calibration_partition_id ||
          x.held_out_partition_id == y.held_out_partition_id)
        contaminated = true;
      const auto &d = *y.coverage_audit;
      for (uint32_t u = 0; u < c.sample_count; ++u)
        for (uint32_t v = 0; v < d.sample_count; ++v) {
          const auto &a = c.samples[u];
          const auto &e = d.samples[v];
          if (a.episode_id == e.episode_id ||
              a.intervention_source_id == e.intervention_source_id ||
              a.observation_id == e.observation_id ||
              a.state_identity == e.state_identity ||
              a.calibration_identity == e.calibration_identity ||
              a.intervention_audit_identity == e.intervention_audit_identity ||
              a.action_transition_identity == e.action_transition_identity ||
              a.reference_transition_identity ==
                  e.reference_transition_identity)
            return INVALID;
        }
    }
    for (uint32_t s = 0; s < c.stratum_count; ++s) {
      if (ni >= WM_MAX_INTERVENTIONAL_REPLICATION_CONTRIBUTIONS)
        return INVALID;
      const auto &z = c.strata[s];
      items[ni++] = {{z.evidence_domain, z.assignment_mechanism, z.entity_kind,
                      z.quantity_kind, z.component_index, z.unit,
                      z.dynamics_model_id, z.regime_key_identity,
                      z.embodiment_id, z.action_space_id, z.horizon_numerator,
                      z.horizon_denominator, z.entity_id},
                     x.batch_id,
                     x.source_family_id,
                     ci,
                     z.bound_numerator,
                     z.bound_denominator,
                     z.covered_count,
                     z.held_out_count,
                     z.coverage_numerator,
                     z.coverage_denominator};
    }
  }
  std::sort(items, items + ni, less_item);
  auto &o = scratch;
  std::memset(&o, 0, sizeof(o));
  o.struct_size = sizeof(o);
  o.abi_version = 158;
  o.accepted = 1;
  o.audit_revision = q->audit_revision;
  o.batch_count = q->batch_count;
  o.contribution_count = ni;
  o.minimum_batch_count = q->minimum_batch_count;
  o.minimum_source_family_count = q->minimum_source_family_count;
  o.canonical_input_order = 1;
  o.unique_embedded_lineage_verified = 1;
  o.declared_batch_lineage_disjoint = !contaminated;
  o.exact_checked_count_arithmetic = 1;
  o.audit_evidence_hash = q->audit_evidence_hash;
  o.audit_id = q->audit_id;
  o.audit_provenance_hash = q->audit_provenance_hash;
  o.coverage_floor_numerator = q->coverage_floor_numerator;
  o.coverage_floor_denominator = q->coverage_floor_denominator;
  uint64_t collection = UINT64_C(1469598103934665603);
  for (uint32_t i = 0; i < ni; ++i) {
    const auto &x = items[i];
    auto &z = o.contributions[i];
    z.canonical_index = i;
    z.batch_id = x.batch;
    z.source_family_id = x.source;
    z.coverage_audit_identity = x.audit;
    z.bound_numerator = x.boundn;
    z.bound_denominator = x.boundd;
    z.covered_count = x.covered;
    z.held_out_count = x.total;
    z.coverage_numerator = x.covn;
    z.coverage_denominator = x.covd;
    z.meets_floor = cmpu(x.covn, x.covd, q->coverage_floor_numerator,
                         q->coverage_floor_denominator) >= 0;
    const uint64_t words[] = {x.batch,   x.source, x.audit, x.boundn, x.boundd,
                              x.covered, x.total,  x.covn,  x.covd};
    for (uint64_t w : words) {
      collection ^= w;
      collection *= UINT64_C(1099511628211);
    }
  }
  o.canonical_batch_collection_identity = collection ? collection : 1;
  uint32_t pos = 0;
  while (pos < ni) {
    uint32_t end = pos + 1;
    while (end < ni && equal_key(items[pos].key, items[end].key))
      ++end;
    if (o.stratum_count >= WM_MAX_INTERVENTIONAL_REPLICATION_STRATA)
      return INVALID;
    auto &z = o.strata[o.stratum_count];
    const auto &k = items[pos].key;
    z.evidence_domain = k.domain;
    z.assignment_mechanism = k.assignment;
    z.entity_kind = k.kind;
    z.quantity_kind = k.quantity;
    z.component_index = k.component;
    z.unit = k.unit;
    z.dynamics_model_id = k.model;
    z.regime_key_identity = k.regime;
    z.embodiment_id = k.embodiment;
    z.action_space_id = k.space;
    z.horizon_numerator = k.hn;
    z.horizon_denominator = k.hd;
    z.entity_id = k.entity;
    z.batch_count = end - pos;
    z.every_batch_meets_floor = 1;
    z.minimum_coverage_numerator = items[pos].covn;
    z.minimum_coverage_denominator = items[pos].covd;
    z.maximum_coverage_numerator = items[pos].covn;
    z.maximum_coverage_denominator = items[pos].covd;
    uint64_t families[WM_MAX_INTERVENTIONAL_REPLICATION_BATCHES]{};
    for (uint32_t i = pos; i < end; ++i) {
      if (z.pooled_covered_count >
              std::numeric_limits<uint64_t>::max() - items[i].covered ||
          z.pooled_held_out_count >
              std::numeric_limits<uint64_t>::max() - items[i].total)
        return INVALID;
      z.pooled_covered_count += items[i].covered;
      z.pooled_held_out_count += items[i].total;
      z.every_batch_meets_floor &= o.contributions[i].meets_floor;
      if (cmpu(items[i].covn, items[i].covd, z.minimum_coverage_numerator,
               z.minimum_coverage_denominator) < 0) {
        z.minimum_coverage_numerator = items[i].covn;
        z.minimum_coverage_denominator = items[i].covd;
      }
      if (cmpu(items[i].covn, items[i].covd, z.maximum_coverage_numerator,
               z.maximum_coverage_denominator) > 0) {
        z.maximum_coverage_numerator = items[i].covn;
        z.maximum_coverage_denominator = items[i].covd;
      }
      bool seen = false;
      for (uint32_t f = 0; f < z.source_family_count; ++f)
        seen |= families[f] == items[i].source;
      if (!seen)
        families[z.source_family_count++] = items[i].source;
    }
    uint64_t g = std::gcd(z.pooled_covered_count, z.pooled_held_out_count);
    z.pooled_coverage_numerator = z.pooled_covered_count / g;
    z.pooled_coverage_denominator = z.pooled_held_out_count / g;
    z.replicated = z.batch_count >= q->minimum_batch_count &&
                   z.source_family_count >= q->minimum_source_family_count;
    ++o.stratum_count;
    pos = end;
  }
  o.every_stratum_replicated = 1;
  o.every_batch_meets_coverage_floor = 1;
  for (uint32_t i = 0; i < o.stratum_count; ++i) {
    o.every_stratum_replicated &= o.strata[i].replicated;
    o.every_batch_meets_coverage_floor &= o.strata[i].every_batch_meets_floor;
  }
  if (unavailable)
    o.abstention_reason = 1;
  else if (q->batch_count < q->minimum_batch_count)
    o.abstention_reason = 2;
  else if (contaminated)
    o.abstention_reason = 5;
  else {
    for (uint32_t i = 0; i < o.stratum_count && !o.abstention_reason; ++i) {
      const auto &z = o.strata[i];
      if (z.batch_count != q->batch_count)
        o.abstention_reason = 4;
      else if (z.source_family_count < q->minimum_source_family_count)
        o.abstention_reason = 3;
    }
  }
  if (o.abstention_reason) {
    o.status = 2;
    o.abstained = 1;
  } else {
    o.status = 1;
    o.audited = 1;
    o.finite_replication_audit_proven = 1;
  }
  uint32_t contribution_index = 0;
  for (uint32_t stratum_index = 0; stratum_index < o.stratum_count;
       ++stratum_index)
    for (uint32_t j = 0; j < o.strata[stratum_index].batch_count; ++j)
      o.contributions[contribution_index++].stratum_index = stratum_index;
  wm_independent_interventional_coverage_replication_audit_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 158;
  s.status = o.status;
  s.accepted = 1;
  s.audited = o.audited;
  s.abstained = o.abstained;
  s.proposal_only = 1;
  s.abstention_reason = o.abstention_reason;
  s.batch_count = o.batch_count;
  s.stratum_count = o.stratum_count;
  s.contribution_count = o.contribution_count;
  s.every_stratum_replicated = o.every_stratum_replicated;
  s.every_batch_meets_coverage_floor = o.every_batch_meets_coverage_floor;
  s.finite_replication_audit_proven = o.finite_replication_audit_proven;
  s.audit_id = o.audit_id;
  s.coverage_floor_numerator = o.coverage_floor_numerator;
  s.coverage_floor_denominator = o.coverage_floor_denominator;
  s.canonical_batch_collection_identity = o.canonical_batch_collection_identity;
  *out = o;
  *summary = s;
  return 0;
}
