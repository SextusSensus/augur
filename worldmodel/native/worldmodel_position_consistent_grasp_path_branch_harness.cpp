#define main worldmodel_position_consistent_grasp_path_base_harness_main
#include "worldmodel_position_consistent_grasp_path_harness.cpp"
#undef main

int main() {
  auto rotation_error = std::make_unique<Fixture>();
  rotation_error->q.joint_positions[2][4][1] += .02;
  if (!run(*rotation_error) || !rotation_error->c.abstained ||
      rotation_error->c.candidates[2].maximum_rotation_error_rad <=
          rotation_error->q.rotation_tolerance_rad)
    return 1;

  auto disconnected = std::make_unique<Fixture>();
  disconnected->q.joints[1].lower_limit = -7;
  disconnected->q.joints[1].upper_limit = 7;
  disconnected->q.joint_positions[2][4][1] += 2 * 3.14159265358979323846;
  disconnected->fresh();
  if (!run(*disconnected) || !disconnected->c.abstained ||
      disconnected->c.candidates[2].maximum_velocity_mismatch <=
          disconnected->q.velocity_consistency_tolerance)
    return 2;

  auto ambiguous = std::make_unique<Fixture>();
  ambiguous->q.joints[1].lower_limit = -4;
  ambiguous->q.joints[1].upper_limit = 4;
  ambiguous->q.joint_positions[2][4][1] += 3.14159265358979323846;
  ambiguous->fresh();
  if (!run(*ambiguous) || !ambiguous->c.abstained ||
      ambiguous->c.candidates[2].first_failed_node_index != 5)
    return 3;

  auto singular = std::make_unique<Fixture>();
  std::memset(singular->vq.models[2][4].spatial_jacobian_world, 0,
              sizeof(singular->vq.models[2][4].spatial_jacobian_world));
  singular->refresh_velocity();
  if (!run(*singular) || !singular->c.abstained ||
      singular->c.candidates[2].velocity_feasible)
    return 4;

  std::printf("ABI246 branch exclusions: rotation=1 disconnected=1 ambiguous=1 singular=1\n");
  return 0;
}
