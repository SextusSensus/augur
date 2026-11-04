#include "worldmodel_action_conditioned_coupled_scene_transition.h"
#include "worldmodel_certificate_arena.h"

#include <cmath>
#include <cstdio>
#include <cstring>
#include <memory>

namespace {
uint64_t id(const void *value, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(value), size);
}
void seal(wm_action_coupled_sphere_body &body) {
  body.state_identity = 0U;
  body.state_identity = id(&body, sizeof(body));
}
void seal(wm_action_coupled_candidate &action) {
  action.action_identity = 0U;
  action.action_identity = id(&action, sizeof(action));
}
struct Fixture {
  wm_action_conditioned_coupled_scene_request request{};
  wm_action_conditioned_coupled_scene_certificate certificate{};
  wm_action_conditioned_coupled_scene_summary summary{};
  Fixture() {
    request.struct_size = sizeof(request);
    request.abi_version = WM_ACTION_COUPLED_SCENE_ABI_VERSION;
    request.analysis_only = 1U;
    request.revision = 1U;
    request.action_count = 3U;
    request.evidence_hash = 66001U;
    request.request_id = 66002U;
    request.provenance_hash = 66003U;
    request.sealing_identity = 66004U;
    request.world_frame_id = 905U;
    request.environment_snapshot_id = 66005U;
    request.prediction_epoch_id = 66006U;
    request.reference_time_s = 10.0;
    request.horizon_s = 2.0;
    request.restitution = 0.0;
    request.friction_coefficient = 0.5;
    request.numerical_tolerance = 1e-12;
    auto &robot = request.robot;
    robot.struct_size = sizeof(robot);
    robot.abi_version = WM_ACTION_COUPLED_SCENE_ABI_VERSION;
    robot.entity_kind = WM_UNIFIED_ENTITY_ROBOT;
    robot.entity_id = 1U;
    robot.world_frame_id = request.world_frame_id;
    robot.provenance_hash = 66007U;
    robot.mass_kg = 2.0;
    robot.radius_m = 0.5;
    seal(robot);
    auto &object = request.object;
    object.struct_size = sizeof(object);
    object.abi_version = WM_ACTION_COUPLED_SCENE_ABI_VERSION;
    object.entity_kind = WM_UNIFIED_ENTITY_RIGID_OBJECT;
    object.entity_id = 2U;
    object.world_frame_id = request.world_frame_id;
    object.provenance_hash = 66008U;
    object.center_world_m[0] = 2.0;
    object.mass_kg = 1.0;
    object.radius_m = 0.5;
    seal(object);
    request.expected_robot_identity = robot.state_identity;
    request.expected_object_identity = object.state_identity;
    for (uint32_t index = 0; index < request.action_count; ++index) {
      auto &action = request.actions[index];
      action.struct_size = sizeof(action);
      action.abi_version = WM_ACTION_COUPLED_SCENE_ABI_VERSION;
      action.action_kind = index + 1U;
      action.action_id = 67001U + index;
      action.provenance_hash = 67011U + index;
      action.target_entity_id = object.entity_id;
    }
    request.actions[0].commanded_robot_velocity_world_m_s[1] = 1.0;
    request.actions[1].commanded_robot_velocity_world_m_s[0] = 1.0;
    for (uint32_t index = 0; index < request.action_count; ++index)
      seal(request.actions[index]);
  }
};
bool run(Fixture &fixture) {
  return wm_predict_action_conditioned_coupled_scene_transition(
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
bool near(double a, double b, double tolerance = 1e-10) {
  return std::abs(a - b) <= tolerance;
}
}  // namespace

#ifndef WM_ACTION_COUPLED_SCENE_HARNESS_MAIN
#define WM_ACTION_COUPLED_SCENE_HARNESS_MAIN main
#endif
#define main WM_ACTION_COUPLED_SCENE_HARNESS_MAIN
int main() {
  auto fixture = std::make_unique<Fixture>();
  const auto before = fixture->request;
  if (!run(*fixture)) {
    std::printf("ABI261 initial request rejected\n");
    return 1;
  }
  if (fixture->certificate.action_count != 3U ||
      fixture->certificate.contact_count != 1U ||
      fixture->certificate.no_contact_count != 2U ||
      fixture->certificate.unresolved_count != 0U ||
      fixture->certificate.execution_authorized != 0U ||
      std::memcmp(&before, &fixture->request, sizeof(before)) != 0)
    return 1;
  const auto &avoid = fixture->certificate.results[0];
  const auto &push = fixture->certificate.results[1];
  const auto &stop = fixture->certificate.results[2];
  if (avoid.status != WM_ACTION_COUPLED_NO_CONTACT ||
      push.status != WM_ACTION_COUPLED_CONTACT ||
      stop.status != WM_ACTION_COUPLED_NO_CONTACT ||
      !near(push.contact_time_s, 1.0) ||
      !near(push.impulse_world_n_s[0], 2.0 / 3.0) ||
      !near(push.robot_velocity_world_m_s[0], 2.0 / 3.0) ||
      !near(push.object_velocity_world_m_s[0], 2.0 / 3.0) ||
      !near(push.momentum_before_world_kg_m_s[0], 2.0) ||
      !near(push.momentum_after_world_kg_m_s[0], 2.0) ||
      push.momentum_residual_norm_kg_m_s > 1e-12 ||
      push.energy_change_j > 1e-12 ||
      !near(avoid.object_velocity_world_m_s[0], 0.0) ||
      !near(stop.object_velocity_world_m_s[0], 0.0) ||
      near(avoid.robot_position_world_m[1], stop.robot_position_world_m[1]))
    return 2;

  auto replay = std::make_unique<Fixture>();
  if (!run(*replay) ||
      std::memcmp(&fixture->certificate, &replay->certificate,
                  sizeof(fixture->certificate)) != 0)
    return 3;
  auto uncertain = std::make_unique<Fixture>();
  uncertain->request.robot.position_uncertainty_radius_m = 0.1;
  seal(uncertain->request.robot);
  uncertain->request.expected_robot_identity = uncertain->request.robot.state_identity;
  if (!run(*uncertain) ||
      uncertain->certificate.results[1].status != WM_ACTION_COUPLED_UNRESOLVED ||
      uncertain->certificate.execution_authorized != 0U)
    return 4;
  auto bad = std::make_unique<Fixture>();
  bad->request.robot.mass_kg = 0.0;
  seal(bad->request.robot);
  bad->request.expected_robot_identity = bad->request.robot.state_identity;
  if (!rejects(*bad)) return 5;
  bad = std::make_unique<Fixture>();
  bad->request.actions[1].action_identity ^= 1U;
  if (!rejects(*bad)) return 6;
  bad = std::make_unique<Fixture>();
  bad->request.restitution = 1.1;
  if (!rejects(*bad)) return 7;
  bad = std::make_unique<Fixture>();
  const auto output_before = bad->certificate;
  if (wm_predict_action_conditioned_coupled_scene_transition(
          &bad->request, &bad->certificate,
          reinterpret_cast<wm_action_conditioned_coupled_scene_summary *>(
              &bad->certificate)) != 7U ||
      std::memcmp(&output_before, &bad->certificate, sizeof(output_before)) != 0)
    return 8;
  std::printf("ABI261 coupled transition: avoid=%u push=%u stop=%u impulse=%.9g energy_delta=%.9g\n",
              avoid.status, push.status, stop.status,
              push.impulse_world_n_s[0], push.energy_change_j);
  return 0;
}
