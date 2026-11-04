#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4715)
#endif
#define main round328_cli_main
#include "bounded_jerk_safety_kernel.cpp"
#undef main
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include <cstdint>

constexpr std::size_t MAX_ACTIONS = 16;
constexpr std::size_t MAX_OBSTACLES = 32;

struct Action {
  std::uint64_t id;
  V start, end;
};
struct Obstacle {
  std::uint64_t id;
  V center_start, center_end;
  M orientation;
  V axes, omega, alpha;
  double omega_std, alpha_std;
};
struct FilterInput {
  std::array<Action, MAX_ACTIONS> actions;
  std::array<Obstacle, MAX_OBSTACLES> obstacles;
  std::size_t action_count, obstacle_count, slices;
  double dt, sigma, radius, margin, jerk;
};
struct ActionResult {
  std::uint64_t id, blocking_obstacle;
  bool safe;
  double minimum_margin;
  std::size_t evaluated_pairs;
};
struct FilterOutput {
  bool valid;
  std::size_t action_count, evaluated_pairs;
  std::array<ActionResult, MAX_ACTIONS> results;
};

static bool finite_action(const Action &a) {
  for (double v : a.start)
    if (!std::isfinite(v))
      return false;
  for (double v : a.end)
    if (!std::isfinite(v))
      return false;
  return a.id != 0;
}
static bool finite_obstacle(const Obstacle &o) {
  if (o.id == 0)
    return false;
  for (double v : o.center_start)
    if (!std::isfinite(v))
      return false;
  for (double v : o.center_end)
    if (!std::isfinite(v))
      return false;
  for (double v : o.orientation)
    if (!std::isfinite(v))
      return false;
  for (double v : o.axes)
    if (!std::isfinite(v) || v <= 0)
      return false;
  for (double v : o.omega)
    if (!std::isfinite(v))
      return false;
  for (double v : o.alpha)
    if (!std::isfinite(v))
      return false;
  return std::isfinite(o.omega_std) && o.omega_std >= 0 &&
         std::isfinite(o.alpha_std) && o.alpha_std >= 0;
}
static FilterOutput filter(const FilterInput &f) {
  FilterOutput out{};
  out.valid = f.action_count > 0 && f.action_count <= MAX_ACTIONS &&
              f.obstacle_count > 0 && f.obstacle_count <= MAX_OBSTACLES &&
              f.action_count <=
                  std::numeric_limits<std::size_t>::max() / f.obstacle_count &&
              f.slices > 0 && f.slices <= MAX_SLICES && std::isfinite(f.dt) &&
              f.dt > 0 && std::isfinite(f.sigma) && f.sigma >= 0 &&
              std::isfinite(f.radius) && f.radius >= 0 &&
              std::isfinite(f.margin) && f.margin >= 0 &&
              std::isfinite(f.jerk) && f.jerk >= 0;
  for (std::size_t i = 0; i < f.action_count && out.valid; ++i) {
    out.valid = finite_action(f.actions[i]);
    for (std::size_t j = 0; j < i && out.valid; ++j)
      out.valid = f.actions[j].id != f.actions[i].id;
  }
  for (std::size_t i = 0; i < f.obstacle_count && out.valid; ++i) {
    out.valid = finite_obstacle(f.obstacles[i]);
    for (std::size_t j = 0; j < i && out.valid; ++j)
      out.valid = f.obstacles[j].id != f.obstacles[i].id;
  }
  if (!out.valid)
    return out;
  out.action_count = f.action_count;
  for (std::size_t i = 0; i < f.action_count; ++i) {
    const Action &a = f.actions[i];
    ActionResult &r = out.results[i];
    r.id = a.id;
    r.safe = true;
    r.minimum_margin = std::numeric_limits<double>::infinity();
    for (std::size_t j = 0; j < f.obstacle_count; ++j) {
      const Obstacle &o = f.obstacles[j];
      Input x{};
      x.relative_start = sub(a.start, o.center_start);
      x.relative_end = sub(a.end, o.center_end);
      x.orientation = o.orientation;
      x.axes = o.axes;
      x.omega = o.omega;
      x.alpha = o.alpha;
      x.robot_radius = f.radius;
      x.safety_margin = f.margin;
      x.omega_std = o.omega_std;
      x.alpha_std = o.alpha_std;
      x.jerk_bound = f.jerk;
      x.dt = f.dt;
      x.confidence_sigma = f.sigma;
      x.slices = f.slices;
      Output certificate = evaluate(x);
      if (!certificate.valid) {
        out.valid = false;
        out.action_count = 0;
        out.evaluated_pairs = 0;
        return out;
      }
      ++r.evaluated_pairs;
      ++out.evaluated_pairs;
      if (!certificate.safe)
        r.safe = false;
      if (certificate.minimum_margin < r.minimum_margin ||
          (certificate.minimum_margin == r.minimum_margin &&
           o.id < r.blocking_obstacle)) {
        r.minimum_margin = certificate.minimum_margin;
        r.blocking_obstacle = o.id;
      }
    }
    if (r.safe)
      r.blocking_obstacle = 0;
  }
  return out;
}

static void error() {
  std::cout << "{\"action_count\":0,\"admissible_count\":0,\"batch_safe\":"
               "false,\"error_code\":\"invalid_filter_input\",\"execution_"
               "authorized\":false,\"hardware_approved\":false,\"proposal_"
               "only\":true,\"results\":[],\"status\":\"error\"}\n";
}
int main() {
  FilterInput f{};
  unsigned long long na = 0, no = 0, slices = 0;
  if (!(std::cin >> na >> no >> slices >> f.dt >> f.sigma >> f.radius >>
        f.margin >> f.jerk)) {
    error();
    return 2;
  }
  if (na > MAX_ACTIONS || no > MAX_OBSTACLES) {
    error();
    return 2;
  }
  f.action_count = std::size_t(na);
  f.obstacle_count = std::size_t(no);
  f.slices = std::size_t(slices);
  for (std::size_t i = 0; i < f.action_count; ++i) {
    Action &a = f.actions[i];
    std::cin >> a.id;
    for (double &v : a.start)
      std::cin >> v;
    for (double &v : a.end)
      std::cin >> v;
  }
  for (std::size_t i = 0; i < f.obstacle_count; ++i) {
    Obstacle &o = f.obstacles[i];
    std::cin >> o.id;
    for (double &v : o.center_start)
      std::cin >> v;
    for (double &v : o.center_end)
      std::cin >> v;
    for (double &v : o.orientation)
      std::cin >> v;
    for (double &v : o.axes)
      std::cin >> v;
    for (double &v : o.omega)
      std::cin >> v;
    for (double &v : o.alpha)
      std::cin >> v;
    std::cin >> o.omega_std >> o.alpha_std;
  }
  if (!std::cin) {
    error();
    return 2;
  }
  FilterOutput out = filter(f);
  if (!out.valid) {
    error();
    return 2;
  }
  auto begin = std::chrono::steady_clock::now();
  FilterOutput timed{};
  for (int i = 0; i < 100; ++i)
    timed = filter(f);
  volatile std::size_t sink = timed.evaluated_pairs;
  (void)sink;
  double ns = std::chrono::duration<double, std::nano>(
                  std::chrono::steady_clock::now() - begin)
                  .count() /
              100;
  std::size_t admissible = 0;
  for (std::size_t i = 0; i < out.action_count; ++i)
    admissible += out.results[i].safe ? 1 : 0;
  std::cout
      << std::setprecision(17) << "{\"action_count\":" << out.action_count
      << ",\"admissible_count\":" << admissible
      << ",\"allocation_free_fixed_capacity\":true,\"batch_safe\":true,"
         "\"evaluated_pairs\":"
      << out.evaluated_pairs
      << ",\"execution_authorized\":false,\"filter_ns\":" << ns
      << ",\"hardware_approved\":false,\"proposal_only\":true,\"results\":[";
  for (std::size_t i = 0; i < out.action_count; ++i) {
    if (i)
      std::cout << ',';
    const ActionResult &r = out.results[i];
    std::cout << "{\"action_id\":" << r.id
              << ",\"blocking_obstacle_id\":" << r.blocking_obstacle
              << ",\"evaluated_pairs\":" << r.evaluated_pairs
              << ",\"minimum_margin\":" << r.minimum_margin
              << ",\"safe\":" << (r.safe ? "true" : "false") << '}';
  }
  std::cout << "],\"status\":\"native_multi_obstacle_proposal_filter\"}\n";
}
