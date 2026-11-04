#include "worldmodel_exact_coverage_floor_significance_sensitivity.h"
#include <cstring>
#include <limits>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1;
constexpr uint32_t ALIAS = 7;
thread_local wm_exact_significance_sensitivity_certificate scratch;

bool zero_bytes(const void *pointer, size_t count) {
  const auto *bytes = static_cast<const unsigned char *>(pointer);
  for (size_t index = 0; index < count; ++index) {
    if (bytes[index] != 0)
      return false;
  }
  return true;
}

bool overlaps(const void *a, size_t a_size, const void *b, size_t b_size) {
  const auto a_start = reinterpret_cast<uintptr_t>(a);
  const auto b_start = reinterpret_cast<uintptr_t>(b);
  return a_start < b_start + b_size && b_start < a_start + a_size;
}

bool fraction_less(uint64_t a_num, uint64_t a_den, uint64_t b_num,
                   uint64_t b_den) {
  return a_num * b_den < b_num * a_den;
}

void fill_summary(
    const wm_exact_significance_sensitivity_certificate &certificate,
    wm_exact_significance_sensitivity_summary &summary) {
  std::memset(&summary, 0, sizeof(summary));
  summary.struct_size = sizeof(summary);
  summary.abi_version =
      WM_EXACT_COVERAGE_FLOOR_SIGNIFICANCE_SENSITIVITY_ABI_VERSION;
  summary.status = certificate.status;
  summary.accepted = certificate.accepted;
  summary.complete = certificate.complete;
  summary.abstained = certificate.abstained;
  summary.proposal_only = 1;
  summary.abstention_reason = certificate.abstention_reason;
  summary.stratum_index = certificate.stratum_index;
  summary.level_count = certificate.level_count;
  summary.point_count = certificate.point_count;
  summary.evaluated_cell_count = certificate.evaluated_cell_count;
  summary.expected_cell_count = certificate.expected_cell_count;
  summary.exact_integer_arithmetic = certificate.exact_integer_arithmetic;
  summary.every_cell_evaluated = certificate.every_cell_evaluated;
  summary.within_row_monotonicity = certificate.within_row_monotonicity;
  summary.across_delta_pointwise_monotonicity =
      certificate.across_delta_pointwise_monotonicity;
  summary.selected_floor_monotonicity = certificate.selected_floor_monotonicity;
  summary.finite_sensitivity_curve_proven =
      certificate.finite_sensitivity_curve_proven;
  summary.primary_endpoint_selected = certificate.primary_endpoint_selected;
  summary.multiplicity_control_proven = certificate.multiplicity_control_proven;
  summary.continuous_optimality_proven =
      certificate.continuous_optimality_proven;
  summary.execution_authorized = certificate.execution_authorized;
  summary.audit_id = certificate.audit_id;
  summary.replication_id = certificate.replication_id;
  summary.grid_id = certificate.grid_id;
  summary.family_id = certificate.family_id;
}
} // namespace

extern "C" uint32_t wm_audit_exact_coverage_floor_significance_sensitivity(
    const wm_exact_significance_sensitivity_request *request,
    wm_exact_significance_sensitivity_certificate *output,
    wm_exact_significance_sensitivity_summary *summary) {
  if (!request || !output || !summary || !request->replication ||
      !request->replication_summary || !request->grid || !request->family) {
    return INVALID;
  }
  if (request->struct_size != sizeof(*request) ||
      request->abi_version !=
          WM_EXACT_COVERAGE_FLOOR_SIGNIFICANCE_SENSITIVITY_ABI_VERSION ||
      request->proposal_only != 1 || request->audit_revision == 0 ||
      request->minimum_trial_count == 0 || request->test_direction != 1 ||
      request->equality_policy != 1 ||
      request->arithmetic_limb_limit > WM_EXACT_BINOMIAL_MAX_LIMBS ||
      request->reserved0 || request->reserved1 || request->reserved2 ||
      request->audit_evidence_hash == 0 || request->audit_id == 0 ||
      request->audit_provenance_hash == 0 ||
      request->expected_replication_identity == 0 ||
      request->expected_grid_identity == 0 ||
      request->expected_family_identity == 0) {
    return INVALID;
  }
  if (overlaps(output, sizeof(*output), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(summary, sizeof(*summary), request, sizeof(*request)) ||
      overlaps(output, sizeof(*output), request->replication,
               sizeof(*request->replication)) ||
      overlaps(summary, sizeof(*summary), request->replication,
               sizeof(*request->replication)) ||
      overlaps(output, sizeof(*output), request->replication_summary,
               sizeof(*request->replication_summary)) ||
      overlaps(summary, sizeof(*summary), request->replication_summary,
               sizeof(*request->replication_summary)) ||
      overlaps(output, sizeof(*output), request->grid,
               sizeof(*request->grid)) ||
      overlaps(summary, sizeof(*summary), request->grid,
               sizeof(*request->grid)) ||
      overlaps(output, sizeof(*output), request->family,
               sizeof(*request->family)) ||
      overlaps(summary, sizeof(*summary), request->family,
               sizeof(*request->family))) {
    return ALIAS;
  }

  const auto &family = *request->family;
  if (family.struct_size != sizeof(family) ||
      family.abi_version !=
          WM_EXACT_COVERAGE_FLOOR_SIGNIFICANCE_SENSITIVITY_ABI_VERSION ||
      family.proposal_only != 1 || family.family_revision == 0 ||
      family.role != WM_SIGNIFICANCE_PRESEALED_SENSITIVITY_CANDIDATE ||
      family.level_count == 0 ||
      family.level_count > WM_MAX_SIGNIFICANCE_SENSITIVITY_LEVELS ||
      family.reserved0 || family.reserved1 ||
      family.family_evidence_hash == 0 || family.family_id == 0 ||
      family.family_provenance_hash == 0 || family.sealing_identity == 0) {
    return INVALID;
  }
  for (uint32_t index = 0; index < WM_MAX_SIGNIFICANCE_SENSITIVITY_LEVELS;
       ++index) {
    if (index >= family.level_count) {
      if (!zero_bytes(&family.levels[index], sizeof(family.levels[index]))) {
        return INVALID;
      }
      continue;
    }
    const auto level = family.levels[index];
    if (level.numerator == 0 || level.denominator == 0 ||
        level.numerator >= level.denominator ||
        level.numerator > std::numeric_limits<uint32_t>::max() ||
        level.denominator > std::numeric_limits<uint32_t>::max() ||
        std::gcd(level.numerator, level.denominator) != 1 ||
        (index > 0 && !fraction_less(family.levels[index - 1].numerator,
                                     family.levels[index - 1].denominator,
                                     level.numerator, level.denominator))) {
      return INVALID;
    }
  }

  const uint64_t replication_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(request->replication),
      sizeof(*request->replication));
  const uint64_t grid_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(request->grid),
      sizeof(*request->grid));
  const uint64_t family_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&family), sizeof(family));
  if (!replication_identity || !grid_identity || !family_identity ||
      replication_identity != request->expected_replication_identity ||
      grid_identity != request->expected_grid_identity ||
      family_identity != request->expected_family_identity) {
    return INVALID;
  }

  auto &certificate = scratch;
  std::memset(&certificate, 0, sizeof(certificate));
  certificate.struct_size = sizeof(certificate);
  certificate.abi_version =
      WM_EXACT_COVERAGE_FLOOR_SIGNIFICANCE_SENSITIVITY_ABI_VERSION;
  certificate.accepted = 1;
  certificate.audit_revision = request->audit_revision;
  certificate.stratum_index = request->stratum_index;
  certificate.level_count = family.level_count;
  certificate.point_count = request->grid->point_count;
  certificate.expected_cell_count =
      family.level_count * request->grid->point_count;
  certificate.audit_evidence_hash = request->audit_evidence_hash;
  certificate.audit_id = request->audit_id;
  certificate.audit_provenance_hash = request->audit_provenance_hash;
  certificate.replication_identity = replication_identity;
  certificate.replication_id = request->replication->audit_id;
  certificate.grid_identity = grid_identity;
  certificate.grid_id = request->grid->grid_id;
  certificate.family_identity = family_identity;
  certificate.family_id = family.family_id;
  certificate.sealing_identity = family.sealing_identity;

  bool any_selected = false;
  bool previous_selected = false;
  uint64_t previous_num = 0;
  uint64_t previous_den = 1;
  for (uint32_t level_index = 0; level_index < family.level_count;
       ++level_index) {
    wm_exact_coverage_floor_inversion_request inversion{};
    inversion.struct_size = sizeof(inversion);
    inversion.abi_version = WM_EXACT_COVERAGE_FLOOR_INVERSION_ABI_VERSION;
    inversion.proposal_only = 1;
    inversion.inversion_revision = request->audit_revision;
    inversion.stratum_index = request->stratum_index;
    inversion.minimum_trial_count = request->minimum_trial_count;
    inversion.test_direction = request->test_direction;
    inversion.equality_policy = request->equality_policy;
    inversion.arithmetic_limb_limit = request->arithmetic_limb_limit;
    inversion.inversion_evidence_hash = request->audit_evidence_hash;
    inversion.inversion_id = request->audit_id;
    inversion.inversion_provenance_hash = request->audit_provenance_hash;
    inversion.delta_numerator = family.levels[level_index].numerator;
    inversion.delta_denominator = family.levels[level_index].denominator;
    inversion.expected_replication_identity = replication_identity;
    inversion.expected_grid_identity = grid_identity;
    inversion.replication = request->replication;
    inversion.replication_summary = request->replication_summary;
    inversion.grid = request->grid;
    wm_exact_coverage_floor_inversion_certificate row_certificate{};
    wm_exact_coverage_floor_inversion_summary row_summary{};
    const uint32_t result = wm_invert_exact_coverage_floor(
        &inversion, &row_certificate, &row_summary);
    if (result != 0)
      return INVALID;
    if (row_certificate.abstained &&
        row_certificate.abstention_reason !=
            WM_EXACT_COVERAGE_FLOOR_INVERSION_ABSTAIN_NO_PASSING_POINT) {
      certificate.abstention_reason = row_certificate.abstention_reason;
      break;
    }

    auto &row = certificate.rows[level_index];
    row.level_index = level_index;
    row.row_complete = 1;
    row.no_passing_point = row_certificate.passing_point_count == 0;
    row.passing_point_count = row_certificate.passing_point_count;
    row.selected_point_index = row_certificate.selected_point_index;
    row.every_point_evaluated = row_certificate.every_point_evaluated;
    row.monotone_grid_decisions = row_certificate.monotone_decisions;
    row.delta_numerator = family.levels[level_index].numerator;
    row.delta_denominator = family.levels[level_index].denominator;
    row.selected_floor_numerator = row_certificate.selected_floor_numerator;
    row.selected_floor_denominator = row_certificate.selected_floor_denominator;
    std::memcpy(row.results, row_certificate.results, sizeof(row.results));
    certificate.evaluated_cell_count += request->grid->point_count;

    const bool selected = row.passing_point_count != 0;
    if (previous_selected && !selected)
      return INVALID;
    if (previous_selected && selected &&
        fraction_less(row.selected_floor_numerator,
                      row.selected_floor_denominator, previous_num,
                      previous_den)) {
      return INVALID;
    }
    if (level_index > 0) {
      const auto &previous = certificate.rows[level_index - 1];
      for (uint32_t point = 0; point < request->grid->point_count; ++point) {
        if (previous.results[point].passes && !row.results[point].passes) {
          return INVALID;
        }
      }
    }
    if (selected) {
      any_selected = true;
      previous_num = row.selected_floor_numerator;
      previous_den = row.selected_floor_denominator;
    }
    previous_selected = selected;
  }

  if (!certificate.abstention_reason &&
      certificate.evaluated_cell_count == certificate.expected_cell_count) {
    certificate.exact_integer_arithmetic = 1;
    certificate.every_cell_evaluated = 1;
    certificate.within_row_monotonicity = 1;
    certificate.across_delta_pointwise_monotonicity = 1;
    certificate.selected_floor_monotonicity = 1;
    if (!any_selected) {
      certificate.abstention_reason =
          WM_EXACT_SIGNIFICANCE_SENSITIVITY_ABSTAIN_UNIVERSAL_NO_PASS;
    } else {
      certificate.finite_sensitivity_curve_proven = 1;
    }
  }
  if (certificate.abstention_reason) {
    certificate.status = WM_EXACT_SIGNIFICANCE_SENSITIVITY_ABSTAINED;
    certificate.abstained = 1;
  } else {
    certificate.status = WM_EXACT_SIGNIFICANCE_SENSITIVITY_COMPLETE;
    certificate.complete = 1;
  }
  wm_exact_significance_sensitivity_summary local_summary{};
  fill_summary(certificate, local_summary);
  *output = certificate;
  *summary = local_summary;
  return 0;
}
