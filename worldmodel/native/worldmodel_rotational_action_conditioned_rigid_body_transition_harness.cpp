#include "worldmodel_rotational_action_conditioned_rigid_body_transition.h"
#include "worldmodel_certificate_arena.h"

#include <cmath>
#include <cstdio>
#include <cstring>
#include <memory>

namespace {
uint64_t test_id(const void *value, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(value), size);
}
void seal(wm_rotational_rigid_body_state &body) {
  body.state_identity = 0U;
  body.state_identity = test_id(&body, sizeof(body));
}
void seal(wm_rotational_contact_action &action) {
  action.action_identity = 0U;
  action.action_identity = test_id(&action, sizeof(action));
}
bool near(double a, double b, double tolerance = 1e-9) {
  return std::abs(a - b) <= tolerance;
}
struct Fixture {
  wm_rotational_action_transition_request request{};
  wm_rotational_action_transition_certificate certificate{};
  wm_rotational_action_transition_summary summary{};
  explicit Fixture(bool off_center = false) {
    request.struct_size = sizeof(request);
    request.abi_version = WM_ROTATIONAL_ACTION_TRANSITION_ABI_VERSION;
    request.analysis_only = 1U;
    request.revision = 1U;
    request.evidence_hash = 76001U;
    request.request_id = 76002U;
    request.provenance_hash = 76003U;
    request.sealing_identity = 76004U;
    request.world_frame_id = 905U;
    request.environment_snapshot_id = 76005U;
    request.prediction_epoch_id = 76006U;
    request.reference_time_s = 10.0;
    request.propagation_horizon_s = 1.0;
    request.contact_point_world_m[0] = 1.0;
    request.contact_point_world_m[1] = off_center ? 0.5 : 0.0;
    request.contact_normal_robot_to_object_world[0] = 1.0;
    request.restitution = 0.0;
    request.friction_coefficient = 0.0;
    request.uncertainty_resolution_threshold = 0.01;
    request.numerical_tolerance = 1e-12;
    auto &robot = request.robot;
    robot.struct_size = sizeof(robot);
    robot.abi_version = WM_ROTATIONAL_ACTION_TRANSITION_ABI_VERSION;
    robot.entity_kind = 1U;
    robot.entity_id = 1U;
    robot.world_frame_id = 905U;
    robot.body_frame_id = 101U;
    robot.provenance_hash = 76007U;
    robot.orientation_xyzw[3] = 1.0;
    robot.mass_kg = 2.0;
    robot.inertia_com_body_kg_m2[0] = 0.4;
    robot.inertia_com_body_kg_m2[4] = 0.4;
    robot.inertia_com_body_kg_m2[8] = 0.4;
    seal(robot);
    auto &object = request.object;
    object.struct_size = sizeof(object);
    object.abi_version = WM_ROTATIONAL_ACTION_TRANSITION_ABI_VERSION;
    object.entity_kind = 2U;
    object.entity_id = 2U;
    object.world_frame_id = 905U;
    object.body_frame_id = 102U;
    object.provenance_hash = 76008U;
    object.position_world_m[0] = 2.0;
    object.orientation_xyzw[3] = 1.0;
    object.mass_kg = 1.0;
    object.inertia_com_body_kg_m2[0] = 0.4;
    object.inertia_com_body_kg_m2[4] = 0.4;
    object.inertia_com_body_kg_m2[8] = 0.4;
    seal(object);
    request.expected_robot_identity = robot.state_identity;
    request.expected_object_identity = object.state_identity;
    auto &action = request.action;
    action.struct_size = sizeof(action);
    action.abi_version = WM_ROTATIONAL_ACTION_TRANSITION_ABI_VERSION;
    action.action_kind = 1U;
    action.action_id = 76101U;
    action.target_entity_id = object.entity_id;
    action.provenance_hash = 76102U;
    action.commanded_robot_linear_velocity_world_m_s[0] = 1.0;
    seal(action);
    request.expected_action_identity = action.action_identity;
  }
};
bool run(Fixture &fixture) {
  return wm_predict_rotational_action_conditioned_rigid_body_transition(
             &fixture.request, &fixture.certificate, &fixture.summary) == 0U;
}
bool rejects(Fixture &fixture) {
  const auto before = fixture.certificate;
  const auto summary_before = fixture.summary;
  return !run(fixture) &&
         std::memcmp(&before, &fixture.certificate, sizeof(before)) == 0 &&
         std::memcmp(&summary_before, &fixture.summary,
                     sizeof(summary_before)) == 0;
}
}  // namespace

#ifndef WM_ROTATIONAL_ACTION_TRANSITION_HARNESS_MAIN
#define WM_ROTATIONAL_ACTION_TRANSITION_HARNESS_MAIN main
#endif
#define main WM_ROTATIONAL_ACTION_TRANSITION_HARNESS_MAIN
int main() {
  auto central = std::make_unique<Fixture>();
  const uint32_t central_code =
      wm_predict_rotational_action_conditioned_rigid_body_transition(
          &central->request, &central->certificate, &central->summary);
  if (central_code != 0U) {
    std::printf("ABI265 central rejected code=%u\n", central_code);
    return 1;
  }
  if (central->certificate.status != WM_ROTATIONAL_ACTION_TRANSITION_COMPLETE ||
      !central->certificate.central_impact_reduction ||
      !central->certificate.linear_momentum_conserved ||
      !central->certificate.angular_momentum_conserved ||
      !central->certificate.energy_noncreation_proven ||
      !near(central->certificate.robot.linear_velocity_world_m_s[0], 2.0 / 3.0) ||
      !near(central->certificate.object.linear_velocity_world_m_s[0], 2.0 / 3.0) ||
      !near(central->certificate.robot.angular_velocity_body_rad_s[2], 0.0) ||
      !near(central->certificate.object.angular_velocity_body_rad_s[2], 0.0) ||
      central->certificate.execution_authorized)
    return 1;
  const double central_impulse =
      central->certificate.object.linear_impulse_world_n_s[0];
  central.reset();

  auto off_center = std::make_unique<Fixture>(true);
  if (!run(*off_center) || off_center->certificate.central_impact_reduction ||
      std::abs(off_center->certificate.robot.angular_velocity_body_rad_s[2]) < 1e-9 ||
      std::abs(off_center->certificate.object.angular_velocity_body_rad_s[2]) < 1e-9 ||
      !off_center->certificate.angular_momentum_conserved ||
      !off_center->certificate.energy_noncreation_proven)
    return 2;
  const double robot_expected_angular_impulse =
      -0.5 * off_center->certificate.robot.linear_impulse_world_n_s[0];
  const double object_expected_angular_impulse =
      -0.5 * off_center->certificate.object.linear_impulse_world_n_s[0];
  double robot_quaternion_norm = 0.0, object_quaternion_norm = 0.0;
  for (uint32_t index = 0; index < 4U; ++index) {
    robot_quaternion_norm +=
        off_center->certificate.robot.orientation_xyzw[index] *
        off_center->certificate.robot.orientation_xyzw[index];
    object_quaternion_norm +=
        off_center->certificate.object.orientation_xyzw[index] *
        off_center->certificate.object.orientation_xyzw[index];
  }
  if (!near(off_center->certificate.robot.angular_impulse_body_n_m_s[2],
            robot_expected_angular_impulse) ||
      !near(off_center->certificate.object.angular_impulse_body_n_m_s[2],
            object_expected_angular_impulse) ||
      !near(off_center->certificate.robot.angular_impulse_body_n_m_s[2],
            0.4 * off_center->certificate.robot.angular_velocity_body_rad_s[2]) ||
      !near(off_center->certificate.object.angular_impulse_body_n_m_s[2],
            0.4 * off_center->certificate.object.angular_velocity_body_rad_s[2]) ||
      !near(robot_quaternion_norm, 1.0) || !near(object_quaternion_norm, 1.0) ||
      std::abs(off_center->certificate.robot.orientation_xyzw[2]) < 1e-9 ||
      std::abs(off_center->certificate.object.orientation_xyzw[2]) < 1e-9)
    return 2;
  const double robot_spin =
      off_center->certificate.robot.angular_velocity_body_rad_s[2];
  const double object_spin =
      off_center->certificate.object.angular_velocity_body_rad_s[2];
  off_center.reset();

  auto friction = std::make_unique<Fixture>(true);
  friction->request.friction_coefficient = 0.5;
  friction->request.action.commanded_robot_linear_velocity_world_m_s[1] = 0.5;
  seal(friction->request.action);
  friction->request.expected_action_identity = friction->request.action.action_identity;
  if (!run(*friction)) return 3;
  const double tangential_impulse =
      std::hypot(friction->certificate.lower_contact_result.impulse_contact_n_s[0],
                 friction->certificate.lower_contact_result.impulse_contact_n_s[1]);
  const double normal_impulse =
      friction->certificate.lower_contact_result.impulse_contact_n_s[2];
  if (tangential_impulse >
          friction->request.friction_coefficient * normal_impulse + 1e-9 ||
      !friction->certificate.energy_noncreation_proven)
    return 3;
  friction.reset();

  auto uncertain = std::make_unique<Fixture>();
  uncertain->request.contact_position_uncertainty_radius_m = 0.02;
  if (!run(*uncertain) ||
      uncertain->certificate.status != WM_ROTATIONAL_ACTION_TRANSITION_UNRESOLVED ||
      !uncertain->certificate.uncertainty_abstained ||
      uncertain->certificate.contact_resolved ||
      uncertain->certificate.execution_authorized)
    return 4;
  uncertain.reset();

  auto bad = std::make_unique<Fixture>();
  bad->request.object.inertia_com_body_kg_m2[8] = -1.0;
  seal(bad->request.object);
  bad->request.expected_object_identity = bad->request.object.state_identity;
  if (!rejects(*bad)) return 5;
  bad.reset();
  bad = std::make_unique<Fixture>();
  bad->request.action.action_identity ^= 1U;
  if (!rejects(*bad)) return 6;
  const auto before = bad->certificate;
  if (wm_predict_rotational_action_conditioned_rigid_body_transition(
          &bad->request, &bad->certificate,
          reinterpret_cast<wm_rotational_action_transition_summary *>(
              &bad->certificate)) != 7U ||
      std::memcmp(&before, &bad->certificate, sizeof(before)) != 0)
    return 7;
  std::printf("ABI265 rotational transition: central_impulse=%.9g robot_spin=%.9g object_spin=%.9g\n",
              central_impulse, robot_spin, object_spin);
  return 0;
}
#undef main
