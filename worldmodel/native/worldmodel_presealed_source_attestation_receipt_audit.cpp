#include "worldmodel_presealed_source_attestation_receipt_audit.h"
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_presealed_source_attestation_receipt_audit_certificate scratch;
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
uint64_t id(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
uint64_t
receipt_content_id(const wm_presealed_source_attestation_receipt_row &r) {
  return id(&r, offsetof(wm_presealed_source_attestation_receipt_row,
                         expected_verification_certificate_identity));
}
bool source_manifest_ok(const wm_presealed_novelty_source_lineage_manifest &m) {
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
bool lineage_ok(const wm_presealed_novelty_source_lineage_audit_certificate &c,
                const wm_presealed_novelty_source_lineage_audit_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 168 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.complete + c.abstained != 1 ||
      !c.audit_revision || !c.endpoint_count || c.endpoint_count > 16 ||
      !c.stratum_count || c.stratum_count > 7 || !c.audit_id ||
      !c.challenge_id || !c.manifest_identity || !c.manifest_id ||
      !c.plan_identity || !c.plan_id || !c.sealing_identity ||
      c.source_identity_authenticity_proven ||
      c.stochastic_independence_proven || c.identically_distributed_proven ||
      c.source_representativeness_proven ||
      c.arbitrary_environment_generalization_proven ||
      c.general_robotics_competence_proven || c.safety_proven ||
      c.controller_authorized || c.runtime_active || c.hardware_approved ||
      c.execution_authorized || c.policy_authorized || c.safety_authorized ||
      c.reserved0 || c.reserved1)
    return false;
  if (s.struct_size != sizeof(s) || s.abi_version != 168 ||
      s.status != c.status || s.accepted != c.accepted ||
      s.complete != c.complete || s.abstained != c.abstained ||
      s.proposal_only != 1 || s.abstention_reason != c.abstention_reason ||
      s.endpoint_count != c.endpoint_count ||
      s.stratum_count != c.stratum_count ||
      s.evaluated_stratum_count != c.evaluated_stratum_count ||
      s.attained_stratum_count != c.attained_stratum_count ||
      s.failed_stratum_count != c.failed_stratum_count ||
      s.every_endpoint_lineage_bound != c.every_endpoint_lineage_bound ||
      s.canonical_lineage_order != c.canonical_lineage_order ||
      s.source_multiplicities_exposed != c.source_multiplicities_exposed ||
      s.diversity_family_attained != c.diversity_family_attained ||
      s.valid_positive_diversity_family != c.valid_positive_diversity_family ||
      s.valid_negative_diversity_family != c.valid_negative_diversity_family ||
      s.source_identity_authenticity_proven ||
      s.stochastic_independence_proven || s.identically_distributed_proven ||
      s.source_representativeness_proven ||
      s.arbitrary_environment_generalization_proven ||
      s.general_robotics_competence_proven || s.safety_proven ||
      s.execution_authorized || s.audit_id != c.audit_id ||
      s.challenge_id != c.challenge_id ||
      s.replication_audit_id != c.replication_audit_id ||
      s.manifest_id != c.manifest_id || s.plan_id != c.plan_id)
    return false;
  if (c.abstained)
    return c.status == 2 && c.abstention_reason >= 1 &&
           c.abstention_reason <= 2;
  return c.status == 1 && !c.abstention_reason &&
         c.evaluated_stratum_count == c.stratum_count &&
         c.every_endpoint_lineage_bound && c.canonical_lineage_order &&
         c.source_multiplicities_exposed;
}
bool registry_ok(const wm_presealed_source_trust_registry &r) {
  if (r.struct_size != sizeof(r) || r.abi_version != 169 ||
      r.proposal_only != 1 || !r.registry_revision || !r.entity_count ||
      r.entity_count > 16 || r.reserved0 || r.reserved1 || r.reserved2 ||
      !r.registry_evidence_hash || !r.registry_id ||
      !r.registry_provenance_hash || !r.sealing_identity || !r.evaluation_time)
    return false;
  for (uint32_t i = 0; i < 16; ++i) {
    const auto &x = r.entities[i];
    if (i >= r.entity_count) {
      if (!zero(&x, sizeof(x)))
        return false;
      continue;
    }
    if (x.canonical_index != i || (x.role != 1 && x.role != 2) ||
        x.trusted > 1 || x.active > 1 || x.reserved0 || x.reserved1 ||
        x.reserved2 || x.reserved3 || !x.entity_id || !x.valid_from_time ||
        x.valid_until_time < x.valid_from_time || !x.authority_identity ||
        (i && x.entity_id <= r.entities[i - 1].entity_id))
      return false;
  }
  return true;
}
const wm_source_trust_entity *
entity(const wm_presealed_source_trust_registry &r, uint64_t eid,
       uint32_t role) {
  for (uint32_t i = 0; i < r.entity_count; ++i)
    if (r.entities[i].entity_id == eid && r.entities[i].role == role)
      return &r.entities[i];
  return nullptr;
}
bool receipts_ok(const wm_presealed_source_attestation_receipt_manifest &m) {
  if (m.struct_size != sizeof(m) || m.abi_version != 169 ||
      m.proposal_only != 1 || !m.manifest_revision || !m.endpoint_count ||
      m.endpoint_count > 16 || m.reserved0 || m.reserved1 || m.reserved2 ||
      !m.manifest_evidence_hash || !m.manifest_id ||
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
        x.verification_method != 1 || x.reserved0 || !x.receipt_id ||
        !x.issuer_id || !x.verifier_id || !x.subject_source_row_identity ||
        !x.verification_time || !x.valid_from_time ||
        x.valid_until_time < x.valid_from_time ||
        !x.expected_verification_certificate_identity ||
        !x.expected_verification_summary_identity)
      return false;
    for (uint32_t j = 0; j < i; ++j)
      if (x.receipt_id == m.rows[j].receipt_id ||
          x.subject_source_row_identity ==
              m.rows[j].subject_source_row_identity ||
          x.expected_verification_certificate_identity ==
              m.rows[j].expected_verification_certificate_identity ||
          x.expected_verification_summary_identity ==
              m.rows[j].expected_verification_summary_identity)
        return false;
  }
  return true;
}
bool verification_ok(const wm_source_receipt_verification_certificate &c,
                     const wm_source_receipt_verification_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 169 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.complete + c.abstained != 1 ||
      c.verification_method != 1 || c.signature_checked > 1 ||
      c.validity_checked > 1 ||
      c.verification_positive + c.verification_negative !=
          (c.complete ? 1u : 0u) ||
      !c.verification_id || !c.receipt_identity || !c.receipt_id ||
      !c.issuer_id || !c.verifier_id || !c.subject_source_row_identity ||
      !c.verification_time || !c.valid_from_time ||
      c.valid_until_time < c.valid_from_time || !c.sealing_identity ||
      c.objective_physical_truth_proven || c.stochastic_independence_proven ||
      c.source_representativeness_proven || c.safety_proven ||
      c.execution_authorized || c.reserved0 || c.reserved1)
    return false;
  if (s.struct_size != sizeof(s) || s.abi_version != 169 ||
      s.status != c.status || s.accepted != c.accepted ||
      s.complete != c.complete || s.abstained != c.abstained ||
      s.verification_positive != c.verification_positive ||
      s.verification_negative != c.verification_negative ||
      s.abstention_reason != c.abstention_reason ||
      s.objective_physical_truth_proven || s.stochastic_independence_proven ||
      s.source_representativeness_proven || s.safety_proven ||
      s.execution_authorized || s.verification_id != c.verification_id ||
      s.receipt_id != c.receipt_id || s.issuer_id != c.issuer_id ||
      s.verifier_id != c.verifier_id)
    return false;
  if (c.abstained)
    return c.status == 2 && c.abstention_reason;
  return c.status == 1 && !c.abstention_reason && c.signature_checked &&
         c.validity_checked;
}
void fill(const wm_presealed_source_attestation_receipt_audit_certificate &c,
          wm_presealed_source_attestation_receipt_audit_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 169;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.endpoint_count = c.endpoint_count;
  s.evaluated_endpoint_count = c.evaluated_endpoint_count;
  s.authenticated_endpoint_count = c.authenticated_endpoint_count;
  s.unauthenticated_endpoint_count = c.unauthenticated_endpoint_count;
  s.stratum_count = c.stratum_count;
  s.authenticated_stratum_count = c.authenticated_stratum_count;
  s.failed_stratum_count = c.failed_stratum_count;
  s.every_source_row_receipted = c.every_source_row_receipted;
  s.registry_relative_authentication_complete =
      c.registry_relative_authentication_complete;
  s.authentication_family_attained = c.authentication_family_attained;
  s.valid_positive_authentication_family =
      c.valid_positive_authentication_family;
  s.valid_negative_authentication_family =
      c.valid_negative_authentication_family;
  s.objective_physical_truth_proven = c.objective_physical_truth_proven;
  s.stochastic_independence_proven = c.stochastic_independence_proven;
  s.source_representativeness_proven = c.source_representativeness_proven;
  s.arbitrary_environment_generalization_proven =
      c.arbitrary_environment_generalization_proven;
  s.general_robotics_competence_proven = c.general_robotics_competence_proven;
  s.safety_proven = c.safety_proven;
  s.execution_authorized = c.execution_authorized;
  s.audit_id = c.audit_id;
  s.lineage_audit_id = c.lineage_audit_id;
  s.source_manifest_id = c.source_manifest_id;
  s.registry_id = c.registry_id;
  s.receipt_manifest_id = c.receipt_manifest_id;
}
} // namespace
extern "C" uint32_t wm_audit_presealed_source_attestation_receipts(
    const wm_presealed_source_attestation_receipt_audit_request *r,
    wm_presealed_source_attestation_receipt_audit_certificate *out,
    wm_presealed_source_attestation_receipt_audit_summary *summary) {
  if (!r || !out || !summary || !r->lineage_certificate ||
      !r->lineage_summary || !r->source_manifest || !r->registry ||
      !r->receipt_manifest || !r->bindings)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 169 ||
      r->proposal_only != 1 || !r->audit_revision || !r->binding_count ||
      r->binding_count > 16 || !r->certificate_endpoint_capacity ||
      r->certificate_endpoint_capacity > 16 || r->reserved0 || r->reserved1 ||
      !r->audit_evidence_hash || !r->audit_id || !r->audit_provenance_hash ||
      !r->expected_lineage_certificate_identity ||
      !r->expected_lineage_summary_identity ||
      !r->expected_source_manifest_identity || !r->expected_registry_identity ||
      !r->expected_receipt_manifest_identity)
    return INVALID;
  const void *in[] = {r,
                      r->lineage_certificate,
                      r->lineage_summary,
                      r->source_manifest,
                      r->registry,
                      r->receipt_manifest,
                      r->bindings};
  const size_t sz[] = {sizeof(*r),
                       sizeof(*r->lineage_certificate),
                       sizeof(*r->lineage_summary),
                       sizeof(*r->source_manifest),
                       sizeof(*r->registry),
                       sizeof(*r->receipt_manifest),
                       sizeof(*r->bindings) * r->binding_count};
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (uint32_t i = 0; i < 7; ++i)
    if (overlap(out, sizeof(*out), in[i], sz[i]) ||
        overlap(summary, sizeof(*summary), in[i], sz[i]))
      return ALIAS;
  const auto &l = *r->lineage_certificate;
  const auto &ls = *r->lineage_summary;
  const auto &sm = *r->source_manifest;
  const auto &reg = *r->registry;
  const auto &rm = *r->receipt_manifest;
  if (!lineage_ok(l, ls) || !source_manifest_ok(sm) || !registry_ok(reg) ||
      !receipts_ok(rm) || r->binding_count != rm.endpoint_count ||
      sm.endpoint_count != rm.endpoint_count ||
      l.endpoint_count != rm.endpoint_count)
    return INVALID;
  const uint64_t li = id(&l, sizeof(l)), lsi = id(&ls, sizeof(ls)),
                 smi = id(&sm, sizeof(sm)), rgi = id(&reg, sizeof(reg)),
                 rmi = id(&rm, sizeof(rm));
  if (!li || !lsi || !smi || !rgi || !rmi ||
      li != r->expected_lineage_certificate_identity ||
      lsi != r->expected_lineage_summary_identity ||
      smi != r->expected_source_manifest_identity ||
      rgi != r->expected_registry_identity ||
      rmi != r->expected_receipt_manifest_identity ||
      l.manifest_identity != smi)
    return INVALID;
  bool unavailable = false;
  for (uint32_t i = 0; i < rm.endpoint_count; ++i) {
    const auto &b = r->bindings[i];
    if (!b.certificate || !b.summary)
      return INVALID;
    if (overlap(out, sizeof(*out), b.certificate, sizeof(*b.certificate)) ||
        overlap(out, sizeof(*out), b.summary, sizeof(*b.summary)) ||
        overlap(summary, sizeof(*summary), b.certificate,
                sizeof(*b.certificate)) ||
        overlap(summary, sizeof(*summary), b.summary, sizeof(*b.summary)))
      return ALIAS;
    if (!verification_ok(*b.certificate, *b.summary) ||
        id(b.certificate, sizeof(*b.certificate)) !=
            rm.rows[i].expected_verification_certificate_identity ||
        id(b.summary, sizeof(*b.summary)) !=
            rm.rows[i].expected_verification_summary_identity)
      return INVALID;
    const auto &x = rm.rows[i];
    const auto &c = *b.certificate;
    const uint64_t rowid = id(&sm.rows[i], sizeof(sm.rows[i])),
                   receiptid = receipt_content_id(x);
    if (!rowid || !receiptid || x.canonical_index != i ||
        x.novelty_mask != sm.rows[i].novelty_mask ||
        x.receipt_id != sm.rows[i].source_attestation_identity ||
        x.subject_source_row_identity != rowid ||
        c.receipt_identity != receiptid || c.receipt_id != x.receipt_id ||
        c.issuer_id != x.issuer_id || c.verifier_id != x.verifier_id ||
        c.subject_source_row_identity != x.subject_source_row_identity ||
        c.verification_time != x.verification_time ||
        c.valid_from_time != x.valid_from_time ||
        c.valid_until_time != x.valid_until_time)
      return INVALID;
    if (c.abstained)
      unavailable = true;
  }
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 169;
  c.accepted = 1;
  c.audit_revision = r->audit_revision;
  c.endpoint_count = rm.endpoint_count;
  c.stratum_count = l.stratum_count;
  c.audit_evidence_hash = r->audit_evidence_hash;
  c.audit_id = r->audit_id;
  c.audit_provenance_hash = r->audit_provenance_hash;
  c.lineage_certificate_identity = li;
  c.lineage_audit_id = l.audit_id;
  c.source_manifest_identity = smi;
  c.source_manifest_id = sm.manifest_id;
  c.registry_identity = rgi;
  c.registry_id = reg.registry_id;
  c.receipt_manifest_identity = rmi;
  c.receipt_manifest_id = rm.manifest_id;
  c.sealing_identity = rm.sealing_identity;
  if (rm.endpoint_count > r->certificate_endpoint_capacity)
    c.abstention_reason = 2;
  else if (l.abstained || unavailable)
    c.abstention_reason = 1;
  else {
    for (uint32_t i = 0; i < rm.endpoint_count; ++i) {
      const auto &x = rm.rows[i];
      const auto &v = *r->bindings[i].certificate;
      const auto *is = entity(reg, x.issuer_id, 1);
      const auto *ve = entity(reg, x.verifier_id, 2);
      auto &q = c.endpoint_results[i];
      q.canonical_index = i;
      q.novelty_mask = x.novelty_mask;
      q.issuer_registered = is != nullptr;
      q.issuer_trusted = is && is->trusted && is->active &&
                         reg.evaluation_time >= is->valid_from_time &&
                         reg.evaluation_time <= is->valid_until_time;
      q.verifier_registered = ve != nullptr;
      q.verifier_trusted = ve && ve->trusted && ve->active &&
                           reg.evaluation_time >= ve->valid_from_time &&
                           reg.evaluation_time <= ve->valid_until_time;
      q.receipt_current = reg.evaluation_time >= x.valid_from_time &&
                          reg.evaluation_time <= x.valid_until_time &&
                          x.verification_time >= x.valid_from_time &&
                          x.verification_time <= x.valid_until_time;
      q.verification_positive = v.verification_positive;
      q.authenticated = q.issuer_trusted && q.verifier_trusted &&
                        q.receipt_current && q.verification_positive;
      q.unauthenticated = !q.authenticated;
      q.receipt_id = x.receipt_id;
      q.issuer_id = x.issuer_id;
      q.verifier_id = x.verifier_id;
      q.source_attestation_identity = sm.rows[i].source_attestation_identity;
      if (q.authenticated)
        ++c.authenticated_endpoint_count;
      else
        c.failure_indices[c.unauthenticated_endpoint_count++] = i;
      ++c.evaluated_endpoint_count;
    }
    for (uint32_t i = 0; i < l.stratum_count; ++i) {
      auto &q = c.stratum_results[i];
      q.canonical_index = i;
      q.novelty_mask = l.results[i].novelty_mask;
      for (uint32_t j = 0; j < c.endpoint_count; ++j)
        if (c.endpoint_results[j].novelty_mask == q.novelty_mask) {
          ++q.endpoint_count;
          q.authenticated_count += c.endpoint_results[j].authenticated;
        }
      q.unauthenticated_count = q.endpoint_count - q.authenticated_count;
      q.all_authenticated = q.endpoint_count && q.unauthenticated_count == 0;
      if (q.all_authenticated)
        ++c.authenticated_stratum_count;
      else
        ++c.failed_stratum_count;
    }
    c.every_source_row_receipted = 1;
    c.registry_relative_authentication_complete = 1;
    c.authentication_family_attained = c.unauthenticated_endpoint_count == 0;
    c.valid_positive_authentication_family = c.authentication_family_attained;
    c.valid_negative_authentication_family = !c.authentication_family_attained;
  }
  if (c.abstention_reason) {
    c.status = 2;
    c.abstained = 1;
  } else {
    c.status = 1;
    c.complete = 1;
  }
  wm_presealed_source_attestation_receipt_audit_summary local{};
  fill(c, local);
  *out = c;
  *summary = local;
  return 0;
}
