#define WM_SUSTAINED_MULTICONTACT_HARNESS_MAIN wm_run_abi267_integration_harness
#include "worldmodel_action_conditioned_sustained_multicontact_state_harness.cpp"

namespace {
void rotate_y90(double *v) { const double x=v[0], z=v[2]; v[0]=z; v[2]=-x; }
}

int main() {
  const int result = wm_run_abi267_integration_harness();
  if (result != 0) return result;
  auto coarse = std::make_unique<SustainedFixture>();
  auto refined = std::make_unique<SustainedFixture>();
  refined->request.step_duration_s = 0.001; refined->request.step_count = 10U;
  if (!run(*coarse) || !run(*refined)) return 20;
  for (uint32_t i = 0; i < coarse->request.scene.body_count; ++i)
    for (uint32_t k = 0; k < 3U; ++k)
      if (!near(coarse->certificate.bodies[i].linear_velocity_world_m_s[k],
                refined->certificate.bodies[i].linear_velocity_world_m_s[k], 1e-8) ||
          !near(coarse->certificate.bodies[i].position_world_m[k],
                refined->certificate.bodies[i].position_world_m[k], 1e-8)) return 21;
  auto qsign = std::make_unique<SustainedFixture>();
  for (uint32_t i = 0; i < qsign->request.scene.body_count; ++i) {
    for (double &q : qsign->request.scene.bodies[i].orientation_xyzw) q = -q;
    seal(qsign->request.scene.bodies[i]);
    qsign->request.body_controls[i].parent_state_identity = qsign->request.scene.bodies[i].state_identity;
    seal(qsign->request.body_controls[i]);
  }
  if (!run(*qsign)) return 22;
  for (uint32_t i = 0; i < coarse->request.scene.body_count; ++i)
    for (uint32_t k = 0; k < 4U; ++k)
      if (!near(coarse->certificate.bodies[i].orientation_xyzw[k],
                qsign->certificate.bodies[i].orientation_xyzw[k], 1e-10)) return 23;
  auto shifted = std::make_unique<SustainedFixture>();
  shifted->request.scene.reference_time_s += 7.0;
  for (uint32_t i = 0; i < shifted->request.scene.contact_count; ++i) {
    shifted->request.prior_contact_memories[i].last_transition_time_s += 7.0;
    seal(shifted->request.prior_contact_memories[i]);
  }
  if (!run(*shifted) || !near(shifted->certificate.end_time_s - coarse->certificate.end_time_s, 7.0))
    return 24;
  for (uint32_t i = 0; i < coarse->request.scene.body_count; ++i)
    for (uint32_t k = 0; k < 3U; ++k)
      if (!near(coarse->certificate.bodies[i].linear_velocity_world_m_s[k],
                shifted->certificate.bodies[i].linear_velocity_world_m_s[k], 1e-10)) return 25;
  auto frame = std::make_unique<SustainedFixture>();
  rotate_y90(frame->request.gravity_world_m_s2);
  rotate_y90(frame->request.scene.action.commanded_robot_linear_velocity_world_m_s);
  seal(frame->request.scene.action);
  frame->request.scene.expected_action_identity=frame->request.scene.action.action_identity;
  const double s=std::sqrt(0.5);
  for (uint32_t i=0;i<frame->request.scene.body_count;++i) {
    auto &body=frame->request.scene.bodies[i]; rotate_y90(body.position_world_m);
    rotate_y90(body.linear_velocity_world_m_s);
    body.orientation_xyzw[0]=0.0; body.orientation_xyzw[1]=s;
    body.orientation_xyzw[2]=0.0; body.orientation_xyzw[3]=s; seal(body);
    auto &control=frame->request.body_controls[i];
    rotate_y90(control.external_force_world_n);
    control.parent_state_identity=body.state_identity; seal(control);
  }
  for (uint32_t i=0;i<frame->request.scene.contact_count;++i) {
    auto &contact=frame->request.scene.contacts[i]; rotate_y90(contact.point_world_m);
    rotate_y90(contact.normal_a_to_b_world); seal(contact);
    auto &memory=frame->request.prior_contact_memories[i];
    rotate_y90(memory.accumulated_impulse_world_n_s);
    rotate_y90(memory.tangential_anchor_world_m);
    memory.contact_identity=contact.contact_identity; seal(memory);
  }
  if (!run(*frame)) return 26;
  for (uint32_t i=0;i<coarse->request.scene.body_count;++i) {
    double expected_position[3], expected_velocity[3];
    std::memcpy(expected_position,coarse->certificate.bodies[i].position_world_m,sizeof(expected_position));
    std::memcpy(expected_velocity,coarse->certificate.bodies[i].linear_velocity_world_m_s,sizeof(expected_velocity));
    rotate_y90(expected_position); rotate_y90(expected_velocity);
    for (uint32_t k=0;k<3U;++k)
      if (!near(expected_position[k],frame->certificate.bodies[i].position_world_m[k],1e-8) ||
          !near(expected_velocity[k],frame->certificate.bodies[i].linear_velocity_world_m_s[k],1e-8)) return 27;
  }
  std::printf("ABI267 invariance: replay=pass order=pass time=pass frame=pass quaternion_sign=pass step_refinement=pass uncertainty=pass\n");
  return 0;
}
