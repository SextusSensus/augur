#include "worldmodel_presealed_out_of_design_generalization_challenge.h"
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7, LIMIT = 16;
thread_local wm_presealed_out_of_design_generalization_challenge_certificate
    scratch;

bool zero(const void *p, size_t n) {
  const auto *b = static_cast<const unsigned char *>(p);
  for (size_t i = 0; i < n; ++i)
    if (b[i])
      return false;
  return true;
}
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a),
             y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
bool member(const uint64_t *values, uint32_t count, uint64_t value) {
  for (uint32_t i = 0; i < count; ++i)
    if (values[i] == value)
      return true;
  return false;
}
bool axis(const uint64_t *values, uint32_t count) {
  if (!count || count > LIMIT)
    return false;
  for (uint32_t i = 0; i < LIMIT; ++i) {
    if (i < count) {
      if (!values[i] || (i && values[i] <= values[i - 1]))
        return false;
    } else if (values[i])
      return false;
  }
  return true;
}
bool design_ok(const wm_presealed_factorial_benchmark_design &d) {
  return d.struct_size == sizeof(d) && d.abi_version == 165 &&
         d.proposal_only == 1 && d.design_revision && d.role == 1 &&
         !d.reserved0 && !d.reserved1 && !d.reserved2 && !d.reserved3 &&
         d.design_evidence_hash && d.design_id && d.design_provenance_hash &&
         d.sealing_identity && axis(d.task_ids, d.task_count) &&
         axis(d.regime_identities, d.regime_count) &&
         axis(d.embodiment_identities, d.embodiment_count);
}
bool coverage_ok(
    const wm_presealed_factorial_benchmark_design &d,
    const wm_presealed_factorial_benchmark_coverage_audit_certificate &c,
    const wm_presealed_factorial_benchmark_coverage_audit_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 165 || c.accepted != 1 ||
      c.status != 1 || !c.complete || c.abstained || c.abstention_reason ||
      !c.audit_revision || c.task_count != d.task_count ||
      c.regime_count != d.regime_count ||
      c.embodiment_count != d.embodiment_count || !c.expected_cell_count ||
      c.observed_endpoint_count != c.expected_cell_count ||
      c.verified_cell_count != c.expected_cell_count || !c.factorial_complete ||
      !c.audit_evidence_hash || !c.audit_id || !c.audit_provenance_hash ||
      !c.design_identity || c.design_id != d.design_id ||
      !c.manifest_identity || !c.suite_id || !c.suite_certificate_identity ||
      !c.suite_summary_identity || !c.sealing_identity ||
      c.real_world_representativeness_proven || c.axis_adequacy_proven ||
      c.unbounded_environment_coverage_proven ||
      c.general_robotics_competence_proven || c.future_performance_proven ||
      c.safety_proven || c.controller_authorized || c.runtime_active ||
      c.hardware_approved || c.execution_authorized || c.policy_authorized ||
      c.safety_authorized || c.reserved0 || c.reserved1)
    return false;
  if (s.struct_size != sizeof(s) || s.abi_version != 165 ||
      s.status != c.status || s.accepted != c.accepted ||
      s.complete != c.complete || s.abstained != c.abstained ||
      s.proposal_only != 1 || s.abstention_reason != c.abstention_reason ||
      s.task_count != c.task_count || s.regime_count != c.regime_count ||
      s.embodiment_count != c.embodiment_count ||
      s.expected_cell_count != c.expected_cell_count ||
      s.observed_endpoint_count != c.observed_endpoint_count ||
      s.verified_cell_count != c.verified_cell_count ||
      s.factorial_complete != c.factorial_complete ||
      s.suite_attained != c.suite_attained ||
      s.suite_valid_positive != c.suite_valid_positive ||
      s.suite_valid_negative != c.suite_valid_negative ||
      s.real_world_representativeness_proven || s.axis_adequacy_proven ||
      s.unbounded_environment_coverage_proven ||
      s.general_robotics_competence_proven || s.future_performance_proven ||
      s.execution_authorized || s.audit_id != c.audit_id ||
      s.design_id != c.design_id || s.suite_id != c.suite_id)
    return false;
  for (uint32_t i = 0; i < c.expected_cell_count; ++i) {
    const auto &x = c.cells[i];
    if (x.canonical_index != i ||
        x.valid_positive_result + x.valid_negative_result != 1 ||
        x.task_index >= d.task_count || x.regime_index >= d.regime_count ||
        x.embodiment_index >= d.embodiment_count ||
        x.task_id != d.task_ids[x.task_index] ||
        x.physical_regime_identity != d.regime_identities[x.regime_index] ||
        x.embodiment_identity != d.embodiment_identities[x.embodiment_index] ||
        !x.endpoint_id)
      return false;
  }
  return true;
}
bool suite_manifest_ok(const wm_presealed_acceptance_suite_manifest &m) {
  if (m.struct_size != sizeof(m) || m.abi_version != 164 ||
      m.proposal_only != 1 || !m.manifest_revision || m.role != 1 ||
      !m.endpoint_count || m.endpoint_count > LIMIT || m.reserved0 ||
      m.reserved1 || !m.manifest_evidence_hash || !m.suite_id ||
      !m.manifest_provenance_hash || !m.sealing_identity)
    return false;
  for (uint32_t i = 0; i < LIMIT; ++i) {
    const auto &x = m.endpoints[i];
    if (i >= m.endpoint_count) {
      if (!zero(&x, sizeof(x)))
        return false;
      continue;
    }
    if (x.canonical_index != i || x.role != 1 || x.reserved0 || x.reserved1 ||
        !x.endpoint_id || !x.task_id || !x.physical_regime_identity ||
        !x.embodiment_identity || !x.expected_join_certificate_identity ||
        !x.expected_join_summary_identity ||
        (i && x.endpoint_id <= m.endpoints[i - 1].endpoint_id))
      return false;
    for (uint32_t j = 0; j < i; ++j)
      if (x.expected_join_certificate_identity ==
              m.endpoints[j].expected_join_certificate_identity ||
          x.expected_join_summary_identity ==
              m.endpoints[j].expected_join_summary_identity)
        return false;
  }
  return true;
}
bool suite_ok(
    const wm_presealed_multi_endpoint_acceptance_suite_audit_certificate &c,
    const wm_presealed_multi_endpoint_acceptance_suite_audit_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 164 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.complete + c.abstained != 1 ||
      !c.audit_revision || !c.endpoint_count || c.endpoint_count > LIMIT ||
      !c.audit_id || !c.manifest_identity || !c.suite_id ||
      !c.sealing_identity || c.multiplicity_control_proven ||
      c.benchmark_representativeness_proven ||
      c.general_robotics_competence_proven || c.training_success_proven ||
      c.future_performance_proven || c.population_transport_proven ||
      c.universal_causal_identification_proven || c.safety_proven ||
      c.controller_authorized || c.runtime_active || c.hardware_approved ||
      c.execution_authorized || c.policy_authorized || c.safety_authorized ||
      c.reserved0 || c.reserved1)
    return false;
  if (s.struct_size != sizeof(s) || s.abi_version != 164 ||
      s.status != c.status || s.accepted != c.accepted ||
      s.complete != c.complete || s.abstained != c.abstained ||
      s.proposal_only != 1 || s.abstention_reason != c.abstention_reason ||
      s.endpoint_count != c.endpoint_count ||
      s.evaluated_endpoint_count != c.evaluated_endpoint_count ||
      s.positive_endpoint_count != c.positive_endpoint_count ||
      s.negative_endpoint_count != c.negative_endpoint_count ||
      s.failure_count != c.failure_count ||
      s.every_endpoint_present != c.every_endpoint_present ||
      s.canonical_endpoint_order != c.canonical_endpoint_order ||
      s.suite_attained != c.suite_attained ||
      s.valid_positive_suite != c.valid_positive_suite ||
      s.valid_negative_suite != c.valid_negative_suite ||
      s.multiplicity_control_proven || s.benchmark_representativeness_proven ||
      s.general_robotics_competence_proven || s.training_success_proven ||
      s.future_performance_proven || s.execution_authorized ||
      s.audit_id != c.audit_id || s.suite_id != c.suite_id ||
      s.manifest_identity != c.manifest_identity)
    return false;
  if (c.abstained)
    return c.status == 2 && c.abstention_reason >= 1 &&
           c.abstention_reason <= 2;
  if (c.status != 1 || c.abstention_reason || !c.every_endpoint_present ||
      !c.canonical_endpoint_order ||
      c.evaluated_endpoint_count != c.endpoint_count ||
      c.positive_endpoint_count + c.negative_endpoint_count !=
          c.endpoint_count ||
      c.failure_count != c.negative_endpoint_count ||
      c.valid_positive_suite + c.valid_negative_suite != 1 ||
      c.suite_attained != c.valid_positive_suite)
    return false;
  for (uint32_t i = 0; i < c.endpoint_count; ++i) {
    const auto &x = c.results[i];
    if (x.canonical_index != i || x.role != 1 ||
        x.valid_positive_result + x.valid_negative_result != 1 ||
        !x.endpoint_id || !x.task_id || !x.physical_regime_identity ||
        !x.embodiment_identity || !x.join_certificate_identity ||
        !x.join_summary_identity || !x.join_id)
      return false;
  }
  return true;
}
bool challenge_manifest_ok(const wm_presealed_held_out_challenge_manifest &m) {
  if (m.struct_size != sizeof(m) || m.abi_version != 166 ||
      m.proposal_only != 1 || !m.manifest_revision || m.role != 1 ||
      !m.endpoint_count || m.endpoint_count > LIMIT || m.reserved0 ||
      m.reserved1 || !m.manifest_evidence_hash || !m.challenge_id ||
      !m.manifest_provenance_hash || !m.sealing_identity)
    return false;
  for (uint32_t i = 0; i < LIMIT; ++i) {
    const auto &x = m.endpoints[i];
    if (i >= m.endpoint_count) {
      if (!zero(&x, sizeof(x)))
        return false;
      continue;
    }
    if (x.canonical_index != i || !x.novelty_mask || (x.novelty_mask & ~7u) ||
        x.reserved0 || x.reserved1 || !x.endpoint_id || !x.task_id ||
        !x.physical_regime_identity || !x.embodiment_identity ||
        !x.expected_join_certificate_identity ||
        !x.expected_join_summary_identity ||
        (i && x.endpoint_id <= m.endpoints[i - 1].endpoint_id))
      return false;
    for (uint32_t j = 0; j < i; ++j)
      if ((x.task_id == m.endpoints[j].task_id &&
           x.physical_regime_identity ==
               m.endpoints[j].physical_regime_identity &&
           x.embodiment_identity == m.endpoints[j].embodiment_identity) ||
          x.expected_join_certificate_identity ==
              m.endpoints[j].expected_join_certificate_identity ||
          x.expected_join_summary_identity ==
              m.endpoints[j].expected_join_summary_identity)
        return false;
  }
  return true;
}
void summary_from(
    const wm_presealed_out_of_design_generalization_challenge_certificate &c,
    wm_presealed_out_of_design_generalization_challenge_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 166;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.endpoint_count = c.endpoint_count;
  s.evaluated_endpoint_count = c.evaluated_endpoint_count;
  s.positive_count = c.positive_count;
  s.negative_count = c.negative_count;
  s.failure_count = c.failure_count;
  s.disjoint_from_factorial_design = c.disjoint_from_factorial_design;
  s.novelty_labels_exact = c.novelty_labels_exact;
  s.held_out_attained = c.held_out_attained;
  s.valid_positive_challenge = c.valid_positive_challenge;
  s.valid_negative_challenge = c.valid_negative_challenge;
  s.distribution_generalization_proven = c.distribution_generalization_proven;
  s.representative_challenges_proven = c.representative_challenges_proven;
  s.environmental_sufficiency_proven = c.environmental_sufficiency_proven;
  s.general_robotics_competence_proven = c.general_robotics_competence_proven;
  s.safety_proven = c.safety_proven;
  s.execution_authorized = c.execution_authorized;
  s.audit_id = c.audit_id;
  s.design_id = c.design_id;
  s.challenge_id = c.challenge_id;
}
} // namespace

extern "C" uint32_t wm_audit_presealed_out_of_design_generalization_challenge(
    const wm_presealed_out_of_design_generalization_challenge_request *r,
    wm_presealed_out_of_design_generalization_challenge_certificate *out,
    wm_presealed_out_of_design_generalization_challenge_summary *summary) {
  if (!r || !out || !summary || !r->design || !r->coverage_certificate ||
      !r->coverage_summary || !r->challenge_manifest ||
      !r->challenge_suite_manifest || !r->challenge_suite_certificate ||
      !r->challenge_suite_summary)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 166 ||
      r->proposal_only != 1 || !r->audit_revision ||
      !r->certificate_endpoint_capacity ||
      r->certificate_endpoint_capacity > LIMIT || r->reserved0 ||
      r->reserved1 || r->reserved2 || !r->audit_evidence_hash || !r->audit_id ||
      !r->audit_provenance_hash || !r->expected_design_identity ||
      !r->expected_coverage_certificate_identity ||
      !r->expected_coverage_summary_identity ||
      !r->expected_challenge_manifest_identity ||
      !r->expected_challenge_suite_manifest_identity ||
      !r->expected_challenge_suite_certificate_identity ||
      !r->expected_challenge_suite_summary_identity)
    return INVALID;
  const void *inputs[] = {r,
                          r->design,
                          r->coverage_certificate,
                          r->coverage_summary,
                          r->challenge_manifest,
                          r->challenge_suite_manifest,
                          r->challenge_suite_certificate,
                          r->challenge_suite_summary};
  const size_t sizes[] = {sizeof(*r),
                          sizeof(*r->design),
                          sizeof(*r->coverage_certificate),
                          sizeof(*r->coverage_summary),
                          sizeof(*r->challenge_manifest),
                          sizeof(*r->challenge_suite_manifest),
                          sizeof(*r->challenge_suite_certificate),
                          sizeof(*r->challenge_suite_summary)};
  if (overlaps(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (uint32_t i = 0; i < 8; ++i)
    if (overlaps(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlaps(summary, sizeof(*summary), inputs[i], sizes[i]))
      return ALIAS;
  const auto &d = *r->design;
  const auto &cov = *r->coverage_certificate;
  const auto &covs = *r->coverage_summary;
  const auto &m = *r->challenge_manifest;
  const auto &sm = *r->challenge_suite_manifest;
  const auto &sc = *r->challenge_suite_certificate;
  const auto &ss = *r->challenge_suite_summary;
  if (!design_ok(d) || !coverage_ok(d, cov, covs) ||
      !challenge_manifest_ok(m) || !suite_manifest_ok(sm) || !suite_ok(sc, ss))
    return INVALID;
  const uint64_t did = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&d), sizeof(d));
  const uint64_t cid = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&cov), sizeof(cov));
  const uint64_t csid = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&covs), sizeof(covs));
  const uint64_t mid = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&m), sizeof(m));
  const uint64_t smid = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&sm), sizeof(sm));
  const uint64_t scid = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&sc), sizeof(sc));
  const uint64_t ssid = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&ss), sizeof(ss));
  if (!did || !cid || !csid || !mid || !smid || !scid || !ssid ||
      did != r->expected_design_identity ||
      cid != r->expected_coverage_certificate_identity ||
      csid != r->expected_coverage_summary_identity ||
      mid != r->expected_challenge_manifest_identity ||
      smid != r->expected_challenge_suite_manifest_identity ||
      scid != r->expected_challenge_suite_certificate_identity ||
      ssid != r->expected_challenge_suite_summary_identity ||
      cov.design_identity != did || smid == cov.manifest_identity ||
      scid == cov.suite_certificate_identity || sc.manifest_identity != smid ||
      sc.suite_id != sm.suite_id || sm.endpoint_count != m.endpoint_count ||
      sc.endpoint_count != m.endpoint_count)
    return INVALID;
  for (uint32_t i = 0; i < m.endpoint_count; ++i)
    for (uint32_t j = 0; j < cov.expected_cell_count; ++j)
      if (m.endpoints[i].endpoint_id == cov.cells[j].endpoint_id)
        return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 166;
  c.accepted = 1;
  c.audit_revision = r->audit_revision;
  c.endpoint_count = m.endpoint_count;
  c.audit_evidence_hash = r->audit_evidence_hash;
  c.audit_id = r->audit_id;
  c.audit_provenance_hash = r->audit_provenance_hash;
  c.design_identity = did;
  c.design_id = d.design_id;
  c.coverage_certificate_identity = cid;
  c.challenge_manifest_identity = mid;
  c.challenge_id = m.challenge_id;
  c.challenge_suite_manifest_identity = smid;
  c.challenge_suite_certificate_identity = scid;
  c.challenge_suite_summary_identity = ssid;
  c.sealing_identity = m.sealing_identity;
  if (m.endpoint_count > r->certificate_endpoint_capacity)
    c.abstention_reason = WM_HELD_OUT_CHALLENGE_ABSTAIN_CAPACITY;
  else if (sc.abstained)
    c.abstention_reason = WM_HELD_OUT_CHALLENGE_ABSTAIN_SUITE_UNAVAILABLE;
  else {
    for (uint32_t i = 0; i < m.endpoint_count; ++i) {
      const auto &x = m.endpoints[i];
      const auto &y = sm.endpoints[i];
      const auto &z = sc.results[i];
      uint32_t mask = 0;
      if (!member(d.task_ids, d.task_count, x.task_id))
        mask |= 1;
      if (!member(d.regime_identities, d.regime_count,
                  x.physical_regime_identity))
        mask |= 2;
      if (!member(d.embodiment_identities, d.embodiment_count,
                  x.embodiment_identity))
        mask |= 4;
      if (!mask || mask != x.novelty_mask || y.canonical_index != i ||
          y.endpoint_id != x.endpoint_id || y.task_id != x.task_id ||
          y.physical_regime_identity != x.physical_regime_identity ||
          y.embodiment_identity != x.embodiment_identity ||
          y.expected_join_certificate_identity !=
              x.expected_join_certificate_identity ||
          y.expected_join_summary_identity !=
              x.expected_join_summary_identity ||
          z.endpoint_id != x.endpoint_id || z.task_id != x.task_id ||
          z.physical_regime_identity != x.physical_regime_identity ||
          z.embodiment_identity != x.embodiment_identity)
        return INVALID;
      auto &q = c.results[i];
      q.canonical_index = i;
      q.novelty_mask = mask;
      q.valid_positive_result = z.valid_positive_result;
      q.valid_negative_result = z.valid_negative_result;
      q.endpoint_id = x.endpoint_id;
      q.task_id = x.task_id;
      q.physical_regime_identity = x.physical_regime_identity;
      q.embodiment_identity = x.embodiment_identity;
      if (q.valid_positive_result)
        ++c.positive_count;
      else
        c.failure_indices[c.failure_count++] = i;
      ++c.evaluated_endpoint_count;
    }
    c.negative_count = c.failure_count;
    c.disjoint_from_factorial_design = 1;
    c.novelty_labels_exact = 1;
    c.held_out_attained = sc.suite_attained;
    c.valid_positive_challenge = sc.valid_positive_suite;
    c.valid_negative_challenge = sc.valid_negative_suite;
  }
  if (c.abstention_reason) {
    c.status = 2;
    c.abstained = 1;
  } else {
    c.status = 1;
    c.complete = 1;
  }
  wm_presealed_out_of_design_generalization_challenge_summary local{};
  summary_from(c, local);
  *out = c;
  *summary = local;
  return 0;
}
