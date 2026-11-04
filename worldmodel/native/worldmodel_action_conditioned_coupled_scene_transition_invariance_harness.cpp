#define WM_ACTION_COUPLED_SCENE_HARNESS_MAIN action_coupled_embedded_main
#include "worldmodel_action_conditioned_coupled_scene_transition_harness.cpp"
#undef main

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <memory>

namespace {
void rotate(double value[3]) {
  const double x = value[0];
  value[0] = -value[1];
  value[1] = x;
}
bool rotated_equal(const double original[3], const double transformed[3]) {
  return near(-original[1], transformed[0]) &&
         near(original[0], transformed[1]) &&
         near(original[2], transformed[2]);
}
}  // namespace

int main() {
  auto baseline = std::make_unique<Fixture>();
  if (!run(*baseline)) return 1;

  auto permuted = std::make_unique<Fixture>();
  std::swap(permuted->request.actions[0], permuted->request.actions[2]);
  if (!run(*permuted) ||
      std::memcmp(&baseline->certificate, &permuted->certificate,
                  sizeof(baseline->certificate)) != 0)
    return 2;

  auto translated = std::make_unique<Fixture>();
  translated->request.reference_time_s += 100.0;
  if (!run(*translated)) return 3;
  for (uint32_t index = 0; index < baseline->certificate.action_count; ++index)
    if (std::memcmp(&baseline->certificate.results[index],
                    &translated->certificate.results[index],
                    sizeof(baseline->certificate.results[index])) != 0)
      return 3;

  auto rotated = std::make_unique<Fixture>();
  rotate(rotated->request.robot.center_world_m);
  rotate(rotated->request.robot.velocity_world_m_s);
  rotate(rotated->request.object.center_world_m);
  rotate(rotated->request.object.velocity_world_m_s);
  seal(rotated->request.robot);
  seal(rotated->request.object);
  rotated->request.expected_robot_identity = rotated->request.robot.state_identity;
  rotated->request.expected_object_identity = rotated->request.object.state_identity;
  for (uint32_t index = 0; index < rotated->request.action_count; ++index) {
    rotate(rotated->request.actions[index].commanded_robot_velocity_world_m_s);
    seal(rotated->request.actions[index]);
  }
  if (!run(*rotated)) return 4;
  for (uint32_t index = 0; index < baseline->certificate.action_count; ++index) {
    const auto &left = baseline->certificate.results[index];
    const auto &right = rotated->certificate.results[index];
    if (left.status != right.status ||
        !near(left.contact_time_s, right.contact_time_s) ||
        !near(left.kinetic_energy_before_j, right.kinetic_energy_before_j) ||
        !near(left.kinetic_energy_after_j, right.kinetic_energy_after_j) ||
        !rotated_equal(left.robot_position_world_m,
                       right.robot_position_world_m) ||
        !rotated_equal(left.object_position_world_m,
                       right.object_position_world_m) ||
        !rotated_equal(left.robot_velocity_world_m_s,
                       right.robot_velocity_world_m_s) ||
        !rotated_equal(left.object_velocity_world_m_s,
                       right.object_velocity_world_m_s) ||
        !rotated_equal(left.impulse_world_n_s, right.impulse_world_n_s))
      return 4;
  }

  auto frictional = std::make_unique<Fixture>();
  frictional->request.actions[1].commanded_robot_velocity_world_m_s[1] = 0.2;
  seal(frictional->request.actions[1]);
  if (!run(*frictional)) return 5;
  const auto &contact = frictional->certificate.results[1];
  const double normal_impulse =
      contact.impulse_world_n_s[0] * contact.contact_normal_world[0] +
      contact.impulse_world_n_s[1] * contact.contact_normal_world[1] +
      contact.impulse_world_n_s[2] * contact.contact_normal_world[2];
  double tangent[3]{};
  for (uint32_t axis = 0; axis < 3U; ++axis)
    tangent[axis] = contact.impulse_world_n_s[axis] -
                    normal_impulse * contact.contact_normal_world[axis];
  const double tangent_norm = std::sqrt(tangent[0] * tangent[0] +
                                        tangent[1] * tangent[1] +
                                        tangent[2] * tangent[2]);
  if (contact.status != WM_ACTION_COUPLED_CONTACT ||
      tangent_norm > frictional->request.friction_coefficient *
                             normal_impulse + 1e-12 ||
      contact.energy_change_j > 1e-12)
    return 5;

  std::printf("ABI261 invariance: order=pass time=pass rotation=pass friction_ratio=%.9g\n",
              normal_impulse > 0.0 ? tangent_norm / normal_impulse : 0.0);
  return 0;
}
