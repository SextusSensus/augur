#include "worldmodel_trajectory_filter.h"
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4715)
#endif
#define main round328_cli_main_for_trajectory_filter
#include "bounded_jerk_safety_kernel.cpp"
#undef main
#ifdef _MSC_VER
#pragma warning(pop)
#endif
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>
static_assert(sizeof(wm_trajectory_filter_result) == 72,
              "trajectory filter result x64");
static_assert(sizeof(wm_trajectory_filter_summary) == 40,
              "trajectory filter summary x64");
static bool tfspan(const void *p, std::size_t n, std::uintptr_t &b,
                   std::uintptr_t &e) {
  if (!p)
    return false;
  b = reinterpret_cast<std::uintptr_t>(p);
  if (n > std::numeric_limits<std::uintptr_t>::max() - b)
    return false;
  e = b + n;
  return true;
}
static bool tfoverlap(const void *a, std::size_t an, const void *b,
                      std::size_t bn) {
  std::uintptr_t ab = 0, ae = 0, bb = 0, be = 0;
  return !tfspan(a, an, ab, ae) || !tfspan(b, bn, bb, be) ||
         (ab < be && bb < ae);
}
static bool tf3(const double *p) {
  return std::isfinite(p[0]) && std::isfinite(p[1]) && std::isfinite(p[2]);
}
extern "C" WM_KIN_API uint32_t wm_filter_joint_trajectory_cover(
    const wm_kinematics_config *kc, const wm_cover_request *cr,
    const wm_filter_config *fc, const wm_kinematic_joint *joints, uint32_t nj,
    const wm_kinematic_link *links, uint32_t nl,
    const wm_joint_trajectory_endpoint *trajectory, uint32_t nt,
    const wm_obstacle_belief *obstacles, uint32_t no,
    wm_trajectory_filter_result *result,
    wm_trajectory_filter_summary *summary) try {
  if (!kc || !cr || !fc || !joints || !links || !trajectory || !obstacles ||
      !result || !summary)
    return WM_STATUS_NULL_POINTER;
  if (nj == 0 || nj > WM_MAX_KINEMATIC_JOINTS || nl == 0 ||
      nl > WM_MAX_KINEMATIC_LINKS || nt != nj || no == 0 ||
      no > WM_MAX_OBSTACLES)
    return WM_STATUS_CAPACITY;
  const void *p[]{kc,         cr,        fc,     joints, links,
                  trajectory, obstacles, result, summary};
  std::size_t z[]{sizeof(*kc),
                  sizeof(*cr),
                  sizeof(*fc),
                  std::size_t(nj) * sizeof(*joints),
                  std::size_t(nl) * sizeof(*links),
                  std::size_t(nt) * sizeof(*trajectory),
                  std::size_t(no) * sizeof(*obstacles),
                  sizeof(*result),
                  sizeof(*summary)};
  for (int i = 0; i < 9; ++i)
    for (int j = i + 1; j < 9; ++j)
      if (tfoverlap(p[i], z[i], p[j], z[j]))
        return WM_STATUS_ALIAS_VIOLATION;
  if (result->struct_size != sizeof(*result) ||
      summary->struct_size != sizeof(*summary))
    return WM_STATUS_STRUCT_SIZE_MISMATCH;
  if (result->abi_version != WM_TRAJECTORY_FILTER_ABI_VERSION ||
      summary->abi_version != WM_TRAJECTORY_FILTER_ABI_VERSION)
    return WM_STATUS_VERSION_MISMATCH;
  if (fc->struct_size != sizeof(*fc) || fc->abi_version != WM_ABI_VERSION)
    return fc->abi_version != WM_ABI_VERSION ? WM_STATUS_VERSION_MISMATCH
                                             : WM_STATUS_STRUCT_SIZE_MISMATCH;
  if (!std::isfinite(fc->dt) || fc->dt <= 0 ||
      !std::isfinite(fc->confidence_sigma) || fc->confidence_sigma < 0 ||
      !std::isfinite(fc->robot_radius) || fc->robot_radius < 0 ||
      !std::isfinite(fc->safety_margin) || fc->safety_margin < 0 ||
      !std::isfinite(fc->angular_jerk_bound) || fc->angular_jerk_bound < 0 ||
      fc->slices == 0 || fc->slices > WM_MAX_SLICES ||
      fc->position_unit != WM_UNIT_METER || fc->angle_unit != WM_UNIT_RADIAN ||
      fc->time_unit != WM_UNIT_SECOND || fc->world_frame != WM_FRAME_WORLD ||
      fc->obstacle_local_frame != WM_FRAME_OBSTACLE_LOCAL ||
      fc->proposal_only != 1)
    return WM_STATUS_INVALID_VALUE;
  for (uint32_t i = 0; i < no; ++i) {
    const auto &o = obstacles[i];
    if (o.struct_size != sizeof(o) || o.abi_version != WM_ABI_VERSION ||
        o.obstacle_id == 0 || !tf3(o.center_start_world_m) ||
        !tf3(o.center_end_world_m) ||
        !std::isfinite(o.angular_velocity_std_rad_s) ||
        o.angular_velocity_std_rad_s < 0 ||
        !std::isfinite(o.angular_acceleration_std_rad_s2) ||
        o.angular_acceleration_std_rad_s2 < 0)
      return WM_STATUS_INVALID_VALUE;
    for (double v : o.orientation_obstacle_to_world)
      if (!std::isfinite(v))
        return WM_STATUS_INVALID_VALUE;
    for (double v : o.semi_axes_obstacle_m)
      if (!std::isfinite(v) || v <= 0)
        return WM_STATUS_INVALID_VALUE;
    for (double v : o.angular_velocity_world_rad_s)
      if (!std::isfinite(v))
        return WM_STATUS_INVALID_VALUE;
    for (double v : o.angular_acceleration_world_rad_s2)
      if (!std::isfinite(v))
        return WM_STATUS_INVALID_VALUE;
    for (uint32_t j = 0; j < i; ++j)
      if (o.obstacle_id == obstacles[j].obstacle_id)
        return WM_STATUS_DUPLICATE_ID;
  }
  std::array<wm_cover_sphere, WM_MAX_COVER_SPHERES> cover{};
  wm_cover_summary cs{};
  cs.struct_size = sizeof(cs);
  cs.abi_version = WM_TRAJECTORY_COVER_ABI_VERSION;
  uint32_t status = wm_generate_joint_trajectory_cover(
      kc, cr, joints, nj, links, nl, trajectory, nt, cover.data(),
      WM_MAX_COVER_SPHERES, &cs);
  if (status)
    return status;
  if (cs.sphere_count > UINT32_MAX / no)
    return WM_STATUS_CAPACITY;
  wm_trajectory_filter_result staged{};
  staged.struct_size = sizeof(staged);
  staged.abi_version = WM_TRAJECTORY_FILTER_ABI_VERSION;
  staged.candidate_id = cr->candidate_id;
  staged.safe = 1;
  staged.minimum_quadratic_margin = std::numeric_limits<double>::infinity();
  staged.cover_sphere_count = cs.sphere_count;
  staged.obstacle_count = no;
  for (uint32_t si = 0; si < cs.sphere_count; ++si)
    for (uint32_t oi = 0; oi < no; ++oi) {
      const auto &s = cover[si];
      const auto &o = obstacles[oi];
      Input x{};
      for (int k = 0; k < 3; ++k) {
        x.relative_start[k] = s.center_world_m[k] - o.center_start_world_m[k];
        x.relative_end[k] = s.center_world_m[k] - o.center_end_world_m[k];
        x.axes[k] = o.semi_axes_obstacle_m[k];
        x.omega[k] = o.angular_velocity_world_rad_s[k];
        x.alpha[k] = o.angular_acceleration_world_rad_s2[k];
      }
      for (int k = 0; k < 9; ++k)
        x.orientation[k] = o.orientation_obstacle_to_world[k];
      x.robot_radius = fc->robot_radius + s.radius_m;
      x.safety_margin = fc->safety_margin;
      x.omega_std = o.angular_velocity_std_rad_s;
      x.alpha_std = o.angular_acceleration_std_rad_s2;
      x.jerk_bound = fc->angular_jerk_bound;
      x.dt = fc->dt;
      x.confidence_sigma = fc->confidence_sigma;
      x.slices = fc->slices;
      Output certificate = evaluate(x);
      if (!certificate.valid || !std::isfinite(certificate.minimum_margin))
        return WM_STATUS_INTERNAL_ERROR;
      ++staged.evaluated_pairs;
      if (!certificate.safe)
        staged.safe = 0;
      bool lower = certificate.minimum_margin < staged.minimum_quadratic_margin;
      bool tie =
          certificate.minimum_margin == staged.minimum_quadratic_margin &&
          (s.link_id < staged.blocking_link_id ||
           (s.link_id == staged.blocking_link_id &&
            (s.sphere_id < staged.blocking_sphere_id ||
             (s.sphere_id == staged.blocking_sphere_id &&
              o.obstacle_id < staged.blocking_obstacle_id))));
      if (lower || tie) {
        staged.minimum_quadratic_margin = certificate.minimum_margin;
        staged.blocking_link_id = s.link_id;
        staged.blocking_sphere_id = s.sphere_id;
        staged.blocking_obstacle_id = o.obstacle_id;
      }
    }
  if (staged.safe) {
    staged.blocking_link_id = staged.blocking_sphere_id =
        staged.blocking_obstacle_id = 0;
  }
  wm_trajectory_filter_summary ss{};
  ss.struct_size = sizeof(ss);
  ss.abi_version = WM_TRAJECTORY_FILTER_ABI_VERSION;
  ss.status = WM_STATUS_OK;
  ss.cover_sphere_count = cs.sphere_count;
  ss.obstacle_count = no;
  ss.evaluated_pairs = staged.evaluated_pairs;
  ss.proposal_only = 1;
  std::memcpy(result, &staged, sizeof(staged));
  std::memcpy(summary, &ss, sizeof(ss));
  return WM_STATUS_OK;
} catch (...) {
  return WM_STATUS_INTERNAL_ERROR;
}
