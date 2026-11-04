#include "worldmodel_presealed_multi_endpoint_acceptance_suite_audit.h"
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1;
constexpr uint32_t ALIAS = 7;
thread_local wm_presealed_multi_endpoint_acceptance_suite_audit_certificate
    scratch;

bool zero_bytes(const void *pointer, size_t count) {
  const auto *bytes = static_cast<const unsigned char *>(pointer);
  for (size_t index = 0; index < count; ++index)
    if (bytes[index])
      return false;
  return true;
}

bool overlaps(const void *a, size_t a_size, const void *b, size_t b_size) {
  const auto a_start = reinterpret_cast<uintptr_t>(a);
  const auto b_start = reinterpret_cast<uintptr_t>(b);
  return a_start < b_start + b_size && b_start < a_start + a_size;
}

bool valid_join_summary(
    const wm_presealed_acceptance_boundary_attainment_join_certificate &c,
    const wm_presealed_acceptance_boundary_attainment_join_summary &s) {
  return s.struct_size == sizeof(s) && s.abi_version == 163 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.plan_row_index == c.plan_row_index &&
         s.replication_stratum_index == c.replication_stratum_index &&
         s.planned_trial_count == c.planned_trial_count &&
         s.minimum_covered_count == c.minimum_covered_count &&
         s.observed_trial_count == c.observed_trial_count &&
         s.observed_covered_count == c.observed_covered_count &&
         s.trial_count_match == c.trial_count_match &&
         s.boundary_attained == c.boundary_attained &&
         s.exact_test_passed == c.exact_test_passed &&
         s.boundary_and_test_agree == c.boundary_and_test_agree &&
         s.valid_positive_result == c.valid_positive_result &&
         s.valid_negative_result == c.valid_negative_result &&
         s.exact_integer_arithmetic == c.exact_integer_arithmetic &&
         !s.execution_authorized && s.join_id == c.join_id &&
         s.plan_id == c.plan_id &&
         s.planning_evaluation_id == c.planning_evaluation_id &&
         s.replication_id == c.replication_id &&
         s.floor_numerator == c.floor_numerator &&
         s.floor_denominator == c.floor_denominator &&
         s.delta_numerator == c.delta_numerator &&
         s.delta_denominator == c.delta_denominator;
}

bool valid_join(
    const wm_presealed_acceptance_boundary_attainment_join_certificate &c,
    const wm_presealed_acceptance_boundary_attainment_join_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 163 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.complete + c.abstained != 1 ||
      !c.join_revision || !c.join_id || !c.plan_identity || !c.plan_id ||
      !c.planning_certificate_identity || !c.planning_evaluation_id ||
      !c.planning_summary_identity || !c.replication_identity ||
      !c.replication_id || !c.replication_summary_identity ||
      !c.floor_numerator || !c.floor_denominator || !c.delta_numerator ||
      !c.delta_denominator || c.training_success_proven ||
      c.checkpoint_quality_proven || c.bernoulli_sampling_proven ||
      c.independence_proven || c.identically_distributed_proven ||
      c.population_representativeness_proven || c.future_coverage_proven ||
      c.population_transport_proven ||
      c.universal_causal_identification_proven ||
      c.dynamics_model_truth_proven || c.objective_validity_proven ||
      c.safety_proven || c.controller_authorized || c.runtime_active ||
      c.hardware_approved || c.execution_authorized || c.policy_authorized ||
      c.safety_authorized || c.reserved0 || c.reserved1 ||
      !valid_join_summary(c, s))
    return false;
  if (c.complete) {
    return c.status == 1 && !c.abstention_reason && c.trial_count_match &&
           c.exact_tail_computed && c.boundary_and_test_agree &&
           c.exact_integer_arithmetic &&
           c.valid_positive_result + c.valid_negative_result == 1 &&
           c.valid_positive_result == c.boundary_attained &&
           c.valid_positive_result == c.exact_test_passed;
  }
  return c.status == 2 && c.abstention_reason >= 1 && c.abstention_reason <= 3;
}

void fill_summary(
    const wm_presealed_multi_endpoint_acceptance_suite_audit_certificate &c,
    wm_presealed_multi_endpoint_acceptance_suite_audit_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 164;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.endpoint_count = c.endpoint_count;
  s.evaluated_endpoint_count = c.evaluated_endpoint_count;
  s.positive_endpoint_count = c.positive_endpoint_count;
  s.negative_endpoint_count = c.negative_endpoint_count;
  s.failure_count = c.failure_count;
  s.every_endpoint_present = c.every_endpoint_present;
  s.canonical_endpoint_order = c.canonical_endpoint_order;
  s.suite_attained = c.suite_attained;
  s.valid_positive_suite = c.valid_positive_suite;
  s.valid_negative_suite = c.valid_negative_suite;
  s.multiplicity_control_proven = c.multiplicity_control_proven;
  s.benchmark_representativeness_proven = c.benchmark_representativeness_proven;
  s.general_robotics_competence_proven = c.general_robotics_competence_proven;
  s.training_success_proven = c.training_success_proven;
  s.future_performance_proven = c.future_performance_proven;
  s.execution_authorized = c.execution_authorized;
  s.audit_id = c.audit_id;
  s.suite_id = c.suite_id;
  s.manifest_identity = c.manifest_identity;
}
} // namespace

extern "C" uint32_t wm_audit_presealed_multi_endpoint_acceptance_suite(
    const wm_presealed_multi_endpoint_acceptance_suite_audit_request *request,
    wm_presealed_multi_endpoint_acceptance_suite_audit_certificate *output,
    wm_presealed_multi_endpoint_acceptance_suite_audit_summary *summary) {
  if (!request || !output || !summary || !request->manifest ||
      !request->bindings)
    return INVALID;
  if (request->struct_size != sizeof(*request) || request->abi_version != 164 ||
      request->proposal_only != 1 || !request->audit_revision ||
      !request->binding_count || !request->certificate_endpoint_capacity ||
      request->certificate_endpoint_capacity >
          WM_MAX_ACCEPTANCE_SUITE_ENDPOINTS ||
      request->reserved0 || request->reserved1 ||
      !request->audit_evidence_hash || !request->audit_id ||
      !request->audit_provenance_hash || !request->expected_manifest_identity)
    return INVALID;
  if (overlaps(output, sizeof(*output), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(summary, sizeof(*summary), request, sizeof(*request)) ||
      overlaps(output, sizeof(*output), request->manifest,
               sizeof(*request->manifest)) ||
      overlaps(summary, sizeof(*summary), request->manifest,
               sizeof(*request->manifest)) ||
      overlaps(output, sizeof(*output), request->bindings,
               sizeof(*request->bindings) * request->binding_count) ||
      overlaps(summary, sizeof(*summary), request->bindings,
               sizeof(*request->bindings) * request->binding_count))
    return ALIAS;

  const auto &manifest = *request->manifest;
  if (manifest.struct_size != sizeof(manifest) || manifest.abi_version != 164 ||
      manifest.proposal_only != 1 || !manifest.manifest_revision ||
      manifest.role != WM_ACCEPTANCE_SUITE_REQUIRED_ONLY_ROLE ||
      !manifest.endpoint_count ||
      manifest.endpoint_count > WM_MAX_ACCEPTANCE_SUITE_ENDPOINTS ||
      request->binding_count != manifest.endpoint_count || manifest.reserved0 ||
      manifest.reserved1 || !manifest.manifest_evidence_hash ||
      !manifest.suite_id || !manifest.manifest_provenance_hash ||
      !manifest.sealing_identity)
    return INVALID;
  for (uint32_t index = 0; index < WM_MAX_ACCEPTANCE_SUITE_ENDPOINTS; ++index) {
    const auto &endpoint = manifest.endpoints[index];
    if (index >= manifest.endpoint_count) {
      if (!zero_bytes(&endpoint, sizeof(endpoint)))
        return INVALID;
      continue;
    }
    if (endpoint.canonical_index != index ||
        endpoint.role != WM_ACCEPTANCE_SUITE_REQUIRED_ENDPOINT_ROLE ||
        endpoint.reserved0 || endpoint.reserved1 || !endpoint.endpoint_id ||
        !endpoint.task_id || !endpoint.physical_regime_identity ||
        !endpoint.embodiment_identity ||
        !endpoint.expected_join_certificate_identity ||
        !endpoint.expected_join_summary_identity ||
        (index &&
         endpoint.endpoint_id <= manifest.endpoints[index - 1].endpoint_id))
      return INVALID;
    for (uint32_t prior = 0; prior < index; ++prior) {
      if (endpoint.expected_join_certificate_identity ==
              manifest.endpoints[prior].expected_join_certificate_identity ||
          endpoint.expected_join_summary_identity ==
              manifest.endpoints[prior].expected_join_summary_identity)
        return INVALID;
    }
  }
  const uint64_t manifest_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&manifest), sizeof(manifest));
  if (!manifest_identity ||
      manifest_identity != request->expected_manifest_identity)
    return INVALID;

  auto &certificate = scratch;
  std::memset(&certificate, 0, sizeof(certificate));
  certificate.struct_size = sizeof(certificate);
  certificate.abi_version = 164;
  certificate.accepted = 1;
  certificate.audit_revision = request->audit_revision;
  certificate.endpoint_count = manifest.endpoint_count;
  certificate.audit_evidence_hash = request->audit_evidence_hash;
  certificate.audit_id = request->audit_id;
  certificate.audit_provenance_hash = request->audit_provenance_hash;
  certificate.manifest_identity = manifest_identity;
  certificate.suite_id = manifest.suite_id;
  certificate.sealing_identity = manifest.sealing_identity;
  if (request->certificate_endpoint_capacity < manifest.endpoint_count) {
    certificate.abstention_reason =
        WM_ACCEPTANCE_SUITE_ABSTAIN_CERTIFICATE_CAPACITY;
  } else {
    for (uint32_t index = 0; index < manifest.endpoint_count; ++index) {
      const auto &binding = request->bindings[index];
      if (!binding.certificate || !binding.summary)
        return INVALID;
      if (overlaps(output, sizeof(*output), binding.certificate,
                   sizeof(*binding.certificate)) ||
          overlaps(summary, sizeof(*summary), binding.certificate,
                   sizeof(*binding.certificate)) ||
          overlaps(output, sizeof(*output), binding.summary,
                   sizeof(*binding.summary)) ||
          overlaps(summary, sizeof(*summary), binding.summary,
                   sizeof(*binding.summary)))
        return ALIAS;
      const auto &upstream = *binding.certificate;
      const auto &upstream_summary = *binding.summary;
      if (!valid_join(upstream, upstream_summary))
        return INVALID;
      const uint64_t upstream_identity = wm_certificate_content_id(
          reinterpret_cast<const unsigned char *>(&upstream), sizeof(upstream));
      const uint64_t upstream_summary_identity = wm_certificate_content_id(
          reinterpret_cast<const unsigned char *>(&upstream_summary),
          sizeof(upstream_summary));
      const auto &endpoint = manifest.endpoints[index];
      if (!upstream_identity || !upstream_summary_identity ||
          upstream_identity != endpoint.expected_join_certificate_identity ||
          upstream_summary_identity != endpoint.expected_join_summary_identity)
        return INVALID;
      if (upstream.abstained) {
        certificate.abstention_reason =
            WM_ACCEPTANCE_SUITE_ABSTAIN_UPSTREAM_UNAVAILABLE;
        break;
      }
      auto &result = certificate.results[index];
      result.canonical_index = index;
      result.role = endpoint.role;
      result.valid_positive_result = upstream.valid_positive_result;
      result.valid_negative_result = upstream.valid_negative_result;
      result.endpoint_id = endpoint.endpoint_id;
      result.task_id = endpoint.task_id;
      result.physical_regime_identity = endpoint.physical_regime_identity;
      result.embodiment_identity = endpoint.embodiment_identity;
      result.join_certificate_identity = upstream_identity;
      result.join_summary_identity = upstream_summary_identity;
      result.join_id = upstream.join_id;
      ++certificate.evaluated_endpoint_count;
      if (upstream.valid_positive_result)
        ++certificate.positive_endpoint_count;
      else {
        ++certificate.negative_endpoint_count;
        certificate.failure_indices[certificate.failure_count++] = index;
      }
    }
  }
  if (certificate.abstention_reason) {
    certificate.status = WM_ACCEPTANCE_SUITE_AUDIT_ABSTAINED;
    certificate.abstained = 1;
  } else {
    certificate.status = WM_ACCEPTANCE_SUITE_AUDIT_COMPLETE;
    certificate.complete = 1;
    certificate.every_endpoint_present = 1;
    certificate.canonical_endpoint_order = 1;
    certificate.suite_attained = certificate.failure_count == 0;
    certificate.valid_positive_suite = certificate.suite_attained;
    certificate.valid_negative_suite = !certificate.suite_attained;
  }
  wm_presealed_multi_endpoint_acceptance_suite_audit_summary local{};
  fill_summary(certificate, local);
  *output = certificate;
  *summary = local;
  return 0;
}
