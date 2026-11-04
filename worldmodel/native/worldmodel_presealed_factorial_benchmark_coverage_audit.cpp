#include "worldmodel_presealed_factorial_benchmark_coverage_audit.h"
#include <cstring>

namespace {
constexpr uint32_t INVALID = 1;
constexpr uint32_t ALIAS = 7;
thread_local wm_presealed_factorial_benchmark_coverage_audit_certificate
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

bool valid_axis(const uint64_t *values, uint32_t count) {
  for (uint32_t index = 0; index < WM_MAX_FACTORIAL_AXIS_IDENTITIES; ++index) {
    if (index < count) {
      if (!values[index] || (index && values[index] <= values[index - 1]))
        return false;
    } else if (values[index])
      return false;
  }
  return true;
}

bool valid_manifest(const wm_presealed_acceptance_suite_manifest &manifest) {
  if (manifest.struct_size != sizeof(manifest) || manifest.abi_version != 164 ||
      manifest.proposal_only != 1 || !manifest.manifest_revision ||
      manifest.role != 1 || !manifest.endpoint_count ||
      manifest.endpoint_count > 16 || manifest.reserved0 ||
      manifest.reserved1 || !manifest.manifest_evidence_hash ||
      !manifest.suite_id || !manifest.manifest_provenance_hash ||
      !manifest.sealing_identity)
    return false;
  for (uint32_t index = 0; index < 16; ++index) {
    const auto &endpoint = manifest.endpoints[index];
    if (index >= manifest.endpoint_count) {
      if (!zero_bytes(&endpoint, sizeof(endpoint)))
        return false;
      continue;
    }
    if (endpoint.canonical_index != index || endpoint.role != 1 ||
        endpoint.reserved0 || endpoint.reserved1 || !endpoint.endpoint_id ||
        !endpoint.task_id || !endpoint.physical_regime_identity ||
        !endpoint.embodiment_identity ||
        !endpoint.expected_join_certificate_identity ||
        !endpoint.expected_join_summary_identity ||
        (index &&
         endpoint.endpoint_id <= manifest.endpoints[index - 1].endpoint_id))
      return false;
    for (uint32_t prior = 0; prior < index; ++prior) {
      if (endpoint.expected_join_certificate_identity ==
              manifest.endpoints[prior].expected_join_certificate_identity ||
          endpoint.expected_join_summary_identity ==
              manifest.endpoints[prior].expected_join_summary_identity)
        return false;
    }
  }
  return true;
}

bool valid_suite_summary(
    const wm_presealed_multi_endpoint_acceptance_suite_audit_certificate &c,
    const wm_presealed_multi_endpoint_acceptance_suite_audit_summary &s) {
  return s.struct_size == sizeof(s) && s.abi_version == 164 &&
         s.status == c.status && s.accepted == c.accepted &&
         s.complete == c.complete && s.abstained == c.abstained &&
         s.proposal_only == 1 && s.abstention_reason == c.abstention_reason &&
         s.endpoint_count == c.endpoint_count &&
         s.evaluated_endpoint_count == c.evaluated_endpoint_count &&
         s.positive_endpoint_count == c.positive_endpoint_count &&
         s.negative_endpoint_count == c.negative_endpoint_count &&
         s.failure_count == c.failure_count &&
         s.every_endpoint_present == c.every_endpoint_present &&
         s.canonical_endpoint_order == c.canonical_endpoint_order &&
         s.suite_attained == c.suite_attained &&
         s.valid_positive_suite == c.valid_positive_suite &&
         s.valid_negative_suite == c.valid_negative_suite &&
         !s.multiplicity_control_proven &&
         !s.benchmark_representativeness_proven &&
         !s.general_robotics_competence_proven && !s.training_success_proven &&
         !s.future_performance_proven && !s.execution_authorized &&
         s.audit_id == c.audit_id && s.suite_id == c.suite_id &&
         s.manifest_identity == c.manifest_identity;
}

bool valid_suite(
    const wm_presealed_multi_endpoint_acceptance_suite_audit_certificate &c,
    const wm_presealed_multi_endpoint_acceptance_suite_audit_summary &s) {
  if (c.struct_size != sizeof(c) || c.abi_version != 164 || c.accepted != 1 ||
      (c.status != 1 && c.status != 2) || c.complete + c.abstained != 1 ||
      !c.audit_revision || !c.endpoint_count || c.endpoint_count > 16 ||
      !c.audit_id || !c.manifest_identity || !c.suite_id ||
      !c.sealing_identity || c.multiplicity_control_proven ||
      c.benchmark_representativeness_proven ||
      c.general_robotics_competence_proven || c.training_success_proven ||
      c.future_performance_proven || c.population_transport_proven ||
      c.universal_causal_identification_proven || c.safety_proven ||
      c.controller_authorized || c.runtime_active || c.hardware_approved ||
      c.execution_authorized || c.policy_authorized || c.safety_authorized ||
      c.reserved0 || c.reserved1 || !valid_suite_summary(c, s))
    return false;
  if (c.complete) {
    if (c.status != 1 || c.abstention_reason || !c.every_endpoint_present ||
        !c.canonical_endpoint_order ||
        c.evaluated_endpoint_count != c.endpoint_count ||
        c.positive_endpoint_count + c.negative_endpoint_count !=
            c.endpoint_count ||
        c.failure_count != c.negative_endpoint_count ||
        c.valid_positive_suite + c.valid_negative_suite != 1 ||
        c.suite_attained != c.valid_positive_suite)
      return false;
    for (uint32_t index = 0; index < c.endpoint_count; ++index) {
      const auto &result = c.results[index];
      if (result.canonical_index != index || result.role != 1 ||
          result.valid_positive_result + result.valid_negative_result != 1 ||
          !result.endpoint_id || !result.task_id ||
          !result.physical_regime_identity || !result.embodiment_identity ||
          !result.join_certificate_identity || !result.join_summary_identity ||
          !result.join_id)
        return false;
    }
    return true;
  }
  return c.status == 2 && c.abstention_reason >= 1 && c.abstention_reason <= 2;
}

void fill_summary(
    const wm_presealed_factorial_benchmark_coverage_audit_certificate &c,
    wm_presealed_factorial_benchmark_coverage_audit_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 165;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.task_count = c.task_count;
  s.regime_count = c.regime_count;
  s.embodiment_count = c.embodiment_count;
  s.expected_cell_count = c.expected_cell_count;
  s.observed_endpoint_count = c.observed_endpoint_count;
  s.verified_cell_count = c.verified_cell_count;
  s.factorial_complete = c.factorial_complete;
  s.suite_attained = c.suite_attained;
  s.suite_valid_positive = c.suite_valid_positive;
  s.suite_valid_negative = c.suite_valid_negative;
  s.real_world_representativeness_proven =
      c.real_world_representativeness_proven;
  s.axis_adequacy_proven = c.axis_adequacy_proven;
  s.unbounded_environment_coverage_proven =
      c.unbounded_environment_coverage_proven;
  s.general_robotics_competence_proven = c.general_robotics_competence_proven;
  s.future_performance_proven = c.future_performance_proven;
  s.execution_authorized = c.execution_authorized;
  s.audit_id = c.audit_id;
  s.design_id = c.design_id;
  s.suite_id = c.suite_id;
}
} // namespace

extern "C" uint32_t wm_audit_presealed_factorial_benchmark_coverage(
    const wm_presealed_factorial_benchmark_coverage_audit_request *request,
    wm_presealed_factorial_benchmark_coverage_audit_certificate *output,
    wm_presealed_factorial_benchmark_coverage_audit_summary *summary) {
  if (!request || !output || !summary || !request->design ||
      !request->manifest || !request->suite_certificate ||
      !request->suite_summary)
    return INVALID;
  if (request->struct_size != sizeof(*request) || request->abi_version != 165 ||
      request->proposal_only != 1 || !request->audit_revision ||
      !request->certificate_cell_capacity ||
      request->certificate_cell_capacity > 16 || request->reserved0 ||
      request->reserved1 || request->reserved2 ||
      !request->audit_evidence_hash || !request->audit_id ||
      !request->audit_provenance_hash || !request->expected_design_identity ||
      !request->expected_manifest_identity ||
      !request->expected_suite_certificate_identity ||
      !request->expected_suite_summary_identity)
    return INVALID;
  const void *inputs[] = {request, request->design, request->manifest,
                          request->suite_certificate, request->suite_summary};
  const size_t sizes[] = {
      sizeof(*request), sizeof(*request->design), sizeof(*request->manifest),
      sizeof(*request->suite_certificate), sizeof(*request->suite_summary)};
  if (overlaps(output, sizeof(*output), summary, sizeof(*summary)))
    return ALIAS;
  for (uint32_t index = 0; index < 5; ++index)
    if (overlaps(output, sizeof(*output), inputs[index], sizes[index]) ||
        overlaps(summary, sizeof(*summary), inputs[index], sizes[index]))
      return ALIAS;

  const auto &design = *request->design;
  const auto &manifest = *request->manifest;
  const auto &suite = *request->suite_certificate;
  const auto &suite_summary = *request->suite_summary;
  if (design.struct_size != sizeof(design) || design.abi_version != 165 ||
      design.proposal_only != 1 || !design.design_revision ||
      design.role != 1 || !design.task_count || design.task_count > 16 ||
      !design.regime_count || design.regime_count > 16 ||
      !design.embodiment_count || design.embodiment_count > 16 ||
      design.reserved0 || design.reserved1 || design.reserved2 ||
      design.reserved3 || !design.design_evidence_hash || !design.design_id ||
      !design.design_provenance_hash || !design.sealing_identity ||
      !valid_axis(design.task_ids, design.task_count) ||
      !valid_axis(design.regime_identities, design.regime_count) ||
      !valid_axis(design.embodiment_identities, design.embodiment_count) ||
      !valid_manifest(manifest) || !valid_suite(suite, suite_summary))
    return INVALID;
  const uint64_t product = uint64_t(design.task_count) * design.regime_count *
                           design.embodiment_count;
  const uint64_t design_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&design), sizeof(design));
  const uint64_t manifest_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&manifest), sizeof(manifest));
  const uint64_t suite_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&suite), sizeof(suite));
  const uint64_t suite_summary_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&suite_summary),
      sizeof(suite_summary));
  if (!design_identity || !manifest_identity || !suite_identity ||
      !suite_summary_identity ||
      design_identity != request->expected_design_identity ||
      manifest_identity != request->expected_manifest_identity ||
      suite_identity != request->expected_suite_certificate_identity ||
      suite_summary_identity != request->expected_suite_summary_identity ||
      suite.manifest_identity != manifest_identity ||
      suite.suite_id != manifest.suite_id ||
      suite.endpoint_count != manifest.endpoint_count)
    return INVALID;

  auto &certificate = scratch;
  std::memset(&certificate, 0, sizeof(certificate));
  certificate.struct_size = sizeof(certificate);
  certificate.abi_version = 165;
  certificate.accepted = 1;
  certificate.audit_revision = request->audit_revision;
  certificate.task_count = design.task_count;
  certificate.regime_count = design.regime_count;
  certificate.embodiment_count = design.embodiment_count;
  certificate.expected_cell_count =
      product <= UINT32_MAX ? uint32_t(product) : 0;
  certificate.observed_endpoint_count = manifest.endpoint_count;
  certificate.audit_evidence_hash = request->audit_evidence_hash;
  certificate.audit_id = request->audit_id;
  certificate.audit_provenance_hash = request->audit_provenance_hash;
  certificate.design_identity = design_identity;
  certificate.design_id = design.design_id;
  certificate.manifest_identity = manifest_identity;
  certificate.suite_id = manifest.suite_id;
  certificate.suite_certificate_identity = suite_identity;
  certificate.suite_summary_identity = suite_summary_identity;
  certificate.sealing_identity = design.sealing_identity;
  if (product > request->certificate_cell_capacity || product > 16) {
    certificate.abstention_reason =
        WM_FACTORIAL_BENCHMARK_ABSTAIN_PRODUCT_CAPACITY;
  } else if (suite.abstained) {
    certificate.abstention_reason =
        WM_FACTORIAL_BENCHMARK_ABSTAIN_SUITE_UNAVAILABLE;
  } else {
    if (manifest.endpoint_count != product)
      return INVALID;
    for (uint32_t index = 0; index < uint32_t(product); ++index) {
      const uint32_t task_index =
          index / (design.regime_count * design.embodiment_count);
      const uint32_t remainder =
          index % (design.regime_count * design.embodiment_count);
      const uint32_t regime_index = remainder / design.embodiment_count;
      const uint32_t embodiment_index = remainder % design.embodiment_count;
      const auto &endpoint = manifest.endpoints[index];
      const auto &source = suite.results[index];
      if (endpoint.task_id != design.task_ids[task_index] ||
          endpoint.physical_regime_identity !=
              design.regime_identities[regime_index] ||
          endpoint.embodiment_identity !=
              design.embodiment_identities[embodiment_index] ||
          source.endpoint_id != endpoint.endpoint_id ||
          source.task_id != endpoint.task_id ||
          source.physical_regime_identity !=
              endpoint.physical_regime_identity ||
          source.embodiment_identity != endpoint.embodiment_identity)
        return INVALID;
      auto &cell = certificate.cells[index];
      cell.canonical_index = index;
      cell.task_index = task_index;
      cell.regime_index = regime_index;
      cell.embodiment_index = embodiment_index;
      cell.valid_positive_result = source.valid_positive_result;
      cell.valid_negative_result = source.valid_negative_result;
      cell.endpoint_id = endpoint.endpoint_id;
      cell.task_id = endpoint.task_id;
      cell.physical_regime_identity = endpoint.physical_regime_identity;
      cell.embodiment_identity = endpoint.embodiment_identity;
      ++certificate.verified_cell_count;
    }
    certificate.factorial_complete = 1;
    certificate.suite_attained = suite.suite_attained;
    certificate.suite_valid_positive = suite.valid_positive_suite;
    certificate.suite_valid_negative = suite.valid_negative_suite;
  }
  if (certificate.abstention_reason) {
    certificate.status = WM_FACTORIAL_BENCHMARK_AUDIT_ABSTAINED;
    certificate.abstained = 1;
  } else {
    certificate.status = WM_FACTORIAL_BENCHMARK_AUDIT_COMPLETE;
    certificate.complete = 1;
  }
  wm_presealed_factorial_benchmark_coverage_audit_summary local{};
  fill_summary(certificate, local);
  *output = certificate;
  *summary = local;
  return 0;
}
