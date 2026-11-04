#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>

constexpr std::size_t MAX_SLICES = 256;
using V = std::array<double, 3>;
using M = std::array<double, 9>;
struct Input {
  V relative_start, relative_end;
  M orientation;
  V axes, omega, alpha;
  double robot_radius, safety_margin, omega_std, alpha_std, jerk_bound, dt,
      confidence_sigma;
  std::size_t slices;
};
struct Certificate {
  double quadratic_margin, reachable_angle, reachable_inflation,
      local_inflation, tau;
};
struct Output {
  bool valid, safe;
  std::size_t evaluations;
  double minimum_margin;
  std::array<Certificate, MAX_SLICES> certificates;
};
static V add(V a, V b) {
  for (int i = 0; i < 3; ++i)
    a[i] += b[i];
  return a;
}
static V mul(V a, double s) {
  for (double &x : a)
    x *= s;
  return a;
}
static V sub(V a, V b) {
  for (int i = 0; i < 3; ++i)
    a[i] -= b[i];
  return a;
}
static double dot(V a, V b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
static double norm(V a) { return std::sqrt(dot(a, a)); }
static M mm(const M &a, const M &b) {
  M c{};
  for (int i = 0; i < 3; ++i)
    for (int j = 0; j < 3; ++j)
      for (int k = 0; k < 3; ++k)
        c[3 * i + j] += a[3 * i + k] * b[3 * k + j];
  return c;
}
static M tr(const M &a) {
  M b{};
  for (int i = 0; i < 3; ++i)
    for (int j = 0; j < 3; ++j)
      b[3 * i + j] = a[3 * j + i];
  return b;
}
static V mv(const M &a, V x) {
  V y{};
  for (int i = 0; i < 3; ++i)
    for (int j = 0; j < 3; ++j)
      y[i] += a[3 * i + j] * x[j];
  return y;
}
static M expm(V v) {
  double t = norm(v);
  M I{1, 0, 0, 0, 1, 0, 0, 0, 1};
  M K{0, -v[2], v[1], v[2], 0, -v[0], -v[1], v[0], 0};
  double a, b;
  if (t <= 1e-14) {
    a = 1;
    b = .5;
  } else {
    a = std::sin(t) / t;
    b = (1 - std::cos(t)) / (t * t);
  }
  M K2 = mm(K, K), R = I;
  for (int i = 0; i < 9; ++i)
    R[i] += a * K[i] + b * K2[i];
  return R;
}
static bool finite(const Input &x) {
  auto ok = [](double v) { return std::isfinite(v); };
  for (double v : x.relative_start)
    if (!ok(v))
      return false;
  for (double v : x.relative_end)
    if (!ok(v))
      return false;
  for (double v : x.orientation)
    if (!ok(v))
      return false;
  for (double v : x.axes)
    if (!ok(v) || v <= 0)
      return false;
  for (double v : x.omega)
    if (!ok(v))
      return false;
  for (double v : x.alpha)
    if (!ok(v))
      return false;
  return ok(x.robot_radius) && x.robot_radius >= 0 && ok(x.safety_margin) &&
         x.safety_margin >= 0 && ok(x.omega_std) && x.omega_std >= 0 &&
         ok(x.alpha_std) && x.alpha_std >= 0 && ok(x.jerk_bound) &&
         x.jerk_bound >= 0 && ok(x.dt) && x.dt > 0 && ok(x.confidence_sigma) &&
         x.confidence_sigma >= 0 && x.slices > 0 && x.slices <= MAX_SLICES;
}
static Output evaluate(const Input &x) {
  Output out{};
  out.valid = finite(x);
  out.safe = out.valid;
  out.minimum_margin = std::numeric_limits<double>::infinity();
  if (!out.valid)
    return out;
  double slice_dt = x.dt / double(x.slices),
         amax = *std::max_element(x.axes.begin(), x.axes.end());
  V delta = sub(x.relative_end, x.relative_start);
  for (std::size_t index = 0; index < x.slices; ++index) {
    double u0 = double(index) / x.slices, u1 = double(index + 1) / x.slices,
           um = .5 * (u0 + u1), tm = um * x.dt;
    V p0 = add(x.relative_start, mul(delta, u0)),
      p1 = add(x.relative_start, mul(delta, u1));
    V rv = add(mul(x.omega, tm), mul(x.alpha, .5 * tm * tm));
    M R = mm(expm(rv), x.orientation);
    double speed = norm(add(x.omega, mul(x.alpha, tm))) +
                   x.confidence_sigma * (x.omega_std + x.dt * x.alpha_std) +
                   norm(x.alpha) * slice_dt / 2;
    double local_angle = std::min(3.14159265358979323846, speed * slice_dt / 2);
    double local = 2 * amax * std::sin(local_angle / 2);
    double angle = std::min(
        3.14159265358979323846,
        x.confidence_sigma * (x.omega_std * tm + .5 * x.alpha_std * tm * tm) +
            x.jerk_bound * tm * tm * tm / 6);
    double reachable = 2 * amax * std::sin(angle / 2);
    M D{};
    for (int i = 0; i < 3; ++i) {
      double e =
          x.axes[i] + x.robot_radius + x.safety_margin + local + reachable;
      D[3 * i + i] = 1 / (e * e);
    }
    M Q = mm(mm(R, D), tr(R));
    V d = sub(p1, p0);
    double den = dot(d, mv(Q, d)),
           tau = den <= 1e-30 ? 0
                              : std::clamp(-dot(d, mv(Q, p0)) / den, 0.0, 1.0);
    V closest = add(p0, mul(d, tau));
    double margin = dot(closest, mv(Q, closest)) - 1;
    out.certificates[index] = {margin, angle, reachable, local, tau};
    out.minimum_margin = std::min(out.minimum_margin, margin);
    out.safe = out.safe && margin >= 0;
    ++out.evaluations;
  }
  return out;
}
int main() {
  Input x{};
  unsigned long long slices = 0;
  if (!(std::cin >> slices >> x.dt >> x.confidence_sigma >> x.robot_radius >>
        x.safety_margin)) {
    std::cout
        << "{\"error_code\":\"invalid_kernel_input\",\"status\":\"error\"}\n";
    return 2;
  }
  x.slices = std::size_t(slices);
  for (double &v : x.relative_start)
    std::cin >> v;
  for (double &v : x.relative_end)
    std::cin >> v;
  for (double &v : x.orientation)
    std::cin >> v;
  for (double &v : x.axes)
    std::cin >> v;
  for (double &v : x.omega)
    std::cin >> v;
  for (double &v : x.alpha)
    std::cin >> v;
  std::cin >> x.omega_std >> x.alpha_std >> x.jerk_bound;
  if (!std::cin) {
    std::cout
        << "{\"error_code\":\"invalid_kernel_input\",\"status\":\"error\"}\n";
    return 2;
  }
  Output out = evaluate(x);
  if (!out.valid) {
    std::cout
        << "{\"error_code\":\"invalid_kernel_input\",\"status\":\"error\"}\n";
    return 2;
  }
  auto begin = std::chrono::steady_clock::now();
  Output timed{};
  for (int i = 0; i < 1000; ++i)
    timed = evaluate(x);
  volatile double sink = timed.minimum_margin;
  (void)sink;
  double ns = std::chrono::duration<double, std::nano>(
                  std::chrono::steady_clock::now() - begin)
                  .count() /
              1000;
  std::cout << std::setprecision(17)
            << "{\"allocation_free_fixed_capacity\":true,\"evaluations\":"
            << out.evaluations << ",\"kernel_ns\":" << ns
            << ",\"minimum_margin\":" << out.minimum_margin
            << ",\"safe\":" << (out.safe ? "true" : "false") << ",\"slices\":[";
  for (std::size_t i = 0; i < out.evaluations; ++i) {
    if (i)
      std::cout << ',';
    auto &c = out.certificates[i];
    std::cout << "{\"local_inflation\":" << c.local_inflation
              << ",\"quadratic_margin\":" << c.quadratic_margin
              << ",\"reachable_angle\":" << c.reachable_angle
              << ",\"reachable_inflation\":" << c.reachable_inflation
              << ",\"tau\":" << c.tau << '}';
  }
  std::cout << "],\"status\":\"native_bounded_jerk_certificate\"}\n";
  return 0;
}
