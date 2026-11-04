#include "worldmodel_actuator_feasibility.h"
#include <cmath>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1U, CAPACITY = 2U, UNITS = 5U, ALIAS = 7U;
bool fin(double x) { return std::isfinite(x) != 0; }
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
double interp(const wm_actuator_model &m, double speed, bool positive) {
  const double *y =
      positive ? m.positive_effort_limits : m.negative_effort_limits;
  if (speed <= m.speed_knots[0])
    return y[0];
  for (uint32_t k = 1; k < m.knot_count; ++k)
    if (speed <= m.speed_knots[k]) {
      double t = (speed - m.speed_knots[k - 1]) /
                 (m.speed_knots[k] - m.speed_knots[k - 1]);
      return y[k - 1] + t * (y[k] - y[k - 1]);
    }
  return 0.0;
}
uint32_t quadrant(double speed, double effort) {
  if (speed == 0 || effort == 0)
    return 0;
  return speed > 0 ? (effort > 0 ? 0U : 1U) : (effort > 0 ? 2U : 3U);
}
} // namespace
extern "C" uint32_t wm_certify_actuator_feasibility(
    const wm_actuator_request *r, const wm_actuator_model *m, uint32_t n,
    const wm_actuator_observation *o, uint32_t no,
    const wm_actuator_exposure_state *p, uint32_t np, wm_actuator_result *out,
    uint32_t cap, wm_actuator_exposure_state *next, uint32_t scap,
    wm_actuator_summary *sum) {
  if (!r || !m || !o || !out || !next || !sum || n == 0 ||
      n > WM_MAX_ACTUATORS || no != n || cap < n || scap < n || np > n ||
      (np && !p))
    return INVALID;
  size_t on = sizeof(*out) * cap, sn = sizeof(*next) * scap;
  if (overlap(out, on, m, sizeof(*m) * n) ||
      overlap(out, on, o, sizeof(*o) * no) || overlap(out, on, next, sn) ||
      overlap(out, on, sum, sizeof(*sum)) ||
      overlap(next, sn, m, sizeof(*m) * n) ||
      overlap(next, sn, o, sizeof(*o) * no) ||
      overlap(next, sn, sum, sizeof(*sum)) ||
      overlap(sum, sizeof(*sum), m, sizeof(*m) * n) ||
      overlap(sum, sizeof(*sum), o, sizeof(*o) * no))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 10 ||
      r->time_unit != 3 || r->proposal_only != 1 || !fin(r->timestamp_s) ||
      r->timestamp_s < 0)
    return UNITS;
  wm_actuator_result tmp[32]{};
  wm_actuator_exposure_state st[32]{};
  bool all = true;
  double worst = -1;
  uint64_t wa = 0, wj = 0;
  uint32_t wc = 0;
  for (uint32_t i = 0; i < n; ++i) {
    const auto &a = m[i];
    if (a.struct_size != sizeof(a) || a.abi_version != 10 ||
        a.actuator_id == 0 || a.joint_id == 0 ||
        (a.joint_type != 1 && a.joint_type != 2) ||
        (a.effort_unit != (a.joint_type == 1 ? 5U : 4U)) ||
        a.speed_unit != (a.joint_type == 1 ? 2U : 1U) || a.quadrant_mask > 15 ||
        !fin(a.signed_motor_per_joint_ratio) ||
        a.signed_motor_per_joint_ratio == 0 || !fin(a.efficiency) ||
        a.efficiency <= 0 || a.efficiency > 1 ||
        !fin(a.continuous_effort_limit) || a.continuous_effort_limit <= 0 ||
        !fin(a.peak_effort_limit) ||
        a.peak_effort_limit < a.continuous_effort_limit ||
        !fin(a.maximum_peak_duration_s) || a.maximum_peak_duration_s < 0 ||
        !fin(a.no_load_speed) || a.no_load_speed <= 0 ||
        !fin(a.max_sample_gap_s) || a.max_sample_gap_s <= 0 ||
        a.knot_count < 2 || a.knot_count > 8)
      return INVALID;
    for (uint32_t j = 0; j < i; ++j)
      if (m[j].actuator_id == a.actuator_id || m[j].joint_id == a.joint_id)
        return INVALID;
    double last = -1;
    for (uint32_t k = 0; k < a.knot_count; ++k) {
      double x = a.speed_knots[k], u = a.positive_effort_limits[k],
             v = a.negative_effort_limits[k];
      if (!fin(x) || !fin(u) || !fin(v) || x < 0 || x <= last || u < 0 ||
          v < 0 ||
          (k && (u > a.positive_effort_limits[k - 1] ||
                 v > a.negative_effort_limits[k - 1])))
        return INVALID;
      last = x;
    }
    if (a.speed_knots[0] != 0 ||
        std::fabs(a.speed_knots[a.knot_count - 1] - a.no_load_speed) > 1e-12)
      return INVALID;
    int oi = -1, pi = -1;
    for (uint32_t j = 0; j < no; ++j)
      if (o[j].actuator_id == a.actuator_id) {
        if (oi >= 0)
          return INVALID;
        oi = (int)j;
      }
    for (uint32_t j = 0; j < np; ++j)
      if (p[j].actuator_id == a.actuator_id) {
        if (pi >= 0)
          return INVALID;
        pi = (int)j;
      }
    if (oi < 0 || o[oi].struct_size != sizeof(o[oi]) ||
        o[oi].abi_version != 10 || o[oi].joint_id != a.joint_id ||
        o[oi].effort_unit != a.effort_unit ||
        o[oi].speed_unit != a.speed_unit || !fin(o[oi].joint_velocity) ||
        !fin(o[oi].required_joint_effort))
      return UNITS;
    double js = o[oi].joint_velocity, je = o[oi].required_joint_effort,
           mp = je * js, ms = a.signed_motor_per_joint_ratio * js,
           me = mp >= 0 ? je / (a.signed_motor_per_joint_ratio * a.efficiency)
                        : a.efficiency * je / a.signed_motor_per_joint_ratio,
           motorp = me * ms, loss = motorp - mp, ae = std::fabs(me),
           as = std::fabs(ms);
    bool cont = ae <= a.continuous_effort_limit,
         peak = ae <= a.peak_effort_limit, speed = as <= a.no_load_speed;
    uint32_t q = quadrant(ms, me);
    bool quad = (a.quadrant_mask & (1U << q)) != 0;
    double envlim = interp(a, as, me >= 0),
           er = envlim > 0 ? ae / envlim : (ae == 0 ? 0 : INFINITY);
    bool env = er <= 1;
    double exposure = 0;
    if (pi >= 0) {
      if (p[pi].struct_size != sizeof(p[pi]) || p[pi].abi_version != 10 ||
          p[pi].initialized != 1 || p[pi].actuator_id != a.actuator_id ||
          !fin(p[pi].last_timestamp_s) || !fin(p[pi].peak_exposure_s) ||
          p[pi].peak_exposure_s < 0 ||
          r->timestamp_s < p[pi].last_timestamp_s ||
          r->timestamp_s - p[pi].last_timestamp_s > a.max_sample_gap_s)
        return INVALID;
      exposure = p[pi].peak_exposure_s +
                 (cont ? 0 : r->timestamp_s - p[pi].last_timestamp_s);
    }
    bool duration = exposure <= a.maximum_peak_duration_s;
    double ratios[6] = {ae / a.continuous_effort_limit,
                        ae / a.peak_effort_limit,
                        as / a.no_load_speed,
                        er,
                        quad ? 0 : INFINITY,
                        a.maximum_peak_duration_s > 0
                            ? exposure / a.maximum_peak_duration_s
                            : (exposure == 0 ? 0 : INFINITY)};
    uint32_t cons[6] = {1, 2, 3, 4, 5, 6};
    double mx = ratios[0];
    uint32_t lc = cons[0];
    for (int k = 1; k < 6; ++k)
      if (ratios[k] > mx) {
        mx = ratios[k];
        lc = cons[k];
      }
    bool feasible = peak && speed && env && quad && duration;
    all = all && feasible;
    if (mx > worst || (mx == worst && a.actuator_id < wa)) {
      worst = mx;
      wa = a.actuator_id;
      wj = a.joint_id;
      wc = lc;
    }
    auto &z = tmp[i];
    z.struct_size = sizeof(z);
    z.abi_version = 10;
    z.actuator_id = a.actuator_id;
    z.joint_id = a.joint_id;
    z.feasible = feasible;
    z.continuous_feasible = cont;
    z.peak_feasible = peak;
    z.speed_feasible = speed;
    z.envelope_feasible = env;
    z.quadrant_feasible = quad;
    z.peak_duration_feasible = duration;
    z.limiting_constraint = lc;
    z.motor_speed = ms;
    z.motor_effort = me;
    z.joint_power = mp;
    z.motor_power = motorp;
    z.modeled_loss_power = loss;
    z.continuous_ratio = ratios[0];
    z.peak_ratio = ratios[1];
    z.speed_ratio = ratios[2];
    z.envelope_ratio = er;
    z.peak_exposure_s = exposure;
    st[i].struct_size = sizeof(st[i]);
    st[i].abi_version = 10;
    st[i].initialized = 1;
    st[i].actuator_id = a.actuator_id;
    st[i].last_timestamp_s = r->timestamp_s;
    st[i].peak_exposure_s = exposure;
  }
  wm_actuator_summary ss{};
  ss.struct_size = sizeof(ss);
  ss.abi_version = 10;
  ss.status = 0;
  ss.actuator_count = n;
  ss.feasible = all;
  ss.proposal_only = 1;
  ss.candidate_id = r->candidate_id;
  ss.model_identity = r->model_identity;
  ss.trajectory_identity = r->trajectory_identity;
  ss.limiting_actuator_id = wa;
  ss.limiting_joint_id = wj;
  ss.limiting_constraint = wc;
  ss.maximum_constraint_ratio = worst;
  std::memcpy(out, tmp, n * sizeof(*out));
  std::memcpy(next, st, n * sizeof(*next));
  *sum = ss;
  return 0;
}
