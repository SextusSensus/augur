#include "worldmodel_self_collision.h"
#include "worldmodel_action_filter.h"
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>
static_assert(sizeof(wm_link_pair_exemption) == 24, "self exemption x64");
static_assert(sizeof(wm_self_collision_result) == 96, "self result x64");
static_assert(sizeof(wm_self_collision_summary) == 40, "self summary x64");
static bool scspan(const void *p, std::size_t n, std::uintptr_t &b,
                   std::uintptr_t &e) {
  if (!p)
    return false;
  b = reinterpret_cast<std::uintptr_t>(p);
  if (n > std::numeric_limits<std::uintptr_t>::max() - b)
    return false;
  e = b + n;
  return true;
}
static bool sco(const void *a, std::size_t an, const void *b, std::size_t bn) {
  std::uintptr_t ab = 0, ae = 0, bb = 0, be = 0;
  return !scspan(a, an, ab, ae) || !scspan(b, bn, bb, be) ||
         (ab < be && bb < ae);
}
static bool known(const wm_kinematic_link *l, uint32_t n, uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (l[i].link_id == id)
      return true;
  return false;
}
static bool exempt(const wm_link_pair_exemption *e, uint32_t n, uint64_t a,
                   uint64_t b) {
  if (a > b) {
    uint64_t t = a;
    a = b;
    b = t;
  }
  for (uint32_t i = 0; i < n; ++i)
    if (e[i].lower_link_id == a && e[i].upper_link_id == b)
      return true;
  return false;
}
extern "C" WM_KIN_API uint32_t wm_filter_joint_trajectory_self_collision(
    const wm_kinematics_config *c, const wm_cover_request *r,
    const wm_kinematic_joint *j, uint32_t nj, const wm_kinematic_link *l,
    uint32_t nl, const wm_joint_trajectory_endpoint *t, uint32_t nt,
    const wm_link_pair_exemption *e, uint32_t ne, wm_self_collision_result *out,
    wm_self_collision_summary *summary) try {
  if (!c || !r || !j || !l || !t || !out || !summary || (ne && !e))
    return WM_STATUS_NULL_POINTER;
  if (nj == 0 || nj > WM_MAX_KINEMATIC_JOINTS || nl < 2 ||
      nl > WM_MAX_KINEMATIC_LINKS || nt != nj ||
      ne > WM_MAX_SELF_COLLISION_EXEMPTIONS)
    return WM_STATUS_CAPACITY;
  const void *p[]{c, r, j, l, t, e, out, summary};
  std::size_t z[]{sizeof(*c),
                  sizeof(*r),
                  std::size_t(nj) * sizeof(*j),
                  std::size_t(nl) * sizeof(*l),
                  std::size_t(nt) * sizeof(*t),
                  std::size_t(ne) * sizeof(*e),
                  sizeof(*out),
                  sizeof(*summary)};
  for (int a = 0; a < 8; ++a)
    for (int b = a + 1; b < 8; ++b)
      if (z[a] && z[b] && sco(p[a], z[a], p[b], z[b]))
        return WM_STATUS_ALIAS_VIOLATION;
  if (out->struct_size != sizeof(*out) ||
      summary->struct_size != sizeof(*summary))
    return WM_STATUS_STRUCT_SIZE_MISMATCH;
  if (out->abi_version != WM_SELF_COLLISION_ABI_VERSION ||
      summary->abi_version != WM_SELF_COLLISION_ABI_VERSION)
    return WM_STATUS_VERSION_MISMATCH;
  for (uint32_t i = 0; i < ne; ++i) {
    if (e[i].struct_size != sizeof(e[i]))
      return WM_STATUS_STRUCT_SIZE_MISMATCH;
    if (e[i].abi_version != WM_SELF_COLLISION_ABI_VERSION)
      return WM_STATUS_VERSION_MISMATCH;
    if (e[i].lower_link_id == 0 || e[i].lower_link_id >= e[i].upper_link_id ||
        !known(l, nl, e[i].lower_link_id) || !known(l, nl, e[i].upper_link_id))
      return WM_STATUS_INVALID_VALUE;
    for (uint32_t k = 0; k < i; ++k)
      if (e[k].lower_link_id == e[i].lower_link_id &&
          e[k].upper_link_id == e[i].upper_link_id)
        return WM_STATUS_DUPLICATE_ID;
  }
  std::array<wm_cover_sphere, WM_MAX_COVER_SPHERES> spheres{};
  wm_cover_summary cs{};
  cs.struct_size = sizeof(cs);
  cs.abi_version = WM_TRAJECTORY_COVER_ABI_VERSION;
  uint32_t status = wm_generate_joint_trajectory_cover(
      c, r, j, nj, l, nl, t, nt, spheres.data(), WM_MAX_COVER_SPHERES, &cs);
  if (status)
    return status;
  uint32_t enabled = 0;
  for (uint32_t a = 0; a < nl; ++a)
    for (uint32_t b = a + 1; b < nl; ++b)
      if (!exempt(e, ne, l[a].link_id, l[b].link_id))
        ++enabled;
  wm_self_collision_result staged{};
  staged.struct_size = sizeof(staged);
  staged.abi_version = WM_SELF_COLLISION_ABI_VERSION;
  staged.candidate_id = r->candidate_id;
  staged.safe = 1;
  staged.minimum_signed_separation_m = std::numeric_limits<double>::infinity();
  staged.cover_sphere_count = cs.sphere_count;
  staged.enabled_link_pairs = enabled;
  for (uint32_t a = 0; a < cs.sphere_count; ++a)
    for (uint32_t b = a + 1; b < cs.sphere_count; ++b) {
      const auto &A = spheres[a];
      const auto &B = spheres[b];
      if (A.link_id == B.link_id || exempt(e, ne, A.link_id, B.link_id))
        continue;
      double lo = std::max(A.temporal_start, B.temporal_start),
             hi = std::min(A.temporal_end, B.temporal_end);
      if (lo > hi)
        continue;
      if (staged.evaluated_sphere_pairs == UINT32_MAX)
        return WM_STATUS_CAPACITY;
      ++staged.evaluated_sphere_pairs;
      double dx = A.center_world_m[0] - B.center_world_m[0],
             dy = A.center_world_m[1] - B.center_world_m[1],
             dz = A.center_world_m[2] - B.center_world_m[2];
      double sep =
          std::sqrt(dx * dx + dy * dy + dz * dz) - A.radius_m - B.radius_m;
      if (!std::isfinite(sep))
        return WM_STATUS_INTERNAL_ERROR;
      if (sep <= 0)
        staged.safe = 0;
      uint64_t al = A.link_id, bl = B.link_id, as = A.sphere_id,
               bs = B.sphere_id;
      if (al > bl) {
        uint64_t x = al;
        al = bl;
        bl = x;
        x = as;
        as = bs;
        bs = x;
      }
      bool lower = sep < staged.minimum_signed_separation_m;
      bool tie = sep == staged.minimum_signed_separation_m &&
                 (al < staged.blocking_lower_link_id ||
                  (al == staged.blocking_lower_link_id &&
                   (bl < staged.blocking_upper_link_id ||
                    (bl == staged.blocking_upper_link_id &&
                     (as < staged.blocking_lower_sphere_id ||
                      (as == staged.blocking_lower_sphere_id &&
                       bs < staged.blocking_upper_sphere_id))))));
      if (lower || tie) {
        staged.minimum_signed_separation_m = sep;
        staged.blocking_lower_link_id = al;
        staged.blocking_upper_link_id = bl;
        staged.blocking_lower_sphere_id = as;
        staged.blocking_upper_sphere_id = bs;
        staged.overlap_start = lo;
        staged.overlap_end = hi;
      }
    }
  if (staged.safe)
    staged.blocking_lower_link_id = staged.blocking_upper_link_id =
        staged.blocking_lower_sphere_id = staged.blocking_upper_sphere_id = 0;
  wm_self_collision_summary ss{};
  ss.struct_size = sizeof(ss);
  ss.abi_version = WM_SELF_COLLISION_ABI_VERSION;
  ss.status = WM_STATUS_OK;
  ss.cover_sphere_count = cs.sphere_count;
  ss.enabled_link_pairs = enabled;
  ss.evaluated_sphere_pairs = staged.evaluated_sphere_pairs;
  ss.proposal_only = 1;
  std::memcpy(out, &staged, sizeof(staged));
  std::memcpy(summary, &ss, sizeof(ss));
  return WM_STATUS_OK;
} catch (...) {
  return WM_STATUS_INTERNAL_ERROR;
}
