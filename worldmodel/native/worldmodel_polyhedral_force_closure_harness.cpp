#include "worldmodel_polyhedral_force_closure.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <limits>

namespace {
void cross(const double* a, const double* b, double* out) {
  out[0] = a[1] * b[2] - a[2] * b[1];
  out[1] = a[2] * b[0] - a[0] * b[2];
  out[2] = a[0] * b[1] - a[1] * b[0];
}

struct Fixture {
  wm_polyhedral_force_closure_request request{};
  wm_polyhedral_force_closure_certificate certificate{};
  wm_polyhedral_force_closure_summary summary{};

  Fixture() {
    request.struct_size = sizeof(request); request.abi_version = 238;
    request.proposal_only = 1; request.revision = 4; request.contact_count = 4;
    request.cone_sides = 8; request.external_wrench_count = 2;
    request.evidence_hash = 701; request.request_id = 702;
    request.provenance_hash = 703; request.sealing_identity = 704;
    request.observation_id = 801; request.action_id = 802;
    request.contact_evidence_id = 803; request.robot_id = 101;
    request.object_id = 202; request.tick = 10;
    request.characteristic_length_m = 1; request.rank_tolerance = 1e-9;
    request.solver_tolerance = 1e-10; request.relative_distance_m = .02;
    request.grasp_distance_m = .04;
    request.maximum_normal_force_per_contact_n = 25;
    const double signs[4][3] = {{1,1,1},{1,-1,-1},{-1,1,-1},{-1,-1,1}};
    for (uint32_t i = 0; i < 4; ++i) {
      auto& c = request.contacts[i];
      for (int j = 0; j < 3; ++j) {
        c.point_world_m[j] = signs[i][j] / std::sqrt(3.0);
        c.inward_normal_world[j] = -c.point_world_m[j];
      }
      const double axis[3] = {1,0,0};
      cross(c.inward_normal_world, axis, c.tangent_direction_world);
      const double norm = std::sqrt(c.tangent_direction_world[0] * c.tangent_direction_world[0] +
          c.tangent_direction_world[1] * c.tangent_direction_world[1] +
          c.tangent_direction_world[2] * c.tangent_direction_world[2]);
      for (double& x : c.tangent_direction_world) x /= norm;
      c.friction_coefficient = .8; c.normal_force_cap_n = 20;
    }
    request.external_wrenches[0].force_world_n[2] = -10;
    request.external_wrenches[1].force_world_n[0] = 3;
    request.external_wrenches[1].force_world_n[1] = 2;
    request.external_wrenches[1].force_world_n[2] = -8;
    request.external_wrenches[1].torque_world_nm[0] = .5;
    request.external_wrenches[1].torque_world_nm[1] = -.2;
    request.external_wrenches[1].torque_world_nm[2] = .1;
  }
};

bool apply(Fixture& f) {
  return wm_certify_polyhedral_force_closure(&f.request, &f.certificate,
                                               &f.summary) == 0;
}

bool refuses_unchanged(Fixture& f) {
  const auto certificate = f.certificate;
  const auto summary = f.summary;
  return wm_certify_polyhedral_force_closure(&f.request, &f.certificate,
                                              &f.summary) != 0 &&
      std::memcmp(&certificate, &f.certificate, sizeof(certificate)) == 0 &&
      std::memcmp(&summary, &f.summary, sizeof(summary)) == 0;
}

bool close(double a, double b, double tolerance = 1e-9) {
  return std::fabs(a - b) <= tolerance;
}

bool same_science(const Fixture& a, const Fixture& b) {
  return a.certificate.wrench_rank == b.certificate.wrench_rank &&
      a.certificate.force_closure == b.certificate.force_closure &&
      a.certificate.grasp_stable == b.certificate.grasp_stable &&
      close(a.certificate.positive_span_margin, b.certificate.positive_span_margin) &&
      close(a.certificate.scenarios[0].maximum_contact_cap_utilization,
            b.certificate.scenarios[0].maximum_contact_cap_utilization) &&
      close(a.certificate.scenarios[1].maximum_contact_cap_utilization,
            b.certificate.scenarios[1].maximum_contact_cap_utilization);
}

bool finite_results(const Fixture& fixture) {
  if (!std::isfinite(fixture.certificate.positive_span_margin) ||
      !std::isfinite(fixture.summary.maximum_scenario_utilization)) return false;
  for (uint32_t i = 0; i < fixture.request.external_wrench_count; ++i)
    if (!std::isfinite(fixture.certificate.scenarios[i].maximum_contact_cap_utilization) ||
        !std::isfinite(fixture.certificate.scenarios[i].reserve_fraction)) return false;
  return true;
}
}

int main() {
  Fixture nominal;
  const auto input_before = nominal.request;
  if (!apply(nominal) || nominal.certificate.wrench_rank != 6 ||
      !nominal.certificate.force_closure || !nominal.certificate.grasp_stable ||
      !close(nominal.certificate.positive_span_margin, .03125) ||
      !close(nominal.certificate.scenarios[0].maximum_contact_cap_utilization,
             .20536142810444752) ||
      !close(nominal.certificate.scenarios[1].maximum_contact_cap_utilization,
             .16858618646141343) ||
      !nominal.certificate.proposal.attachment_transition_proposed ||
      nominal.certificate.proposal.abi_version != 237 ||
      nominal.certificate.exact_circular_coulomb_cone ||
      nominal.certificate.attachment_authorized ||
      nominal.certificate.execution_authorized ||
      !finite_results(nominal) ||
      std::memcmp(&input_before, &nominal.request, sizeof(input_before))) return 1;

  Fixture repeat;
  if (!apply(repeat) || std::memcmp(&repeat.certificate, &nominal.certificate,
                                    sizeof(repeat.certificate)) ||
      std::memcmp(&repeat.summary, &nominal.summary, sizeof(repeat.summary))) return 2;

  Fixture translated;
  for (int j = 0; j < 3; ++j) translated.request.object_com_world_m[j] = (j == 0 ? 4 : j == 1 ? -2 : 3);
  for (uint32_t i = 0; i < 4; ++i) for (int j = 0; j < 3; ++j)
    translated.request.contacts[i].point_world_m[j] += translated.request.object_com_world_m[j];
  if (!apply(translated) || !same_science(nominal, translated)) return 3;

  Fixture scaled;
  scaled.request.characteristic_length_m = 3;
  for (uint32_t i = 0; i < 4; ++i) for (double& x : scaled.request.contacts[i].point_world_m) x *= 3;
  for (uint32_t s = 0; s < 2; ++s) for (double& x : scaled.request.external_wrenches[s].torque_world_nm) x *= 3;
  if (!apply(scaled) || !same_science(nominal, scaled)) return 4;

  Fixture permuted;
  const uint32_t order[4] = {2,0,3,1};
  wm_force_closure_contact contacts[WM_FORCE_CLOSURE_MAX_CONTACTS]{};
  std::memcpy(contacts, permuted.request.contacts, sizeof(contacts));
  for (uint32_t i = 0; i < 4; ++i) permuted.request.contacts[i] = contacts[order[i]];
  if (!apply(permuted) || !same_science(nominal, permuted)) return 5;

  Fixture rotated;
  const double angle = .73, c = std::cos(angle), s = std::sin(angle);
  auto rotate = [c,s](double* v) { const double x = v[0], y = v[1]; v[0] = c*x-s*y; v[1] = s*x+c*y; };
  for (uint32_t i = 0; i < 4; ++i) {
    rotate(rotated.request.contacts[i].point_world_m);
    rotate(rotated.request.contacts[i].inward_normal_world);
    rotate(rotated.request.contacts[i].tangent_direction_world);
  }
  for (uint32_t i = 0; i < 2; ++i) {
    rotate(rotated.request.external_wrenches[i].force_world_n);
    rotate(rotated.request.external_wrenches[i].torque_world_nm);
  }
  if (!apply(rotated) || !same_science(nominal, rotated)) return 6;

  Fixture frictionless;
  for (uint32_t i = 0; i < 4; ++i) frictionless.request.contacts[i].friction_coefficient = 0;
  if (!apply(frictionless) || !finite_results(frictionless) || frictionless.certificate.force_closure ||
      frictionless.certificate.proposal.attachment_transition_proposed) return 7;

  Fixture two;
  two.request.contact_count = 2;
  if (!apply(two) || !finite_results(two) || two.certificate.force_closure || two.certificate.wrench_rank == 6) return 8;

  Fixture weak;
  weak.request.external_wrench_count = 1;
  weak.request.maximum_normal_force_per_contact_n = 1;
  for (uint32_t i = 0; i < 4; ++i) weak.request.contacts[i].normal_force_cap_n = 1;
  weak.request.external_wrenches[0] = {};
  weak.request.external_wrenches[0].force_world_n[2] = -100;
  if (!apply(weak) || !finite_results(weak) || !weak.certificate.force_closure || weak.certificate.grasp_stable ||
      weak.certificate.scenarios[0].resisted) return 9;

  Fixture torque;
  torque.request.external_wrench_count = 1;
  torque.request.maximum_normal_force_per_contact_n = 5;
  for (uint32_t i = 0; i < 4; ++i) torque.request.contacts[i].normal_force_cap_n = 5;
  torque.request.external_wrenches[0] = {};
  torque.request.external_wrenches[0].torque_world_nm[0] = 100;
  if (!apply(torque) || !finite_results(torque) || torque.certificate.grasp_stable) return 10;

  Fixture far;
  far.request.relative_distance_m = .08;
  if (!apply(far) || !far.certificate.grasp_stable ||
      far.certificate.proposal.attachment_transition_proposed) return 11;

  nominal.request.contacts[0].inward_normal_world[0] *= 2;
  if (!refuses_unchanged(nominal)) return 12;
  nominal.request = input_before; nominal.request.contacts[0].normal_force_cap_n = 30;
  if (!refuses_unchanged(nominal)) return 13;
  nominal.request = input_before; nominal.request.cone_sides = 7;
  if (!refuses_unchanged(nominal)) return 14;
  nominal.request = input_before; nominal.request.rank_tolerance = 0;
  if (!refuses_unchanged(nominal)) return 15;
  nominal.request = input_before; nominal.request.contacts[0].point_world_m[0] = std::numeric_limits<double>::quiet_NaN();
  if (!refuses_unchanged(nominal)) return 16;
  nominal.request = input_before; nominal.request.reserved0 = 1;
  if (!refuses_unchanged(nominal)) return 17;
  nominal.request = input_before;
  const auto before_alias = nominal.certificate;
  if (wm_certify_polyhedral_force_closure(
          &nominal.request, &nominal.certificate,
          reinterpret_cast<wm_polyhedral_force_closure_summary*>(&nominal.certificate)) != 7 ||
      std::memcmp(&before_alias, &nominal.certificate, sizeof(before_alias))) return 18;

  std::printf("ABI238 polyhedral force closure: rank=%u margin=%.17g util=[%.17g,%.17g]\n",
      repeat.certificate.wrench_rank, repeat.certificate.positive_span_margin,
      repeat.certificate.scenarios[0].maximum_contact_cap_utilization,
      repeat.certificate.scenarios[1].maximum_contact_cap_utilization);
  return 0;
}
