#include "worldmodel_presealed_novelty_source_lineage_audit.h"
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_presealed_novelty_source_lineage_audit_certificate scratch;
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
uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool challenge_ok(
    const wm_presealed_out_of_design_generalization_challenge_certificate &c,
    const wm_presealed_out_of_design_generalization_challenge_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 166 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.complete + c.abstained != 1 ||
      !c.audit_revision || !c.endpoint_count || c.endpoint_count > 16 ||
      !c.audit_id || !c.challenge_id || !c.design_identity ||
      !c.challenge_manifest_identity || !c.sealing_identity ||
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
      c.failure_count != c.negative_count)
    return false;
  for (uint32_t i = 0; i < c.endpoint_count; ++i) {
    const auto &x = c.results[i];
    if (x.canonical_index != i || !x.novelty_mask || x.novelty_mask > 7 ||
        x.valid_positive_result + x.valid_negative_result != 1 ||
        !x.endpoint_id)
      return false;
  }
  return true;
}
bool replication_ok(
    const wm_presealed_novelty_stratified_replication_audit_certificate &c,
    const wm_presealed_novelty_stratified_replication_audit_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 167 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.complete + c.abstained != 1 ||
      !c.audit_revision || !c.stratum_count || c.stratum_count > 7 ||
      !c.audit_id || !c.challenge_certificate_identity || !c.challenge_id ||
      !c.plan_identity || !c.plan_id || !c.sealing_identity ||
      c.bernoulli_sampling_proven || c.independence_proven ||
      c.identically_distributed_proven ||
      c.novelty_population_representativeness_proven ||
      c.arbitrary_environment_generalization_proven ||
      c.general_robotics_competence_proven || c.safety_proven ||
      c.controller_authorized || c.runtime_active || c.hardware_approved ||
      c.execution_authorized || c.policy_authorized || c.safety_authorized ||
      c.reserved0 || c.reserved1)
    return false;
  if (s.struct_size != sizeof(s) || s.abi_version != 167 ||
      s.status != c.status || s.accepted != c.accepted ||
      s.complete != c.complete || s.abstained != c.abstained ||
      s.proposal_only != 1 || s.abstention_reason != c.abstention_reason ||
      s.stratum_count != c.stratum_count ||
      s.evaluated_stratum_count != c.evaluated_stratum_count ||
      s.attained_stratum_count != c.attained_stratum_count ||
      s.failed_stratum_count != c.failed_stratum_count ||
      s.every_endpoint_stratified != c.every_endpoint_stratified ||
      s.replication_requirements_met != c.replication_requirements_met ||
      s.exact_integer_boundaries_bound != c.exact_integer_boundaries_bound ||
      s.family_error_budget_valid != c.family_error_budget_valid ||
      s.family_attained != c.family_attained ||
      s.valid_positive_family != c.valid_positive_family ||
      s.valid_negative_family != c.valid_negative_family ||
      s.bernoulli_sampling_proven || s.independence_proven ||
      s.identically_distributed_proven ||
      s.novelty_population_representativeness_proven ||
      s.arbitrary_environment_generalization_proven ||
      s.general_robotics_competence_proven || s.safety_proven ||
      s.execution_authorized || s.audit_id != c.audit_id ||
      s.challenge_id != c.challenge_id || s.plan_id != c.plan_id)
    return false;
  if (c.abstained)
    return c.status == 2 && c.abstention_reason >= 1 &&
           c.abstention_reason <= 2;
  if (c.status != 1 || c.abstention_reason ||
      c.evaluated_stratum_count != c.stratum_count ||
      !c.every_endpoint_stratified || !c.replication_requirements_met ||
      !c.exact_integer_boundaries_bound || !c.family_error_budget_valid ||
      c.attained_stratum_count + c.failed_stratum_count != c.stratum_count)
    return false;
  for (uint32_t i = 0; i < c.stratum_count; ++i) {
    const auto &x = c.results[i];
    if (x.canonical_index != i || !x.novelty_mask || x.novelty_mask > 7 ||
        !x.observed_count ||
        x.positive_count + x.negative_count != x.observed_count)
      return false;
  }
  return true;
}
bool manifest_ok(const wm_presealed_novelty_source_lineage_manifest &m) {
  if (m.struct_size != sizeof(m) || m.abi_version != 168 ||
      m.proposal_only != 1 || !m.manifest_revision || m.role != 1 ||
      !m.endpoint_count || m.endpoint_count > 16 || m.reserved0 ||
      m.reserved1 || !m.manifest_evidence_hash || !m.manifest_id ||
      !m.manifest_provenance_hash || !m.sealing_identity)
    return false;
  for (uint32_t i = 0; i < 16; ++i) {
    const auto &x = m.rows[i];
    if (i >= m.endpoint_count) {
      if (!zero(&x, sizeof(x)))
        return false;
      continue;
    }
    if (x.canonical_index != i || !x.novelty_mask || x.novelty_mask > 7 ||
        x.reserved0 || x.reserved1 || !x.endpoint_id || !x.source_domain_id ||
        !x.acquisition_session_id || !x.generator_seed_id ||
        !x.parent_dataset_id || !x.embodiment_instance_id ||
        !x.source_attestation_identity)
      return false;
    for (uint32_t j = 0; j < i; ++j)
      if (x.endpoint_id == m.rows[j].endpoint_id ||
          x.source_attestation_identity ==
              m.rows[j].source_attestation_identity)
        return false;
  }
  return true;
}
bool plan_ok(const wm_presealed_novelty_source_diversity_plan &p) {
  if (p.struct_size != sizeof(p) || p.abi_version != 168 ||
      p.proposal_only != 1 || !p.plan_revision || p.role != 1 ||
      !p.stratum_count || p.stratum_count > 7 || p.reserved0 || p.reserved1 ||
      !p.plan_evidence_hash || !p.plan_id || !p.plan_provenance_hash ||
      !p.sealing_identity)
    return false;
  for (uint32_t i = 0; i < 7; ++i) {
    const auto &x = p.strata[i];
    if (i >= p.stratum_count) {
      if (!zero(&x, sizeof(x)))
        return false;
      continue;
    }
    if (x.canonical_index != i || !x.novelty_mask || x.novelty_mask > 7 ||
        !x.minimum_distinct_domains || !x.minimum_distinct_sessions ||
        x.allow_repeated_seeds > 1 || x.allow_repeated_parents > 1 ||
        x.allow_repeated_embodiment_instances > 1 || x.reserved0 ||
        (i && x.novelty_mask <= p.strata[i - 1].novelty_mask))
      return false;
  }
  return true;
}
template <typename F>
uint32_t distinct(const wm_presealed_novelty_source_lineage_manifest &m,
                  uint32_t mask, F f, uint32_t &maxmult, uint32_t &repeats) {
  uint32_t d = 0;
  maxmult = 0;
  repeats = 0;
  for (uint32_t i = 0; i < m.endpoint_count; ++i)
    if (m.rows[i].novelty_mask == mask) {
      bool prior = false;
      for (uint32_t j = 0; j < i; ++j)
        if (m.rows[j].novelty_mask == mask && f(m.rows[j]) == f(m.rows[i]))
          prior = true;
      if (prior) {
        ++repeats;
        continue;
      }
      ++d;
      uint32_t mult = 0;
      for (uint32_t j = 0; j < m.endpoint_count; ++j)
        if (m.rows[j].novelty_mask == mask && f(m.rows[j]) == f(m.rows[i]))
          ++mult;
      if (mult > maxmult)
        maxmult = mult;
    }
  return d;
}
void fill(const wm_presealed_novelty_source_lineage_audit_certificate &c,
          wm_presealed_novelty_source_lineage_audit_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 168;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.endpoint_count = c.endpoint_count;
  s.stratum_count = c.stratum_count;
  s.evaluated_stratum_count = c.evaluated_stratum_count;
  s.attained_stratum_count = c.attained_stratum_count;
  s.failed_stratum_count = c.failed_stratum_count;
  s.every_endpoint_lineage_bound = c.every_endpoint_lineage_bound;
  s.canonical_lineage_order = c.canonical_lineage_order;
  s.source_multiplicities_exposed = c.source_multiplicities_exposed;
  s.diversity_family_attained = c.diversity_family_attained;
  s.valid_positive_diversity_family = c.valid_positive_diversity_family;
  s.valid_negative_diversity_family = c.valid_negative_diversity_family;
  s.source_identity_authenticity_proven = c.source_identity_authenticity_proven;
  s.stochastic_independence_proven = c.stochastic_independence_proven;
  s.identically_distributed_proven = c.identically_distributed_proven;
  s.source_representativeness_proven = c.source_representativeness_proven;
  s.arbitrary_environment_generalization_proven =
      c.arbitrary_environment_generalization_proven;
  s.general_robotics_competence_proven = c.general_robotics_competence_proven;
  s.safety_proven = c.safety_proven;
  s.execution_authorized = c.execution_authorized;
  s.audit_id = c.audit_id;
  s.challenge_id = c.challenge_id;
  s.replication_audit_id = c.replication_audit_id;
  s.manifest_id = c.manifest_id;
  s.plan_id = c.plan_id;
}
} // namespace
extern "C" uint32_t wm_audit_presealed_novelty_source_lineage(
    const wm_presealed_novelty_source_lineage_audit_request *r,
    wm_presealed_novelty_source_lineage_audit_certificate *out,
    wm_presealed_novelty_source_lineage_audit_summary *summary) {
  if (!r || !out || !summary || !r->challenge_certificate ||
      !r->challenge_summary || !r->replication_certificate ||
      !r->replication_summary || !r->manifest || !r->plan)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 168 ||
      r->proposal_only != 1 || !r->audit_revision ||
      !r->certificate_stratum_capacity || r->certificate_stratum_capacity > 7 ||
      r->reserved0 || r->reserved1 || r->reserved2 || !r->audit_evidence_hash ||
      !r->audit_id || !r->audit_provenance_hash ||
      !r->expected_challenge_certificate_identity ||
      !r->expected_challenge_summary_identity ||
      !r->expected_replication_certificate_identity ||
      !r->expected_replication_summary_identity ||
      !r->expected_manifest_identity || !r->expected_plan_identity)
    return INVALID;
  const void *in[] = {r,
                      r->challenge_certificate,
                      r->challenge_summary,
                      r->replication_certificate,
                      r->replication_summary,
                      r->manifest,
                      r->plan};
  const size_t sz[] = {sizeof(*r),
                       sizeof(*r->challenge_certificate),
                       sizeof(*r->challenge_summary),
                       sizeof(*r->replication_certificate),
                       sizeof(*r->replication_summary),
                       sizeof(*r->manifest),
                       sizeof(*r->plan)};
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (uint32_t i = 0; i < 7; ++i)
    if (overlap(out, sizeof(*out), in[i], sz[i]) ||
        overlap(summary, sizeof(*summary), in[i], sz[i]))
      return ALIAS;
  const auto &ch = *r->challenge_certificate;
  const auto &chs = *r->challenge_summary;
  const auto &rep = *r->replication_certificate;
  const auto &reps = *r->replication_summary;
  const auto &m = *r->manifest;
  const auto &p = *r->plan;
  if (!challenge_ok(ch, chs) || !replication_ok(rep, reps) || !manifest_ok(m) ||
      !plan_ok(p))
    return INVALID;
  const uint64_t chi = cid(&ch, sizeof(ch)), chsi = cid(&chs, sizeof(chs)),
                 ri = cid(&rep, sizeof(rep)), rsi = cid(&reps, sizeof(reps)),
                 mi = cid(&m, sizeof(m)), pi = cid(&p, sizeof(p));
  if (!chi || !chsi || !ri || !rsi || !mi || !pi ||
      chi != r->expected_challenge_certificate_identity ||
      chsi != r->expected_challenge_summary_identity ||
      ri != r->expected_replication_certificate_identity ||
      rsi != r->expected_replication_summary_identity ||
      mi != r->expected_manifest_identity || pi != r->expected_plan_identity ||
      rep.challenge_certificate_identity != chi ||
      rep.challenge_id != ch.challenge_id ||
      rep.stratum_count != p.stratum_count ||
      m.endpoint_count != ch.endpoint_count)
    return INVALID;
  if (rep.complete)
    for (uint32_t i = 0; i < p.stratum_count; ++i)
      if (p.strata[i].novelty_mask != rep.results[i].novelty_mask)
        return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 168;
  c.accepted = 1;
  c.audit_revision = r->audit_revision;
  c.endpoint_count = m.endpoint_count;
  c.stratum_count = p.stratum_count;
  c.audit_evidence_hash = r->audit_evidence_hash;
  c.audit_id = r->audit_id;
  c.audit_provenance_hash = r->audit_provenance_hash;
  c.challenge_certificate_identity = chi;
  c.challenge_id = ch.challenge_id;
  c.replication_certificate_identity = ri;
  c.replication_audit_id = rep.audit_id;
  c.manifest_identity = mi;
  c.manifest_id = m.manifest_id;
  c.plan_identity = pi;
  c.plan_id = p.plan_id;
  c.sealing_identity = m.sealing_identity;
  if (p.stratum_count > r->certificate_stratum_capacity)
    c.abstention_reason = 2;
  else if (ch.abstained || rep.abstained)
    c.abstention_reason = 1;
  else {
    for (uint32_t i = 0; i < m.endpoint_count; ++i)
      if (m.rows[i].endpoint_id != ch.results[i].endpoint_id ||
          m.rows[i].novelty_mask != ch.results[i].novelty_mask)
        return INVALID;
    uint32_t assigned = 0;
    for (uint32_t i = 0; i < p.stratum_count; ++i) {
      const auto &pr = p.strata[i];
      auto &x = c.results[i];
      x.canonical_index = i;
      x.novelty_mask = pr.novelty_mask;
      uint32_t unused = 0;
      x.distinct_domain_count = distinct(
          m, pr.novelty_mask, [](const auto &a) { return a.source_domain_id; },
          x.max_domain_multiplicity, unused);
      x.distinct_session_count = distinct(
          m, pr.novelty_mask,
          [](const auto &a) { return a.acquisition_session_id; },
          x.max_session_multiplicity, unused);
      uint32_t maxjunk = 0;
      x.endpoint_count = 0;
      for (uint32_t j = 0; j < m.endpoint_count; ++j)
        if (m.rows[j].novelty_mask == pr.novelty_mask)
          ++x.endpoint_count;
      distinct(
          m, pr.novelty_mask, [](const auto &a) { return a.generator_seed_id; },
          maxjunk, x.repeated_seed_count);
      distinct(
          m, pr.novelty_mask, [](const auto &a) { return a.parent_dataset_id; },
          maxjunk, x.repeated_parent_count);
      distinct(
          m, pr.novelty_mask,
          [](const auto &a) { return a.embodiment_instance_id; }, maxjunk,
          x.repeated_embodiment_instance_count);
      if (x.endpoint_count != rep.results[i].observed_count)
        return INVALID;
      assigned += x.endpoint_count;
      x.domain_requirement_met =
          x.distinct_domain_count >= pr.minimum_distinct_domains;
      x.session_requirement_met =
          x.distinct_session_count >= pr.minimum_distinct_sessions;
      x.dependence_policy_met =
          (pr.allow_repeated_seeds || !x.repeated_seed_count) &&
          (pr.allow_repeated_parents || !x.repeated_parent_count) &&
          (pr.allow_repeated_embodiment_instances ||
           !x.repeated_embodiment_instance_count);
      x.diversity_attained = x.domain_requirement_met &&
                             x.session_requirement_met &&
                             x.dependence_policy_met;
      ++c.evaluated_stratum_count;
      if (x.diversity_attained)
        ++c.attained_stratum_count;
      else
        c.failure_indices[c.failed_stratum_count++] = i;
    }
    if (assigned != m.endpoint_count)
      return INVALID;
    c.every_endpoint_lineage_bound = 1;
    c.canonical_lineage_order = 1;
    c.source_multiplicities_exposed = 1;
    c.diversity_family_attained = c.failed_stratum_count == 0;
    c.valid_positive_diversity_family = c.diversity_family_attained;
    c.valid_negative_diversity_family = !c.diversity_family_attained;
  }
  if (c.abstention_reason) {
    c.status = 2;
    c.abstained = 1;
  } else {
    c.status = 1;
    c.complete = 1;
  }
  wm_presealed_novelty_source_lineage_audit_summary local{};
  fill(c, local);
  *out = c;
  *summary = local;
  return 0;
}
