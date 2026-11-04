#include "worldmodel_floating_contact.h"
#include <cmath>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t OK = 0U, INVALID = 1U, CAPACITY = 2U, UNITS = 5U, ALIAS = 7U;
bool fin(double x) { return std::isfinite(x) != 0; }
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
void cross(const double *a, const double *b, double *c) {
  c[0] = a[1] * b[2] - a[2] * b[1];
  c[1] = a[2] * b[0] - a[0] * b[2];
  c[2] = a[0] * b[1] - a[1] * b[0];
}
void rv(const double *R, const double *x, double *y) {
  for (int i = 0; i < 3; ++i) {
    y[i] = 0;
    for (int j = 0; j < 3; ++j)
      y[i] += R[3 * i + j] * x[j];
  }
}
bool rot(const double *R) {
  for (int i = 0; i < 9; ++i)
    if (!fin(R[i]))
      return false;
  for (int i = 0; i < 3; ++i)
    for (int j = 0; j < 3; ++j) {
      double z = 0;
      for (int k = 0; k < 3; ++k)
        z += R[3 * k + i] * R[3 * k + j];
      if (std::fabs(z - (i == j ? 1. : 0.)) > 1e-9)
        return false;
    }
  double d = R[0] * (R[4] * R[8] - R[5] * R[7]) -
             R[1] * (R[3] * R[8] - R[5] * R[6]) +
             R[2] * (R[3] * R[7] - R[4] * R[6]);
  return std::fabs(d - 1) < 1e-9;
}
bool rigid(const double *T) {
  double R[9] = {T[0], T[1], T[2], T[4], T[5], T[6], T[8], T[9], T[10]};
  for (int i = 0; i < 16; ++i)
    if (!fin(T[i]))
      return false;
  return rot(R) && std::fabs(T[12]) + std::fabs(T[13]) + std::fabs(T[14]) +
                           std::fabs(T[15] - 1) <
                       1e-9;
}
bool inertia(const double *I) {
  for (int i = 0; i < 9; ++i)
    if (!fin(I[i]))
      return false;
  for (int i = 0; i < 3; ++i)
    for (int j = i + 1; j < 3; ++j)
      if (std::fabs(I[3 * i + j] - I[3 * j + i]) > 1e-10)
        return false;
  double a = I[0], b = I[1], c = I[2], d = I[4], e = I[5], f = I[8];
  return a > 0 && a * d - b * b > 0 &&
         a * (d * f - e * e) - b * (b * f - c * e) + c * (b * e - c * d) > 0;
}
void project(const double *z, const wm_support_contact &c, double *x) {
  double r = std::hypot(z[0], z[1]),
         a[4] = {r, std::fabs(z[3]), std::fabs(z[4]), std::fabs(z[5])},
         k[4] = {c.friction_coefficient, c.cop_half_extent_y_m,
                 c.cop_half_extent_x_m, c.torsion_coefficient_m};
  auto der = [&](double n) {
    double q = n - z[2];
    for (int i = 0; i < 4; ++i)
      q -= k[i] * std::fmax(a[i] - k[i] * n, 0.);
    return q;
  };
  double lo = 0, hi = c.maximum_normal_force_n, n;
  if (der(lo) >= 0)
    n = lo;
  else if (der(hi) <= 0)
    n = hi;
  else {
    for (int i = 0; i < 64; ++i) {
      double m = .5 * (lo + hi);
      if (der(m) < 0)
        lo = m;
      else
        hi = m;
    }
    n = .5 * (lo + hi);
  }
  double s = r > 0 ? std::fmin(1., c.friction_coefficient * n / r) : 0;
  x[0] = z[0] * s;
  x[1] = z[1] * s;
  x[2] = n;
  x[3] = std::fmax(-k[1] * n, std::fmin(k[1] * n, z[3]));
  x[4] = std::fmax(-k[2] * n, std::fmin(k[2] * n, z[4]));
  x[5] = std::fmax(-k[3] * n, std::fmin(k[3] * n, z[5]));
}
void map(const wm_support_contact &c, const double *x, double *w) {
  rv(c.contact_to_world, x, w);
  rv(c.contact_to_world, x + 3, w + 3);
  double pxf[3];
  cross(c.point_from_base_origin_world_m, w, pxf);
  for (int i = 0; i < 3; ++i)
    w[i + 3] += pxf[i];
}
void at(const wm_support_contact &c, const double *w, double *x) {
  double q[3];
  cross(w + 3, c.point_from_base_origin_world_m, q);
  double f[3] = {w[0] + q[0], w[1] + q[1], w[2] + q[2]};
  for (int i = 0; i < 3; ++i) {
    x[i] = 0;
    x[i + 3] = 0;
    for (int j = 0; j < 3; ++j) {
      x[i] += c.contact_to_world[3 * j + i] * f[j];
      x[i + 3] += c.contact_to_world[3 * j + i] * w[j + 3];
    }
  }
}
void required(const wm_floating_base_request *r,
              const wm_floating_base_model *b, double *req) {
  double R[9] = {b->base_to_world[0], b->base_to_world[1],
                 b->base_to_world[2], b->base_to_world[4],
                 b->base_to_world[5], b->base_to_world[6],
                 b->base_to_world[8], b->base_to_world[9],
                 b->base_to_world[10]},
         rc[3];
  rv(R, b->center_of_mass_base_m, rc);
  double aa[3], wwr[3], ac[3];
  cross(r->angular_acceleration_world_rad_s2, rc, aa);
  cross(r->angular_velocity_world_rad_s, rc, wwr);
  cross(r->angular_velocity_world_rad_s, wwr, ac);
  for (int i = 0; i < 3; ++i)
    ac[i] += r->linear_acceleration_base_origin_world_m_s2[i] + aa[i];
  for (int i = 0; i < 3; ++i)
    req[i] = b->mass_kg * (ac[i] - r->gravity_world_m_s2[i]);
  double RI[9]{}, Iw[9]{};
  for (int i = 0; i < 3; ++i)
    for (int j = 0; j < 3; ++j)
      for (int k = 0; k < 3; ++k)
        RI[3 * i + j] += R[3 * i + k] * b->inertia_com_base_kg_m2[3 * k + j];
  for (int i = 0; i < 3; ++i)
    for (int j = 0; j < 3; ++j)
      for (int k = 0; k < 3; ++k)
        Iw[3 * i + j] += RI[3 * i + k] * R[3 * j + k];
  double ia[3], iw[3], gyro[3], rcf[3];
  rv(Iw, r->angular_acceleration_world_rad_s2, ia);
  rv(Iw, r->angular_velocity_world_rad_s, iw);
  cross(r->angular_velocity_world_rad_s, iw, gyro);
  cross(rc, req, rcf);
  for (int i = 0; i < 3; ++i)
    req[i + 3] = ia[i] + gyro[i] + rcf[i];
  for (int i = 0; i < 6; ++i)
    req[i] -= r->external_wrench_base_origin_world[i] +
              r->articulated_wrench_base_origin_world[i];
}
} // namespace
extern "C" uint32_t wm_evaluate_floating_contact_feasibility(
    const wm_floating_base_request *r, const wm_floating_base_model *b,
    const wm_support_contact *c, uint32_t n, wm_contact_wrench_result *out,
    uint32_t cap, wm_floating_contact_summary *sum) {
  if (!r || !b || !sum || (n && (!c || !out)) || n > WM_MAX_SUPPORT_CONTACTS ||
      cap < n)
    return n > cap ? CAPACITY : INVALID;
  if ((n && overlap(out, sizeof(*out) * cap, c, sizeof(*c) * n)) ||
      overlap(sum, sizeof(*sum), r, sizeof(*r)) ||
      overlap(sum, sizeof(*sum), b, sizeof(*b)) ||
      (n && overlap(sum, sizeof(*sum), c, sizeof(*c) * n)))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 14 ||
      b->struct_size != sizeof(*b) || b->abi_version != 14 ||
      r->time_unit != 3 || r->force_unit != 4 || r->torque_unit != 5 ||
      r->proposal_only != 1 || b->position_unit != 1 || b->angle_unit != 2)
    return UNITS;
  if (!b->base_id || !rigid(b->base_to_world) || !fin(b->mass_kg) ||
      b->mass_kg <= 0 || !inertia(b->inertia_com_base_kg_m2) ||
      !fin(r->balance_tolerance) || r->balance_tolerance <= 0 ||
      !fin(r->solver_tolerance) || r->solver_tolerance <= 0 ||
      r->maximum_iterations == 0)
    return INVALID;
  for (double z : b->center_of_mass_base_m)
    if (!fin(z))
      return INVALID;
  for (double z : r->gravity_world_m_s2)
    if (!fin(z))
      return INVALID;
  for (double z : r->linear_acceleration_base_origin_world_m_s2)
    if (!fin(z))
      return INVALID;
  for (double z : r->angular_velocity_world_rad_s)
    if (!fin(z))
      return INVALID;
  for (double z : r->angular_acceleration_world_rad_s2)
    if (!fin(z))
      return INVALID;
  for (double z : r->external_wrench_base_origin_world)
    if (!fin(z))
      return INVALID;
  for (double z : r->articulated_wrench_base_origin_world)
    if (!fin(z))
      return INVALID;
  for (uint32_t i = 0; i < n; ++i) {
    if (c[i].struct_size != sizeof(c[i]) || c[i].abi_version != 14 ||
        !c[i].contact_id || !c[i].body_id || c[i].position_unit != 1 ||
        c[i].force_unit != 4 || c[i].torque_unit != 5 ||
        c[i].declared_stable != 1 || !rot(c[i].contact_to_world) ||
        !fin(c[i].friction_coefficient) || c[i].friction_coefficient < 0 ||
        !fin(c[i].maximum_normal_force_n) || c[i].maximum_normal_force_n <= 0 ||
        !fin(c[i].cop_half_extent_x_m) || c[i].cop_half_extent_x_m < 0 ||
        !fin(c[i].cop_half_extent_y_m) || c[i].cop_half_extent_y_m < 0 ||
        !fin(c[i].torsion_coefficient_m) || c[i].torsion_coefficient_m < 0)
      return INVALID;
    for (double z : c[i].point_from_base_origin_world_m)
      if (!fin(z))
        return INVALID;
    for (uint32_t j = 0; j < i; ++j)
      if (c[j].contact_id == c[i].contact_id)
        return INVALID;
  }
  double req[6];
  required(r, b, req);
  double x[96]{}, ach[6]{}, L = 0;
  for (uint32_t i = 0; i < n; ++i) {
    for (int j = 0; j < 6; ++j) {
      double e[6]{}, w[6];
      e[j] = 1;
      map(c[i], e, w);
      for (double value : w)
        L += value * value;
    }
  }
  if (L < 1)
    L = 1;
  uint32_t it = 0;
  double pg = 0;
  for (; it < r->maximum_iterations; ++it) {
    for (int k = 0; k < 6; ++k)
      ach[k] = 0;
    for (uint32_t i = 0; i < n; ++i) {
      double w[6];
      map(c[i], x + 6 * i, w);
      for (int k = 0; k < 6; ++k)
        ach[k] += w[k];
    }
    double res[6];
    for (int k = 0; k < 6; ++k)
      res[k] = ach[k] - req[k];
    pg = 0;
    for (uint32_t i = 0; i < n; ++i) {
      double g[6], z[6], p[6];
      at(c[i], res, g);
      for (int k = 0; k < 6; ++k)
        z[k] = x[6 * i + k] - g[k] / L;
      project(z, c[i], p);
      for (int k = 0; k < 6; ++k) {
        double d = L * (x[6 * i + k] - p[k]);
        pg += d * d;
        x[6 * i + k] = p[k];
      }
    }
    pg = std::sqrt(pg);
    if (pg <= r->solver_tolerance) {
      ++it;
      break;
    }
  }
  for (int k = 0; k < 6; ++k)
    ach[k] = 0;
  wm_contact_wrench_result tmp[16]{};
  for (uint32_t i = 0; i < n; ++i) {
    tmp[i].struct_size = sizeof(tmp[i]);
    tmp[i].abi_version = 14;
    tmp[i].contact_id = c[i].contact_id;
    tmp[i].body_id = c[i].body_id;
    std::memcpy(tmp[i].wrench_contact, x + 6 * i, 6 * sizeof(double));
    map(c[i], x + 6 * i, tmp[i].wrench_base_origin_world);
    tmp[i].cone_feasible = 1;
    for (int k = 0; k < 6; ++k)
      ach[k] += tmp[i].wrench_base_origin_world[k];
  }
  double residual = 0;
  for (int k = 0; k < 6; ++k) {
    double d = ach[k] - req[k];
    residual += d * d;
  }
  residual = std::sqrt(residual);
  wm_floating_contact_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 14;
  s.status = OK;
  s.solver_status = pg <= r->solver_tolerance ? 0 : 1;
  s.feasible = s.solver_status == 0 && residual <= r->balance_tolerance;
  s.contact_count = n;
  s.iterations = it;
  s.proposal_only = 1;
  s.candidate_id = r->candidate_id;
  s.model_identity = r->model_identity;
  s.trajectory_identity = r->trajectory_identity;
  s.input_evidence_hash = r->input_evidence_hash;
  s.base_id = b->base_id;
  std::memcpy(s.required_wrench_base_origin_world, req, sizeof(req));
  std::memcpy(s.achieved_wrench_base_origin_world, ach, sizeof(ach));
  s.balance_residual = residual;
  s.projected_gradient_norm = pg;
  s.maximum_cone_violation = 0;
  if (n)
    std::memcpy(out, tmp, n * sizeof(*out));
  *sum = s;
  return OK;
}

extern "C" uint32_t wm_validate_prescribed_contact_wrenches(
    const wm_floating_base_request *r, const wm_floating_base_model *b,
    const wm_support_contact *c, uint32_t n, const wm_contact_wrench_result *w,
    uint32_t nw, wm_floating_contact_summary *sum) {
  if (!r || !b || !sum || (n && (!c || !w)) || n > WM_MAX_SUPPORT_CONTACTS ||
      nw != n)
    return INVALID;
  if (overlap(sum, sizeof(*sum), r, sizeof(*r)) ||
      overlap(sum, sizeof(*sum), b, sizeof(*b)) ||
      (n && (overlap(sum, sizeof(*sum), c, sizeof(*c) * n) ||
             overlap(sum, sizeof(*sum), w, sizeof(*w) * n))))
    return ALIAS;
  if (r->struct_size != sizeof(*r) || r->abi_version != 14 ||
      b->struct_size != sizeof(*b) || b->abi_version != 14 ||
      r->time_unit != 3 || r->force_unit != 4 || r->torque_unit != 5 ||
      r->proposal_only != 1 || b->position_unit != 1 || b->angle_unit != 2)
    return UNITS;
  if (!b->base_id || !rigid(b->base_to_world) || !fin(b->mass_kg) ||
      b->mass_kg <= 0 || !inertia(b->inertia_com_base_kg_m2) ||
      !fin(r->balance_tolerance) || r->balance_tolerance <= 0)
    return INVALID;
  for (double z : b->center_of_mass_base_m)
    if (!fin(z))
      return INVALID;
  for (double z : r->gravity_world_m_s2)
    if (!fin(z))
      return INVALID;
  for (double z : r->linear_acceleration_base_origin_world_m_s2)
    if (!fin(z))
      return INVALID;
  for (double z : r->angular_velocity_world_rad_s)
    if (!fin(z))
      return INVALID;
  for (double z : r->angular_acceleration_world_rad_s2)
    if (!fin(z))
      return INVALID;
  for (double z : r->external_wrench_base_origin_world)
    if (!fin(z))
      return INVALID;
  for (double z : r->articulated_wrench_base_origin_world)
    if (!fin(z))
      return INVALID;
  double ach[6]{}, maxcone = 0;
  for (uint32_t i = 0; i < n; ++i) {
    if (c[i].struct_size != sizeof(c[i]) || c[i].abi_version != 14 ||
        !c[i].contact_id || !c[i].body_id || c[i].position_unit != 1 ||
        c[i].force_unit != 4 || c[i].torque_unit != 5 ||
        c[i].declared_stable != 1 || !rot(c[i].contact_to_world) ||
        !fin(c[i].friction_coefficient) || c[i].friction_coefficient < 0 ||
        !fin(c[i].maximum_normal_force_n) || c[i].maximum_normal_force_n <= 0 ||
        !fin(c[i].cop_half_extent_x_m) || c[i].cop_half_extent_x_m < 0 ||
        !fin(c[i].cop_half_extent_y_m) || c[i].cop_half_extent_y_m < 0 ||
        !fin(c[i].torsion_coefficient_m) || c[i].torsion_coefficient_m < 0 ||
        w[i].struct_size != sizeof(w[i]) || w[i].abi_version != 14)
      return INVALID;
    int q = -1;
    for (uint32_t j = 0; j < n; ++j)
      if (w[j].contact_id == c[i].contact_id)
        q = (int)j;
    if (q < 0 || w[q].body_id != c[i].body_id)
      return INVALID;
    for (int k = 0; k < 6; ++k)
      if (!fin(w[q].wrench_contact[k]))
        return INVALID;
    double fn = w[q].wrench_contact[2], viol = std::fmax(0., -fn);
    viol = std::fmax(viol, std::fmax(0., fn - c[i].maximum_normal_force_n));
    viol = std::fmax(viol, std::fmax(0., std::hypot(w[q].wrench_contact[0],
                                                    w[q].wrench_contact[1]) -
                                             c[i].friction_coefficient * fn));
    viol = std::fmax(viol, std::fmax(0., std::fabs(w[q].wrench_contact[3]) -
                                             c[i].cop_half_extent_y_m * fn));
    viol = std::fmax(viol, std::fmax(0., std::fabs(w[q].wrench_contact[4]) -
                                             c[i].cop_half_extent_x_m * fn));
    viol = std::fmax(viol, std::fmax(0., std::fabs(w[q].wrench_contact[5]) -
                                             c[i].torsion_coefficient_m * fn));
    maxcone = std::fmax(maxcone, viol);
    double mapped[6];
    map(c[i], w[q].wrench_contact, mapped);
    for (int k = 0; k < 6; ++k)
      ach[k] += mapped[k];
  }
  double req[6];
  required(r, b, req);
  double residual = 0;
  for (int k = 0; k < 6; ++k) {
    double d = ach[k] - req[k];
    residual += d * d;
  }
  residual = std::sqrt(residual);
  wm_floating_contact_summary s{};
  s.struct_size = sizeof(s);
  s.abi_version = 14;
  s.feasible =
      residual <= r->balance_tolerance && maxcone <= r->balance_tolerance;
  s.contact_count = n;
  s.proposal_only = 1;
  s.candidate_id = r->candidate_id;
  s.model_identity = r->model_identity;
  s.trajectory_identity = r->trajectory_identity;
  s.input_evidence_hash = r->input_evidence_hash;
  s.base_id = b->base_id;
  std::memcpy(s.required_wrench_base_origin_world, req, sizeof(req));
  std::memcpy(s.achieved_wrench_base_origin_world, ach, sizeof(ach));
  s.balance_residual = residual;
  s.maximum_cone_violation = maxcone;
  *sum = s;
  return OK;
}
