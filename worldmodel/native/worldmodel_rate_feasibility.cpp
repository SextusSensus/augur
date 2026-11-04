#include "worldmodel_rate_feasibility.h"
#include "worldmodel_action_filter.h"
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>
static_assert(sizeof(wm_rate_request) == 48, "rate request x64");
static_assert(sizeof(wm_joint_rate_limit) == 40, "rate limit x64");
static_assert(sizeof(wm_joint_rate_certificate) == 120, "rate cert x64");
static_assert(sizeof(wm_rate_geometric_certificate) == 376,
              "rate geometric x64");
static bool rfspan(const void *p, std::size_t n, std::uintptr_t &b,
                   std::uintptr_t &e) {
  if (!p)
    return false;
  b = reinterpret_cast<std::uintptr_t>(p);
  if (n > std::numeric_limits<std::uintptr_t>::max() - b)
    return false;
  e = b + n;
  return true;
}
static bool rfo(const void *a, std::size_t an, const void *b, std::size_t bn) {
  std::uintptr_t ab = 0, ae = 0, bb = 0, be = 0;
  return !rfspan(a, an, ab, ae) || !rfspan(b, bn, bb, be) ||
         (ab < be && bb < ae);
}
static int tidx(const wm_joint_trajectory_endpoint *t, uint32_t n,
                uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (t[i].joint_id == id)
      return int(i);
  return -1;
}
static int lidx(const wm_joint_rate_limit *l, uint32_t n, uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (l[i].joint_id == id)
      return int(i);
  return -1;
}
extern "C" WM_KIN_API uint32_t
wm_certify_joint_rates(const wm_rate_request *r, const wm_kinematic_joint *j,
                       uint32_t nj, const wm_joint_trajectory_endpoint *t,
                       uint32_t nt, const wm_joint_rate_limit *l, uint32_t nl,
                       wm_joint_rate_certificate *out) try {
  if (!r || !j || !t || !l || !out)
    return WM_STATUS_NULL_POINTER;
  if (nj == 0 || nj > WM_MAX_KINEMATIC_JOINTS || nt != nj || nl != nj ||
      r->candidate_id == 0 || r->model_identity == 0 ||
      r->trajectory_identity == 0)
    return WM_STATUS_CAPACITY;
  const void *p[]{r, j, t, l, out};
  std::size_t z[]{sizeof(*r), std::size_t(nj) * sizeof(*j),
                  std::size_t(nt) * sizeof(*t), std::size_t(nl) * sizeof(*l),
                  sizeof(*out)};
  for (int a = 0; a < 5; ++a)
    for (int b = a + 1; b < 5; ++b)
      if (rfo(p[a], z[a], p[b], z[b]))
        return WM_STATUS_ALIAS_VIOLATION;
  if (r->struct_size != sizeof(*r) || out->struct_size != sizeof(*out))
    return WM_STATUS_STRUCT_SIZE_MISMATCH;
  if (r->abi_version != WM_RATE_FEASIBILITY_ABI_VERSION ||
      out->abi_version != WM_RATE_FEASIBILITY_ABI_VERSION)
    return WM_STATUS_VERSION_MISMATCH;
  if ((r->profile != WM_PROFILE_CONSTANT_VELOCITY &&
       r->profile != WM_PROFILE_CUBIC_SMOOTHSTEP) ||
      r->time_unit != WM_UNIT_SECOND || !std::isfinite(r->chosen_duration_s) ||
      r->chosen_duration_s <= 0)
    return WM_STATUS_INVALID_VALUE;
  double sv = r->profile == WM_PROFILE_CONSTANT_VELOCITY ? 1.0 : 1.5,
         sa = r->profile == WM_PROFILE_CONSTANT_VELOCITY ? 0.0 : 6.0;
  wm_joint_rate_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = WM_RATE_FEASIBILITY_ABI_VERSION;
  c.candidate_id = r->candidate_id;
  c.model_identity = r->model_identity;
  c.trajectory_identity = r->trajectory_identity;
  c.profile = r->profile;
  c.time_unit = WM_UNIT_SECOND;
  c.chosen_duration_s = r->chosen_duration_s;
  c.feasible = c.velocity_feasible = c.acceleration_feasible = 1;
  for (uint32_t i = 0; i < nj; ++i) {
    int ti = tidx(t, nt, j[i].joint_id), li = lidx(l, nl, j[i].joint_id);
    if (ti < 0 || li < 0)
      return WM_STATUS_INVALID_VALUE;
    const auto &x = t[ti];
    const auto &m = l[li];
    if (m.struct_size != sizeof(m) || x.struct_size != sizeof(x))
      return WM_STATUS_STRUCT_SIZE_MISMATCH;
    if (m.abi_version != WM_RATE_FEASIBILITY_ABI_VERSION ||
        x.abi_version != WM_TRAJECTORY_COVER_ABI_VERSION)
      return WM_STATUS_VERSION_MISMATCH;
    if (m.coordinate_unit != j[i].coordinate_unit ||
        x.coordinate_unit != j[i].coordinate_unit ||
        m.time_unit != WM_UNIT_SECOND || !std::isfinite(m.maximum_velocity) ||
        m.maximum_velocity <= 0 || !std::isfinite(m.maximum_acceleration) ||
        m.maximum_acceleration <= 0 || !std::isfinite(x.start_value) ||
        !std::isfinite(x.end_value))
      return WM_STATUS_INVALID_VALUE;
    for (uint32_t k = 0; k < i; ++k)
      if (m.joint_id == l[k].joint_id)
        return WM_STATUS_DUPLICATE_ID;
    double dq = std::abs(x.end_value - x.start_value);
    if (j[i].joint_type == WM_JOINT_FIXED && dq != 0)
      return WM_STATUS_INVALID_VALUE;
    double tv = dq * sv / m.maximum_velocity,
           ta = sa == 0 ? 0 : std::sqrt(dq * sa / m.maximum_acceleration);
    if (tv > c.minimum_velocity_duration_s ||
        (tv == c.minimum_velocity_duration_s &&
         j[i].joint_id < c.velocity_limiting_joint_id)) {
      c.minimum_velocity_duration_s = tv;
      c.velocity_limiting_joint_id = j[i].joint_id;
    }
    if (ta > c.minimum_acceleration_duration_s ||
        (ta == c.minimum_acceleration_duration_s &&
         j[i].joint_id < c.acceleration_limiting_joint_id)) {
      c.minimum_acceleration_duration_s = ta;
      c.acceleration_limiting_joint_id = j[i].joint_id;
    }
    double vr = dq * sv / (r->chosen_duration_s * m.maximum_velocity),
           ar = dq * sa /
                (r->chosen_duration_s * r->chosen_duration_s *
                 m.maximum_acceleration);
    c.maximum_velocity_ratio = std::max(c.maximum_velocity_ratio, vr);
    c.maximum_acceleration_ratio = std::max(c.maximum_acceleration_ratio, ar);
  }
  c.minimum_duration_s = std::max(c.minimum_velocity_duration_s,
                                  c.minimum_acceleration_duration_s);
  c.velocity_feasible = c.maximum_velocity_ratio <= 1;
  c.acceleration_feasible = c.maximum_acceleration_ratio <= 1;
  c.feasible = c.velocity_feasible && c.acceleration_feasible;
  std::memcpy(out, &c, sizeof(c));
  return WM_STATUS_OK;
} catch (...) {
  return WM_STATUS_INTERNAL_ERROR;
}
extern "C" WM_KIN_API uint32_t wm_certify_rate_and_geometry(
    const wm_rate_request *rr, const wm_joint_rate_limit *limits,
    uint32_t nlimits, const wm_kinematics_config *kc,
    const wm_cover_request *cr, const wm_filter_config *fc,
    const wm_kinematic_joint *j, uint32_t nj, const wm_kinematic_link *l,
    uint32_t nl, const wm_joint_trajectory_endpoint *t, uint32_t nt,
    const wm_obstacle_belief *o, uint32_t no, const wm_link_pair_exemption *e,
    uint32_t ne, wm_rate_geometric_certificate *out) try {
  if (!rr || !limits || !kc || !cr || !fc || !j || !l || !t || !o || !out ||
      (ne && !e))
    return WM_STATUS_NULL_POINTER;
  if (out->struct_size != sizeof(*out) ||
      out->abi_version != WM_RATE_FEASIBILITY_ABI_VERSION)
    return out->abi_version != WM_RATE_FEASIBILITY_ABI_VERSION
               ? WM_STATUS_VERSION_MISMATCH
               : WM_STATUS_STRUCT_SIZE_MISMATCH;
  wm_joint_rate_certificate rate{};
  rate.struct_size = sizeof(rate);
  rate.abi_version = WM_RATE_FEASIBILITY_ABI_VERSION;
  uint32_t a = wm_certify_joint_rates(rr, j, nj, t, nt, limits, nlimits, &rate);
  wm_unified_geometric_certificate geo{};
  geo.struct_size = sizeof(geo);
  geo.abi_version = WM_UNIFIED_CERTIFICATE_ABI_VERSION;
  wm_unified_certificate_summary gs{};
  gs.struct_size = sizeof(gs);
  gs.abi_version = WM_UNIFIED_CERTIFICATE_ABI_VERSION;
  uint32_t b = wm_certify_joint_trajectory_geometry(
      kc, cr, fc, j, nj, l, nl, t, nt, o, no, e, ne, rr->model_identity,
      rr->trajectory_identity, &geo, &gs);
  if (a)
    return a;
  if (b)
    return b;
  if (rate.candidate_id != geo.candidate_id ||
      rate.model_identity != geo.model_identity ||
      rate.trajectory_identity != geo.trajectory_identity)
    return WM_STATUS_INTERNAL_ERROR;
  wm_rate_geometric_certificate c{};
  c.struct_size = sizeof(c);
  c.abi_version = WM_RATE_FEASIBILITY_ABI_VERSION;
  c.safe = rate.feasible && geo.safe;
  c.blocking_domains = (rate.feasible ? 0u : 1u) | (geo.safe ? 0u : 2u);
  c.candidate_id = rate.candidate_id;
  c.model_identity = rate.model_identity;
  c.trajectory_identity = rate.trajectory_identity;
  c.rate_certificate = rate;
  c.geometric_certificate = geo;
  std::memcpy(out, &c, sizeof(c));
  return WM_STATUS_OK;
} catch (...) {
  return WM_STATUS_INTERNAL_ERROR;
}
