#include "worldmodel_action_filter.h"
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4715)
#endif
#define main round328_cli_main_for_c_abi
#include "bounded_jerk_safety_kernel.cpp"
#undef main
#ifdef _MSC_VER
#pragma warning(pop)
#endif
#include <array>
#include <cstdint>
#include <cstring>
#include <limits>

static_assert(sizeof(wm_filter_config) == 80, "wm_filter_config x64 layout");
static_assert(sizeof(wm_action_segment) == 64, "wm_action_segment x64 layout");
static_assert(sizeof(wm_obstacle_belief) == 224,
              "wm_obstacle_belief x64 layout");
static_assert(sizeof(wm_action_filter_result) == 48,
              "wm_action_filter_result x64 layout");
static_assert(sizeof(wm_filter_summary) == 40, "wm_filter_summary x64 layout");
static_assert(sizeof(wm_articulated_action) == 24,
              "wm_articulated_action x64 layout");
static_assert(sizeof(wm_swept_body_segment) == 72,
              "wm_swept_body_segment x64 layout");
static_assert(sizeof(wm_articulated_filter_result) == 56,
              "wm_articulated_filter_result x64 layout");
static_assert(sizeof(wm_articulated_filter_summary) == 48,
              "wm_articulated_filter_summary x64 layout");

static bool span(const void *p, std::size_t n, std::uintptr_t &begin,
                 std::uintptr_t &end) {
  if (!p)
    return false;
  begin = reinterpret_cast<std::uintptr_t>(p);
  if (n > std::numeric_limits<std::uintptr_t>::max() - begin)
    return false;
  end = begin + n;
  return true;
}
static bool overlap(const void *a, std::size_t an, const void *b,
                    std::size_t bn) {
  std::uintptr_t ab = 0, ae = 0, bb = 0, be = 0;
  return !span(a, an, ab, ae) || !span(b, bn, bb, be) || (ab < be && bb < ae);
}
static bool finite3(const double *x) {
  return std::isfinite(x[0]) && std::isfinite(x[1]) && std::isfinite(x[2]);
}
static bool finite9(const double *x) {
  for (int i = 0; i < 9; ++i)
    if (!std::isfinite(x[i]))
      return false;
  return true;
}
static uint32_t validate_header(uint32_t size, uint32_t expected,
                                uint32_t version) {
  if (version != WM_ABI_VERSION)
    return WM_STATUS_VERSION_MISMATCH;
  if (size != expected)
    return WM_STATUS_STRUCT_SIZE_MISMATCH;
  return WM_STATUS_OK;
}

extern "C" WM_API uint32_t wm_action_filter_abi_version(void) {
  return WM_ABI_VERSION;
}
extern "C" WM_API uint32_t
wm_filter_actions(const wm_filter_config *c, const wm_action_segment *actions,
                  uint32_t na, const wm_obstacle_belief *obstacles, uint32_t no,
                  wm_action_filter_result *results, uint32_t capacity,
                  wm_filter_summary *summary) try {
  if (!c || !actions || !obstacles || !results || !summary)
    return WM_STATUS_NULL_POINTER;
  uint32_t status = validate_header(c->struct_size, sizeof(*c), c->abi_version);
  if (status)
    return status;
  status = validate_header(summary->struct_size, sizeof(*summary),
                           summary->abi_version);
  if (status)
    return status;
  if (na == 0 || na > WM_MAX_ACTIONS || no == 0 || no > WM_MAX_OBSTACLES ||
      capacity < na || c->slices == 0 || c->slices > WM_MAX_SLICES)
    return WM_STATUS_CAPACITY;
  if (na > SIZE_MAX / sizeof(*actions) || no > SIZE_MAX / sizeof(*obstacles) ||
      capacity > SIZE_MAX / sizeof(*results))
    return WM_STATUS_CAPACITY;
  const std::size_t as = std::size_t(na) * sizeof(*actions),
                    os = std::size_t(no) * sizeof(*obstacles),
                    rs = std::size_t(capacity) * sizeof(*results);
  if (overlap(c, sizeof(*c), actions, as) ||
      overlap(c, sizeof(*c), obstacles, os) ||
      overlap(c, sizeof(*c), results, rs) ||
      overlap(c, sizeof(*c), summary, sizeof(*summary)) ||
      overlap(actions, as, obstacles, os) ||
      overlap(actions, as, results, rs) ||
      overlap(actions, as, summary, sizeof(*summary)) ||
      overlap(obstacles, os, results, rs) ||
      overlap(obstacles, os, summary, sizeof(*summary)) ||
      overlap(results, rs, summary, sizeof(*summary)))
    return WM_STATUS_ALIAS_VIOLATION;
  if (!std::isfinite(c->dt) || c->dt <= 0 ||
      !std::isfinite(c->confidence_sigma) || c->confidence_sigma < 0 ||
      !std::isfinite(c->robot_radius) || c->robot_radius < 0 ||
      !std::isfinite(c->safety_margin) || c->safety_margin < 0 ||
      !std::isfinite(c->angular_jerk_bound) || c->angular_jerk_bound < 0 ||
      c->position_unit != WM_UNIT_METER || c->angle_unit != WM_UNIT_RADIAN ||
      c->time_unit != WM_UNIT_SECOND || c->world_frame != WM_FRAME_WORLD ||
      c->obstacle_local_frame != WM_FRAME_OBSTACLE_LOCAL ||
      c->proposal_only != 1)
    return WM_STATUS_INVALID_VALUE;
  for (uint32_t i = 0; i < na; ++i) {
    status = validate_header(actions[i].struct_size, sizeof(actions[i]),
                             actions[i].abi_version);
    if (status)
      return status;
    if (actions[i].action_id == 0 || !finite3(actions[i].start_world_m) ||
        !finite3(actions[i].end_world_m))
      return WM_STATUS_INVALID_VALUE;
    for (uint32_t j = 0; j < i; ++j)
      if (actions[i].action_id == actions[j].action_id)
        return WM_STATUS_DUPLICATE_ID;
  }
  for (uint32_t i = 0; i < no; ++i) {
    const auto &o = obstacles[i];
    status = validate_header(o.struct_size, sizeof(o), o.abi_version);
    if (status)
      return status;
    if (o.obstacle_id == 0 || !finite3(o.center_start_world_m) ||
        !finite3(o.center_end_world_m) ||
        !finite9(o.orientation_obstacle_to_world) ||
        !finite3(o.semi_axes_obstacle_m) ||
        !finite3(o.angular_velocity_world_rad_s) ||
        !finite3(o.angular_acceleration_world_rad_s2) ||
        !std::isfinite(o.angular_velocity_std_rad_s) ||
        o.angular_velocity_std_rad_s < 0 ||
        !std::isfinite(o.angular_acceleration_std_rad_s2) ||
        o.angular_acceleration_std_rad_s2 < 0)
      return WM_STATUS_INVALID_VALUE;
    for (double axis : o.semi_axes_obstacle_m)
      if (axis <= 0)
        return WM_STATUS_INVALID_VALUE;
    for (uint32_t j = 0; j < i; ++j)
      if (o.obstacle_id == obstacles[j].obstacle_id)
        return WM_STATUS_DUPLICATE_ID;
  }
  std::array<wm_action_filter_result, WM_MAX_ACTIONS> staged{};
  uint32_t total = 0, admissible = 0;
  for (uint32_t i = 0; i < na; ++i) {
    auto &r = staged[i];
    r.struct_size = sizeof(r);
    r.abi_version = WM_ABI_VERSION;
    r.action_id = actions[i].action_id;
    r.safe = 1;
    r.minimum_quadratic_margin = std::numeric_limits<double>::infinity();
    for (uint32_t j = 0; j < no; ++j) {
      const auto &o = obstacles[j];
      Input x{};
      for (int k = 0; k < 3; ++k) {
        x.relative_start[k] =
            actions[i].start_world_m[k] - o.center_start_world_m[k];
        x.relative_end[k] = actions[i].end_world_m[k] - o.center_end_world_m[k];
        x.axes[k] = o.semi_axes_obstacle_m[k];
        x.omega[k] = o.angular_velocity_world_rad_s[k];
        x.alpha[k] = o.angular_acceleration_world_rad_s2[k];
      }
      for (int k = 0; k < 9; ++k)
        x.orientation[k] = o.orientation_obstacle_to_world[k];
      x.robot_radius = c->robot_radius;
      x.safety_margin = c->safety_margin;
      x.omega_std = o.angular_velocity_std_rad_s;
      x.alpha_std = o.angular_acceleration_std_rad_s2;
      x.jerk_bound = c->angular_jerk_bound;
      x.dt = c->dt;
      x.confidence_sigma = c->confidence_sigma;
      x.slices = c->slices;
      Output certificate = evaluate(x);
      if (!certificate.valid)
        return WM_STATUS_INTERNAL_ERROR;
      ++r.evaluated_pairs;
      ++total;
      if (!certificate.safe)
        r.safe = 0;
      if (certificate.minimum_margin < r.minimum_quadratic_margin ||
          (certificate.minimum_margin == r.minimum_quadratic_margin &&
           o.obstacle_id < r.blocking_obstacle_id)) {
        r.minimum_quadratic_margin = certificate.minimum_margin;
        r.blocking_obstacle_id = o.obstacle_id;
      }
    }
    if (r.safe) {
      r.blocking_obstacle_id = 0;
      ++admissible;
    }
  }
  wm_filter_summary staged_summary{};
  staged_summary.struct_size = sizeof(staged_summary);
  staged_summary.abi_version = WM_ABI_VERSION;
  staged_summary.status = WM_STATUS_OK;
  staged_summary.action_count = na;
  staged_summary.admissible_count = admissible;
  staged_summary.evaluated_pairs = total;
  staged_summary.proposal_only = 1;
  std::memcpy(results, staged.data(), std::size_t(na) * sizeof(*results));
  std::memcpy(summary, &staged_summary, sizeof(*summary));
  return WM_STATUS_OK;
} catch (...) {
  return WM_STATUS_INTERNAL_ERROR;
}

extern "C" WM_API uint32_t wm_filter_articulated_actions(
    const wm_filter_config *c, const wm_articulated_action *actions,
    uint32_t na, const wm_swept_body_segment *bodies, uint32_t nb,
    const wm_obstacle_belief *obstacles, uint32_t no,
    wm_articulated_filter_result *results, uint32_t capacity,
    wm_articulated_filter_summary *summary) try {
  if (!c || !actions || !bodies || !obstacles || !results || !summary)
    return WM_STATUS_NULL_POINTER;
  uint32_t status = validate_header(c->struct_size, sizeof(*c), c->abi_version);
  if (status)
    return status;
  if (summary->struct_size != sizeof(*summary))
    return WM_STATUS_STRUCT_SIZE_MISMATCH;
  if (summary->abi_version != WM_ARTICULATED_ABI_VERSION)
    return WM_STATUS_VERSION_MISMATCH;
  if (na == 0 || na > WM_MAX_ACTIONS || nb == 0 || nb > WM_MAX_BODIES ||
      no == 0 || no > WM_MAX_OBSTACLES || capacity < na || c->slices == 0 ||
      c->slices > WM_MAX_SLICES)
    return WM_STATUS_CAPACITY;
  if (nb > UINT32_MAX / no || na > SIZE_MAX / sizeof(*actions) ||
      nb > SIZE_MAX / sizeof(*bodies) || no > SIZE_MAX / sizeof(*obstacles) ||
      capacity > SIZE_MAX / sizeof(*results))
    return WM_STATUS_CAPACITY;
  const std::size_t as = std::size_t(na) * sizeof(*actions),
                    bs = std::size_t(nb) * sizeof(*bodies),
                    os = std::size_t(no) * sizeof(*obstacles),
                    rs = std::size_t(capacity) * sizeof(*results);
  const void *pointers[]{c, actions, bodies, obstacles, results, summary};
  const std::size_t sizes[]{sizeof(*c), as, bs, os, rs, sizeof(*summary)};
  for (int i = 0; i < 6; ++i)
    for (int j = i + 1; j < 6; ++j)
      if (overlap(pointers[i], sizes[i], pointers[j], sizes[j]))
        return WM_STATUS_ALIAS_VIOLATION;
  if (!std::isfinite(c->dt) || c->dt <= 0 ||
      !std::isfinite(c->confidence_sigma) || c->confidence_sigma < 0 ||
      !std::isfinite(c->robot_radius) || c->robot_radius < 0 ||
      !std::isfinite(c->safety_margin) || c->safety_margin < 0 ||
      !std::isfinite(c->angular_jerk_bound) || c->angular_jerk_bound < 0 ||
      c->position_unit != WM_UNIT_METER || c->angle_unit != WM_UNIT_RADIAN ||
      c->time_unit != WM_UNIT_SECOND || c->world_frame != WM_FRAME_WORLD ||
      c->obstacle_local_frame != WM_FRAME_OBSTACLE_LOCAL ||
      c->proposal_only != 1)
    return WM_STATUS_INVALID_VALUE;
  uint32_t cursor = 0;
  for (uint32_t i = 0; i < na; ++i) {
    if (actions[i].struct_size != sizeof(actions[i]))
      return WM_STATUS_STRUCT_SIZE_MISMATCH;
    if (actions[i].abi_version != WM_ARTICULATED_ABI_VERSION)
      return WM_STATUS_VERSION_MISMATCH;
    if (actions[i].action_id == 0 || actions[i].body_count == 0 ||
        actions[i].first_body_index != cursor ||
        actions[i].body_count > nb - cursor)
      return WM_STATUS_INVALID_VALUE;
    for (uint32_t j = 0; j < i; ++j)
      if (actions[i].action_id == actions[j].action_id)
        return WM_STATUS_DUPLICATE_ID;
    cursor += actions[i].body_count;
  }
  if (cursor != nb)
    return WM_STATUS_INVALID_VALUE;
  for (uint32_t i = 0; i < nb; ++i) {
    if (bodies[i].struct_size != sizeof(bodies[i]))
      return WM_STATUS_STRUCT_SIZE_MISMATCH;
    if (bodies[i].abi_version != WM_ARTICULATED_ABI_VERSION)
      return WM_STATUS_VERSION_MISMATCH;
    if (bodies[i].body_id == 0 || !finite3(bodies[i].start_world_m) ||
        !finite3(bodies[i].end_world_m) || !std::isfinite(bodies[i].radius_m) ||
        bodies[i].radius_m < 0)
      return WM_STATUS_INVALID_VALUE;
  }
  for (uint32_t i = 0; i < na; ++i)
    for (uint32_t j = 0; j < actions[i].body_count; ++j)
      for (uint32_t k = 0; k < j; ++k)
        if (bodies[actions[i].first_body_index + j].body_id ==
            bodies[actions[i].first_body_index + k].body_id)
          return WM_STATUS_DUPLICATE_ID;
  for (uint32_t i = 0; i < no; ++i) {
    const auto &o = obstacles[i];
    status = validate_header(o.struct_size, sizeof(o), o.abi_version);
    if (status)
      return status;
    if (o.obstacle_id == 0 || !finite3(o.center_start_world_m) ||
        !finite3(o.center_end_world_m) ||
        !finite9(o.orientation_obstacle_to_world) ||
        !finite3(o.semi_axes_obstacle_m) ||
        !finite3(o.angular_velocity_world_rad_s) ||
        !finite3(o.angular_acceleration_world_rad_s2) ||
        !std::isfinite(o.angular_velocity_std_rad_s) ||
        o.angular_velocity_std_rad_s < 0 ||
        !std::isfinite(o.angular_acceleration_std_rad_s2) ||
        o.angular_acceleration_std_rad_s2 < 0)
      return WM_STATUS_INVALID_VALUE;
    for (double axis : o.semi_axes_obstacle_m)
      if (axis <= 0)
        return WM_STATUS_INVALID_VALUE;
    for (uint32_t j = 0; j < i; ++j)
      if (o.obstacle_id == obstacles[j].obstacle_id)
        return WM_STATUS_DUPLICATE_ID;
  }
  std::array<wm_articulated_filter_result, WM_MAX_ACTIONS> staged{};
  uint32_t total = 0, admissible = 0;
  for (uint32_t i = 0; i < na; ++i) {
    auto &r = staged[i];
    r.struct_size = sizeof(r);
    r.abi_version = WM_ARTICULATED_ABI_VERSION;
    r.action_id = actions[i].action_id;
    r.safe = 1;
    r.minimum_quadratic_margin = std::numeric_limits<double>::infinity();
    r.body_count = actions[i].body_count;
    for (uint32_t bi = 0; bi < actions[i].body_count; ++bi) {
      const auto &b = bodies[actions[i].first_body_index + bi];
      for (uint32_t oi = 0; oi < no; ++oi) {
        const auto &o = obstacles[oi];
        Input x{};
        for (int k = 0; k < 3; ++k) {
          x.relative_start[k] = b.start_world_m[k] - o.center_start_world_m[k];
          x.relative_end[k] = b.end_world_m[k] - o.center_end_world_m[k];
          x.axes[k] = o.semi_axes_obstacle_m[k];
          x.omega[k] = o.angular_velocity_world_rad_s[k];
          x.alpha[k] = o.angular_acceleration_world_rad_s2[k];
        }
        for (int k = 0; k < 9; ++k)
          x.orientation[k] = o.orientation_obstacle_to_world[k];
        x.robot_radius = c->robot_radius + b.radius_m;
        x.safety_margin = c->safety_margin;
        x.omega_std = o.angular_velocity_std_rad_s;
        x.alpha_std = o.angular_acceleration_std_rad_s2;
        x.jerk_bound = c->angular_jerk_bound;
        x.dt = c->dt;
        x.confidence_sigma = c->confidence_sigma;
        x.slices = c->slices;
        Output certificate = evaluate(x);
        if (!certificate.valid)
          return WM_STATUS_INTERNAL_ERROR;
        ++r.evaluated_pairs;
        ++total;
        if (!certificate.safe)
          r.safe = 0;
        bool lower = certificate.minimum_margin < r.minimum_quadratic_margin;
        bool tie = certificate.minimum_margin == r.minimum_quadratic_margin &&
                   (b.body_id < r.blocking_body_id ||
                    (b.body_id == r.blocking_body_id &&
                     o.obstacle_id < r.blocking_obstacle_id));
        if (lower || tie) {
          r.minimum_quadratic_margin = certificate.minimum_margin;
          r.blocking_body_id = b.body_id;
          r.blocking_obstacle_id = o.obstacle_id;
        }
      }
    }
    if (r.safe) {
      r.blocking_body_id = 0;
      r.blocking_obstacle_id = 0;
      ++admissible;
    }
  }
  wm_articulated_filter_summary staged_summary{};
  staged_summary.struct_size = sizeof(staged_summary);
  staged_summary.abi_version = WM_ARTICULATED_ABI_VERSION;
  staged_summary.status = WM_STATUS_OK;
  staged_summary.action_count = na;
  staged_summary.body_count = nb;
  staged_summary.obstacle_count = no;
  staged_summary.evaluated_pairs = total;
  staged_summary.admissible_count = admissible;
  staged_summary.proposal_only = 1;
  std::memcpy(results, staged.data(), std::size_t(na) * sizeof(*results));
  std::memcpy(summary, &staged_summary, sizeof(*summary));
  return WM_STATUS_OK;
} catch (...) {
  return WM_STATUS_INTERNAL_ERROR;
}
