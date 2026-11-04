#include "worldmodel_exact_binomial_acceptance_boundary_planning.h"
#include <algorithm>
#include <cstring>
#include <limits>
#include <numeric>

namespace {
constexpr uint32_t INVALID = 1;
constexpr uint32_t ALIAS = 7;
constexpr uint32_t MAX_LIMBS = WM_EXACT_BINOMIAL_MAX_LIMBS;
thread_local wm_exact_acceptance_boundary_planning_certificate scratch;

struct Big {
  uint32_t count = 1;
  uint32_t limbs[MAX_LIMBS]{};
};

void normalize(Big &value) {
  while (value.count > 1 && value.limbs[value.count - 1] == 0)
    --value.count;
}

Big one() {
  Big value;
  value.limbs[0] = 1;
  return value;
}

bool multiply_small(Big &value, uint32_t factor, uint32_t capacity) {
  uint64_t carry = 0;
  for (uint32_t index = 0; index < value.count; ++index) {
    const uint64_t product = uint64_t(value.limbs[index]) * factor + carry;
    value.limbs[index] = uint32_t(product);
    carry = product >> 32;
  }
  if (carry) {
    if (value.count >= capacity)
      return false;
    value.limbs[value.count++] = uint32_t(carry);
  }
  return true;
}

bool divide_small_exact(Big &value, uint32_t divisor) {
  uint64_t remainder = 0;
  for (uint32_t index = value.count; index-- > 0;) {
    const uint64_t dividend = (remainder << 32) | value.limbs[index];
    value.limbs[index] = uint32_t(dividend / divisor);
    remainder = dividend % divisor;
  }
  normalize(value);
  return remainder == 0;
}

bool add(Big &value, const Big &other, uint32_t capacity) {
  const uint32_t count = std::max(value.count, other.count);
  if (count > capacity)
    return false;
  uint64_t carry = 0;
  for (uint32_t index = 0; index < count; ++index) {
    const uint64_t sum = carry +
                         (index < value.count ? value.limbs[index] : 0) +
                         (index < other.count ? other.limbs[index] : 0);
    value.limbs[index] = uint32_t(sum);
    carry = sum >> 32;
  }
  value.count = count;
  if (carry) {
    if (value.count >= capacity)
      return false;
    value.limbs[value.count++] = uint32_t(carry);
  }
  return true;
}

bool multiply(const Big &left, const Big &right, Big &product,
              uint32_t capacity) {
  product = Big{};
  std::memset(product.limbs, 0, sizeof(product.limbs));
  for (uint32_t i = 0; i < left.count; ++i) {
    uint64_t carry = 0;
    for (uint32_t j = 0; j < right.count; ++j) {
      const uint32_t index = i + j;
      if (index >= capacity)
        return false;
      const uint64_t term = uint64_t(left.limbs[i]) * right.limbs[j] +
                            product.limbs[index] + carry;
      product.limbs[index] = uint32_t(term);
      carry = term >> 32;
    }
    uint32_t index = i + right.count;
    while (carry) {
      if (index >= capacity)
        return false;
      const uint64_t term = uint64_t(product.limbs[index]) + carry;
      product.limbs[index] = uint32_t(term);
      carry = term >> 32;
      ++index;
    }
  }
  product.count = std::min(capacity, left.count + right.count);
  normalize(product);
  return true;
}

bool power(uint32_t base, uint32_t exponent, Big &result, uint32_t capacity) {
  result = one();
  for (uint32_t index = 0; index < exponent; ++index) {
    if (!multiply_small(result, base, capacity))
      return false;
  }
  return true;
}

bool choose(uint32_t n, uint32_t k, Big &result, uint32_t capacity) {
  k = std::min(k, n - k);
  result = one();
  for (uint32_t index = 1; index <= k; ++index) {
    if (!multiply_small(result, n - k + index, capacity) ||
        !divide_small_exact(result, index))
      return false;
  }
  return true;
}

int compare(const Big &left, const Big &right) {
  if (left.count != right.count)
    return left.count < right.count ? -1 : 1;
  for (uint32_t index = left.count; index-- > 0;) {
    if (left.limbs[index] != right.limbs[index]) {
      return left.limbs[index] < right.limbs[index] ? -1 : 1;
    }
  }
  return 0;
}

void store(const Big &source, wm_exact_binomial_big_uint &destination) {
  destination.limb_count = source.count;
  for (uint32_t index = 0; index < source.count; ++index) {
    destination.limbs[index] = source.limbs[index];
  }
}

bool exact_tail(uint32_t covered, uint32_t trials, uint32_t floor_numerator,
                uint32_t floor_denominator, uint32_t delta_numerator,
                uint32_t delta_denominator, uint32_t capacity, Big &numerator,
                Big &denominator, bool &passes) {
  numerator = Big{};
  std::memset(numerator.limbs, 0, sizeof(numerator.limbs));
  for (uint32_t count = covered; count <= trials; ++count) {
    Big coefficient, successes, failures, partial, term;
    if (!choose(trials, count, coefficient, capacity) ||
        !power(floor_numerator, count, successes, capacity) ||
        !power(floor_denominator - floor_numerator, trials - count, failures,
               capacity) ||
        !multiply(coefficient, successes, partial, capacity) ||
        !multiply(partial, failures, term, capacity) ||
        !add(numerator, term, capacity))
      return false;
  }
  if (!power(floor_denominator, trials, denominator, capacity))
    return false;
  Big left = numerator;
  Big right = denominator;
  if (!multiply_small(left, delta_denominator, capacity) ||
      !multiply_small(right, delta_numerator, capacity))
    return false;
  passes = compare(left, right) <= 0;
  return true;
}

bool overlaps(const void *a, size_t a_size, const void *b, size_t b_size) {
  const auto a_start = reinterpret_cast<uintptr_t>(a);
  const auto b_start = reinterpret_cast<uintptr_t>(b);
  return a_start < b_start + b_size && b_start < a_start + a_size;
}

void fill_summary(const wm_exact_acceptance_boundary_planning_certificate &c,
                  wm_exact_acceptance_boundary_planning_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = WM_EXACT_BINOMIAL_ACCEPTANCE_BOUNDARY_PLANNING_ABI_VERSION;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.row_count = c.row_count;
  s.attainable_row_count = c.attainable_row_count;
  s.unattainable_row_count = c.unattainable_row_count;
  s.exact_integer_arithmetic = c.exact_integer_arithmetic;
  s.every_row_evaluated = c.every_row_evaluated;
  s.every_attainable_minimality_verified =
      c.every_attainable_minimality_verified;
  s.finite_acceptance_boundaries_proven = c.finite_acceptance_boundaries_proven;
  s.observed_outcomes_consumed = c.observed_outcomes_consumed;
  s.achieved_coverage_proven = c.achieved_coverage_proven;
  s.statistical_power_proven = c.statistical_power_proven;
  s.execution_authorized = c.execution_authorized;
  s.evaluation_id = c.evaluation_id;
  s.plan_id = c.plan_id;
  s.floor_numerator = c.floor_numerator;
  s.floor_denominator = c.floor_denominator;
  s.delta_numerator = c.delta_numerator;
  s.delta_denominator = c.delta_denominator;
}
} // namespace

extern "C" uint32_t wm_plan_exact_binomial_acceptance_boundaries(
    const wm_exact_acceptance_boundary_planning_request *request,
    wm_exact_acceptance_boundary_planning_certificate *output,
    wm_exact_acceptance_boundary_planning_summary *summary) {
  if (!request || !output || !summary || !request->plan)
    return INVALID;
  if (request->struct_size != sizeof(*request) ||
      request->abi_version !=
          WM_EXACT_BINOMIAL_ACCEPTANCE_BOUNDARY_PLANNING_ABI_VERSION ||
      request->proposal_only != 1 || request->evaluation_revision == 0 ||
      request->arithmetic_limb_limit > MAX_LIMBS || request->reserved0 ||
      request->reserved1 || request->reserved2 ||
      request->evaluation_evidence_hash == 0 || request->evaluation_id == 0 ||
      request->evaluation_provenance_hash == 0 ||
      request->expected_plan_identity == 0)
    return INVALID;
  if (overlaps(output, sizeof(*output), summary, sizeof(*summary)) ||
      overlaps(output, sizeof(*output), request, sizeof(*request)) ||
      overlaps(summary, sizeof(*summary), request, sizeof(*request)) ||
      overlaps(output, sizeof(*output), request->plan,
               sizeof(*request->plan)) ||
      overlaps(summary, sizeof(*summary), request->plan,
               sizeof(*request->plan))) {
    return ALIAS;
  }

  const auto &plan = *request->plan;
  if (plan.struct_size != sizeof(plan) ||
      plan.abi_version !=
          WM_EXACT_BINOMIAL_ACCEPTANCE_BOUNDARY_PLANNING_ABI_VERSION ||
      plan.proposal_only != 1 || plan.plan_revision == 0 ||
      plan.role != WM_ACCEPTANCE_BOUNDARY_PROSPECTIVE_ROLE ||
      plan.trial_count_count == 0 ||
      plan.trial_count_count > WM_MAX_ACCEPTANCE_BOUNDARY_TRIAL_COUNTS ||
      plan.test_direction != WM_EXACT_BINOMIAL_UPPER_TAIL ||
      plan.equality_policy != WM_EXACT_BINOMIAL_EQUALITY_PASSES ||
      plan.reserved0 || plan.reserved1 || plan.reserved2 || plan.reserved3 ||
      plan.plan_evidence_hash == 0 || plan.plan_id == 0 ||
      plan.plan_provenance_hash == 0 || plan.sealing_identity == 0 ||
      plan.floor_numerator == 0 || plan.floor_denominator == 0 ||
      plan.floor_numerator >= plan.floor_denominator ||
      plan.delta_numerator == 0 || plan.delta_denominator == 0 ||
      plan.delta_numerator >= plan.delta_denominator ||
      plan.floor_numerator > std::numeric_limits<uint32_t>::max() ||
      plan.floor_denominator > std::numeric_limits<uint32_t>::max() ||
      plan.delta_numerator > std::numeric_limits<uint32_t>::max() ||
      plan.delta_denominator > std::numeric_limits<uint32_t>::max() ||
      std::gcd(plan.floor_numerator, plan.floor_denominator) != 1 ||
      std::gcd(plan.delta_numerator, plan.delta_denominator) != 1)
    return INVALID;
  for (uint32_t index = 0; index < WM_MAX_ACCEPTANCE_BOUNDARY_TRIAL_COUNTS;
       ++index) {
    if (index < plan.trial_count_count) {
      if (plan.trial_counts[index] == 0 ||
          plan.trial_counts[index] > WM_MAX_ACCEPTANCE_BOUNDARY_TRIAL_COUNT ||
          (index > 0 &&
           plan.trial_counts[index] <= plan.trial_counts[index - 1])) {
        return INVALID;
      }
    } else if (plan.trial_counts[index] != 0) {
      return INVALID;
    }
  }

  const uint64_t plan_identity = wm_certificate_content_id(
      reinterpret_cast<const unsigned char *>(&plan), sizeof(plan));
  if (!plan_identity || plan_identity != request->expected_plan_identity) {
    return INVALID;
  }

  auto &certificate = scratch;
  std::memset(&certificate, 0, sizeof(certificate));
  certificate.struct_size = sizeof(certificate);
  certificate.abi_version =
      WM_EXACT_BINOMIAL_ACCEPTANCE_BOUNDARY_PLANNING_ABI_VERSION;
  certificate.accepted = 1;
  certificate.evaluation_revision = request->evaluation_revision;
  certificate.row_count = plan.trial_count_count;
  certificate.arithmetic_limb_limit = request->arithmetic_limb_limit
                                          ? request->arithmetic_limb_limit
                                          : MAX_LIMBS;
  certificate.evaluation_evidence_hash = request->evaluation_evidence_hash;
  certificate.evaluation_id = request->evaluation_id;
  certificate.evaluation_provenance_hash = request->evaluation_provenance_hash;
  certificate.plan_identity = plan_identity;
  certificate.plan_id = plan.plan_id;
  certificate.sealing_identity = plan.sealing_identity;
  certificate.floor_numerator = plan.floor_numerator;
  certificate.floor_denominator = plan.floor_denominator;
  certificate.delta_numerator = plan.delta_numerator;
  certificate.delta_denominator = plan.delta_denominator;

  bool capacity_failure = false;
  for (uint32_t index = 0; index < plan.trial_count_count; ++index) {
    auto &row = certificate.rows[index];
    row.schedule_index = index;
    row.trial_count = plan.trial_counts[index];
    Big tail_numerator, tail_denominator;
    bool final_count_passes = false;
    if (!exact_tail(
            row.trial_count, row.trial_count, uint32_t(plan.floor_numerator),
            uint32_t(plan.floor_denominator), uint32_t(plan.delta_numerator),
            uint32_t(plan.delta_denominator), certificate.arithmetic_limb_limit,
            tail_numerator, tail_denominator, final_count_passes)) {
      capacity_failure = true;
      break;
    }
    if (!final_count_passes) {
      ++certificate.unattainable_row_count;
      continue;
    }

    uint32_t low = 0;
    uint32_t high = row.trial_count;
    while (low < high) {
      const uint32_t middle = low + (high - low) / 2;
      Big ignored_numerator, ignored_denominator;
      bool passes = false;
      if (!exact_tail(middle, row.trial_count, uint32_t(plan.floor_numerator),
                      uint32_t(plan.floor_denominator),
                      uint32_t(plan.delta_numerator),
                      uint32_t(plan.delta_denominator),
                      certificate.arithmetic_limb_limit, ignored_numerator,
                      ignored_denominator, passes)) {
        capacity_failure = true;
        break;
      }
      if (passes)
        high = middle;
      else
        low = middle + 1;
    }
    if (capacity_failure)
      break;
    row.attainable = 1;
    row.minimum_covered_count = low;
    bool boundary_passes = false;
    if (!exact_tail(
            low, row.trial_count, uint32_t(plan.floor_numerator),
            uint32_t(plan.floor_denominator), uint32_t(plan.delta_numerator),
            uint32_t(plan.delta_denominator), certificate.arithmetic_limb_limit,
            tail_numerator, tail_denominator, boundary_passes) ||
        !boundary_passes) {
      capacity_failure = true;
      break;
    }
    row.passing_tail_computed = 1;
    store(tail_numerator, row.passing_tail_numerator);
    store(tail_denominator, row.passing_tail_denominator);
    if (low > 0) {
      bool predecessor_passes = false;
      if (!exact_tail(low - 1, row.trial_count, uint32_t(plan.floor_numerator),
                      uint32_t(plan.floor_denominator),
                      uint32_t(plan.delta_numerator),
                      uint32_t(plan.delta_denominator),
                      certificate.arithmetic_limb_limit, tail_numerator,
                      tail_denominator, predecessor_passes)) {
        capacity_failure = true;
        break;
      }
      if (predecessor_passes)
        return INVALID;
      row.predecessor_defined = 1;
      row.predecessor_tail_computed = 1;
      store(tail_numerator, row.predecessor_tail_numerator);
      store(tail_denominator, row.predecessor_tail_denominator);
    }
    row.minimality_verified = 1;
    ++certificate.attainable_row_count;
  }

  if (capacity_failure) {
    certificate.abstention_reason = WM_ACCEPTANCE_BOUNDARY_ABSTAIN_CAPACITY;
  } else {
    certificate.exact_integer_arithmetic = 1;
    certificate.every_row_evaluated = 1;
    certificate.every_attainable_minimality_verified = 1;
    if (certificate.attainable_row_count == 0) {
      certificate.abstention_reason =
          WM_ACCEPTANCE_BOUNDARY_ABSTAIN_ALL_UNATTAINABLE;
    } else {
      certificate.finite_acceptance_boundaries_proven = 1;
    }
  }
  if (certificate.abstention_reason) {
    certificate.status = WM_ACCEPTANCE_BOUNDARY_PLAN_ABSTAINED;
    certificate.abstained = 1;
  } else {
    certificate.status = WM_ACCEPTANCE_BOUNDARY_PLAN_COMPLETE;
    certificate.complete = 1;
  }
  wm_exact_acceptance_boundary_planning_summary local_summary{};
  fill_summary(certificate, local_summary);
  *output = certificate;
  *summary = local_summary;
  return 0;
}
