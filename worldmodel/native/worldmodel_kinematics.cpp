#include "worldmodel_kinematics.h"
#include "worldmodel_action_filter.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>

static_assert(sizeof(wm_kinematics_config) == 160,
              "kinematics config x64 layout");
static_assert(sizeof(wm_kinematic_joint) == 112, "kinematic joint x64 layout");
static_assert(sizeof(wm_kinematic_link) == 208, "kinematic link x64 layout");
static_assert(sizeof(wm_joint_coordinate) == 32, "coordinate x64 layout");
static_assert(sizeof(wm_link_kinematics_result) == 3280, "result x64 layout");
static_assert(sizeof(wm_kinematics_summary) == 288, "summary x64 layout");
using Mat4 = std::array<double, 16>;
using Vec3 = std::array<double, 3>;
using Twist = std::array<double, 6>;
static Mat4 identity4() {
  return {1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1};
}
static Mat4 multiply4(const Mat4 &a, const Mat4 &b) {
  Mat4 c{};
  for (int i = 0; i < 4; ++i)
    for (int j = 0; j < 4; ++j)
      for (int k = 0; k < 4; ++k)
        c[4 * i + j] += a[4 * i + k] * b[4 * k + j];
  return c;
}
static Vec3 transform_point(const Mat4 &t, const double *p) {
  return {t[0] * p[0] + t[1] * p[1] + t[2] * p[2] + t[3],
          t[4] * p[0] + t[5] * p[1] + t[6] * p[2] + t[7],
          t[8] * p[0] + t[9] * p[1] + t[10] * p[2] + t[11]};
}
static double dot3(const double *a, const double *b) {
  return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}
static Vec3 cross3(const double *a, const double *b) {
  return {a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
          a[0] * b[1] - a[1] * b[0]};
}
static bool finite_array(const double *p, std::size_t n) {
  for (std::size_t i = 0; i < n; ++i)
    if (!std::isfinite(p[i]))
      return false;
  return true;
}
static bool rigid(const double *p) {
  if (!finite_array(p, 16) || std::abs(p[12]) > 1e-12 ||
      std::abs(p[13]) > 1e-12 || std::abs(p[14]) > 1e-12 ||
      std::abs(p[15] - 1) > 1e-12)
    return false;
  for (int i = 0; i < 3; ++i)
    for (int j = 0; j < 3; ++j) {
      double s = 0;
      for (int k = 0; k < 3; ++k)
        s += p[4 * k + i] * p[4 * k + j];
      if (std::abs(s - (i == j ? 1.0 : 0.0)) > 1e-9)
        return false;
    }
  double d = p[0] * (p[5] * p[10] - p[6] * p[9]) -
             p[1] * (p[4] * p[10] - p[6] * p[8]) +
             p[2] * (p[4] * p[9] - p[5] * p[8]);
  return std::abs(d - 1) < 1e-9;
}
static Mat4 inverse_rigid(const Mat4 &t) {
  Mat4 r = identity4();
  for (int i = 0; i < 3; ++i)
    for (int j = 0; j < 3; ++j)
      r[4 * i + j] = t[4 * j + i];
  for (int i = 0; i < 3; ++i)
    r[4 * i + 3] =
        -(r[4 * i] * t[3] + r[4 * i + 1] * t[7] + r[4 * i + 2] * t[11]);
  return r;
}
static Twist adjoint(const Mat4 &t, const Twist &s) {
  Twist y{};
  for (int i = 0; i < 3; ++i) {
    for (int j = 0; j < 3; ++j) {
      y[i] += t[4 * i + j] * s[j];
      y[i + 3] += t[4 * i + j] * s[j + 3];
    }
  }
  double p[3]{t[3], t[7], t[11]};
  Vec3 pxw = cross3(p, y.data());
  for (int i = 0; i < 3; ++i)
    y[i + 3] += pxw[i];
  return y;
}
static Mat4 exponential(const wm_kinematic_joint &j, double q) {
  Mat4 t = identity4();
  const double *w = j.space_screw_model, *v = j.space_screw_model + 3;
  if (j.joint_type == WM_JOINT_FIXED)
    return t;
  if (j.joint_type == WM_JOINT_PRISMATIC) {
    t[3] = v[0] * q;
    t[7] = v[1] * q;
    t[11] = v[2] * q;
    return t;
  }
  double c = std::cos(q), s = std::sin(q), one = 1 - c;
  double x = w[0], y = w[1], z = w[2];
  t[0] = c + x * x * one;
  t[1] = x * y * one - z * s;
  t[2] = x * z * one + y * s;
  t[4] = y * x * one + z * s;
  t[5] = c + y * y * one;
  t[6] = y * z * one - x * s;
  t[8] = z * x * one - y * s;
  t[9] = z * y * one + x * s;
  t[10] = c + z * z * one;
  Vec3 wxv = cross3(w, v), wxwxv = cross3(w, wxv.data());
  t[3] = wxv[0] * (1 - c) + wxwxv[0] * (q - s) + v[0] * q;
  t[7] = wxv[1] * (1 - c) + wxwxv[1] * (q - s) + v[1] * q;
  t[11] = wxv[2] * (1 - c) + wxwxv[2] * (q - s) + v[2] * q;
  return t;
}
static bool span(const void *p, std::size_t n, std::uintptr_t &b,
                 std::uintptr_t &e) {
  if (!p)
    return false;
  b = reinterpret_cast<std::uintptr_t>(p);
  if (n > std::numeric_limits<std::uintptr_t>::max() - b)
    return false;
  e = b + n;
  return true;
}
static bool overlap(const void *a, std::size_t an, const void *b,
                    std::size_t bn) {
  std::uintptr_t ab = 0, ae = 0, bb = 0, be = 0;
  return !span(a, an, ab, ae) || !span(b, bn, bb, be) || (ab < be && bb < ae);
}
static int link_index(const wm_kinematic_link *l, uint32_t n, uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (l[i].link_id == id)
      return int(i);
  return -1;
}
static int joint_index(const wm_kinematic_joint *j, uint32_t n, uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (j[i].joint_id == id)
      return int(i);
  return -1;
}
static int coordinate_index(const wm_joint_coordinate *q, uint32_t n,
                            uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (q[i].joint_id == id)
      return int(i);
  return -1;
}

extern "C" WM_KIN_API uint32_t wm_evaluate_forward_kinematics(
    const wm_kinematics_config *c, const wm_kinematic_joint *joints,
    uint32_t nj, const wm_kinematic_link *links, uint32_t nl,
    const wm_joint_coordinate *q, uint32_t nq,
    wm_link_kinematics_result *results, uint32_t capacity,
    wm_kinematics_summary *summary) try {
  if (!c || !joints || !links || !q || !results || !summary)
    return WM_STATUS_NULL_POINTER;
  if (c->struct_size != sizeof(*c) || summary->struct_size != sizeof(*summary))
    return WM_STATUS_STRUCT_SIZE_MISMATCH;
  if (c->abi_version != WM_KINEMATICS_ABI_VERSION ||
      summary->abi_version != WM_KINEMATICS_ABI_VERSION)
    return WM_STATUS_VERSION_MISMATCH;
  if (nj == 0 || nj > WM_MAX_KINEMATIC_JOINTS || nl == 0 ||
      nl > WM_MAX_KINEMATIC_LINKS || nq != nj || capacity < nl)
    return WM_STATUS_CAPACITY;
  const void *ptr[]{c, joints, links, q, results, summary};
  std::size_t sz[]{sizeof(*c),
                   std::size_t(nj) * sizeof(*joints),
                   std::size_t(nl) * sizeof(*links),
                   std::size_t(nq) * sizeof(*q),
                   std::size_t(capacity) * sizeof(*results),
                   sizeof(*summary)};
  for (int i = 0; i < 6; ++i)
    for (int k = i + 1; k < 6; ++k)
      if (overlap(ptr[i], sz[i], ptr[k], sz[k]))
        return WM_STATUS_ALIAS_VIOLATION;
  if (!rigid(c->model_to_world) || c->position_unit != WM_UNIT_METER ||
      c->angle_unit != WM_UNIT_RADIAN || c->world_frame != WM_FRAME_WORLD ||
      c->model_frame == 0 || c->proposal_only != 1)
    return WM_STATUS_INVALID_VALUE;
  Mat4 base{};
  std::copy(c->model_to_world, c->model_to_world + 16, base.begin());
  uint32_t roots = 0;
  for (uint32_t i = 0; i < nl; ++i) {
    const auto &l = links[i];
    if (l.struct_size != sizeof(l))
      return WM_STATUS_STRUCT_SIZE_MISMATCH;
    if (l.abi_version != WM_KINEMATICS_ABI_VERSION)
      return WM_STATUS_VERSION_MISMATCH;
    if (l.link_id == 0 || !rigid(l.home_link_to_model) ||
        !finite_array(l.capsule_start_link_m, 3) ||
        !finite_array(l.capsule_end_link_m, 3) ||
        !std::isfinite(l.capsule_radius_m) || l.capsule_radius_m < 0)
      return WM_STATUS_INVALID_VALUE;
    if (l.parent_joint_id == 0)
      ++roots;
    for (uint32_t k = 0; k < i; ++k)
      if (l.link_id == links[k].link_id)
        return WM_STATUS_DUPLICATE_ID;
  }
  if (roots != 1)
    return WM_STATUS_INVALID_VALUE;
  for (uint32_t i = 0; i < nj; ++i) {
    const auto &j = joints[i];
    if (j.struct_size != sizeof(j))
      return WM_STATUS_STRUCT_SIZE_MISMATCH;
    if (j.abi_version != WM_KINEMATICS_ABI_VERSION)
      return WM_STATUS_VERSION_MISMATCH;
    if (j.joint_id == 0 || j.parent_link_id == 0 || j.child_link_id == 0 ||
        j.parent_link_id == j.child_link_id ||
        link_index(links, nl, j.parent_link_id) < 0 ||
        link_index(links, nl, j.child_link_id) < 0 ||
        !finite_array(j.space_screw_model, 6) ||
        !std::isfinite(j.lower_limit) || !std::isfinite(j.upper_limit) ||
        j.lower_limit > j.upper_limit)
      return WM_STATUS_INVALID_VALUE;
    for (uint32_t k = 0; k < i; ++k)
      if (j.joint_id == joints[k].joint_id)
        return WM_STATUS_DUPLICATE_ID;
    double wn = std::sqrt(dot3(j.space_screw_model, j.space_screw_model)),
           vn = std::sqrt(
               dot3(j.space_screw_model + 3, j.space_screw_model + 3));
    if (j.joint_type == WM_JOINT_REVOLUTE) {
      if (j.coordinate_unit != WM_UNIT_RADIAN || std::abs(wn - 1) > 1e-9 ||
          std::abs(dot3(j.space_screw_model, j.space_screw_model + 3)) > 1e-9)
        return WM_STATUS_INVALID_VALUE;
    } else if (j.joint_type == WM_JOINT_PRISMATIC) {
      if (j.coordinate_unit != WM_UNIT_METER || wn > 1e-12 ||
          std::abs(vn - 1) > 1e-9)
        return WM_STATUS_INVALID_VALUE;
    } else if (j.joint_type == WM_JOINT_FIXED) {
      if (j.coordinate_unit != WM_UNIT_RADIAN || wn > 1e-12 || vn > 1e-12 ||
          j.lower_limit != 0 || j.upper_limit != 0)
        return WM_STATUS_INVALID_VALUE;
    } else
      return WM_STATUS_INVALID_VALUE;
    int child = link_index(links, nl, j.child_link_id);
    if (child < 0 || links[child].parent_joint_id != j.joint_id)
      return WM_STATUS_INVALID_VALUE;
  }
  for (uint32_t i = 0; i < nq; ++i) {
    if (q[i].struct_size != sizeof(q[i]))
      return WM_STATUS_STRUCT_SIZE_MISMATCH;
    if (q[i].abi_version != WM_KINEMATICS_ABI_VERSION)
      return WM_STATUS_VERSION_MISMATCH;
    int ji = joint_index(joints, nj, q[i].joint_id);
    if (ji < 0 || !std::isfinite(q[i].value) ||
        q[i].coordinate_unit != joints[ji].coordinate_unit ||
        q[i].value < joints[ji].lower_limit ||
        q[i].value > joints[ji].upper_limit)
      return WM_STATUS_INVALID_VALUE;
    for (uint32_t k = 0; k < i; ++k)
      if (q[i].joint_id == q[k].joint_id)
        return WM_STATUS_DUPLICATE_ID;
  }
  std::array<uint32_t, WM_MAX_KINEMATIC_JOINTS> joint_order{};
  for (uint32_t i = 0; i < nj; ++i)
    joint_order[i] = i;
  std::sort(joint_order.begin(), joint_order.begin() + nj,
            [&](uint32_t a, uint32_t b) {
              return joints[a].joint_id < joints[b].joint_id;
            });
  std::array<uint32_t, WM_MAX_KINEMATIC_LINKS> link_order{};
  for (uint32_t i = 0; i < nl; ++i)
    link_order[i] = i;
  std::sort(link_order.begin(), link_order.begin() + nl,
            [&](uint32_t a, uint32_t b) {
              return links[a].link_id < links[b].link_id;
            });
  std::array<wm_link_kinematics_result, WM_MAX_KINEMATIC_LINKS> staged{};
  for (uint32_t outi = 0; outi < nl; ++outi) {
    const auto &link = links[link_order[outi]];
    std::array<uint32_t, WM_MAX_KINEMATIC_JOINTS> path{};
    uint32_t depth = 0;
    const wm_kinematic_link *current = &link;
    while (current->parent_joint_id != 0) {
      if (depth >= nj)
        return WM_STATUS_INVALID_VALUE;
      int ji = joint_index(joints, nj, current->parent_joint_id);
      if (ji < 0 || joints[ji].child_link_id != current->link_id)
        return WM_STATUS_INVALID_VALUE;
      path[depth++] = uint32_t(ji);
      int parent = link_index(links, nl, joints[ji].parent_link_id);
      if (parent < 0)
        return WM_STATUS_INVALID_VALUE;
      current = &links[parent];
    }
    Mat4 prefix = identity4();
    std::array<Twist, WM_MAX_KINEMATIC_JOINTS> jmodel{};
    for (uint32_t rev = 0; rev < depth; ++rev) {
      uint32_t ji = path[depth - 1 - rev];
      Twist screw{};
      std::copy(joints[ji].space_screw_model, joints[ji].space_screw_model + 6,
                screw.begin());
      for (uint32_t col = 0; col < nj; ++col)
        if (joint_order[col] == ji)
          jmodel[col] = adjoint(prefix, screw);
      int qi = coordinate_index(q, nq, joints[ji].joint_id);
      if (qi < 0)
        return WM_STATUS_INVALID_VALUE;
      prefix = multiply4(prefix, exponential(joints[ji], q[qi].value));
    }
    Mat4 home{};
    std::copy(link.home_link_to_model, link.home_link_to_model + 16,
              home.begin());
    Mat4 world = multiply4(base, multiply4(prefix, home));
    auto &r = staged[outi];
    r.struct_size = sizeof(r);
    r.abi_version = WM_KINEMATICS_ABI_VERSION;
    r.link_id = link.link_id;
    std::copy(world.begin(), world.end(), r.link_to_world);
    Vec3 a = transform_point(world, link.capsule_start_link_m),
         b = transform_point(world, link.capsule_end_link_m);
    std::copy(a.begin(), a.end(), r.capsule_start_world_m);
    std::copy(b.begin(), b.end(), r.capsule_end_world_m);
    r.capsule_radius_m = link.capsule_radius_m;
    r.jacobian_columns = nj;
    Mat4 winv = inverse_rigid(world);
    for (uint32_t col = 0; col < nj; ++col) {
      Twist sw = adjoint(base, jmodel[col]), body = adjoint(winv, sw);
      for (int row = 0; row < 6; ++row) {
        r.spatial_jacobian[6 * col + row] = sw[row];
        r.body_jacobian[6 * col + row] = body[row];
      }
    }
  }
  wm_kinematics_summary staged_summary{};
  staged_summary.struct_size = sizeof(staged_summary);
  staged_summary.abi_version = WM_KINEMATICS_ABI_VERSION;
  staged_summary.status = WM_STATUS_OK;
  staged_summary.joint_count = nj;
  staged_summary.link_count = nl;
  staged_summary.proposal_only = 1;
  for (uint32_t i = 0; i < nj; ++i)
    staged_summary.joint_column_ids[i] = joints[joint_order[i]].joint_id;
  std::memcpy(results, staged.data(), std::size_t(nl) * sizeof(*results));
  std::memcpy(summary, &staged_summary, sizeof(*summary));
  return WM_STATUS_OK;
} catch (...) {
  return WM_STATUS_INTERNAL_ERROR;
}
