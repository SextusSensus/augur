#define WM_SIMULTANEOUS_MULTICONTACT_HARNESS_MAIN multicontact_embedded_main
#include "worldmodel_action_conditioned_simultaneous_multicontact_scene_harness.cpp"

namespace {
void rz(double *v) { const double x = v[0]; v[0] = -v[1]; v[1] = x; }
void qz(double *q) {
  const double s = std::sqrt(0.5), x = q[0], y = q[1], z = q[2], w = q[3];
  q[0] = s * x - s * y; q[1] = s * y + s * x;
  q[2] = s * z + s * w; q[3] = s * w - s * z;
}
bool rv(const double *a, const double *b, double e = 2e-7) {
  return near(b[0], -a[1], e) && near(b[1], a[0], e) && near(b[2], a[2], e);
}
}  // namespace

int main() {
  auto base = std::make_unique<Fixture>();
  if (!run(*base)) return 1;
  auto replay = std::make_unique<Fixture>();
  if (!run(*replay) ||
      std::memcmp(&base->certificate, &replay->certificate,
                  sizeof(base->certificate)) != 0) return 1;
  replay.reset();

  auto shifted = std::make_unique<Fixture>();
  shifted->request.reference_time_s += 100.0;
  if (!run(*shifted) ||
      !near(shifted->certificate.reference_time_s,
            base->certificate.reference_time_s + 100.0) ||
      !near(shifted->certificate.end_time_s,
            base->certificate.end_time_s + 100.0) ||
      !near(shifted->certificate.energy_change_j,
            base->certificate.energy_change_j)) return 2;
  shifted.reset();

  auto rotated = std::make_unique<Fixture>();
  for (uint32_t i = 0; i < rotated->request.body_count; ++i) {
    rz(rotated->request.bodies[i].position_world_m);
    rz(rotated->request.bodies[i].linear_velocity_world_m_s);
    qz(rotated->request.bodies[i].orientation_xyzw);
    seal(rotated->request.bodies[i]);
  }
  for (uint32_t i = 0; i < rotated->request.contact_count; ++i) {
    rz(rotated->request.contacts[i].point_world_m);
    rz(rotated->request.contacts[i].normal_a_to_b_world);
    seal(rotated->request.contacts[i]);
  }
  rz(rotated->request.action.commanded_robot_linear_velocity_world_m_s);
  seal(rotated->request.action);
  rotated->request.expected_action_identity = rotated->request.action.action_identity;
  if (!run(*rotated)) return 3;
  for (uint32_t i = 0; i < 3U; ++i)
    if (!rv(base->certificate.bodies[i].position_world_m,
            rotated->certificate.bodies[i].position_world_m) ||
        !rv(base->certificate.bodies[i].linear_velocity_world_m_s,
            rotated->certificate.bodies[i].linear_velocity_world_m_s)) return 3;
  if (!near(base->certificate.energy_change_j,
            rotated->certificate.energy_change_j, 1e-7)) return 3;
  rotated.reset();

  auto sign = std::make_unique<Fixture>();
  for (uint32_t i = 0; i < sign->request.body_count; ++i) {
    for (double &x : sign->request.bodies[i].orientation_xyzw) x = -x;
    seal(sign->request.bodies[i]);
  }
  if (!run(*sign)) return 4;
  for (uint32_t i = 0; i < 3U; ++i)
    if (std::memcmp(base->certificate.bodies[i].orientation_xyzw,
                    sign->certificate.bodies[i].orientation_xyzw,
                    sizeof(base->certificate.bodies[i].orientation_xyzw)) != 0)
      return 4;
  sign.reset();

  auto uncertain = std::make_unique<Fixture>();
  uncertain->request.bodies[2].orientation_uncertainty_rad = 0.02;
  seal(uncertain->request.bodies[2]);
  if (!run(*uncertain) || !uncertain->certificate.uncertainty_abstained ||
      uncertain->certificate.status != WM_SIMULTANEOUS_MULTICONTACT_UNRESOLVED ||
      uncertain->certificate.execution_authorized) return 5;
  std::printf("ABI266 invariance: replay=pass time=pass frame=pass quaternion_sign=pass order=pass uncertainty=pass\n");
  return 0;
}
