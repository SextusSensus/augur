#include "worldmodel_coupled_impact.h"
#include <cmath>
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1U, CAPACITY = 2U, ALIAS = 7U;
bool fin(double x) { return std::isfinite(x) != 0; }
bool ov(const void *a, size_t an, const void *b, size_t bn) {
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
bool invspd(const double *A, double *B, double pivot) {
  double L[9]{};
  for (int i = 0; i < 3; ++i)
    for (int j = 0; j <= i; ++j) {
      double s = A[3 * i + j];
      for (int k = 0; k < j; ++k)
        s -= L[3 * i + k] * L[3 * j + k];
      if (i == j) {
        if (s <= pivot)
          return false;
        L[3 * i + j] = std::sqrt(s);
      } else
        L[3 * i + j] = s / L[3 * j + j];
    }
  for (int col = 0; col < 3; ++col) {
    double y[3], x[3];
    for (int i = 0; i < 3; ++i) {
      double s = i == col ? 1. : 0.;
      for (int k = 0; k < i; ++k)
        s -= L[3 * i + k] * y[k];
      y[i] = s / L[3 * i + i];
    }
    for (int i = 2; i >= 0; --i) {
      double s = y[i];
      for (int k = i + 1; k < 3; ++k)
        s -= L[3 * k + i] * x[k];
      x[i] = s / L[3 * i + i];
    }
    for (int i = 0; i < 3; ++i)
      B[3 * i + col] = x[i];
  }
  return true;
}
void project(const double *z, double mu, double *x) {
  double r = std::hypot(z[0], z[1]);
  auto der = [&](double n) {
    return n - z[2] - mu * std::fmax(r - mu * n, 0.);
  };
  double n;
  if (der(0) >= 0)
    n = 0;
  else {
    double lo = 0, hi = std::fmax(z[2] + mu * r, 1.);
    while (der(hi) < 0)
      hi *= 2;
    for (int k = 0; k < 64; ++k) {
      double m = .5 * (lo + hi);
      if (der(m) < 0)
        lo = m;
      else
        hi = m;
    }
    n = .5 * (lo + hi);
  }
  double s = r > 0 ? std::fmin(1., mu * n / r) : 0;
  x[0] = s * z[0];
  x[1] = s * z[1];
  x[2] = n;
}
int body(const wm_impact_body *b, uint32_t n, uint64_t id) {
  for (uint32_t i = 0; i < n; ++i)
    if (b[i].body_id == id)
      return (int)i;
  return -1;
}
} // namespace
extern "C" uint32_t wm_seed_contact_modes_from_coupled_impact(
    const wm_coupled_contact_result *c, uint32_t n,
    const wm_coupled_impact_summary *s, wm_contact_mode_result *out,
    uint32_t cap) {
  if (!c || !s || !out || n == 0 || n > WM_MAX_COUPLED_CONTACTS || cap < n)
    return cap < n ? CAPACITY : INVALID;
  if (ov(out, sizeof(*out) * cap, c, sizeof(*c) * n) ||
      ov(out, sizeof(*out) * cap, s, sizeof(*s)))
    return ALIAS;
  if (s->struct_size != sizeof(*s) || s->abi_version != 17 ||
      s->solver_status != WM_COUPLED_SOLVER_CONVERGED ||
      s->contact_count != n ||
      s->projected_gradient_norm > s->maximum_physics_residual)
    return INVALID;
  wm_contact_mode_result tmp[8]{};
  for (uint32_t i = 0; i < n; ++i) {
    if (c[i].struct_size != sizeof(c[i]) || c[i].abi_version != 17 ||
        !c[i].contact_id ||
        (c[i].mode != WM_CONTACT_MODE_IMPACT_STICK &&
         c[i].mode != WM_CONTACT_MODE_IMPACT_SLIP))
      return INVALID;
    tmp[i].struct_size = sizeof(tmp[i]);
    tmp[i].abi_version = 16;
    tmp[i].contact_id = c[i].contact_id;
    tmp[i].body_a_id = c[i].body_a_id;
    tmp[i].body_b_id = c[i].body_b_id;
    tmp[i].mode = c[i].mode;
    tmp[i].determinate = 1;
    tmp[i].stable_support = 0;
    tmp[i].impulse_applied = 1;
    std::memcpy(tmp[i].impulse_contact_n_s, c[i].impulse_contact_n_s,
                3 * sizeof(double));
    std::memcpy(tmp[i].post_relative_velocity_contact_m_s,
                c[i].post_velocity_contact_m_s, 3 * sizeof(double));
    tmp[i].normal_complementarity_residual = c[i].complementarity_residual;
    tmp[i].friction_cone_residual = c[i].cone_violation;
    tmp[i].impulse_momentum_residual = s->maximum_physics_residual;
    tmp[i].kinetic_energy_change_j = s->energy_change_j;
  }
  std::memcpy(out, tmp, n * sizeof(*out));
  return 0;
}
extern "C" uint32_t wm_evaluate_coupled_impact(
    const wm_coupled_impact_policy *p, const wm_impact_body *b, uint32_t nb,
    const wm_coupled_contact *c, uint32_t nc, wm_coupled_contact_result *out,
    uint32_t ocap, wm_coupled_body_result *bout, uint32_t bcap,
    wm_coupled_impact_summary *sum) {
  if (!p || !b || !c || !out || !bout || !sum || nb == 0 ||
      nb > WM_MAX_IMPACT_BODIES || nc == 0 || nc > WM_MAX_COUPLED_CONTACTS ||
      ocap < nc || bcap < nb)
    return ocap < nc || bcap < nb ? CAPACITY : INVALID;
  if (ov(out, sizeof(*out) * ocap, b, sizeof(*b) * nb) ||
      ov(out, sizeof(*out) * ocap, c, sizeof(*c) * nc) ||
      ov(bout, sizeof(*bout) * bcap, b, sizeof(*b) * nb) ||
      ov(bout, sizeof(*bout) * bcap, c, sizeof(*c) * nc) ||
      ov(sum, sizeof(*sum), b, sizeof(*b) * nb) ||
      ov(sum, sizeof(*sum), c, sizeof(*c) * nc) ||
      ov(out, sizeof(*out) * ocap, bout, sizeof(*bout) * bcap) ||
      ov(out, sizeof(*out) * ocap, sum, sizeof(*sum)) ||
      ov(bout, sizeof(*bout) * bcap, sum, sizeof(*sum)))
    return ALIAS;
  if (p->struct_size != sizeof(*p) || p->abi_version != 17 ||
      p->proposal_only != 1 || p->maximum_iterations == 0 ||
      !fin(p->solver_tolerance) || p->solver_tolerance <= 0 ||
      !fin(p->physics_tolerance) || p->physics_tolerance <= 0 ||
      !fin(p->minimum_pivot) || p->minimum_pivot <= 0)
    return INVALID;
  double invI[16][9]{}, Rb[16][9]{}, q[96]{}, ke0 = 0;
  for (uint32_t i = 0; i < nb; ++i) {
    const auto &x = b[i];
    if (x.struct_size != sizeof(x) || x.abi_version != 17 || !x.body_id ||
        !rigid(x.body_to_world) || !fin(x.mass_kg) || x.mass_kg <= 0 ||
        x.position_unit != 1 || x.velocity_unit != 10)
      return INVALID;
    for (uint32_t j = 0; j < i; ++j)
      if (b[j].body_id == x.body_id)
        return INVALID;
    for (int k = 0; k < 9; ++k)
      Rb[i][k] = x.body_to_world[(k / 3) * 4 + k % 3];
    for (int k = 0; k < 3; ++k)
      if (!fin(x.linear_velocity_world_m_s[k]) ||
          !fin(x.angular_velocity_body_rad_s[k]))
        return INVALID;
    if (!invspd(x.inertia_com_body_kg_m2, invI[i], p->minimum_pivot))
      return INVALID;
    for (int k = 0; k < 3; ++k) {
      q[6 * i + k] = x.linear_velocity_world_m_s[k];
      q[6 * i + 3 + k] = x.angular_velocity_body_rad_s[k];
      ke0 += .5 * x.mass_kg * q[6 * i + k] * q[6 * i + k];
    }
    double Iw[3];
    rv(x.inertia_com_body_kg_m2, x.angular_velocity_body_rad_s, Iw);
    for (int k = 0; k < 3; ++k)
      ke0 += .5 * x.angular_velocity_body_rad_s[k] * Iw[k];
  }
  uint32_t dim = 3 * nc;
  double J[24][96]{}, u[24]{}, W[24][24]{}, linear[24]{}, mu[8]{};
  int ia[8], ib[8];
  for (uint32_t k = 0; k < nc; ++k) {
    const auto &x = c[k];
    if (x.struct_size != sizeof(x) || x.abi_version != 17 || !x.contact_id ||
        x.body_a_id == x.body_b_id || !rot(x.contact_to_world) ||
        !fin(x.restitution) || x.restitution < 0 || x.restitution > 1 ||
        !fin(x.friction_coefficient) || x.friction_coefficient < 0 ||
        x.position_unit != 1 || x.velocity_unit != 10)
      return INVALID;
    for (double z : x.point_world_m)
      if (!fin(z))
        return INVALID;
    for (uint32_t j = 0; j < k; ++j)
      if (c[j].contact_id == x.contact_id)
        return INVALID;
    ia[k] = body(b, nb, x.body_a_id);
    ib[k] = body(b, nb, x.body_b_id);
    if (ia[k] < 0 || ib[k] < 0)
      return INVALID;
    mu[k] = x.friction_coefficient;
    for (int local = 0; local < 3; ++local) {
      double axis[3] = {x.contact_to_world[local],
                        x.contact_to_world[3 + local],
                        x.contact_to_world[6 + local]};
      for (int side = 0; side < 2; ++side) {
        int bi = side ? ib[k] : ia[k];
        double sign = side ? -1. : 1.,
               pos[3] = {b[bi].body_to_world[3], b[bi].body_to_world[7],
                         b[bi].body_to_world[11]},
               r[3] = {x.point_world_m[0] - pos[0], x.point_world_m[1] - pos[1],
                       x.point_world_m[2] - pos[2]},
               rx[3], rb[3];
        cross(r, axis, rx);
        for (int z = 0; z < 3; ++z) {
          rb[z] = 0;
          for (int h = 0; h < 3; ++h)
            rb[z] += Rb[bi][3 * h + z] * rx[h];
          J[3 * k + local][6 * bi + z] += sign * axis[z];
          J[3 * k + local][6 * bi + 3 + z] += sign * rb[z];
        }
      }
    }
  }
  for (uint32_t i = 0; i < dim; ++i) {
    for (uint32_t j = 0; j < 6 * nb; ++j)
      u[i] += J[i][j] * q[j];
    linear[i] = u[i];
    if (i % 3 == 2)
      linear[i] *= 1 + c[i / 3].restitution;
  }
  for (uint32_t i = 0; i < dim; ++i)
    for (uint32_t j = 0; j < dim; ++j)
      for (uint32_t bi = 0; bi < nb; ++bi) {
        double z = 0;
        for (int a = 0; a < 3; ++a)
          z += J[i][6 * bi + a] * J[j][6 * bi + a] / b[bi].mass_kg;
        for (int a = 0; a < 3; ++a)
          for (int h = 0; h < 3; ++h)
            z += J[i][6 * bi + 3 + a] * invI[bi][3 * a + h] *
                 J[j][6 * bi + 3 + h];
        W[i][j] += z;
      }
  double L[576];
  std::memcpy(L, W, sizeof(W));
  for (uint32_t k = 0; k < dim; ++k) {
    double s = L[k * 24 + k];
    for (uint32_t h = 0; h < k; ++h)
      s -= L[k * 24 + h] * L[k * 24 + h];
    if (s <= p->minimum_pivot) {
      wm_coupled_impact_summary st{};
      st.struct_size = sizeof(st);
      st.abi_version = 17;
      st.solver_status = WM_COUPLED_SOLVER_DEGENERATE;
      st.body_count = nb;
      st.contact_count = nc;
      st.proposal_only = 1;
      for (uint32_t i = 0; i < dim; ++i)
        for (uint32_t j = 0; j < dim; ++j)
          st.mobility[i * 24 + j] = W[i][j];
      *sum = st;
      return 0;
    }
    L[k * 24 + k] = std::sqrt(s);
    for (uint32_t i = k + 1; i < dim; ++i) {
      double v = L[i * 24 + k];
      for (uint32_t h = 0; h < k; ++h)
        v -= L[i * 24 + h] * L[k * 24 + h];
      L[i * 24 + k] = v / L[k * 24 + k];
    }
  }
  double fro = 0;
  for (uint32_t i = 0; i < dim; ++i)
    for (uint32_t j = 0; j < dim; ++j)
      fro += W[i][j] * W[i][j];
  if (fro < 1)
    fro = 1;
  double lam[24]{}, pg = 0;
  uint32_t it = 0;
  for (; it < p->maximum_iterations; ++it) {
    double grad[24], candidate[24];
    for (uint32_t i = 0; i < dim; ++i) {
      grad[i] = linear[i];
      for (uint32_t j = 0; j < dim; ++j)
        grad[i] += W[i][j] * lam[j];
      candidate[i] = lam[i] - grad[i] / fro;
    }
    pg = 0;
    for (uint32_t k = 0; k < nc; ++k) {
      double z[3];
      project(candidate + 3 * k, mu[k], z);
      for (int h = 0; h < 3; ++h) {
        double d = fro * (lam[3 * k + h] - z[h]);
        pg += d * d;
        lam[3 * k + h] = z[h];
      }
    }
    pg = std::sqrt(pg);
    if (pg <= p->solver_tolerance) {
      ++it;
      break;
    }
  }
  double q1[96];
  std::memcpy(q1, q, sizeof(q1));
  for (uint32_t bi = 0; bi < nb; ++bi) {
    for (uint32_t k = 0; k < nc; ++k)
      for (int h = 0; h < 3; ++h) {
        double imp = lam[3 * k + h];
        for (int a = 0; a < 3; ++a) {
          q1[6 * bi + a] += J[3 * k + h][6 * bi + a] * imp / b[bi].mass_kg;
          for (int z = 0; z < 3; ++z)
            q1[6 * bi + 3 + a] +=
                invI[bi][3 * a + z] * J[3 * k + h][6 * bi + 3 + z] * imp;
        }
      }
  }
  double post[24]{};
  for (uint32_t i = 0; i < dim; ++i)
    for (uint32_t j = 0; j < 6 * nb; ++j)
      post[i] += J[i][j] * q1[j];
  double ke1 = 0;
  wm_coupled_body_result bt[16]{};
  for (uint32_t bi = 0; bi < nb; ++bi) {
    bt[bi].struct_size = sizeof(bt[bi]);
    bt[bi].abi_version = 17;
    bt[bi].body_id = b[bi].body_id;
    for (int a = 0; a < 3; ++a) {
      bt[bi].linear_velocity_world_m_s[a] = q1[6 * bi + a];
      bt[bi].angular_velocity_body_rad_s[a] = q1[6 * bi + 3 + a];
      bt[bi].linear_impulse_world_n_s[a] =
          b[bi].mass_kg * (q1[6 * bi + a] - q[6 * bi + a]);
    }
    double dw[3] = {q1[6 * bi + 3] - q[6 * bi + 3],
                    q1[6 * bi + 4] - q[6 * bi + 4],
                    q1[6 * bi + 5] - q[6 * bi + 5]};
    rv(b[bi].inertia_com_body_kg_m2, dw, bt[bi].angular_impulse_body_n_m_s);
    double Iw[3];
    rv(b[bi].inertia_com_body_kg_m2, q1 + 6 * bi + 3, Iw);
    for (int a = 0; a < 3; ++a)
      ke1 += .5 * b[bi].mass_kg * q1[6 * bi + a] * q1[6 * bi + a] +
             .5 * q1[6 * bi + 3 + a] * Iw[a];
  }
  wm_coupled_contact_result ct[8]{};
  double maxphys = 0;
  for (uint32_t k = 0; k < nc; ++k) {
    auto &r = ct[k];
    r.struct_size = sizeof(r);
    r.abi_version = 17;
    r.contact_id = c[k].contact_id;
    r.body_a_id = c[k].body_a_id;
    r.body_b_id = c[k].body_b_id;
    for (int h = 0; h < 3; ++h) {
      r.pre_velocity_contact_m_s[h] = u[3 * k + h];
      r.impulse_contact_n_s[h] = lam[3 * k + h];
      r.post_velocity_contact_m_s[h] = post[3 * k + h];
    }
    double tn = std::hypot(lam[3 * k], lam[3 * k + 1]);
    r.cone_violation = std::fmax(0., tn - mu[k] * lam[3 * k + 2]);
    r.normal_violation = std::fmax(0., -post[3 * k + 2]);
    r.complementarity_residual = pg;
    r.mode = lam[3 * k + 2] <= p->physics_tolerance
                 ? WM_CONTACT_MODE_SEPARATED
                 : (tn < mu[k] * lam[3 * k + 2] - p->physics_tolerance
                        ? WM_CONTACT_MODE_IMPACT_STICK
                        : WM_CONTACT_MODE_IMPACT_SLIP);
    maxphys =
        std::fmax(maxphys, std::fmax(r.cone_violation, r.normal_violation));
  }
  wm_coupled_impact_summary st{};
  st.struct_size = sizeof(st);
  st.abi_version = 17;
  st.solver_status = pg <= p->solver_tolerance
                         ? WM_COUPLED_SOLVER_CONVERGED
                         : WM_COUPLED_SOLVER_ITERATION_LIMIT;
  st.body_count = nb;
  st.contact_count = nc;
  st.iterations = it;
  st.proposal_only = 1;
  st.projected_gradient_norm = pg;
  st.maximum_physics_residual = std::fmax(maxphys, pg);
  st.kinetic_energy_before_j = ke0;
  st.kinetic_energy_after_j = ke1;
  st.energy_change_j = ke1 - ke0;
  for (uint32_t i = 0; i < dim; ++i)
    for (uint32_t j = 0; j < dim; ++j)
      st.mobility[i * 24 + j] = W[i][j];
  std::memcpy(out, ct, nc * sizeof(*out));
  std::memcpy(bout, bt, nb * sizeof(*bout));
  *sum = st;
  return 0;
}
