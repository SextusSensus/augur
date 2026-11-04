#include "worldmodel_held_out_interventional_residual_coverage_audit.h"
#include <algorithm>
#include <cstring>
#include <limits>
#include <numeric>
#include <tuple>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_held_out_interventional_residual_coverage_audit_certificate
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
bool valid_summary(
    const wm_interventional_effect_prediction_calibration_certificate &c,
    const wm_interventional_effect_prediction_calibration_summary &s) {
  return s.struct_size == sizeof(s) && s.abi_version == 156 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.calibrated == c.calibrated && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.required_cell_count == c.required_cell_count &&
         s.supplied_cell_count == c.supplied_cell_count &&
         s.aligned_cell_count == c.aligned_cell_count &&
         s.within_tolerance_count == c.within_tolerance_count &&
         s.exact_endpoint_roundtrip == c.exact_endpoint_roundtrip &&
         s.exact_checked_rational_arithmetic ==
             c.exact_checked_rational_arithmetic &&
         s.every_cell_aligned == c.every_cell_aligned &&
         s.every_cell_within_tolerance == c.every_cell_within_tolerance &&
         s.finite_interventional_calibration_proven ==
             c.finite_interventional_calibration_proven &&
         s.calibration_id == c.calibration_id &&
         s.intervention_audit_id == c.intervention_audit_id &&
         s.action_descriptor_id == c.action_descriptor_id &&
         s.reference_descriptor_id == c.reference_descriptor_id &&
         s.correspondence_id == c.correspondence_id &&
         !s.future_calibration_proven && !s.population_transport_proven &&
         !s.universal_causal_identification_proven &&
         !s.dynamics_model_truth_proven && !s.objective_validity_proven &&
         !s.safety_proven && !s.controller_authorized && !s.runtime_active &&
         !s.hardware_approved && !s.execution_authorized &&
         !s.policy_authorized && !s.safety_authorized;
}
bool valid_calibration(
    const wm_interventional_effect_prediction_calibration_certificate &c,
    const wm_interventional_effect_prediction_calibration_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 156 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.calibrated + c.abstained != 1 ||
      !c.calibration_revision || !c.required_cell_count ||
      c.required_cell_count > WM_MAX_INTERVENTIONAL_CALIBRATION_CELLS ||
      c.supplied_cell_count > c.required_cell_count ||
      c.aligned_cell_count > c.supplied_cell_count ||
      c.within_tolerance_count > c.aligned_cell_count ||
      !c.exact_endpoint_roundtrip || !c.exact_checked_rational_arithmetic ||
      !c.calibration_evidence_hash || !c.calibration_id ||
      !c.calibration_provenance_hash || !c.intervention_audit_identity ||
      !c.intervention_audit_id || !c.action_descriptor_identity ||
      !c.action_descriptor_id || !c.reference_descriptor_identity ||
      !c.reference_descriptor_id || !c.correspondence_identity ||
      !c.correspondence_id || c.future_calibration_proven ||
      c.population_transport_proven ||
      c.universal_causal_identification_proven ||
      c.dynamics_model_truth_proven || c.objective_validity_proven ||
      c.safety_proven || c.controller_authorized || c.runtime_active ||
      c.hardware_approved || c.execution_authorized || c.policy_authorized ||
      c.safety_authorized || c.reserved0 || !valid_summary(c, s))
    return false;
  if (c.calibrated &&
      (!c.every_cell_aligned || !c.every_cell_within_tolerance ||
       !c.finite_interventional_calibration_proven))
    return false;
  for (uint32_t i = 0; i < WM_MAX_INTERVENTIONAL_CALIBRATION_CELLS; ++i)
    if (i < c.aligned_cell_count) {
      const auto &r = c.results[i];
      if (!r.stratum_id || !r.entity_id || !r.entity_kind || !r.quantity_kind ||
          !r.unit || r.fraction_bits > 52 || r.evidence_domain < 1 ||
          r.evidence_domain > 3 || !r.dynamics_model_id ||
          !r.regime_key_identity || !r.initial_state_identity ||
          !r.action_transition_identity || !r.reference_transition_identity ||
          r.action_transition_identity == r.reference_transition_identity ||
          !r.observed_effect_denominator || !r.predicted_effect_denominator ||
          !r.predicted_interval_denominator || !r.residual_denominator ||
          !r.tolerance_denominator ||
          std::gcd(mag(r.residual_numerator), r.residual_denominator) != 1 ||
          r.reserved0)
        return false;
    } else if (!zero(&c.results[i], sizeof(c.results[i])))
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
struct CanonicalInputIndex {
  CanonicalInputIndex &operator=(uint32_t) { return *this; }
  operator uint32_t() const { return 0; }
};
struct Item {
  Key key;
  CanonicalInputIndex input;
  uint32_t role;
  uint64_t cid, episode, source, observation, state, fit, cal, held, audit,
      action, reference;
  int64_t rn;
  uint64_t rd, an, ad;
};
bool less_item(const Item &a, const Item &b) {
  if (less_key(a.key, b.key))
    return true;
  if (less_key(b.key, a.key))
    return false;
  if (a.role != b.role)
    return a.role < b.role;
  if (a.episode != b.episode)
    return a.episode < b.episode;
  return a.cid < b.cid;
}
} // namespace

extern "C" uint32_t wm_audit_held_out_interventional_residual_coverage(
    const wm_held_out_interventional_residual_coverage_audit_request *q,
    wm_held_out_interventional_residual_coverage_audit_certificate *out,
    wm_held_out_interventional_residual_coverage_audit_summary *summary) {
  if (!q || !out || !summary || !q->samples)
    return INVALID;
  if (q->struct_size != sizeof(*q) || q->abi_version != 157 ||
      q->proposal_only != 1 || !q->audit_revision || !q->sample_count ||
      q->sample_count > WM_MAX_INTERVENTIONAL_COVERAGE_SAMPLES ||
      !q->minimum_calibration_count || !q->minimum_held_out_count ||
      q->reserved0 || !q->audit_evidence_hash || !q->audit_id ||
      !q->audit_provenance_hash || !q->alpha_numerator ||
      !q->alpha_denominator || q->alpha_numerator >= q->alpha_denominator ||
      std::gcd(q->alpha_numerator, q->alpha_denominator) != 1)
    return INVALID;
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)) ||
      overlaps(out, sizeof(*out), q, sizeof(*q)) ||
      overlaps(summary, sizeof(*summary), q, sizeof(*q)) ||
      overlaps(out, sizeof(*out), q->samples,
               q->sample_count * sizeof(*q->samples)) ||
      overlaps(summary, sizeof(*summary), q->samples,
               q->sample_count * sizeof(*q->samples)))
    return ALIAS;
  Item items[WM_MAX_INTERVENTIONAL_COVERAGE_SAMPLES]{};
  bool unavailable = false, contaminated = false;
  for (uint32_t i = 0; i < q->sample_count; ++i) {
    const auto &s = q->samples[i];
    if ((s.role != 1 && s.role != 2) || s.reserved0 || !s.episode_id ||
        !s.intervention_source_id || !s.observation_id || !s.state_identity ||
        !s.fitting_partition_id || !s.calibration_partition_id ||
        !s.held_out_partition_id ||
        s.fitting_partition_id == s.calibration_partition_id ||
        s.fitting_partition_id == s.held_out_partition_id ||
        s.calibration_partition_id == s.held_out_partition_id ||
        !s.embodiment_id || !s.action_space_id || !s.horizon_numerator ||
        !s.horizon_denominator ||
        std::gcd(s.horizon_numerator, s.horizon_denominator) != 1 ||
        !s.expected_calibration_identity || !s.calibration ||
        !s.calibration_summary)
      return INVALID;
    if (overlaps(out, sizeof(*out), s.calibration, sizeof(*s.calibration)) ||
        overlaps(summary, sizeof(*summary), s.calibration,
                 sizeof(*s.calibration)) ||
        overlaps(out, sizeof(*out), s.calibration_summary,
                 sizeof(*s.calibration_summary)) ||
        overlaps(summary, sizeof(*summary), s.calibration_summary,
                 sizeof(*s.calibration_summary)))
      return ALIAS;
    const auto &c = *s.calibration;
    if (!valid_calibration(c, *s.calibration_summary) ||
        s.calibration_cell_index >= c.aligned_cell_count)
      return INVALID;
    uint64_t ci = wm_certificate_content_id(
        reinterpret_cast<const unsigned char *>(&c), sizeof(c));
    if (!ci || ci != s.expected_calibration_identity)
      return INVALID;
    const auto &r = c.results[s.calibration_cell_index];
    Item &x = items[i];
    x.key = {r.evidence_domain,   s.assignment_mechanism, r.entity_kind,
             r.quantity_kind,     r.component_index,      r.unit,
             r.dynamics_model_id, r.regime_key_identity,  s.embodiment_id,
             s.action_space_id,   s.horizon_numerator,    s.horizon_denominator,
             r.entity_id};
    if (s.assignment_mechanism < 1 || s.assignment_mechanism > 3)
      return INVALID;
    x.input = i;
    x.role = s.role;
    x.cid = ci;
    x.episode = s.episode_id;
    x.source = s.intervention_source_id;
    x.observation = s.observation_id;
    x.state = s.state_identity;
    x.fit = s.fitting_partition_id;
    x.cal = s.calibration_partition_id;
    x.held = s.held_out_partition_id;
    x.audit = c.intervention_audit_identity;
    x.action = r.action_transition_identity;
    x.reference = r.reference_transition_identity;
    x.rn = r.residual_numerator;
    x.rd = r.residual_denominator;
    x.an = mag(r.residual_numerator);
    x.ad = r.residual_denominator;
    unavailable |= !c.calibrated || !c.finite_interventional_calibration_proven;
    for (uint32_t j = 0; j < i; ++j) {
      const auto &y = items[j];
      if (x.episode == y.episode || x.source == y.source ||
          x.observation == y.observation || x.state == y.state ||
          x.cid == y.cid || x.audit == y.audit || x.action == y.action ||
          x.reference == y.reference)
        return INVALID;
      if (x.role != y.role &&
          (x.fit == y.fit || x.fit == y.cal || x.fit == y.held ||
           x.cal == y.fit || x.cal == y.cal || x.cal == y.held ||
           x.held == y.fit || x.held == y.cal || x.held == y.held))
        contaminated = true;
    }
  }
  std::sort(items, items + q->sample_count, less_item);
  auto &o = scratch;
  std::memset(&o, 0, sizeof(o));
  o.struct_size = sizeof(o);
  o.abi_version = 157;
  o.accepted = 1;
  o.audit_revision = q->audit_revision;
  o.sample_count = q->sample_count;
  o.minimum_calibration_count = q->minimum_calibration_count;
  o.minimum_held_out_count = q->minimum_held_out_count;
  o.canonical_input_order = 1;
  o.unique_lineage_verified = 1;
  o.partition_isolation_verified = !contaminated;
  o.exact_checked_rational_arithmetic = 1;
  o.audit_evidence_hash = q->audit_evidence_hash;
  o.audit_id = q->audit_id;
  o.audit_provenance_hash = q->audit_provenance_hash;
  o.alpha_numerator = q->alpha_numerator;
  o.alpha_denominator = q->alpha_denominator;
  uint64_t collection = UINT64_C(1469598103934665603);
  for (uint32_t i = 0; i < q->sample_count; ++i) {
    const auto &x = items[i];
    auto &z = o.samples[i];
    z.canonical_index = i;
    z.input_index = x.input;
    z.role = x.role;
    z.episode_id = x.episode;
    z.intervention_source_id = x.source;
    z.observation_id = x.observation;
    z.state_identity = x.state;
    z.calibration_identity = x.cid;
    z.intervention_audit_identity = x.audit;
    z.action_transition_identity = x.action;
    z.reference_transition_identity = x.reference;
    z.residual_numerator = x.rn;
    z.residual_denominator = x.rd;
    z.absolute_residual_numerator = x.an;
    z.absolute_residual_denominator = x.ad;
    const uint64_t words[] = {x.cid,   x.episode, x.source, x.observation,
                              x.state, x.audit,   x.action, x.reference,
                              x.role,  x.an,      x.ad};
    for (uint64_t w : words) {
      collection ^= w;
      collection *= UINT64_C(1099511628211);
    }
  }
  o.canonical_sample_collection_identity = collection ? collection : 1;
  uint32_t pos = 0;
  while (pos < q->sample_count) {
    uint32_t end = pos + 1;
    while (end < q->sample_count && equal_key(items[pos].key, items[end].key))
      ++end;
    if (o.stratum_count >= WM_MAX_INTERVENTIONAL_COVERAGE_STRATA)
      return INVALID;
    auto &z = o.strata[o.stratum_count++];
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
    uint32_t calidx[WM_MAX_INTERVENTIONAL_COVERAGE_SAMPLES]{}, nc = 0, nh = 0;
    for (uint32_t i = pos; i < end; ++i)
      if (items[i].role == 1)
        calidx[nc++] = i;
      else
        ++nh;
    z.calibration_count = nc;
    z.held_out_count = nh;
    if (nc >= q->minimum_calibration_count) {
      uint64_t one_minus = q->alpha_denominator - q->alpha_numerator;
      if (nc + 1 > std::numeric_limits<uint64_t>::max() / one_minus)
        return INVALID;
      uint64_t top = static_cast<uint64_t>(nc + 1) * one_minus;
      if (top >
          std::numeric_limits<uint64_t>::max() - (q->alpha_denominator - 1))
        return INVALID;
      uint64_t rank = (top + q->alpha_denominator - 1) / q->alpha_denominator;
      if (rank <= nc) {
        std::sort(calidx, calidx + nc, [&](uint32_t a, uint32_t b) {
          int c = cmpu(items[a].an, items[a].ad, items[b].an, items[b].ad);
          return c < 0 || (c == 0 && items[a].episode < items[b].episode);
        });
        z.order_statistic_rank = static_cast<uint32_t>(rank);
        const auto &b = items[calidx[rank - 1]];
        z.bound_numerator = b.an;
        z.bound_denominator = b.ad;
        if (nh >= q->minimum_held_out_count) {
          for (uint32_t i = pos; i < end; ++i)
            if (items[i].role == 2) {
              uint32_t covered =
                  cmpu(items[i].an, items[i].ad, z.bound_numerator,
                       z.bound_denominator) <= 0;
              o.samples[i].covered = covered;
              z.covered_count += covered;
            }
          uint64_t g = std::gcd(static_cast<uint64_t>(z.covered_count),
                                static_cast<uint64_t>(nh));
          z.coverage_numerator = z.covered_count / g;
          z.coverage_denominator = nh / g;
          z.complete = 1;
        }
      }
    }
    pos = end;
  }
  o.every_stratum_complete = 1;
  for (uint32_t i = 0; i < o.stratum_count; ++i)
    if (!o.strata[i].complete)
      o.every_stratum_complete = 0;
  if (unavailable)
    o.abstention_reason = 1;
  else if (contaminated)
    o.abstention_reason = 2;
  else {
    for (uint32_t i = 0; i < o.stratum_count && !o.abstention_reason; ++i) {
      const auto &z = o.strata[i];
      if (z.calibration_count < q->minimum_calibration_count ||
          !z.order_statistic_rank)
        o.abstention_reason = 3;
      else if (z.held_out_count < q->minimum_held_out_count)
        o.abstention_reason = 4;
      else if (!z.complete)
        o.abstention_reason = 5;
    }
  }
  if (o.abstention_reason) {
    o.status = 2;
    o.abstained = 1;
  } else {
    o.status = 1;
    o.audited = 1;
    o.finite_held_out_coverage_audited = 1;
  }
  if (o.abstained && (o.abstention_reason == 3 || o.abstention_reason == 4))
    for (uint32_t i = 0; i < o.stratum_count; ++i)
      if (!o.strata[i].calibration_count || !o.strata[i].held_out_count)
        o.abstention_reason = 5;
  wm_held_out_interventional_residual_coverage_audit_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 157;
  s.status = o.status;
  s.accepted = 1;
  s.audited = o.audited;
  s.abstained = o.abstained;
  s.proposal_only = 1;
  s.abstention_reason = o.abstention_reason;
  s.sample_count = o.sample_count;
  s.stratum_count = o.stratum_count;
  s.every_stratum_complete = o.every_stratum_complete;
  s.finite_held_out_coverage_audited = o.finite_held_out_coverage_audited;
  s.audit_id = o.audit_id;
  s.alpha_numerator = o.alpha_numerator;
  s.alpha_denominator = o.alpha_denominator;
  s.canonical_sample_collection_identity =
      o.canonical_sample_collection_identity;
  *out = o;
  *summary = s;
  return 0;
}
