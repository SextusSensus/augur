#include "worldmodel_action_conditioned_sustained_multicontact_state.h"

#define WM_SIMULTANEOUS_MULTICONTACT_HARNESS_MAIN wm_run_abi266_predecessor_harness
#include "worldmodel_action_conditioned_simultaneous_multicontact_scene_harness.cpp"

namespace {
void seal(wm_sustained_multicontact_body_control &c) {
  c.control_identity = 0U; c.control_identity = hid(&c, sizeof(c));
}
void seal(wm_sustained_contact_memory &m) {
  m.memory_identity = 0U; m.memory_identity = hid(&m, sizeof(m));
}
struct SustainedFixture {
  wm_action_conditioned_sustained_multicontact_request request{};
  wm_action_conditioned_sustained_multicontact_certificate certificate{};
  wm_action_conditioned_sustained_multicontact_summary summary{};
  SustainedFixture() {
    Fixture base(3U); request.struct_size = sizeof(request);
    request.abi_version = WM_SUSTAINED_MULTICONTACT_STATE_ABI_VERSION;
    request.analysis_only = 1U; request.revision = 1U; request.step_count = 1U;
    request.evidence_hash = 88001U; request.request_id = 88002U;
    request.provenance_hash = 88003U; request.sealing_identity = 88004U;
    request.step_duration_s = 0.01; request.penetration_tolerance_m = 1e-8;
    request.velocity_tolerance_m_s = 1e-7; request.solver_tolerance = 1e-10;
    request.uncertainty_resolution_threshold = 0.01;
    request.gravity_world_m_s2[2] = -9.81; request.scene = base.request;
    request.scene.reference_time_s = 20.0; request.scene.propagation_horizon_s = 0.0;
    request.scene.action.commanded_robot_linear_velocity_world_m_s[0] = 0.0;
    seal(request.scene.action); request.scene.expected_action_identity = request.scene.action.action_identity;
    for (uint32_t i = 0; i < 3U; ++i) {
      auto &b = request.scene.bodies[i]; b.position_world_m[0] = 0.0;
      b.position_world_m[2] = static_cast<double>(i); seal(b);
      auto &c = request.body_controls[i]; c.struct_size = sizeof(c);
      c.abi_version = WM_SUSTAINED_MULTICONTACT_STATE_ABI_VERSION;
      c.kinematic = i == 0U; c.entity_id = b.entity_id;
      c.parent_state_identity = b.state_identity; seal(c);
    }
    for (uint32_t i = 0; i < 2U; ++i) {
      auto &c = request.scene.contacts[i]; c.point_world_m[0] = 0.0;
      c.point_world_m[2] = 0.5 + static_cast<double>(i);
      c.normal_a_to_b_world[0] = 0.0; c.normal_a_to_b_world[2] = 1.0;
      c.friction_coefficient = 0.8; seal(c);
      auto &m = request.prior_contact_memories[i]; m.struct_size = sizeof(m);
      m.abi_version = WM_SUSTAINED_MULTICONTACT_STATE_ABI_VERSION;
      m.mode = WM_SUSTAINED_CONTACT_STICKING; m.active = 1U;
      m.contact_id = c.contact_id; m.contact_identity = c.contact_identity;
      m.last_transition_time_s = 19.0; seal(m);
    }
  }
};
bool run(SustainedFixture &f) {
  return wm_step_action_conditioned_sustained_multicontact_state(
      &f.request, &f.certificate, &f.summary) == 0U;
}
bool rejects(SustainedFixture &f) {
  const auto a = f.certificate; const auto b = f.summary;
  return !run(f) && std::memcmp(&a, &f.certificate, sizeof(a)) == 0 &&
      std::memcmp(&b, &f.summary, sizeof(b)) == 0;
}
}  // namespace

#ifndef WM_SUSTAINED_MULTICONTACT_HARNESS_MAIN
#define WM_SUSTAINED_MULTICONTACT_HARNESS_MAIN main
#endif
#define main WM_SUSTAINED_MULTICONTACT_HARNESS_MAIN
int main() {
  auto rest = std::make_unique<SustainedFixture>();
  if (!run(*rest) || rest->certificate.status != WM_SUSTAINED_MULTICONTACT_COMPLETE ||
      !rest->certificate.coupled_active_set || !rest->certificate.nonpenetration_proven ||
      !rest->certificate.support_equilibrium_proven ||
      rest->summary.active_contact_count != 2U || rest->summary.sticking_count != 2U ||
      std::abs(rest->certificate.bodies[1].linear_velocity_world_m_s[2]) > 1e-7 ||
      std::abs(rest->certificate.bodies[2].linear_velocity_world_m_s[2]) > 1e-7 ||
      std::abs(rest->certificate.contacts[0].normal_force_n - 19.62) > 1e-5 ||
      std::abs(rest->certificate.contacts[1].normal_force_n - 9.81) > 1e-5 ||
      rest->certificate.momentum_balance_residual_norm_kg_m_s > 1e-7 ||
      rest->certificate.execution_authorized) return 1;
  const auto canonical = rest->certificate;
  auto replay = std::make_unique<SustainedFixture>();
  if (!run(*replay) || std::memcmp(&canonical, &replay->certificate, sizeof(canonical)) != 0)
    return 2;
  auto order = std::make_unique<SustainedFixture>();
  std::swap(order->request.scene.bodies[0], order->request.scene.bodies[2]);
  std::swap(order->request.body_controls[0], order->request.body_controls[2]);
  std::swap(order->request.scene.contacts[0], order->request.scene.contacts[1]);
  std::swap(order->request.prior_contact_memories[0], order->request.prior_contact_memories[1]);
  std::swap(order->request.contact_gaps_m[0], order->request.contact_gaps_m[1]);
  if (!run(*order) || std::memcmp(&canonical, &order->certificate, sizeof(canonical)) != 0)
    return 3;
  auto zero = std::make_unique<SustainedFixture>(); zero->request.step_duration_s = 0.0;
  auto probe = zero->request.scene; probe.propagation_horizon_s = 0.0;
  wm_action_conditioned_multicontact_scene_certificate lower{};
  wm_action_conditioned_multicontact_scene_summary lower_summary{};
  if (!run(*zero) || !zero->certificate.zero_duration_abi266_reduction ||
      wm_predict_action_conditioned_simultaneous_multicontact_scene(
          &probe, &lower, &lower_summary) != 0U ||
      std::memcmp(zero->certificate.bodies, lower.bodies,
          zero->request.scene.body_count * sizeof(lower.bodies[0])) != 0) return 4;
  auto fall = std::make_unique<SustainedFixture>(); fall->request.contact_gaps_m[0] = 0.2;
  fall->request.prior_contact_memories[0].mode = WM_SUSTAINED_CONTACT_SEPARATED;
  fall->request.prior_contact_memories[0].active = 0U; seal(fall->request.prior_contact_memories[0]);
  if (!run(*fall) || fall->certificate.bodies[1].linear_velocity_world_m_s[2] >= -1e-4)
    return 5;
  auto uncertain = std::make_unique<SustainedFixture>();
  uncertain->request.scene.contacts[0].normal_uncertainty_rad = 0.02;
  seal(uncertain->request.scene.contacts[0]);
  uncertain->request.prior_contact_memories[0].contact_identity = uncertain->request.scene.contacts[0].contact_identity;
  seal(uncertain->request.prior_contact_memories[0]);
  if (!run(*uncertain) || !uncertain->certificate.uncertainty_abstained ||
      uncertain->certificate.execution_authorized) return 6;
  auto bad = std::make_unique<SustainedFixture>(); bad->request.body_controls[1].parent_state_identity ^= 1U;
  seal(bad->request.body_controls[1]); if (!rejects(*bad)) return 7;
  const auto before = bad->certificate;
  if (wm_step_action_conditioned_sustained_multicontact_state(
      &bad->request, &bad->certificate,
      reinterpret_cast<wm_action_conditioned_sustained_multicontact_summary *>(&bad->certificate)) != 7U ||
      std::memcmp(&before, &bad->certificate, sizeof(before)) != 0) return 8;
  auto stick = std::make_unique<SustainedFixture>();
  stick->request.scene.action.commanded_robot_linear_velocity_world_m_s[0] = 0.02;
  seal(stick->request.scene.action);
  stick->request.scene.expected_action_identity = stick->request.scene.action.action_identity;
  if (!run(*stick) || stick->summary.sticking_count != 2U)
    return 9;
  auto slide = std::make_unique<SustainedFixture>();
  slide->request.scene.action.commanded_robot_linear_velocity_world_m_s[0] = 2.0;
  seal(slide->request.scene.action);
  slide->request.scene.expected_action_identity = slide->request.scene.action.action_identity;
  if (!run(*slide) || slide->summary.sliding_count == 0U ||
      std::abs(slide->certificate.bodies[1].angular_velocity_body_rad_s[1]) < 1e-6)
    return 10;
  auto reverse = std::make_unique<SustainedFixture>();
  reverse->request.scene.action.commanded_robot_linear_velocity_world_m_s[0] = -2.0;
  seal(reverse->request.scene.action);
  reverse->request.scene.expected_action_identity = reverse->request.scene.action.action_identity;
  if (!run(*reverse) || reverse->summary.sliding_count != slide->summary.sliding_count ||
      std::abs(reverse->certificate.bodies[1].linear_velocity_world_m_s[0] +
               slide->certificate.bodies[1].linear_velocity_world_m_s[0]) > 1e-7)
    return 11;
  std::printf("ABI267 sustained multicontact: lower_force=%.9g upper_force=%.9g max_penetration=%.3g\n",
      canonical.contacts[0].normal_force_n, canonical.contacts[1].normal_force_n,
      canonical.maximum_penetration_m);
  return 0;
}
#undef main
