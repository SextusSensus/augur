#define WM_ROTATIONAL_ACTION_TRANSITION_HARNESS_MAIN rotational_embedded_main
#include "worldmodel_rotational_action_conditioned_rigid_body_transition_harness.cpp"

namespace {
void rotate_z90(double *vector) {
  const double x = vector[0];
  vector[0] = -vector[1];
  vector[1] = x;
}
void left_multiply_z90(double *q) {
  const double s = std::sqrt(0.5);
  const double rotation[4] = {0.0, 0.0, s, s};
  double result[4];
  result[0] = rotation[3] * q[0] - rotation[2] * q[1];
  result[1] = rotation[3] * q[1] + rotation[2] * q[0];
  result[2] = rotation[3] * q[2] + rotation[2] * q[3];
  result[3] = rotation[3] * q[3] - rotation[2] * q[2];
  std::memcpy(q, result, sizeof(result));
}
bool rotated_vector(const double *original, const double *rotated,
                    double tolerance = 1e-9) {
  return near(rotated[0], -original[1], tolerance) &&
         near(rotated[1], original[0], tolerance) &&
         near(rotated[2], original[2], tolerance);
}
}  // namespace

int main() {
  auto base = std::make_unique<Fixture>(true);
  if (!run(*base)) return 1;
  auto replay = std::make_unique<Fixture>(true);
  if (!run(*replay) ||
      std::memcmp(&base->certificate, &replay->certificate,
                  sizeof(base->certificate)) != 0 ||
      std::memcmp(&base->summary, &replay->summary, sizeof(base->summary)) != 0)
    return 1;
  replay.reset();

  auto shifted = std::make_unique<Fixture>(true);
  shifted->request.reference_time_s += 100.0;
  if (!run(*shifted) ||
      !near(shifted->certificate.reference_time_s,
            base->certificate.reference_time_s + 100.0) ||
      !near(shifted->certificate.end_time_s,
            base->certificate.end_time_s + 100.0) ||
      !near(shifted->certificate.energy_change_j,
            base->certificate.energy_change_j) ||
      !near(shifted->certificate.object.angular_velocity_body_rad_s[2],
            base->certificate.object.angular_velocity_body_rad_s[2]))
    return 2;
  shifted.reset();

  auto rotated = std::make_unique<Fixture>(true);
  rotate_z90(rotated->request.contact_point_world_m);
  rotate_z90(rotated->request.contact_normal_robot_to_object_world);
  rotate_z90(rotated->request.robot.position_world_m);
  rotate_z90(rotated->request.robot.linear_velocity_world_m_s);
  left_multiply_z90(rotated->request.robot.orientation_xyzw);
  seal(rotated->request.robot);
  rotated->request.expected_robot_identity = rotated->request.robot.state_identity;
  rotate_z90(rotated->request.object.position_world_m);
  rotate_z90(rotated->request.object.linear_velocity_world_m_s);
  left_multiply_z90(rotated->request.object.orientation_xyzw);
  seal(rotated->request.object);
  rotated->request.expected_object_identity = rotated->request.object.state_identity;
  rotate_z90(
      rotated->request.action.commanded_robot_linear_velocity_world_m_s);
  seal(rotated->request.action);
  rotated->request.expected_action_identity = rotated->request.action.action_identity;
  if (!run(*rotated) ||
      !rotated_vector(base->certificate.robot.position_world_m,
                      rotated->certificate.robot.position_world_m) ||
      !rotated_vector(base->certificate.object.position_world_m,
                      rotated->certificate.object.position_world_m) ||
      !rotated_vector(base->certificate.robot.linear_velocity_world_m_s,
                      rotated->certificate.robot.linear_velocity_world_m_s) ||
      !rotated_vector(base->certificate.object.linear_velocity_world_m_s,
                      rotated->certificate.object.linear_velocity_world_m_s) ||
      !near(base->certificate.robot.angular_velocity_body_rad_s[2],
            rotated->certificate.robot.angular_velocity_body_rad_s[2]) ||
      !near(base->certificate.object.angular_velocity_body_rad_s[2],
            rotated->certificate.object.angular_velocity_body_rad_s[2]) ||
      !near(base->certificate.energy_change_j,
            rotated->certificate.energy_change_j, 1e-8))
    return 3;
  rotated.reset();

  auto sign_equivalent = std::make_unique<Fixture>(true);
  for (double &component : sign_equivalent->request.robot.orientation_xyzw)
    component = -component;
  seal(sign_equivalent->request.robot);
  sign_equivalent->request.expected_robot_identity =
      sign_equivalent->request.robot.state_identity;
  for (double &component : sign_equivalent->request.object.orientation_xyzw)
    component = -component;
  seal(sign_equivalent->request.object);
  sign_equivalent->request.expected_object_identity =
      sign_equivalent->request.object.state_identity;
  if (!run(*sign_equivalent) ||
      std::memcmp(base->certificate.robot.orientation_xyzw,
                  sign_equivalent->certificate.robot.orientation_xyzw,
                  sizeof(base->certificate.robot.orientation_xyzw)) != 0 ||
      std::memcmp(base->certificate.object.orientation_xyzw,
                  sign_equivalent->certificate.object.orientation_xyzw,
                  sizeof(base->certificate.object.orientation_xyzw)) != 0)
    return 4;
  sign_equivalent.reset();

  auto more_uncertain = std::make_unique<Fixture>(true);
  more_uncertain->request.contact_normal_uncertainty_rad = 0.02;
  if (!run(*more_uncertain) ||
      more_uncertain->certificate.status !=
          WM_ROTATIONAL_ACTION_TRANSITION_UNRESOLVED ||
      more_uncertain->certificate.contact_resolved ||
      more_uncertain->certificate.execution_authorized)
    return 5;
  std::printf("ABI265 invariance: replay=pass time=pass frame=pass quaternion_sign=pass uncertainty=pass\n");
  return 0;
}
