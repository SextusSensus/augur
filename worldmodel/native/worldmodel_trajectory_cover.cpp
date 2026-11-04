#include "worldmodel_trajectory_cover.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>
static_assert(sizeof(wm_joint_trajectory_endpoint) == 40,
              "trajectory endpoint x64");
static_assert(sizeof(wm_cover_request) == 24, "cover request x64");
static_assert(sizeof(wm_cover_sphere) == 120, "cover sphere x64");
static_assert(sizeof(wm_cover_summary) == 48, "cover summary x64");
static bool cvfinite(const double *p, std::size_t n) {
  for (std::size_t i = 0; i < n; ++i)
    if (!std::isfinite(p[i]))
      return false;
  return true;
}
static bool cvspan(const void *p, std::size_t n, std::uintptr_t &b,
                   std::uintptr_t &e) {
  if (!p)
    return false;
  b = reinterpret_cast<std::uintptr_t>(p);
  if (n > std::numeric_limits<std::uintptr_t>::max() - b)
    return false;
  e = b + n;
  return true;
}
static bool cvoverlap(const void *a, std::size_t an, const void *b,
                      std::size_t bn) {
  std::uintptr_t ab = 0, ae = 0, bb = 0, be = 0;
  return !cvspan(a, an, ab, ae) || !cvspan(b, bn, bb, be) ||
         (ab < be && bb < ae);
}
static int trajectory_index(const wm_joint_trajectory_endpoint *t, uint32_t n,
                            uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (t[i].joint_id == id)
      return int(i);
  return -1;
}
static double norm3(const double *p) {
  return std::sqrt(p[0] * p[0] + p[1] * p[1] + p[2] * p[2]);
}
extern "C" WM_KIN_API uint32_t wm_generate_joint_trajectory_cover(
    const wm_kinematics_config *c, const wm_cover_request *request,
    const wm_kinematic_joint *joints, uint32_t nj,
    const wm_kinematic_link *links, uint32_t nl,
    const wm_joint_trajectory_endpoint *trajectory, uint32_t nt,
    wm_cover_sphere *spheres, uint32_t capacity,
    wm_cover_summary *summary) try {
  if (!c || !request || !joints || !links || !trajectory || !spheres ||
      !summary)
    return WM_STATUS_NULL_POINTER;
  if (c->struct_size != sizeof(*c) ||
      request->struct_size != sizeof(*request) ||
      summary->struct_size != sizeof(*summary))
    return WM_STATUS_STRUCT_SIZE_MISMATCH;
  if (c->abi_version != WM_KINEMATICS_ABI_VERSION ||
      request->abi_version != WM_TRAJECTORY_COVER_ABI_VERSION ||
      summary->abi_version != WM_TRAJECTORY_COVER_ABI_VERSION)
    return WM_STATUS_VERSION_MISMATCH;
  if (nj == 0 || nj > WM_MAX_KINEMATIC_JOINTS || nl == 0 ||
      nl > WM_MAX_KINEMATIC_LINKS || nt != nj ||
      request->maximum_level > WM_MAX_COVER_LEVEL || request->candidate_id == 0)
    return WM_STATUS_CAPACITY;
  uint32_t required = 0;
  for (uint32_t level = 0; level <= request->maximum_level; ++level) {
    uint32_t cells = UINT32_C(1) << level;
    if (cells > UINT32_MAX / cells || nl > UINT32_MAX / (cells * cells) ||
        required > UINT32_MAX - nl * cells * cells)
      return WM_STATUS_CAPACITY;
    required += nl * cells * cells;
  }
  if (required > WM_MAX_COVER_SPHERES || capacity < required)
    return WM_STATUS_CAPACITY;
  const void *p[]{c, request, joints, links, trajectory, spheres, summary};
  std::size_t z[]{sizeof(*c),
                  sizeof(*request),
                  std::size_t(nj) * sizeof(*joints),
                  std::size_t(nl) * sizeof(*links),
                  std::size_t(nt) * sizeof(*trajectory),
                  std::size_t(capacity) * sizeof(*spheres),
                  sizeof(*summary)};
  for (int i = 0; i < 7; ++i)
    for (int j = i + 1; j < 7; ++j)
      if (cvoverlap(p[i], z[i], p[j], z[j]))
        return WM_STATUS_ALIAS_VIOLATION;
  double prismatic_budget = 0;
  for (uint32_t i = 0; i < nt; ++i) {
    const auto &t = trajectory[i];
    if (t.struct_size != sizeof(t))
      return WM_STATUS_STRUCT_SIZE_MISMATCH;
    if (t.abi_version != WM_TRAJECTORY_COVER_ABI_VERSION)
      return WM_STATUS_VERSION_MISMATCH;
    if (!std::isfinite(t.start_value) || !std::isfinite(t.end_value) ||
        t.interpolation_type != 1)
      return WM_STATUS_INVALID_VALUE;
    for (uint32_t k = 0; k < i; ++k)
      if (t.joint_id == trajectory[k].joint_id)
        return WM_STATUS_DUPLICATE_ID;
    int ji = -1;
    for (uint32_t k = 0; k < nj; ++k)
      if (joints[k].joint_id == t.joint_id)
        ji = int(k);
    if (ji < 0 || t.coordinate_unit != joints[ji].coordinate_unit ||
        t.start_value < joints[ji].lower_limit ||
        t.start_value > joints[ji].upper_limit ||
        t.end_value < joints[ji].lower_limit ||
        t.end_value > joints[ji].upper_limit)
      return WM_STATUS_INVALID_VALUE;
    if (joints[ji].joint_type == WM_JOINT_PRISMATIC)
      prismatic_budget += std::max(std::abs(joints[ji].lower_limit),
                                   std::abs(joints[ji].upper_limit));
  }
  std::array<double, WM_MAX_KINEMATIC_LINKS> home_norm{};
  for (uint32_t li = 0; li < nl; ++li) {
    if (!cvfinite(links[li].home_link_to_model, 16) ||
        !cvfinite(links[li].capsule_start_link_m, 3) ||
        !cvfinite(links[li].capsule_end_link_m, 3) ||
        !std::isfinite(links[li].capsule_radius_m) ||
        links[li].capsule_radius_m < 0)
      return WM_STATUS_INVALID_VALUE;
    auto transformed = [&](const double *x) {
      double y[3]{links[li].home_link_to_model[0] * x[0] +
                      links[li].home_link_to_model[1] * x[1] +
                      links[li].home_link_to_model[2] * x[2] +
                      links[li].home_link_to_model[3],
                  links[li].home_link_to_model[4] * x[0] +
                      links[li].home_link_to_model[5] * x[1] +
                      links[li].home_link_to_model[6] * x[2] +
                      links[li].home_link_to_model[7],
                  links[li].home_link_to_model[8] * x[0] +
                      links[li].home_link_to_model[9] * x[1] +
                      links[li].home_link_to_model[10] * x[2] +
                      links[li].home_link_to_model[11]};
      return norm3(y);
    };
    home_norm[li] = std::max(transformed(links[li].capsule_start_link_m),
                             transformed(links[li].capsule_end_link_m)) +
                    prismatic_budget;
  }
  std::array<wm_cover_sphere, WM_MAX_COVER_SPHERES> staged{};
  uint32_t out = 0;
  std::array<wm_joint_coordinate, WM_MAX_KINEMATIC_JOINTS> coords{};
  std::array<wm_link_kinematics_result, WM_MAX_KINEMATIC_LINKS> fk{};
  wm_kinematics_summary fks{};
  for (uint32_t level = 0; level <= request->maximum_level; ++level) {
    uint32_t cells = UINT32_C(1) << level;
    for (uint32_t ti = 0; ti < cells; ++ti) {
      double t0 = double(ti) / cells, t1 = double(ti + 1) / cells,
             tm = .5 * (t0 + t1);
      double inflation = 0;
      for (uint32_t j = 0; j < nj; ++j) {
        int qi = trajectory_index(trajectory, nt, joints[j].joint_id);
        if (qi < 0)
          return WM_STATUS_INVALID_VALUE;
        coords[j].struct_size = sizeof(coords[j]);
        coords[j].abi_version = WM_KINEMATICS_ABI_VERSION;
        coords[j].joint_id = joints[j].joint_id;
        coords[j].coordinate_unit = joints[j].coordinate_unit;
        coords[j].value =
            trajectory[qi].start_value +
            tm * (trajectory[qi].end_value - trajectory[qi].start_value);
        double half =
            std::abs(trajectory[qi].end_value - trajectory[qi].start_value) /
            (2 * cells);
        if (joints[j].joint_type == WM_JOINT_PRISMATIC)
          inflation += half;
        else if (joints[j].joint_type == WM_JOINT_REVOLUTE) {
          double axis_point[3]{
              joints[j].space_screw_model[1] * joints[j].space_screw_model[5] -
                  joints[j].space_screw_model[2] *
                      joints[j].space_screw_model[4],
              joints[j].space_screw_model[2] * joints[j].space_screw_model[3] -
                  joints[j].space_screw_model[0] *
                      joints[j].space_screw_model[5],
              joints[j].space_screw_model[0] * joints[j].space_screw_model[4] -
                  joints[j].space_screw_model[1] *
                      joints[j].space_screw_model[3]};
          double maximum_home = 0;
          for (uint32_t li = 0; li < nl; ++li)
            maximum_home = std::max(maximum_home, home_norm[li]);
          double R = maximum_home + norm3(axis_point);
          inflation +=
              2 * R * std::sin(std::min(3.14159265358979323846, half) / 2);
        }
      }
      fks = {};
      fks.struct_size = sizeof(fks);
      fks.abi_version = WM_KINEMATICS_ABI_VERSION;
      uint32_t status = wm_evaluate_forward_kinematics(
          c, joints, nj, links, nl, coords.data(), nj, fk.data(), nl, &fks);
      if (status)
        return status;
      for (uint32_t li = 0; li < nl; ++li) {
        double dx = fk[li].capsule_end_world_m[0] -
                    fk[li].capsule_start_world_m[0],
               dy = fk[li].capsule_end_world_m[1] -
                    fk[li].capsule_start_world_m[1],
               dz = fk[li].capsule_end_world_m[2] -
                    fk[li].capsule_start_world_m[2],
               length = std::sqrt(dx * dx + dy * dy + dz * dz);
        for (uint32_t si = 0; si < cells; ++si) {
          double s0 = double(si) / cells, s1 = double(si + 1) / cells,
                 sm = .5 * (s0 + s1);
          auto &r = staged[out++];
          r.struct_size = sizeof(r);
          r.abi_version = WM_TRAJECTORY_COVER_ABI_VERSION;
          r.level = level;
          r.temporal_cell = ti;
          r.spatial_cell = si;
          r.candidate_id = request->candidate_id;
          r.link_id = fk[li].link_id;
          r.sphere_id = (uint64_t(level) << 56) | (uint64_t(ti) << 40) |
                        (uint64_t(si) << 24) | fk[li].link_id;
          for (int k = 0; k < 3; ++k)
            r.center_world_m[k] = fk[li].capsule_start_world_m[k] +
                                  sm * (fk[li].capsule_end_world_m[k] -
                                        fk[li].capsule_start_world_m[k]);
          r.radius_m =
              fk[li].capsule_radius_m + length / (2 * cells) + inflation;
          r.temporal_start = t0;
          r.temporal_end = t1;
          r.spatial_start = s0;
          r.spatial_end = s1;
          r.motion_inflation_m = inflation;
        }
      }
    }
  }
  wm_cover_summary ss{};
  ss.struct_size = sizeof(ss);
  ss.abi_version = WM_TRAJECTORY_COVER_ABI_VERSION;
  ss.status = WM_STATUS_OK;
  ss.level_count = request->maximum_level + 1;
  ss.sphere_count = out;
  ss.link_count = nl;
  ss.joint_count = nj;
  ss.proposal_only = 1;
  std::memcpy(spheres, staged.data(), std::size_t(out) * sizeof(*spheres));
  std::memcpy(summary, &ss, sizeof(*summary));
  return WM_STATUS_OK;
} catch (...) {
  return WM_STATUS_INTERNAL_ERROR;
}
