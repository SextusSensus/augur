#include "worldmodel_action_conditioned_simultaneous_multicontact_scene.h"
#include "worldmodel_certificate_arena.h"

#include <cmath>
#include <cstdio>
#include <cstring>
#include <memory>
#include <utility>

namespace {
uint64_t hid(const void *x, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(x), n);
}
void seal(wm_rotational_rigid_body_state &b) {
  b.state_identity = 0U; b.state_identity = hid(&b, sizeof(b));
}
void seal(wm_rotational_contact_action &a) {
  a.action_identity = 0U; a.action_identity = hid(&a, sizeof(a));
}
void seal(wm_simultaneous_multicontact_descriptor &c) {
  c.contact_identity = 0U; c.contact_identity = hid(&c, sizeof(c));
}
bool near(double a, double b, double e = 1e-8) { return std::abs(a - b) <= e; }
struct Fixture {
  wm_action_conditioned_multicontact_scene_request request{};
  wm_action_conditioned_multicontact_scene_certificate certificate{};
  wm_action_conditioned_multicontact_scene_summary summary{};
  explicit Fixture(uint32_t count = 3U) {
    request.struct_size = sizeof(request);
    request.abi_version = WM_SIMULTANEOUS_MULTICONTACT_SCENE_ABI_VERSION;
    request.analysis_only = 1U; request.revision = 1U;
    request.body_count = count; request.contact_count = count - 1U;
    request.evidence_hash = 77001U; request.request_id = 77002U;
    request.provenance_hash = 77003U; request.sealing_identity = 77004U;
    request.world_frame_id = 905U; request.environment_snapshot_id = 77005U;
    request.prediction_epoch_id = 77006U; request.robot_entity_id = 1U;
    request.reference_time_s = 10.0; request.propagation_horizon_s = 1.0;
    request.uncertainty_resolution_threshold = 0.01;
    request.numerical_tolerance = 1e-10;
    for (uint32_t i = 0; i < count; ++i) {
      auto &b = request.bodies[i]; b.struct_size = sizeof(b);
      b.abi_version = WM_ROTATIONAL_ACTION_TRANSITION_ABI_VERSION;
      b.entity_kind = i == 0U ? 1U : 2U; b.entity_id = i + 1U;
      b.world_frame_id = 905U; b.body_frame_id = 101U + i;
      b.provenance_hash = 77100U + i; b.position_world_m[0] = 2.0 * i;
      b.orientation_xyzw[3] = 1.0; b.mass_kg = 1.0;
      b.inertia_com_body_kg_m2[0] = 0.4;
      b.inertia_com_body_kg_m2[4] = 0.4;
      b.inertia_com_body_kg_m2[8] = 0.4; seal(b);
    }
    for (uint32_t i = 0; i + 1U < count; ++i) {
      auto &c = request.contacts[i]; c.struct_size = sizeof(c);
      c.abi_version = WM_SIMULTANEOUS_MULTICONTACT_SCENE_ABI_VERSION;
      c.contact_id = 77201U + i; c.body_a_id = i + 1U;
      c.body_b_id = i + 2U; c.provenance_hash = 77301U + i;
      c.point_world_m[0] = 1.0 + 2.0 * i;
      c.normal_a_to_b_world[0] = 1.0; seal(c);
    }
    auto &a = request.action; a.struct_size = sizeof(a);
    a.abi_version = WM_ROTATIONAL_ACTION_TRANSITION_ABI_VERSION;
    a.action_kind = 1U; a.action_id = 77401U; a.target_entity_id = 2U;
    a.provenance_hash = 77402U;
    a.commanded_robot_linear_velocity_world_m_s[0] = 1.0; seal(a);
    request.expected_action_identity = a.action_identity;
  }
};
bool run(Fixture &f) {
  return wm_predict_action_conditioned_simultaneous_multicontact_scene(
             &f.request, &f.certificate, &f.summary) == 0U;
}
bool rejects(Fixture &f) {
  const auto before = f.certificate; const auto sb = f.summary;
  return !run(f) && std::memcmp(&before, &f.certificate, sizeof(before)) == 0 &&
         std::memcmp(&sb, &f.summary, sizeof(sb)) == 0;
}
}  // namespace

#ifndef WM_SIMULTANEOUS_MULTICONTACT_HARNESS_MAIN
#define WM_SIMULTANEOUS_MULTICONTACT_HARNESS_MAIN main
#endif
#define main WM_SIMULTANEOUS_MULTICONTACT_HARNESS_MAIN
int main() {
  auto one = std::make_unique<Fixture>(2U);
  if (!run(*one) || !one->certificate.one_contact_reduction_proven ||
      !near(one->certificate.bodies[0].linear_velocity_world_m_s[0], 0.5) ||
      !near(one->certificate.bodies[1].linear_velocity_world_m_s[0], 0.5)) return 1;
  one.reset();

  auto coupled = std::make_unique<Fixture>();
  if (!run(*coupled)) {
    std::printf("ABI266 coupled fixture rejected\n");
    return 2;
  }
  if (!coupled->certificate.contact_set_coupled ||
      !coupled->certificate.linear_momentum_conserved ||
      !coupled->certificate.angular_momentum_conserved ||
      !coupled->certificate.energy_noncreation_proven ||
      coupled->certificate.execution_authorized) return 2;
  for (uint32_t i = 0; i < 3U; ++i)
    if (!near(coupled->certificate.bodies[i].linear_velocity_world_m_s[0],
              1.0 / 3.0, 2e-7) ||
        !near(coupled->certificate.bodies[i].angular_velocity_body_rad_s[2], 0.0))
      return 2;
  for (uint32_t i = 0; i < 2U; ++i)
    if (coupled->certificate.contacts[i].cone_violation > 1e-8 ||
        coupled->certificate.contacts[i].normal_violation > 1e-8 ||
        coupled->certificate.contacts[i].complementarity_residual > 1e-8)
      return 2;
  const double sequential[3] = {0.5, 0.25, 0.25};
  double sequential_difference = 0.0;
  for (uint32_t i = 0; i < 3U; ++i)
    sequential_difference += std::abs(
        coupled->certificate.bodies[i].linear_velocity_world_m_s[0] - sequential[i]);
  if (sequential_difference < 0.3) return 3;
  const auto canonical = coupled->certificate;
  coupled.reset();

  auto permuted = std::make_unique<Fixture>();
  std::swap(permuted->request.bodies[0], permuted->request.bodies[2]);
  std::swap(permuted->request.contacts[0], permuted->request.contacts[1]);
  if (!run(*permuted) ||
      std::memcmp(&canonical, &permuted->certificate, sizeof(canonical)) != 0)
    return 4;
  permuted.reset();

  auto off_center = std::make_unique<Fixture>();
  off_center->request.contacts[0].point_world_m[1] = 0.5;
  off_center->request.contacts[1].point_world_m[1] = 0.5;
  seal(off_center->request.contacts[0]);
  seal(off_center->request.contacts[1]);
  if (!run(*off_center) || !off_center->certificate.angular_momentum_conserved ||
      !off_center->certificate.energy_noncreation_proven ||
      (std::abs(off_center->certificate.bodies[0].angular_velocity_body_rad_s[2]) < 1e-9 &&
       std::abs(off_center->certificate.bodies[1].angular_velocity_body_rad_s[2]) < 1e-9 &&
       std::abs(off_center->certificate.bodies[2].angular_velocity_body_rad_s[2]) < 1e-9))
    return 5;
  off_center.reset();

  auto friction = std::make_unique<Fixture>();
  friction->request.action.commanded_robot_linear_velocity_world_m_s[1] = 0.4;
  seal(friction->request.action);
  friction->request.expected_action_identity = friction->request.action.action_identity;
  for (uint32_t i = 0; i < 2U; ++i) {
    friction->request.contacts[i].friction_coefficient = 0.5;
    seal(friction->request.contacts[i]);
  }
  if (!run(*friction) || !friction->certificate.energy_noncreation_proven) return 6;
  for (uint32_t i = 0; i < 2U; ++i)
    if (friction->certificate.contacts[i].cone_violation > 1e-8 ||
        friction->certificate.contacts[i].normal_violation > 1e-8)
      return 6;
  friction.reset();

  auto uncertain = std::make_unique<Fixture>();
  uncertain->request.contacts[1].normal_uncertainty_rad = 0.02;
  seal(uncertain->request.contacts[1]);
  if (!run(*uncertain) ||
      uncertain->certificate.status != WM_SIMULTANEOUS_MULTICONTACT_UNRESOLVED ||
      !uncertain->certificate.uncertainty_abstained ||
      uncertain->certificate.execution_authorized) return 7;
  uncertain.reset();

  auto bad = std::make_unique<Fixture>();
  bad->request.contacts[1].body_b_id = 99U; seal(bad->request.contacts[1]);
  if (!rejects(*bad)) return 8;
  bad->request.contacts[1].body_b_id = 3U; seal(bad->request.contacts[1]);
  bad->request.bodies[2].inertia_com_body_kg_m2[8] = -1.0; seal(bad->request.bodies[2]);
  if (!rejects(*bad)) return 9;
  const auto before = bad->certificate;
  if (wm_predict_action_conditioned_simultaneous_multicontact_scene(
          &bad->request, &bad->certificate,
          reinterpret_cast<wm_action_conditioned_multicontact_scene_summary *>(
              &bad->certificate)) != 7U ||
      std::memcmp(&before, &bad->certificate, sizeof(before)) != 0) return 10;
  std::printf("ABI266 simultaneous multicontact: bodies=3 contacts=2 velocity=%.9g sequential_delta=%.9g\n",
              canonical.bodies[0].linear_velocity_world_m_s[0],
              sequential_difference);
  return 0;
}
#undef main
