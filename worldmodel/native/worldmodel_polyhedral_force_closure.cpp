#include "worldmodel_polyhedral_force_closure.h"
#include "worldmodel_certificate_arena.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <vector>

namespace {
constexpr uint32_t invalid = 1, alias = 7;

uint64_t content_id(const void* data, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char*>(data), size);
}

bool overlaps(const void* a, size_t an, const void* b, size_t bn) {
  if (!a || !b || !an || !bn) return false;
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  return x < y ? y - x < an : x - y < bn;
}

bool finite(double x) { return std::isfinite(x); }
double dot(const double* a, const double* b) {
  return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}
void cross(const double* a, const double* b, double* out) {
  out[0] = a[1] * b[2] - a[2] * b[1];
  out[1] = a[2] * b[0] - a[0] * b[2];
  out[2] = a[0] * b[1] - a[1] * b[0];
}

class Simplex {
 public:
  Simplex(const std::vector<std::vector<double>>& A,
          const std::vector<double>& b, const std::vector<double>& c,
          double eps)
      : m_(b.size()), n_(c.size()), eps_(eps), B_(m_), N_(n_ + 1),
        D_(m_ + 2, std::vector<double>(n_ + 2)) {
    for (size_t i = 0; i < m_; ++i)
      for (size_t j = 0; j < n_; ++j) D_[i][j] = A[i][j];
    for (size_t i = 0; i < m_; ++i) {
      B_[i] = static_cast<int>(n_ + i); D_[i][n_] = -1; D_[i][n_ + 1] = b[i];
    }
    for (size_t j = 0; j < n_; ++j) {
      N_[j] = static_cast<int>(j); D_[m_][j] = -c[j];
    }
    N_[n_] = -1; D_[m_ + 1][n_] = 1;
  }

  bool solve(std::vector<double>& x, double& value) {
    size_t r = 0;
    for (size_t i = 1; i < m_; ++i)
      if (D_[i][n_ + 1] < D_[r][n_ + 1]) r = i;
    if (m_ && D_[r][n_ + 1] < -eps_) {
      pivot(r, n_);
      if (!simplex(1) || D_[m_ + 1][n_ + 1] < -eps_ ||
          std::fabs(D_[m_ + 1][n_ + 1]) > eps_) return false;
      for (size_t i = 0; i < m_; ++i) if (B_[i] == -1) {
        size_t s = 0;
        for (size_t j = 1; j <= n_; ++j)
          if (D_[i][j] < D_[i][s] - eps_ ||
              (std::fabs(D_[i][j] - D_[i][s]) <= eps_ && N_[j] < N_[s])) s = j;
        pivot(i, s);
      }
    }
    if (!simplex(2)) return false;
    x.assign(n_, 0);
    for (size_t i = 0; i < m_; ++i)
      if (B_[i] >= 0 && static_cast<size_t>(B_[i]) < n_)
        x[static_cast<size_t>(B_[i])] = D_[i][n_ + 1];
    value = D_[m_][n_ + 1];
    return finite(value);
  }

 private:
  void pivot(size_t r, size_t s) {
    const double inv = 1.0 / D_[r][s];
    for (size_t i = 0; i < m_ + 2; ++i) if (i != r)
      for (size_t j = 0; j < n_ + 2; ++j) if (j != s)
        D_[i][j] -= D_[r][j] * D_[i][s] * inv;
    for (size_t j = 0; j < n_ + 2; ++j) if (j != s) D_[r][j] *= inv;
    for (size_t i = 0; i < m_ + 2; ++i) if (i != r) D_[i][s] *= -inv;
    D_[r][s] = inv;
    std::swap(B_[r], N_[s]);
  }

  bool simplex(int phase) {
    const size_t objective = phase == 1 ? m_ + 1 : m_;
    while (true) {
      size_t s = 0;
      for (size_t j = 1; j <= n_; ++j) {
        if (phase == 2 && N_[j] == -1) continue;
        if ((phase == 2 && N_[s] == -1) || D_[objective][j] < D_[objective][s] - eps_ ||
            (std::fabs(D_[objective][j] - D_[objective][s]) <= eps_ && N_[j] < N_[s])) s = j;
      }
      if (D_[objective][s] >= -eps_) return true;
      size_t r = m_;
      for (size_t i = 0; i < m_; ++i) if (D_[i][s] > eps_) {
        if (r == m_ || D_[i][n_ + 1] / D_[i][s] < D_[r][n_ + 1] / D_[r][s] - eps_ ||
            (std::fabs(D_[i][n_ + 1] / D_[i][s] - D_[r][n_ + 1] / D_[r][s]) <= eps_ && B_[i] < B_[r])) r = i;
      }
      if (r == m_) return false;
      pivot(r, s);
    }
  }

  size_t m_, n_;
  double eps_;
  std::vector<int> B_, N_;
  std::vector<std::vector<double>> D_;
};

void add_equality(std::vector<std::vector<double>>& A, std::vector<double>& b,
                  const std::vector<double>& row, double rhs) {
  A.push_back(row); b.push_back(rhs);
  auto negative = row;
  for (double& value : negative) value = -value;
  A.push_back(negative); b.push_back(-rhs);
}

uint32_t matrix_rank(std::vector<std::vector<double>> a, double tolerance) {
  const size_t rows = a.size(), columns = rows ? a[0].size() : 0;
  size_t row = 0;
  for (size_t column = 0; column < columns && row < rows; ++column) {
    size_t pivot = row;
    for (size_t i = row + 1; i < rows; ++i)
      if (std::fabs(a[i][column]) > std::fabs(a[pivot][column])) pivot = i;
    if (std::fabs(a[pivot][column]) <= tolerance) continue;
    std::swap(a[row], a[pivot]);
    const double scale = a[row][column];
    for (size_t j = column; j < columns; ++j) a[row][j] /= scale;
    for (size_t i = 0; i < rows; ++i) if (i != row) {
      const double factor = a[i][column];
      for (size_t j = column; j < columns; ++j) a[i][j] -= factor * a[row][j];
    }
    ++row;
  }
  return static_cast<uint32_t>(row);
}

bool request_valid(const wm_polyhedral_force_closure_request& q) {
  if (q.struct_size != sizeof(q) || q.abi_version != 238 || q.proposal_only != 1 ||
      q.reserved0 || q.contact_count < 2 || q.contact_count > 8 ||
      q.cone_sides < 4 || q.cone_sides > 16 || q.cone_sides % 2 ||
      !q.external_wrench_count || q.external_wrench_count > 8 ||
      !q.evidence_hash || !q.request_id || !q.provenance_hash || !q.sealing_identity ||
      !q.observation_id || !q.action_id || !q.contact_evidence_id ||
      !q.robot_id || !q.object_id || q.robot_id == q.object_id ||
      !finite(q.characteristic_length_m) || q.characteristic_length_m <= 0 ||
      !finite(q.rank_tolerance) || q.rank_tolerance <= 0 ||
      !finite(q.solver_tolerance) || q.solver_tolerance <= 0 ||
      !finite(q.relative_distance_m) || q.relative_distance_m < 0 ||
      !finite(q.grasp_distance_m) || q.grasp_distance_m <= 0 ||
      !finite(q.maximum_normal_force_per_contact_n) ||
      q.maximum_normal_force_per_contact_n <= 0) return false;
  for (double x : q.object_com_world_m) if (!finite(x)) return false;
  for (uint32_t i = 0; i < q.contact_count; ++i) {
    const auto& c = q.contacts[i];
    for (double x : c.point_world_m) if (!finite(x)) return false;
    for (double x : c.inward_normal_world) if (!finite(x)) return false;
    for (double x : c.tangent_direction_world) if (!finite(x)) return false;
    if (!finite(c.friction_coefficient) || c.friction_coefficient < 0 ||
        !finite(c.normal_force_cap_n) || c.normal_force_cap_n <= 0 ||
        c.normal_force_cap_n > q.maximum_normal_force_per_contact_n + q.solver_tolerance ||
        std::fabs(dot(c.inward_normal_world, c.inward_normal_world) - 1) > 1e-10 ||
        std::fabs(dot(c.tangent_direction_world, c.tangent_direction_world) - 1) > 1e-10 ||
        std::fabs(dot(c.inward_normal_world, c.tangent_direction_world)) > 1e-10) return false;
  }
  for (uint32_t i = 0; i < q.external_wrench_count; ++i) {
    for (double x : q.external_wrenches[i].force_world_n) if (!finite(x)) return false;
    for (double x : q.external_wrenches[i].torque_world_nm) if (!finite(x)) return false;
  }
  return true;
}
}

extern "C" uint32_t wm_certify_polyhedral_force_closure(
    const wm_polyhedral_force_closure_request* request,
    wm_polyhedral_force_closure_certificate* certificate,
    wm_polyhedral_force_closure_summary* summary) {
  if (!request || !certificate || !summary) return invalid;
  if (overlaps(request, sizeof(*request), certificate, sizeof(*certificate)) ||
      overlaps(request, sizeof(*request), summary, sizeof(*summary)) ||
      overlaps(certificate, sizeof(*certificate), summary, sizeof(*summary))) return alias;
  if (!request_valid(*request)) return invalid;
  const auto& q = *request;
  const uint32_t m = q.contact_count * q.cone_sides;
  std::vector<std::vector<double>> G(6, std::vector<double>(m));
  const double pi = std::acos(-1.0);
  for (uint32_t i = 0; i < q.contact_count; ++i) {
    const auto& c = q.contacts[i];
    double bitangent[3]; cross(c.inward_normal_world, c.tangent_direction_world, bitangent);
    double lever[3]; for (int j = 0; j < 3; ++j) lever[j] = c.point_world_m[j] - q.object_com_world_m[j];
    for (uint32_t k = 0; k < q.cone_sides; ++k) {
      const double theta = 2 * pi * k / q.cone_sides;
      double force[3];
      for (int j = 0; j < 3; ++j)
        force[j] = c.inward_normal_world[j] + c.friction_coefficient *
            (std::cos(theta) * c.tangent_direction_world[j] + std::sin(theta) * bitangent[j]);
      double torque[3]; cross(lever, force, torque);
      const uint32_t column = i * q.cone_sides + k;
      for (int j = 0; j < 3; ++j) { G[j][column] = force[j]; G[j + 3][column] = torque[j] / q.characteristic_length_m; }
    }
  }
  const uint32_t rank = matrix_rank(G, q.rank_tolerance);
  const size_t variables = static_cast<size_t>(m) + 1;
  std::vector<std::vector<double>> A;
  std::vector<double> b;
  for (int row = 0; row < 6; ++row) {
    std::vector<double> equation(variables);
    double sum = 0;
    for (uint32_t j = 0; j < m; ++j) { equation[j] = G[row][j]; sum += G[row][j]; }
    equation[m] = sum;
    add_equality(A, b, equation, 0);
  }
  std::vector<double> normalization(variables, 1); normalization[m] = static_cast<double>(m);
  add_equality(A, b, normalization, 1);
  std::vector<double> objective(variables); objective[m] = 1;
  std::vector<double> solution;
  double margin = 0;
  const bool closure_feasible = Simplex(A, b, objective, q.solver_tolerance).solve(solution, margin);
  if (!closure_feasible || margin < 0) margin = 0;
  const bool force_closure = closure_feasible && rank == 6 && margin > q.rank_tolerance;

  wm_polyhedral_force_closure_certificate out{};
  out.struct_size = sizeof(out); out.abi_version = 238; out.accepted = 1;
  out.status = WM_FORCE_CLOSURE_COMPLETE; out.contact_count = q.contact_count;
  out.cone_sides = q.cone_sides; out.primitive_wrench_count = m; out.wrench_rank = rank;
  out.force_closure = force_closure; out.external_wrench_count = q.external_wrench_count;
  out.all_external_wrenches_resisted = 1; out.within_grasp_distance = q.relative_distance_m <= q.grasp_distance_m;
  out.certificate_applies_to_discretized_cone = 1;
  out.evidence_hash = q.evidence_hash; out.request_id = q.request_id;
  out.provenance_hash = q.provenance_hash; out.input_content_identity = content_id(&q, sizeof(q));
  out.characteristic_length_m = q.characteristic_length_m; out.positive_span_margin = margin;
  for (uint32_t scenario = 0; scenario < q.external_wrench_count; ++scenario) {
    A.clear(); b.clear();
    for (int row = 0; row < 6; ++row) {
      std::vector<double> equation(variables);
      for (uint32_t j = 0; j < m; ++j) equation[j] = G[row][j];
      const double external = row < 3 ? q.external_wrenches[scenario].force_world_n[row]
                                      : q.external_wrenches[scenario].torque_world_nm[row - 3] / q.characteristic_length_m;
      add_equality(A, b, equation, -external);
    }
    for (uint32_t contact = 0; contact < q.contact_count; ++contact) {
      std::vector<double> cap(variables);
      for (uint32_t k = 0; k < q.cone_sides; ++k) cap[contact * q.cone_sides + k] = 1;
      cap[m] = -q.contacts[contact].normal_force_cap_n;
      A.push_back(cap); b.push_back(0);
    }
    objective.assign(variables, 0); objective[m] = -1;
    double optimum = 0;
    const bool feasible = Simplex(A, b, objective, q.solver_tolerance).solve(solution, optimum);
    const double utilization = feasible ? std::max(0.0, -optimum) : 0.0;
    auto& result = out.scenarios[scenario]; result.feasible = feasible;
    result.resisted = feasible && utilization <= 1 + q.solver_tolerance;
    result.maximum_contact_cap_utilization = utilization;
    result.reserve_fraction = feasible ? std::max(0.0, 1 - utilization) : 0;
    if (!result.resisted) out.all_external_wrenches_resisted = 0;
  }
  out.grasp_stable = out.force_closure && out.all_external_wrenches_resisted;
  struct force_identity_material { uint64_t input; uint32_t rank, closure, resisted, stable; double margin; } force_material{
    out.input_content_identity, out.wrench_rank, out.force_closure,
    out.all_external_wrenches_resisted, out.grasp_stable, out.positive_span_margin};
  out.force_closure_certificate_id = content_id(&force_material, sizeof(force_material));
  auto& proposal = out.proposal;
  proposal.struct_size = sizeof(proposal); proposal.abi_version = 237;
  proposal.proposal_only = 1; proposal.revision = q.revision;
  proposal.prior_relation = WM_ATTACHMENT_RELATION_SOURCE_SUPPORT;
  proposal.attachment_transition_proposed = out.within_grasp_distance && out.grasp_stable;
  proposal.observation_id = q.observation_id; proposal.action_id = q.action_id;
  proposal.contact_evidence_id = q.contact_evidence_id; proposal.robot_id = q.robot_id;
  proposal.object_id = q.object_id; proposal.tick = q.tick;
  proposal.force_closure_certificate_id = out.force_closure_certificate_id;
  proposal.within_grasp_distance = out.within_grasp_distance;
  proposal.force_closure = out.force_closure;
  proposal.all_external_wrenches_resisted = out.all_external_wrenches_resisted;
  proposal.proposal_id = content_id(&proposal, sizeof(proposal));
  out.proposal_content_identity = content_id(&proposal, sizeof(proposal));
  out.proposal_emitted = 1;
  wm_polyhedral_force_closure_summary brief{};
  brief.struct_size = sizeof(brief); brief.abi_version = 238; brief.status = out.status;
  brief.accepted = 1; brief.wrench_rank = rank; brief.force_closure = out.force_closure;
  brief.all_external_wrenches_resisted = out.all_external_wrenches_resisted;
  brief.grasp_stable = out.grasp_stable;
  brief.attachment_transition_proposed = proposal.attachment_transition_proposed;
  brief.request_id = q.request_id; brief.force_closure_certificate_id = out.force_closure_certificate_id;
  brief.proposal_id = proposal.proposal_id; brief.positive_span_margin = margin;
  for (uint32_t i = 0; i < q.external_wrench_count; ++i)
    brief.maximum_scenario_utilization = std::max(brief.maximum_scenario_utilization,
        out.scenarios[i].maximum_contact_cap_utilization);
  *certificate = out; *summary = brief;
  return 0;
}
