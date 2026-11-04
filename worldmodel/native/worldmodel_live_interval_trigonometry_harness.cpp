#include "worldmodel_live_state_parameter_interval_inverse_dynamics.h"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <random>

#define CHECK(x) do { if (!(x)) { std::fprintf(stderr, "check failed line %d: %s\n", __LINE__, #x); std::abort(); } } while (0)

namespace {
void verify_interval(double lower, double upper, uint32_t expected_saturated) {
  wm_live_interval_trigonometry_bounds bounds{};
  CHECK(wm_bound_live_interval_trigonometry(lower, upper, &bounds) == 0);
  CHECK(bounds.struct_size == sizeof(bounds));
  CHECK(bounds.abi_version == 214 && bounds.accepted == 1);
  CHECK(bounds.saturated == expected_saturated);
  CHECK(bounds.input_lower == lower && bounds.input_upper == upper);
  CHECK(-1 <= bounds.sine_lower && bounds.sine_lower <= bounds.sine_upper && bounds.sine_upper <= 1);
  CHECK(-1 <= bounds.cosine_lower && bounds.cosine_lower <= bounds.cosine_upper && bounds.cosine_upper <= 1);
  for (int sample = 0; sample <= 256; ++sample) {
    const double phase = lower + (upper - lower) * static_cast<double>(sample) / 256.0;
    const double sine = std::sin(phase);
    const double cosine = std::cos(phase);
    CHECK(bounds.sine_lower <= sine && sine <= bounds.sine_upper);
    CHECK(bounds.cosine_lower <= cosine && cosine <= bounds.cosine_upper);
  }
}

long double factorial(uint32_t n) {
  long double value = 1;
  for (uint32_t k = 2; k <= n; ++k) value *= k;
  return value;
}

long double sine_polynomial(long double x) {
  long double sum = x;
  long double term = x;
  for (uint32_t k = 1; k <= 14; ++k) {
    term = -term * x * x / static_cast<long double>((2 * k) * (2 * k + 1));
    sum += term;
  }
  return sum;
}

long double cosine_polynomial(long double x) {
  long double sum = 1;
  long double term = 1;
  for (uint32_t k = 1; k <= 15; ++k) {
    term = -term * x * x / static_cast<long double>((2 * k - 1) * (2 * k));
    sum += term;
  }
  return sum;
}
}

int main() {
  const double pi = std::acos(-1.0);
  const double points[] = {-4, -pi, -pi / 2, -0.0, 0.0, pi / 2, pi, 4};
  for (double point : points) verify_interval(point, point, 0);
  verify_interval(-4, 4, 0);
  verify_interval(-pi, pi, 0);
  verify_interval(-pi / 2, pi / 2, 0);
  verify_interval(std::nextafter(-4.0, 0.0), 4, 0);
  verify_interval(-4, std::nextafter(4.0, 0.0), 0);
  verify_interval(std::nextafter(-4.0, -5.0), 0, 1);
  verify_interval(0, std::nextafter(4.0, 5.0), 1);
  verify_interval(-1e300, 1e300, 1);

  std::mt19937_64 generator(551214551);
  std::uniform_real_distribution<double> phase(-4, 4);
  for (int test = 0; test < 10000; ++test) {
    double lower = phase(generator);
    double upper = phase(generator);
    if (lower > upper) { const double swap = lower; lower = upper; upper = swap; }
    verify_interval(lower, upper, 0);
  }

  const long double sine_remainder = std::pow(4.0L, 31) / factorial(31);
  const long double cosine_remainder = std::pow(4.0L, 32) / factorial(32);
  const long double evaluation_error = 16 * std::numeric_limits<long double>::epsilon();
  for (int sample = 0; sample <= 200000; ++sample) {
    const long double x = -4.0L + 8.0L * sample / 200000.0L;
    CHECK(std::fabs(std::sin(x) - sine_polynomial(x)) <= sine_remainder + evaluation_error);
    CHECK(std::fabs(std::cos(x) - cosine_polynomial(x)) <= cosine_remainder + evaluation_error);
  }

  wm_live_interval_trigonometry_bounds unchanged{};
  std::memset(&unchanged, 0xa5, sizeof(unchanged));
  const auto before = unchanged;
  CHECK(wm_bound_live_interval_trigonometry(1, -1, &unchanged) == 1);
  CHECK(std::memcmp(&unchanged, &before, sizeof(unchanged)) == 0);
  CHECK(wm_bound_live_interval_trigonometry(
            std::numeric_limits<double>::quiet_NaN(), 0, &unchanged) == 1);
  CHECK(std::memcmp(&unchanged, &before, sizeof(unchanged)) == 0);
  CHECK(wm_bound_live_interval_trigonometry(0, 1, nullptr) == 1);
}
