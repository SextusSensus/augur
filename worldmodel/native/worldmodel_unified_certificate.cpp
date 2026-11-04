#include "worldmodel_unified_certificate.h"
#include "worldmodel_action_filter.h"
#include <cstdint>
#include <cstring>
#include <limits>
static_assert(sizeof(wm_unified_geometric_certificate) == 216,
              "unified certificate x64");
static_assert(sizeof(wm_unified_certificate_summary) == 40,
              "unified summary x64");
static bool ucspan(const void *p, std::size_t n, std::uintptr_t &b,
                   std::uintptr_t &e) {
  if (!p)
    return false;
  b = reinterpret_cast<std::uintptr_t>(p);
  if (n > std::numeric_limits<std::uintptr_t>::max() - b)
    return false;
  e = b + n;
  return true;
}
static bool uco(const void *a, std::size_t an, const void *b, std::size_t bn) {
  std::uintptr_t ab = 0, ae = 0, bb = 0, be = 0;
  return !ucspan(a, an, ab, ae) || !ucspan(b, bn, bb, be) ||
         (ab < be && bb < ae);
}
extern "C" WM_KIN_API uint32_t wm_certify_joint_trajectory_geometry(
    const wm_kinematics_config *kc, const wm_cover_request *cr,
    const wm_filter_config *fc, const wm_kinematic_joint *j, uint32_t nj,
    const wm_kinematic_link *l, uint32_t nl,
    const wm_joint_trajectory_endpoint *t, uint32_t nt,
    const wm_obstacle_belief *o, uint32_t no, const wm_link_pair_exemption *e,
    uint32_t ne, uint64_t model_id, uint64_t trajectory_id,
    wm_unified_geometric_certificate *out,
    wm_unified_certificate_summary *summary) try {
  if (!kc || !cr || !fc || !j || !l || !t || !o || !out || !summary ||
      (ne && !e))
    return WM_STATUS_NULL_POINTER;
  if (nj == 0 || nj > WM_MAX_KINEMATIC_JOINTS || nl < 2 ||
      nl > WM_MAX_KINEMATIC_LINKS || nt != nj || no == 0 ||
      no > WM_MAX_OBSTACLES || ne > WM_MAX_SELF_COLLISION_EXEMPTIONS ||
      model_id == 0 || trajectory_id == 0)
    return WM_STATUS_CAPACITY;
  const void *p[]{kc, cr, fc, j, l, t, o, e, out, summary};
  std::size_t z[]{sizeof(*kc),
                  sizeof(*cr),
                  sizeof(*fc),
                  std::size_t(nj) * sizeof(*j),
                  std::size_t(nl) * sizeof(*l),
                  std::size_t(nt) * sizeof(*t),
                  std::size_t(no) * sizeof(*o),
                  std::size_t(ne) * sizeof(*e),
                  sizeof(*out),
                  sizeof(*summary)};
  for (int a = 0; a < 10; ++a)
    for (int b = a + 1; b < 10; ++b)
      if (z[a] && z[b] && uco(p[a], z[a], p[b], z[b]))
        return WM_STATUS_ALIAS_VIOLATION;
  if (out->struct_size != sizeof(*out) ||
      summary->struct_size != sizeof(*summary))
    return WM_STATUS_STRUCT_SIZE_MISMATCH;
  if (out->abi_version != WM_UNIFIED_CERTIFICATE_ABI_VERSION ||
      summary->abi_version != WM_UNIFIED_CERTIFICATE_ABI_VERSION)
    return WM_STATUS_VERSION_MISMATCH;
  wm_trajectory_filter_result ext{};
  ext.struct_size = sizeof(ext);
  ext.abi_version = WM_TRAJECTORY_FILTER_ABI_VERSION;
  wm_trajectory_filter_summary exts{};
  exts.struct_size = sizeof(exts);
  exts.abi_version = WM_TRAJECTORY_FILTER_ABI_VERSION;
  uint32_t a = wm_filter_joint_trajectory_cover(kc, cr, fc, j, nj, l, nl, t, nt,
                                                o, no, &ext, &exts);
  wm_self_collision_result self{};
  self.struct_size = sizeof(self);
  self.abi_version = WM_SELF_COLLISION_ABI_VERSION;
  wm_self_collision_summary selfs{};
  selfs.struct_size = sizeof(selfs);
  selfs.abi_version = WM_SELF_COLLISION_ABI_VERSION;
  uint32_t b = wm_filter_joint_trajectory_self_collision(
      kc, cr, j, nj, l, nl, t, nt, e, ne, &self, &selfs);
  if (a)
    return a;
  if (b)
    return b;
  if (ext.candidate_id != self.candidate_id ||
      ext.candidate_id != cr->candidate_id ||
      ext.cover_sphere_count != self.cover_sphere_count)
    return WM_STATUS_INTERNAL_ERROR;
  wm_unified_geometric_certificate staged{};
  staged.struct_size = sizeof(staged);
  staged.abi_version = WM_UNIFIED_CERTIFICATE_ABI_VERSION;
  staged.candidate_id = cr->candidate_id;
  staged.safe = ext.safe && self.safe;
  staged.blocking_domain =
      ext.safe ? (self.safe ? WM_BLOCK_NONE : WM_BLOCK_SELF)
               : (self.safe ? WM_BLOCK_EXTERNAL : WM_BLOCK_BOTH);
  staged.cover_level = cr->maximum_level;
  staged.cover_sphere_count = ext.cover_sphere_count;
  staged.model_identity = model_id;
  staged.trajectory_identity = trajectory_id;
  staged.external_certificate = ext;
  staged.self_certificate = self;
  wm_unified_certificate_summary ss{};
  ss.struct_size = sizeof(ss);
  ss.abi_version = WM_UNIFIED_CERTIFICATE_ABI_VERSION;
  ss.status = WM_STATUS_OK;
  ss.external_evaluated_pairs = ext.evaluated_pairs;
  ss.self_evaluated_pairs = self.evaluated_sphere_pairs;
  ss.proposal_only = 1;
  std::memcpy(out, &staged, sizeof(staged));
  std::memcpy(summary, &ss, sizeof(ss));
  return WM_STATUS_OK;
} catch (...) {
  return WM_STATUS_INTERNAL_ERROR;
}
