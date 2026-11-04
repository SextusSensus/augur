#define WM_FLOATING_ARTICULATED_HARNESS_MAIN wm_round623_embedded_abi269_harness
#include "worldmodel_floating_base_articulated_contact_dynamics_harness.cpp"
#undef main

#include <string_view>

namespace {
void emit_vector3(const char* name, const double* value, bool comma = true) {
  std::printf("\"%s\":[%.17g,%.17g,%.17g]%s", name, value[0], value[1], value[2],
              comma ? "," : "");
}

void emit_base(const char* scenario_id, const FloatingFixture& fixture) {
  std::printf("{\"execution_authorized\":false,\"protocol_identity\":"
              "\"round623-preregistered-2026-08-17\",\"scenario_id\":\"%s\",",
              scenario_id);
  emit_vector3("base_position_world_m", fixture.c.base.position_world_m);
  std::printf("\"base_orientation_xyzw\":[%.17g,%.17g,%.17g,%.17g],",
              fixture.c.base.orientation_xyzw[0], fixture.c.base.orientation_xyzw[1],
              fixture.c.base.orientation_xyzw[2], fixture.c.base.orientation_xyzw[3]);
  emit_vector3("base_linear_velocity_world_m_s",
               fixture.c.base.linear_velocity_world_m_s);
  emit_vector3("base_angular_velocity_world_rad_s",
               fixture.c.base.angular_velocity_world_rad_s, false);
}
}

int main(int argc, char** argv) {
  if (argc != 3 || std::string_view(argv[1]) != "--scenario") {
    std::fprintf(stderr, "usage: worldmodel_round623_abi269_scenario_runner --scenario ID\n");
    return 2;
  }
  const std::string_view scenario(argv[2]);
  FloatingFixture fixture;
  if (scenario == "free-base-force-torque" ||
      scenario == "free-base-force-torque-rotated-z90" ||
      scenario == "free-base-force-torque-two-half-steps") {
    if (scenario == "free-base-force-torque-rotated-z90") {
      const double half_sqrt = std::sqrt(0.5);
      fixture.q.base.orientation_xyzw[2] = half_sqrt;
      fixture.q.base.orientation_xyzw[3] = half_sqrt;
      fixture.q.base.external_force_world_n[0] = 0.0;
      fixture.q.base.external_force_world_n[1] = 4.0;
      seal(fixture.q.base);
    }
    if (scenario == "free-base-force-torque-two-half-steps") {
      fixture.q.step_duration_s = 0.05;
    }
    if (!run(fixture) || fixture.c.status != WM_FLOATING_ARTICULATED_COMPLETE) return 3;
    if (scenario == "free-base-force-torque-two-half-steps") {
      fixture.q.reference_time_s += 0.05;
      for (uint32_t index = 0; index < 3; ++index) {
        fixture.q.base.position_world_m[index] = fixture.c.base.position_world_m[index];
        fixture.q.base.angular_velocity_world_rad_s[index] =
          fixture.c.base.angular_velocity_world_rad_s[index];
        fixture.q.base.linear_velocity_world_m_s[index] =
          fixture.c.base.linear_velocity_world_m_s[index];
      }
      for (uint32_t index = 0; index < 4; ++index)
        fixture.q.base.orientation_xyzw[index] = fixture.c.base.orientation_xyzw[index];
      seal(fixture.q.base);
      fixture.c = {};
      fixture.s = {};
      if (!run(fixture) || fixture.c.status != WM_FLOATING_ARTICULATED_COMPLETE) return 3;
    }
    emit_base(argv[2], fixture);
    std::printf(",\"linear_momentum_world_kg_m_s\":[%.17g,%.17g,%.17g]}\n",
                fixture.q.base.mass_kg * fixture.c.base.linear_velocity_world_m_s[0],
                fixture.q.base.mass_kg * fixture.c.base.linear_velocity_world_m_s[1],
                fixture.q.base.mass_kg * fixture.c.base.linear_velocity_world_m_s[2]);
    return 0;
  }
  if (scenario == "floating-two-link-free" || scenario == "floating-two-link-supported" ||
      scenario == "floating-two-link-two-contact-order-a" ||
      scenario == "floating-two-link-two-contact-order-b") {
    const bool two_contact = scenario == "floating-two-link-two-contact-order-a" ||
                             scenario == "floating-two-link-two-contact-order-b";
    make_two_prismatic(fixture);
    auto& articulated = fixture.q.articulated;
    std::memset(articulated.joints[0].space_screw_model, 0,
                sizeof(articulated.joints[0].space_screw_model));
    std::memset(articulated.joints[1].space_screw_model, 0,
                sizeof(articulated.joints[1].space_screw_model));
    articulated.joints[0].space_screw_model[4] = 1.0;
    articulated.joints[1].space_screw_model[two_contact ? 4 : 5] = 1.0;
    std::memset(articulated.bodies[0].joint_axis_body, 0,
                sizeof(articulated.bodies[0].joint_axis_body));
    std::memset(articulated.bodies[1].joint_axis_body, 0,
                sizeof(articulated.bodies[1].joint_axis_body));
    articulated.bodies[0].joint_axis_body[4] = 1.0;
    articulated.bodies[1].joint_axis_body[two_contact ? 4 : 5] = 1.0;
    articulated.links[2].home_link_to_model[3] = 0.2;
    articulated.joint_states[0].commanded_effort = 0.0;
    articulated.joint_states[1].commanded_effort = 0.0;
    seal(articulated.joint_states[0]);
    seal(articulated.joint_states[1]);
    fixture.q.base.external_force_world_n[0] = 1.0;
    fixture.q.base.external_force_world_n[2] = two_contact ? 1.0 : 0.0;
    seal(fixture.q.base);
    if (scenario != "floating-two-link-free") {
      const uint32_t contact_count = two_contact ? 2U : 1U;
      fixture.q.contact_count = contact_count;
      for (uint32_t index = 0; index < contact_count; ++index) {
        const uint32_t physical_index = two_contact &&
          scenario == "floating-two-link-two-contact-order-b" ? 1U - index : index;
        auto& contact = fixture.q.contacts[index];
        contact.struct_size = sizeof(contact);
        contact.abi_version = WM_FLOATING_ARTICULATED_CONTACT_DYNAMICS_ABI_VERSION;
        contact.active = 1;
        contact.contact_id = 62311 + physical_index;
        contact.link_id = 3;
        contact.provenance_hash = 62321 + physical_index;
        contact.point_world_m[0] = 0.2;
        contact.normal_link_to_environment_world[physical_index ? 2 : 0] = -1.0;
        contact.friction_coefficient = two_contact ? 0.2 : 0.5;
        contact.gap_m = two_contact ? 0.0 : -0.01;
        seal(contact);
      }
    }
    if (scenario == "floating-two-link-supported") {
      fixture.q.base.linear_velocity_world_m_s[1] = 1.0;
      seal(fixture.q.base);
    }
    if (!run(fixture) || fixture.c.status != WM_FLOATING_ARTICULATED_COMPLETE) return 3;
    emit_base(argv[2], fixture);
    std::printf(",\"joint_positions\":[%.17g,%.17g],\"joint_velocities\":[%.17g,%.17g],",
                fixture.c.joints[0].child_position, fixture.c.joints[1].child_position,
                fixture.c.joints[0].child_velocity, fixture.c.joints[1].child_velocity);
    std::printf("\"terminal_link_position_world_m\":[%.17g,%.17g,%.17g],",
                fixture.c.links[2].link_to_world[3], fixture.c.links[2].link_to_world[7],
                fixture.c.links[2].link_to_world[11]);
    double normal_impulse = 0.0, tangent_impulse = 0.0, slip_before = 0.0,
           slip_after = 0.0;
    bool friction_bound = true;
    for (uint32_t index = 0; index < fixture.c.contact_count; ++index) {
      normal_impulse += fixture.c.contacts[index].normal_impulse_n_s;
      tangent_impulse += std::hypot(fixture.c.contacts[index].tangential_impulse_n_s[0],
                                    fixture.c.contacts[index].tangential_impulse_n_s[1]);
      slip_before = std::max(slip_before,
        std::hypot(fixture.c.contacts[index].tangential_velocity_before_m_s[0],
                   fixture.c.contacts[index].tangential_velocity_before_m_s[1]));
      slip_after = std::max(slip_after,
        std::hypot(fixture.c.contacts[index].tangential_velocity_after_m_s[0],
                   fixture.c.contacts[index].tangential_velocity_after_m_s[1]));
      friction_bound = friction_bound && fixture.c.contacts[index].friction_bound_satisfied;
    }
    std::printf("\"normal_impulse_n_s\":%.17g,\"tangential_impulse_n_s\":%.17g,"
                "\"tangential_speed_before_m_s\":%.17g,\"tangential_speed_after_m_s\":%.17g,"
                "\"friction_bound_satisfied\":%s,\"nonpenetration_proven\":%s,",
                normal_impulse,
                tangent_impulse, slip_before, slip_after,
                friction_bound ? "true" : "false",
                fixture.c.nonpenetration_proven ? "true" : "false");
    std::printf("\"linear_momentum_residual_norm_kg_m_s\":%.17g}\n",
                fixture.c.linear_momentum_residual_norm_kg_m_s);
    return 0;
  }
  if (scenario == "floating-one-prismatic-internal-force" ||
      scenario == "floating-one-prismatic-axis-sign") {
    make_prismatic(fixture);
    if (scenario == "floating-one-prismatic-axis-sign") {
      fixture.q.articulated.joints[0].space_screw_model[3] = -1.0;
      fixture.q.articulated.bodies[0].joint_axis_body[3] = -1.0;
      fixture.q.articulated.joint_states[0].commanded_effort = -1.0;
      seal(fixture.q.articulated.joint_states[0]);
    }
  } else if (scenario == "floating-one-revolute-internal-torque") {
    make_locked_revolute(fixture);
    fixture.q.base.base_locked = 0;
    fixture.q.articulated.fixed_base = 0;
    fixture.q.gravity_world_m_s2[0] = 0.0;
    fixture.q.gravity_world_m_s2[1] = 0.0;
    fixture.q.gravity_world_m_s2[2] = 0.0;
    fixture.q.articulated.dynamics_config.gravity_world[0] = 0.0;
    fixture.q.articulated.dynamics_config.gravity_world[1] = 0.0;
    fixture.q.articulated.dynamics_config.gravity_world[2] = 0.0;
    seal(fixture.q.base);
  } else {
    std::fprintf(stderr, "unsupported scenario\n");
    return 2;
  }
  if (!run(fixture) || fixture.c.status != WM_FLOATING_ARTICULATED_COMPLETE) return 3;
  emit_base(argv[2], fixture);
  std::printf(",\"joint_position\":%.17g,\"joint_velocity\":%.17g,",
              fixture.c.joints[0].child_position, fixture.c.joints[0].child_velocity);
  std::printf("\"linear_momentum_residual_norm_kg_m_s\":%.17g",
              fixture.c.linear_momentum_residual_norm_kg_m_s);
  std::printf("}\n");
  return 0;
}
