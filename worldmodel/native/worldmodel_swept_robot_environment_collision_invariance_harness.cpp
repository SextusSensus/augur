#define WM_SWEPT_COLLISION_HARNESS_MAIN worldmodel_swept_collision_embedded_main
#include "worldmodel_swept_robot_environment_collision_harness.cpp"
#undef main
#undef WM_SWEPT_COLLISION_HARNESS_MAIN

int main() {
  auto baseline = std::make_unique<CollisionFixture>();
  if (!evaluate(*baseline) || !baseline->c.recommendation_emitted)
    return 1;

  auto ordered = std::make_unique<CollisionFixture>();
  ordered->q.obstacle_count = 2;
  ordered->q.obstacles[1] = ordered->q.obstacles[0];
  ordered->q.obstacles[1].obstacle_id = 5201;
  ordered->q.obstacles[1].entity_id = 5202;
  ordered->q.obstacles[1].center_world_m[0] = 6;
  if (!evaluate(*ordered) || ordered->c.selected_duration_s != 2)
    return 2;
  auto permuted = std::make_unique<CollisionFixture>();
  permuted->q.obstacle_count = 2;
  permuted->q.obstacles[1] = permuted->q.obstacles[0];
  permuted->q.obstacles[1].obstacle_id = 5201;
  permuted->q.obstacles[1].entity_id = 5202;
  permuted->q.obstacles[1].center_world_m[0] = 6;
  std::swap(permuted->q.obstacles[0], permuted->q.obstacles[1]);
  if (!evaluate(*permuted) || permuted->c.selected_duration_s != 2 ||
      permuted->c.collision_free_candidate_count != ordered->c.collision_free_candidate_count)
    return 3;

  auto rotated = std::make_unique<CollisionFixture>();
  rotated->path.s.translation_delta_world_m[0] = 0;
  rotated->path.s.translation_delta_world_m[1] = .2;
  for (uint32_t i = 0; i < 4; ++i) {
    auto &g = rotated->path.s.base_force_template.contacts[i];
    double x = g.point_world_m[0]; g.point_world_m[0] = -g.point_world_m[1]; g.point_world_m[1] = x;
    x = g.inward_normal_world[0]; g.inward_normal_world[0] = -g.inward_normal_world[1]; g.inward_normal_world[1] = x;
    x = g.tangent_direction_world[0]; g.tangent_direction_world[0] = -g.tangent_direction_world[1]; g.tangent_direction_world[1] = x;
  }
  for (uint32_t k = 0; k < 3; ++k)
    for (uint32_t n = 0; n < 8; ++n) {
      rotated->path.vq.models[k][n].spatial_jacobian_world[0] = 0;
      rotated->path.vq.models[k][n].spatial_jacobian_world[1] = 1;
    }
  rotated->path.q.joints[0].space_screw_model[3] = 0;
  rotated->path.q.joints[0].space_screw_model[4] = 1;
  rotated->path.resynthesize();
  rotated->q.obstacles[0].center_world_m[0] = 0;
  rotated->q.obstacles[0].center_world_m[1] = 5;
  rotated->refresh();
  if (!evaluate(*rotated) || rotated->c.selected_duration_s != 2 ||
      rotated->c.collision_free_candidate_count != baseline->c.collision_free_candidate_count)
    return 4;

  auto endpoint = std::make_unique<CollisionFixture>();
  endpoint->q.obstacles[0].center_world_m[0] = 0;
  endpoint->q.obstacles[0].sphere_radius_m = .001;
  endpoint->q.obstacles[0].required_clearance_m = 0;
  if (!evaluate(*endpoint) || endpoint->c.candidates[2].status != WM_SWEPT_CANDIDATE_COLLISION)
    return 5;

  std::printf("ABI247 invariance: order=1 rotation=1 endpoint=1\n");
  return 0;
}
