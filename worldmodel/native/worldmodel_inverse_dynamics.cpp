#include "worldmodel_inverse_dynamics.h"
#include <cmath>
#include <cstddef>
#include <cstring>

namespace {
constexpr uint32_t OK = 0U, INVALID = 1U, CAPACITY = 2U, TOPOLOGY = 3U,
                   UNITS = 5U, ALIAS = 7U;
bool scalar_finite(double x) { return std::isfinite(x) != 0; }
#define finite scalar_finite
void zero6(double *a) {
  for (int i = 0; i < 6; ++i)
    a[i] = 0.0;
}
void cross3(const double *a, const double *b, double *out) {
  out[0] = a[1] * b[2] - a[2] * b[1];
  out[1] = a[2] * b[0] - a[0] * b[2];
  out[2] = a[0] * b[1] - a[1] * b[0];
}
void crm(const double *v, const double *x, double *out) {
  cross3(v, x, out);
  cross3(v, x + 3, out + 3);
  double t[3];
  cross3(v + 3, x, t);
  for (int i = 0; i < 3; ++i)
    out[i + 3] += t[i];
}
void crf(const double *v, const double *f, double *out) {
  double n[3], p[3], t[3];
  cross3(v, f, n);
  cross3(v + 3, f + 3, t);
  for (int i = 0; i < 3; ++i)
    n[i] += t[i];
  cross3(v, f + 3, p);
  for (int i = 0; i < 3; ++i) {
    out[i] = n[i];
    out[i + 3] = p[i];
  }
}
void mat6v(const double *A, const double *x, double *y) {
  for (int i = 0; i < 6; ++i) {
    y[i] = 0.0;
    for (int j = 0; j < 6; ++j)
      y[i] += A[6 * i + j] * x[j];
  }
}
void mat6tv(const double *A, const double *x, double *y) {
  for (int i = 0; i < 6; ++i) {
    y[i] = 0.0;
    for (int j = 0; j < 6; ++j)
      y[i] += A[6 * j + i] * x[j];
  }
}
void skew(const double *x, double *S) {
  S[0] = 0;
  S[1] = -x[2];
  S[2] = x[1];
  S[3] = x[2];
  S[4] = 0;
  S[5] = -x[0];
  S[6] = -x[1];
  S[7] = x[0];
  S[8] = 0;
}
void mm3(const double *A, const double *B, double *C) {
  for (int i = 0; i < 3; ++i)
    for (int j = 0; j < 3; ++j) {
      C[3 * i + j] = 0;
      for (int k = 0; k < 3; ++k)
        C[3 * i + j] += A[3 * i + k] * B[3 * k + j];
    }
}
void rot_axis(const double *a, double q, double *R) {
  double c = std::cos(q), s = std::sin(q), v = 1 - c;
  R[0] = c + a[0] * a[0] * v;
  R[1] = a[0] * a[1] * v - a[2] * s;
  R[2] = a[0] * a[2] * v + a[1] * s;
  R[3] = a[1] * a[0] * v + a[2] * s;
  R[4] = c + a[1] * a[1] * v;
  R[5] = a[1] * a[2] * v - a[0] * s;
  R[6] = a[2] * a[0] * v - a[1] * s;
  R[7] = a[2] * a[1] * v + a[0] * s;
  R[8] = c + a[2] * a[2] * v;
}
void spatial_x(const double *E, const double *r, double *X) {
  for (int i = 0; i < 36; ++i)
    X[i] = 0;
  double S[9], SE[9];
  skew(r, S);
  mm3(S, E, SE);
  for (int i = 0; i < 3; ++i)
    for (int j = 0; j < 3; ++j) {
      X[6 * i + j] = E[3 * i + j];
      X[6 * (i + 3) + (j + 3)] = E[3 * i + j];
      X[6 * (i + 3) + j] = -SE[3 * i + j];
    }
}
void compose_x(const double *A, const double *B, double *C) {
  for (int i = 0; i < 6; ++i)
    for (int j = 0; j < 6; ++j) {
      C[6 * i + j] = 0;
      for (int k = 0; k < 6; ++k)
        C[6 * i + j] += A[6 * i + k] * B[6 * k + j];
    }
}
bool rigid(const double *T) {
  for (int i = 0; i < 16; ++i)
    if (!scalar_finite(T[i]))
      return false;
  if (std::fabs(T[12]) > 1e-10 || std::fabs(T[13]) > 1e-10 ||
      std::fabs(T[14]) > 1e-10 || std::fabs(T[15] - 1) > 1e-10)
    return false;
  for (int i = 0; i < 3; ++i)
    for (int j = 0; j < 3; ++j) {
      double z = 0;
      for (int k = 0; k < 3; ++k)
        z += T[4 * k + i] * T[4 * k + j];
      if (std::fabs(z - (i == j ? 1.0 : 0.0)) > 1e-9)
        return false;
    }
  double d = T[0] * (T[5] * T[10] - T[6] * T[9]) -
             T[1] * (T[4] * T[10] - T[6] * T[8]) +
             T[2] * (T[4] * T[9] - T[5] * T[8]);
  return std::fabs(d - 1) < 1e-9;
}
bool inertia_ok(const double *A) {
  for (int i = 0; i < 9; ++i)
    if (!finite(A[i]))
      return false;
  for (int i = 0; i < 3; ++i)
    for (int j = i + 1; j < 3; ++j)
      if (std::fabs(A[3 * i + j] - A[3 * j + i]) > 1e-10)
        return false;
  double B[9];
  std::memcpy(B, A, sizeof(B));
  for (int sweep = 0; sweep < 16; ++sweep)
    for (int p = 0; p < 2; ++p)
      for (int q = p + 1; q < 3; ++q) {
        double apq = B[3 * p + q];
        if (std::fabs(apq) < 1e-15)
          continue;
        double phi = .5 * std::atan2(2 * apq, B[3 * q + q] - B[3 * p + p]),
               c = std::cos(phi), s = std::sin(phi);
        for (int k = 0; k < 3; ++k) {
          double x = B[3 * k + p], y = B[3 * k + q];
          B[3 * k + p] = c * x - s * y;
          B[3 * k + q] = s * x + c * y;
        }
        for (int k = 0; k < 3; ++k) {
          double x = B[3 * p + k], y = B[3 * q + k];
          B[3 * p + k] = c * x - s * y;
          B[3 * q + k] = s * x + c * y;
        }
      }
  double tr = B[0] + B[4] + B[8], mx = B[0];
  for (int i = 0; i < 3; ++i) {
    if (B[3 * i + i] <= 0)
      return false;
    if (B[3 * i + i] > mx)
      mx = B[3 * i + i];
  }
  return 2 * mx <= tr + 1e-10;
}
void spatial_inertia(const wm_rigid_body &b, double *I) {
  for (int i = 0; i < 36; ++i)
    I[i] = 0;
  double C[9], Ct[9], CCt[9];
  skew(b.center_of_mass_body_m, C);
  for (int i = 0; i < 3; ++i)
    for (int j = 0; j < 3; ++j)
      Ct[3 * i + j] = C[3 * j + i];
  mm3(C, Ct, CCt);
  for (int i = 0; i < 3; ++i)
    for (int j = 0; j < 3; ++j) {
      I[6 * i + j] =
          b.inertia_com_body_kg_m2[3 * i + j] + b.mass_kg * CCt[3 * i + j];
      I[6 * i + (j + 3)] = b.mass_kg * C[3 * i + j];
      I[6 * (i + 3) + j] = b.mass_kg * Ct[3 * i + j];
      I[6 * (i + 3) + (j + 3)] = (i == j ? b.mass_kg : 0);
    }
}
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  auto A = (const unsigned char *)a, B = (const unsigned char *)b;
  return A < B + bn && B < A + an;
}
} // namespace
extern "C" uint32_t wm_evaluate_inverse_dynamics(
    const wm_dynamics_config *c, const wm_rigid_body *b, uint32_t n,
    const wm_joint_dynamics_state *s, uint32_t ns,
    const wm_body_external_wrench *w, uint32_t nw, wm_joint_effort_result *out,
    uint32_t cap, wm_inverse_dynamics_summary *sum) {
  if (!c || !b || !out || !sum || n == 0 || n > WM_MAX_DYNAMICS_BODIES ||
      cap < n || ns > n || nw > n)
    return INVALID;
  if (overlap(out, sizeof(*out) * cap, c, sizeof(*c)) ||
      overlap(out, sizeof(*out) * cap, b, sizeof(*b) * n) ||
      overlap(out, sizeof(*out) * cap, sum, sizeof(*sum)) ||
      overlap(sum, sizeof(*sum), c, sizeof(*c)) ||
      overlap(sum, sizeof(*sum), b, sizeof(*b) * n))
    return ALIAS;
  if (c->struct_size != sizeof(*c) || c->abi_version != 9 ||
      c->position_unit != 1 || c->angle_unit != 2 || c->time_unit != 3 ||
      c->force_unit != 4 || c->torque_unit != 5 || c->proposal_only != 1)
    return UNITS;
  for (double x : c->gravity_world)
    if (!finite(x))
      return INVALID;
  for (double x : c->base_spatial_acceleration_world)
    if (!finite(x))
      return INVALID;
  double X[32][36]{}, V[32][6]{}, A[32][6]{}, F[32][6]{}, S[32][6]{};
  int parent[32];
  int state_ix[32], w_ix[32];
  for (uint32_t i = 0; i < n; ++i) {
    state_ix[i] = -1;
    w_ix[i] = -1;
  }
  uint32_t roots = 0;
  for (uint32_t i = 0; i < n; ++i) {
    const auto &x = b[i];
    if (x.struct_size != sizeof(x) || x.abi_version != 9 || x.body_id == 0 ||
        x.joint_id == 0 || !rigid(x.body_to_parent_home) ||
        !finite(x.mass_kg) || x.mass_kg <= 0 ||
        !inertia_ok(x.inertia_com_body_kg_m2))
      return INVALID;
    for (double z : x.center_of_mass_body_m)
      if (!finite(z))
        return INVALID;
    for (uint32_t j = 0; j < i; ++j)
      if (b[j].body_id == x.body_id || b[j].joint_id == x.joint_id)
        return TOPOLOGY;
    if (x.parent_body_id == 0) {
      parent[i] = -1;
      ++roots;
    } else {
      parent[i] = -1;
      for (uint32_t j = 0; j < i; ++j)
        if (b[j].body_id == x.parent_body_id)
          parent[i] = (int)j;
      if (parent[i] < 0)
        return TOPOLOGY;
    }
    if (x.joint_type > 2)
      return INVALID;
    double norm = 0;
    for (double z : x.joint_axis_body) {
      if (!finite(z))
        return INVALID;
      norm += z * z;
    }
    if (x.joint_type == 0) {
      if (norm > 1e-20)
        return INVALID;
    } else if (std::fabs(norm - 1) > 1e-10)
      return INVALID;
  }
  if (roots != 1)
    return TOPOLOGY;
  for (uint32_t j = 0; j < ns; ++j) {
    if (s[j].struct_size != sizeof(s[j]) || s[j].abi_version != 9 ||
        s[j].time_unit != 3 || !finite(s[j].position) ||
        !finite(s[j].velocity) || !finite(s[j].acceleration))
      return INVALID;
    int k = -1;
    for (uint32_t i = 0; i < n; ++i)
      if (b[i].joint_id == s[j].joint_id)
        k = (int)i;
    if (k < 0 || state_ix[k] >= 0 ||
        s[j].coordinate_unit != b[k].coordinate_unit)
      return INVALID;
    state_ix[k] = (int)j;
  }
  for (uint32_t i = 0; i < n; ++i)
    if ((b[i].joint_type == 0) != (state_ix[i] < 0))
      return INVALID;
  for (uint32_t j = 0; j < nw; ++j) {
    if (w[j].struct_size != sizeof(w[j]) || w[j].abi_version != 9 ||
        w[j].force_unit != 4 || w[j].torque_unit != 5)
      return UNITS;
    int k = -1;
    for (uint32_t i = 0; i < n; ++i)
      if (b[i].body_id == w[j].body_id)
        k = (int)i;
    if (k < 0 || w_ix[k] >= 0 || w[j].body_frame != b[k].body_frame)
      return INVALID;
    for (double z : w[j].wrench_body)
      if (!finite(z))
        return INVALID;
    w_ix[k] = (int)j;
  }
  for (uint32_t i = 0; i < n; ++i) {
    double E0[9], r0[3];
    for (int u = 0; u < 3; ++u) {
      r0[u] = 0;
      for (int v = 0; v < 3; ++v) {
        E0[3 * u + v] = b[i].body_to_parent_home[4 * v + u];
        r0[u] += E0[3 * u + v] * b[i].body_to_parent_home[4 * v + 3];
      }
    }
    double Xt[36], Xj[36], Ej[9], rj[3]{0, 0, 0};
    spatial_x(E0, r0, Xt);
    for (int k = 0; k < 6; ++k)
      S[i][k] = b[i].joint_axis_body[k];
    double q = state_ix[i] >= 0 ? s[state_ix[i]].position : 0,
           qd = state_ix[i] >= 0 ? s[state_ix[i]].velocity : 0,
           qdd = state_ix[i] >= 0 ? s[state_ix[i]].acceleration : 0;
    if (b[i].joint_type == 1) {
      rot_axis(S[i], q, Ej);
      double Et[9];
      for (int u = 0; u < 3; ++u)
        for (int v = 0; v < 3; ++v)
          Et[3 * u + v] = Ej[3 * v + u];
      spatial_x(Et, rj, Xj);
    } else {
      for (int u = 0; u < 9; ++u)
        Ej[u] = (u % 4 == 0 ? 1 : 0);
      if (b[i].joint_type == 2)
        for (int u = 0; u < 3; ++u)
          rj[u] = q * S[i][u + 3];
      spatial_x(Ej, rj, Xj);
    }
    compose_x(Xj, Xt, X[i]);
    double vp[6], ap[6];
    if (parent[i] >= 0) {
      std::memcpy(vp, V[parent[i]], sizeof(vp));
      std::memcpy(ap, A[parent[i]], sizeof(ap));
    } else {
      zero6(vp);
      for (int k = 0; k < 6; ++k)
        ap[k] = c->base_spatial_acceleration_world[k];
      for (int k = 0; k < 3; ++k)
        ap[k + 3] -= c->gravity_world[k];
    }
    mat6v(X[i], vp, V[i]);
    for (int k = 0; k < 6; ++k)
      V[i][k] += S[i][k] * qd;
    mat6v(X[i], ap, A[i]);
    double vj[6], bias[6];
    for (int k = 0; k < 6; ++k)
      vj[k] = S[i][k] * qd;
    crm(V[i], vj, bias);
    for (int k = 0; k < 6; ++k)
      A[i][k] += S[i][k] * qdd + bias[k];
    double I[36], Iv[6], Ia[6], cf[6];
    spatial_inertia(b[i], I);
    mat6v(I, V[i], Iv);
    mat6v(I, A[i], Ia);
    crf(V[i], Iv, cf);
    for (int k = 0; k < 6; ++k)
      F[i][k] = Ia[k] + cf[k] - (w_ix[i] >= 0 ? w[w_ix[i]].wrench_body[k] : 0);
  }
  wm_joint_effort_result tmp[32]{};
  double maxe = -1;
  uint64_t maxb = 0, maxj = 0;
  uint32_t active = 0;
  for (int ii = (int)n - 1; ii >= 0; --ii) {
    double effort = 0;
    for (int k = 0; k < 6; ++k)
      effort += S[ii][k] * F[ii][k];
    tmp[ii].struct_size = sizeof(tmp[ii]);
    tmp[ii].abi_version = 9;
    tmp[ii].body_id = b[ii].body_id;
    tmp[ii].joint_id = b[ii].joint_id;
    tmp[ii].joint_type = b[ii].joint_type;
    tmp[ii].effort_unit =
        b[ii].joint_type == 1 ? 5 : (b[ii].joint_type == 2 ? 4 : 0);
    tmp[ii].required_effort = effort;
    std::memcpy(tmp[ii].transmitted_wrench_body, F[ii], sizeof(F[ii]));
    if (b[ii].joint_type != 0) {
      ++active;
      double ae = std::fabs(effort);
      if (ae > maxe || (ae == maxe && b[ii].joint_id < maxj)) {
        maxe = ae;
        maxb = b[ii].body_id;
        maxj = b[ii].joint_id;
      }
    }
    if (parent[ii] >= 0) {
      double fp[6];
      mat6tv(X[ii], F[ii], fp);
      for (int k = 0; k < 6; ++k)
        F[parent[ii]][k] += fp[k];
    }
  }
  wm_inverse_dynamics_summary st{};
  st.struct_size = sizeof(st);
  st.abi_version = 9;
  st.status = OK;
  st.body_count = n;
  st.active_joint_count = active;
  st.proposal_only = 1;
  st.runtime_active = 0;
  st.hardware_approved = 0;
  st.execution_authorized = 0;
  st.limiting_body_id = maxb;
  st.limiting_joint_id = maxj;
  st.maximum_absolute_effort = maxe < 0 ? 0 : maxe;
  std::memcpy(out, tmp, n * sizeof(*out));
  *sum = st;
  return OK;
}
