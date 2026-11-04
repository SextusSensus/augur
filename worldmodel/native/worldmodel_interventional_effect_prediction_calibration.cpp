#include "worldmodel_interventional_effect_prediction_calibration.h"
#include <cmath>
#include <cstring>
#include <limits>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
constexpr uint64_t EXACT_LIMIT = UINT64_C(9007199254740992);
thread_local wm_interventional_effect_prediction_calibration_certificate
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
bool exact_endpoint(int64_t fixed, uint32_t bits, double endpoint) {
  if (bits > 52 || !exact_int(fixed) || !std::isfinite(endpoint))
    return false;
  double x = std::ldexp(static_cast<double>(fixed), -static_cast<int>(bits));
  return std::memcmp(&x, &endpoint, sizeof(x)) == 0;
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
bool valid_audit(
    const wm_matched_physical_intervention_effect_audit_certificate &c,
    const wm_matched_physical_intervention_effect_audit_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 155 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.proven + c.abstained != 1 ||
      !c.audit_revision || c.abstention_reason > 3 || !c.observation_count ||
      !c.stratum_count || !c.channel_count ||
      c.result_count != c.stratum_count * c.channel_count ||
      c.result_count > WM_MAX_INTERVENTIONAL_CALIBRATION_CELLS ||
      !c.unique_lineage_verified || !c.partition_nonreuse_verified ||
      !c.pre_treatment_matching_verified || !c.exact_checked_arithmetic ||
      c.population_transport_proven || c.no_unmeasured_confounding_proven ||
      c.dynamics_model_truth_proven || c.objective_validity_proven ||
      c.safety_proven || c.controller_authorized || c.runtime_active ||
      c.hardware_approved || c.execution_authorized || c.policy_authorized ||
      c.safety_authorized || c.reserved0 || !c.audit_id ||
      !c.action_descriptor_identity || !c.reference_descriptor_identity ||
      !c.horizon_numerator || !c.horizon_denominator)
    return false;
  if (c.proven && (!c.every_count_sufficient || !c.every_assignment_qualified ||
                   !c.finite_matched_intervention_effect_proven))
    return false;
  if (s.struct_size != sizeof(s) || s.abi_version != 155 ||
      s.status != c.status || s.accepted != 1 || s.proven != c.proven ||
      s.abstained != c.abstained || s.proposal_only != 1 ||
      s.abstention_reason != c.abstention_reason ||
      s.observation_count != c.observation_count ||
      s.stratum_count != c.stratum_count ||
      s.channel_count != c.channel_count || s.result_count != c.result_count ||
      s.finite_matched_intervention_effect_proven !=
          c.finite_matched_intervention_effect_proven ||
      s.audit_id != c.audit_id ||
      s.action_descriptor_id != c.action_descriptor_id ||
      s.reference_descriptor_id != c.reference_descriptor_id ||
      s.controller_authorized || s.runtime_active || s.hardware_approved ||
      s.execution_authorized || s.policy_authorized || s.safety_authorized)
    return false;
  for (uint32_t i = 0; i < WM_MAX_INTERVENTIONAL_CALIBRATION_CELLS; ++i)
    if (i < c.result_count) {
      const auto &r = c.results[i];
      if (!r.stratum_id || !r.entity_id || !r.entity_kind || !r.quantity_kind ||
          !r.unit || r.fraction_bits > 52 || r.assignment_mechanism < 1 ||
          r.assignment_mechanism > 3 || r.evidence_domain < 1 ||
          r.evidence_domain > 3 || !r.action_count || !r.reference_count ||
          !r.effect_denominator ||
          std::gcd(mag(r.effect_numerator), r.effect_denominator) != 1 ||
          r.effect_sign !=
              (r.effect_numerator > 0) - (r.effect_numerator < 0) ||
          r.reserved0)
        return false;
    } else if (!zero(&c.results[i], sizeof(c.results[i])))
      return false;
  return true;
}
bool valid_hypothesis(const wm_candidate_scenario_transition_hypothesis &h) {
  if (h.struct_size != sizeof(h) || h.abi_version != 151 ||
      h.proposal_only != 1 || !h.hypothesis_revision ||
      !h.predicted_channel_count ||
      h.predicted_channel_count > WM_MAX_PHYSICAL_STATE_CHANNELS ||
      h.reserved0 || h.reserved1 || h.reserved2 ||
      !h.hypothesis_evidence_hash || !h.hypothesis_id ||
      !h.hypothesis_provenance_hash || !h.candidate_id || !h.scenario_id ||
      !h.regime_key_identity || !h.initial_state_identity ||
      !h.action_descriptor_identity || !h.embodiment_id || !h.action_space_id ||
      !h.dynamics_model_id || !h.dynamics_model_provenance_hash ||
      !h.horizon_numerator || !h.horizon_denominator ||
      std::gcd(h.horizon_numerator, h.horizon_denominator) != 1)
    return false;
  for (uint32_t i = 0; i < WM_MAX_PHYSICAL_STATE_CHANNELS; ++i)
    if (i < h.predicted_channel_count) {
      const auto &x = h.predicted_channels[i];
      if (!x.entity_id || !x.entity_kind || !x.quantity_kind || !x.unit ||
          x.reserved0 || x.reserved1 || !std::isfinite(x.lower_bound) ||
          !std::isfinite(x.nominal_value) || !std::isfinite(x.upper_bound) ||
          x.lower_bound > x.nominal_value || x.nominal_value > x.upper_bound)
        return false;
    } else if (!zero(&h.predicted_channels[i], sizeof(h.predicted_channels[i])))
      return false;
  return true;
}
int find_channel(const wm_candidate_scenario_transition_hypothesis &h,
                 const wm_intervention_effect_result &r) {
  int found = -1;
  for (uint32_t i = 0; i < h.predicted_channel_count; ++i) {
    const auto &x = h.predicted_channels[i];
    if (x.entity_id == r.entity_id && x.entity_kind == r.entity_kind &&
        x.quantity_kind == r.quantity_kind &&
        x.component_index == r.component_index && x.unit == r.unit) {
      if (found >= 0)
        return -2;
      found = static_cast<int>(i);
    }
  }
  return found;
}
bool valid_correspondence(const wm_interventional_prediction_correspondence &c,
                          uint32_t hypothesis_count, uint32_t required) {
  if (c.struct_size != sizeof(c) || c.abi_version != 156 ||
      c.proposal_only != 1 || !c.correspondence_revision ||
      c.row_count > required || c.hypothesis_count != hypothesis_count ||
      c.reserved0 || c.reserved1 || !c.correspondence_evidence_hash ||
      !c.correspondence_id || !c.correspondence_provenance_hash)
    return false;
  for (uint32_t i = 0; i < WM_MAX_INTERVENTIONAL_CALIBRATION_CELLS; ++i)
    if (i < c.row_count) {
      const auto &r = c.rows[i];
      if (r.observed_result_index != i ||
          r.action_hypothesis_index >= hypothesis_count ||
          r.reference_hypothesis_index >= hypothesis_count ||
          r.action_hypothesis_index == r.reference_hypothesis_index ||
          r.evidence_domain < 1 || r.evidence_domain > 3 ||
          r.fraction_bits > 52 || r.reserved0 || r.reserved1 || r.reserved2 ||
          !r.tolerance_denominator ||
          std::gcd(r.tolerance_numerator, r.tolerance_denominator) != 1 ||
          !exact_int(r.action_lower_fixed) ||
          !exact_int(r.action_nominal_fixed) ||
          !exact_int(r.action_upper_fixed) ||
          !exact_int(r.reference_lower_fixed) ||
          !exact_int(r.reference_nominal_fixed) ||
          !exact_int(r.reference_upper_fixed) ||
          r.action_lower_fixed > r.action_nominal_fixed ||
          r.action_nominal_fixed > r.action_upper_fixed ||
          r.reference_lower_fixed > r.reference_nominal_fixed ||
          r.reference_nominal_fixed > r.reference_upper_fixed)
        return false;
    } else if (!zero(&c.rows[i], sizeof(c.rows[i])))
      return false;
  return true;
}
} // namespace

extern "C" uint32_t wm_calibrate_interventional_effect_predictions(
    const wm_interventional_effect_prediction_calibration_request *q,
    wm_interventional_effect_prediction_calibration_certificate *out,
    wm_interventional_effect_prediction_calibration_summary *summary) {
  if (!q || !out || !summary || !q->intervention_audit ||
      !q->intervention_audit_summary || !q->action_descriptor ||
      !q->reference_descriptor || (!q->hypotheses && q->hypothesis_count) ||
      !q->correspondence)
    return INVALID;
  if (q->struct_size != sizeof(*q) || q->abi_version != 156 ||
      q->proposal_only != 1 || !q->calibration_revision ||
      !q->hypothesis_count ||
      q->hypothesis_count > WM_MAX_INTERVENTIONAL_CALIBRATION_CELLS * 2 ||
      q->reserved0 || q->reserved1 || q->reserved2 ||
      !q->calibration_evidence_hash || !q->calibration_id ||
      !q->calibration_provenance_hash ||
      !q->expected_intervention_audit_identity ||
      !q->expected_action_descriptor_identity ||
      !q->expected_reference_descriptor_identity ||
      !q->expected_correspondence_identity)
    return INVALID;
  const void *in[] = {q,
                      q->intervention_audit,
                      q->intervention_audit_summary,
                      q->action_descriptor,
                      q->reference_descriptor,
                      q->correspondence};
  const size_t sz[] = {sizeof(*q),
                       sizeof(*q->intervention_audit),
                       sizeof(*q->intervention_audit_summary),
                       sizeof(*q->action_descriptor),
                       sizeof(*q->reference_descriptor),
                       sizeof(*q->correspondence)};
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (size_t i = 0; i < 6; ++i)
    if (overlaps(out, sizeof(*out), in[i], sz[i]) ||
        overlaps(summary, sizeof(*summary), in[i], sz[i]))
      return ALIAS;
  if (overlaps(out, sizeof(*out), q->hypotheses,
               q->hypothesis_count * sizeof(*q->hypotheses)) ||
      overlaps(summary, sizeof(*summary), q->hypotheses,
               q->hypothesis_count * sizeof(*q->hypotheses)))
    return ALIAS;
  const auto &audit = *q->intervention_audit;
  const auto &ad = *q->action_descriptor;
  const auto &rd = *q->reference_descriptor;
  const auto &co = *q->correspondence;
  if (!valid_audit(audit, *q->intervention_audit_summary) ||
      !valid_descriptor(ad) || !valid_descriptor(rd) ||
      !valid_correspondence(co, q->hypothesis_count, audit.result_count) ||
      ad.candidate_id == rd.candidate_id ||
      ad.embodiment_id != rd.embodiment_id ||
      ad.action_space_id != rd.action_space_id ||
      audit.action_descriptor_id != ad.descriptor_id ||
      audit.reference_descriptor_id != rd.descriptor_id)
    return INVALID;
  uint64_t au = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&audit), sizeof(audit)),
           ai = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&ad), sizeof(ad)),
           ri = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&rd), sizeof(rd)),
           ci = wm_certificate_content_id(
               reinterpret_cast<const unsigned char *>(&co), sizeof(co));
  if (!au || !ai || !ri || !ci ||
      au != q->expected_intervention_audit_identity ||
      ai != q->expected_action_descriptor_identity ||
      ri != q->expected_reference_descriptor_identity ||
      ci != q->expected_correspondence_identity ||
      audit.action_descriptor_identity != ai ||
      audit.reference_descriptor_identity != ri)
    return INVALID;
  uint64_t identities[WM_MAX_INTERVENTIONAL_CALIBRATION_CELLS * 2]{};
  for (uint32_t i = 0; i < q->hypothesis_count; ++i) {
    if (!valid_hypothesis(q->hypotheses[i]))
      return INVALID;
    identities[i] = wm_certificate_content_id(
        reinterpret_cast<const unsigned char *>(&q->hypotheses[i]),
        sizeof(q->hypotheses[i]));
    if (!identities[i])
      return INVALID;
    for (uint32_t j = 0; j < i; ++j)
      if (identities[i] == identities[j])
        return INVALID;
  }
  auto &o = scratch;
  std::memset(&o, 0, sizeof(o));
  o.struct_size = sizeof(o);
  o.abi_version = 156;
  o.accepted = 1;
  o.calibration_revision = q->calibration_revision;
  o.required_cell_count = audit.result_count;
  o.supplied_cell_count = co.row_count;
  o.exact_endpoint_roundtrip = 1;
  o.exact_checked_rational_arithmetic = 1;
  o.calibration_evidence_hash = q->calibration_evidence_hash;
  o.calibration_id = q->calibration_id;
  o.calibration_provenance_hash = q->calibration_provenance_hash;
  o.intervention_audit_identity = au;
  o.intervention_audit_id = audit.audit_id;
  o.action_descriptor_identity = ai;
  o.action_descriptor_id = ad.descriptor_id;
  o.reference_descriptor_identity = ri;
  o.reference_descriptor_id = rd.descriptor_id;
  o.correspondence_identity = ci;
  o.correspondence_id = co.correspondence_id;
  for (uint32_t n = 0; n < co.row_count; ++n) {
    const auto &row = co.rows[n];
    const auto &obs = audit.results[n];
    const auto &ah = q->hypotheses[row.action_hypothesis_index];
    const auto &rh = q->hypotheses[row.reference_hypothesis_index];
    if (row.evidence_domain != obs.evidence_domain ||
        ah.candidate_id != ad.candidate_id ||
        rh.candidate_id != rd.candidate_id ||
        ah.action_descriptor_identity != ai ||
        rh.action_descriptor_identity != ri ||
        ah.scenario_id != rh.scenario_id ||
        ah.regime_key_identity != rh.regime_key_identity ||
        ah.initial_state_identity != rh.initial_state_identity ||
        ah.embodiment_id != rh.embodiment_id ||
        ah.action_space_id != rh.action_space_id ||
        ah.dynamics_model_id != rh.dynamics_model_id ||
        ah.dynamics_model_provenance_hash !=
            rh.dynamics_model_provenance_hash ||
        ah.horizon_numerator != rh.horizon_numerator ||
        ah.horizon_denominator != rh.horizon_denominator ||
        ah.embodiment_id != audit.embodiment_id ||
        ah.action_space_id != audit.action_space_id ||
        ah.horizon_numerator != audit.horizon_numerator ||
        ah.horizon_denominator != audit.horizon_denominator ||
        ah.predicted_channel_count != rh.predicted_channel_count)
      return INVALID;
    int ac = find_channel(ah, obs), rc = find_channel(rh, obs);
    if (ac < 0 || rc < 0)
      return INVALID;
    const auto &ax = ah.predicted_channels[ac];
    const auto &rx = rh.predicted_channels[rc];
    if (!exact_endpoint(row.action_lower_fixed, row.fraction_bits,
                        ax.lower_bound) ||
        !exact_endpoint(row.action_nominal_fixed, row.fraction_bits,
                        ax.nominal_value) ||
        !exact_endpoint(row.action_upper_fixed, row.fraction_bits,
                        ax.upper_bound) ||
        !exact_endpoint(row.reference_lower_fixed, row.fraction_bits,
                        rx.lower_bound) ||
        !exact_endpoint(row.reference_nominal_fixed, row.fraction_bits,
                        rx.nominal_value) ||
        !exact_endpoint(row.reference_upper_fixed, row.fraction_bits,
                        rx.upper_bound) ||
        row.fraction_bits != obs.fraction_bits)
      return INVALID;
    int64_t pred = 0, pl = 0, pu = 0, scaled = 0, resnum = 0;
    if (!sub_signed(row.action_nominal_fixed, row.reference_nominal_fixed,
                    pred) ||
        !sub_signed(row.action_lower_fixed, row.reference_upper_fixed, pl) ||
        !sub_signed(row.action_upper_fixed, row.reference_lower_fixed, pu) ||
        !mul_signed(pred, obs.effect_denominator, scaled) ||
        !sub_signed(obs.effect_numerator, scaled, resnum))
      return INVALID;
    uint64_t rg = std::gcd(mag(resnum), obs.effect_denominator);
    auto &z = o.results[n];
    z.stratum_id = obs.stratum_id;
    z.entity_id = obs.entity_id;
    z.entity_kind = obs.entity_kind;
    z.quantity_kind = obs.quantity_kind;
    z.component_index = obs.component_index;
    z.unit = obs.unit;
    z.fraction_bits = obs.fraction_bits;
    z.evidence_domain = obs.evidence_domain;
    z.dynamics_model_id = ah.dynamics_model_id;
    z.regime_key_identity = ah.regime_key_identity;
    z.initial_state_identity = ah.initial_state_identity;
    z.action_transition_identity = identities[row.action_hypothesis_index];
    z.reference_transition_identity =
        identities[row.reference_hypothesis_index];
    z.observed_effect_numerator = obs.effect_numerator;
    z.observed_effect_denominator = obs.effect_denominator;
    z.predicted_effect_numerator = pred;
    z.predicted_effect_denominator = 1;
    z.predicted_lower_numerator = pl;
    z.predicted_upper_numerator = pu;
    z.predicted_interval_denominator = 1;
    z.residual_numerator = resnum / static_cast<int64_t>(rg);
    z.residual_denominator = obs.effect_denominator / rg;
    z.tolerance_numerator = row.tolerance_numerator;
    z.tolerance_denominator = row.tolerance_denominator;
    z.within_tolerance =
        cmpu(mag(z.residual_numerator), z.residual_denominator,
             z.tolerance_numerator, z.tolerance_denominator) <= 0;
    o.within_tolerance_count += z.within_tolerance;
    ++o.aligned_cell_count;
  }
  o.every_cell_aligned = o.aligned_cell_count == o.required_cell_count;
  o.every_cell_within_tolerance =
      o.every_cell_aligned && o.within_tolerance_count == o.required_cell_count;
  if (!audit.proven || !audit.finite_matched_intervention_effect_proven)
    o.abstention_reason = 1;
  else if (!o.every_cell_aligned)
    o.abstention_reason = 2;
  else if (!o.every_cell_within_tolerance)
    o.abstention_reason = 3;
  if (o.abstention_reason) {
    o.status = 2;
    o.abstained = 1;
  } else {
    o.status = 1;
    o.calibrated = 1;
    o.finite_interventional_calibration_proven = 1;
  }
  wm_interventional_effect_prediction_calibration_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 156;
  s.status = o.status;
  s.accepted = 1;
  s.calibrated = o.calibrated;
  s.abstained = o.abstained;
  s.proposal_only = 1;
  s.abstention_reason = o.abstention_reason;
  s.required_cell_count = o.required_cell_count;
  s.supplied_cell_count = o.supplied_cell_count;
  s.aligned_cell_count = o.aligned_cell_count;
  s.within_tolerance_count = o.within_tolerance_count;
  s.exact_endpoint_roundtrip = o.exact_endpoint_roundtrip;
  s.exact_checked_rational_arithmetic = o.exact_checked_rational_arithmetic;
  s.every_cell_aligned = o.every_cell_aligned;
  s.every_cell_within_tolerance = o.every_cell_within_tolerance;
  s.finite_interventional_calibration_proven =
      o.finite_interventional_calibration_proven;
  s.calibration_id = o.calibration_id;
  s.intervention_audit_id = o.intervention_audit_id;
  s.action_descriptor_id = o.action_descriptor_id;
  s.reference_descriptor_id = o.reference_descriptor_id;
  s.correspondence_id = o.correspondence_id;
  *out = o;
  *summary = s;
  return 0;
}
