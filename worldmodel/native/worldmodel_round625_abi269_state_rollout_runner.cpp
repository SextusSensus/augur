#define WM_FLOATING_ARTICULATED_HARNESS_MAIN wm_round625_embedded_abi269_harness
#include "worldmodel_floating_base_articulated_contact_dynamics_harness.cpp"
#undef main

#include <cerrno>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <string_view>

namespace {
bool parse_finite(const char* text, double& output) {
  errno = 0;
  char* end = nullptr;
  const double value = std::strtod(text, &end);
  if (errno != 0 || end == text || *end != '\0' || !std::isfinite(value)) return false;
  output = value;
  return true;
}

bool parse_sequence(const char* text, unsigned long long& output) {
  errno = 0;
  char* end = nullptr;
  const unsigned long long value = std::strtoull(text, &end, 10);
  if (errno != 0 || end == text || *end != '\0') return false;
  output = value;
  return true;
}

void emit_vec3(const char* name, const double* values) {
  std::printf("\"%s\":[%.17g,%.17g,%.17g],", name, values[0], values[1], values[2]);
}

struct PlanningState {
  std::array<double, 3> position{};
  std::array<double, 3> linear_velocity{};
  std::array<double, 3> angular_velocity{};
  double joint_position{};
  double joint_velocity{};
};

struct TransitionResult {
  PlanningState state{};
  unsigned long long identity{};
  unsigned long long certificate{};
  double kinetic_energy_before{};
  double kinetic_energy_after{};
  double actuator_work{};
  double work_energy_residual{};
};

bool transition(const PlanningState& state, unsigned long long sequence,
                double duration, double effort, TransitionResult& output) {
  FloatingFixture fixture;
  make_prismatic(fixture);
  fixture.q.reference_time_s = static_cast<double>(sequence) * duration;
  fixture.q.step_duration_s = duration;
  fixture.q.request_id = 625000 + sequence;
  fixture.q.articulated.reference_time_s = fixture.q.reference_time_s;
  fixture.q.articulated.step_duration_s = duration;
  fixture.q.articulated.request_id = 625100 + sequence;
  for (int index = 0; index < 3; ++index) {
    fixture.q.base.position_world_m[index] = state.position[static_cast<std::size_t>(index)];
    fixture.q.base.linear_velocity_world_m_s[index] = state.linear_velocity[static_cast<std::size_t>(index)];
    fixture.q.base.angular_velocity_world_rad_s[index] = state.angular_velocity[static_cast<std::size_t>(index)];
  }
  seal(fixture.q.base);
  auto& joint = fixture.q.articulated.joint_states[0];
  joint.position = state.joint_position;
  joint.velocity = state.joint_velocity;
  joint.commanded_effort = effort;
  seal(joint);
  if (!run(fixture) || fixture.c.status != WM_FLOATING_ARTICULATED_COMPLETE ||
      !fixture.c.accepted || fixture.c.execution_authorized) return false;
  for (int index = 0; index < 3; ++index) {
    output.state.position[static_cast<std::size_t>(index)] = fixture.c.base.position_world_m[index];
    output.state.linear_velocity[static_cast<std::size_t>(index)] = fixture.c.base.linear_velocity_world_m_s[index];
    output.state.angular_velocity[static_cast<std::size_t>(index)] = fixture.c.base.angular_velocity_world_rad_s[index];
  }
  output.state.joint_position = fixture.c.joints[0].child_position;
  output.state.joint_velocity = fixture.c.joints[0].child_velocity;
  output.identity = static_cast<unsigned long long>(fixture.c.transition_identity);
  output.certificate = static_cast<unsigned long long>(fixture.c.certificate_id);
  output.kinetic_energy_before = fixture.c.kinetic_energy_before_j;
  output.kinetic_energy_after = fixture.c.kinetic_energy_after_j;
  output.actuator_work = fixture.c.actuator_work_j;
  output.work_energy_residual = fixture.c.work_energy_residual_j;
  return true;
}

double terminal_cost(const PlanningState& state, double goal, double effort_cost) {
  const double error = state.joint_position - goal;
  const double base_speed_squared = state.linear_velocity[0] * state.linear_velocity[0] +
    state.linear_velocity[1] * state.linear_velocity[1] +
    state.linear_velocity[2] * state.linear_velocity[2];
  return error * error + 0.02 * state.joint_velocity * state.joint_velocity +
    0.02 * base_speed_squared + 0.00001 * effort_cost;
}

struct BeamNode {
  PlanningState state{};
  std::vector<double> actions{};
  std::vector<unsigned long long> transition_identities{};
  double effort_cost{};
  double cost{};
};
}

int main(int argc, char** argv) {
  const bool rollout_mode = argc == 16 && std::string_view(argv[1]) == "--rollout";
  const bool plan_mode = argc == 18 && std::string_view(argv[1]) == "--plan";
  if (!rollout_mode && !plan_mode) {
    std::fprintf(stderr,
      "usage: worldmodel_round625_abi269_state_rollout_runner --rollout "
      "SEQ DT BX BY BZ BVX BVY BVZ BWX BWY BWZ Q QD EFFORT\n"
      "   or: worldmodel_round625_abi269_state_rollout_runner --plan "
      "SEQ DT BX BY BZ BVX BVY BVZ BWX BWY BWZ Q QD GOAL HORIZON BEAM\n");
    return 2;
  }
  unsigned long long sequence = 0;
  double values[15]{};
  if (!parse_sequence(argv[2], sequence)) return 2;
  const int value_count = rollout_mode ? 13 : 15;
  for (int index = 0; index < value_count; ++index)
    if (!parse_finite(argv[index + 3], values[index])) return 2;
  const double duration = values[0];
  if (!(duration > 0.0 && duration <= 0.1)) return 2;

  PlanningState initial{};
  for (int index = 0; index < 3; ++index) {
    initial.position[static_cast<std::size_t>(index)] = values[1 + index];
    initial.linear_velocity[static_cast<std::size_t>(index)] = values[4 + index];
    initial.angular_velocity[static_cast<std::size_t>(index)] = values[7 + index];
  }
  initial.joint_position = values[10];
  initial.joint_velocity = values[11];

  if (plan_mode) {
    const double goal = values[12];
    const auto horizon = static_cast<unsigned int>(values[13]);
    const auto beam_width = static_cast<unsigned int>(values[14]);
    if (values[13] != static_cast<double>(horizon) || values[14] != static_cast<double>(beam_width) ||
        horizon < 1U || horizon > 30U || beam_width < 3U || beam_width > 256U) return 2;
    std::vector<BeamNode> beam(1);
    beam[0].state = initial;
    constexpr std::array<double, 3> efforts{-1.0, 0.0, 1.0};
    unsigned long long expanded = 0;
    for (unsigned int depth = 0; depth < horizon; ++depth) {
      std::vector<BeamNode> next;
      next.reserve(beam.size() * efforts.size());
      for (const auto& node : beam) {
        for (const double effort : efforts) {
          TransitionResult result{};
          if (!transition(node.state, sequence + depth, duration, effort, result)) return 3;
          BeamNode child = node;
          child.state = result.state;
          child.actions.push_back(effort);
          child.transition_identities.push_back(result.identity);
          child.effort_cost += effort * effort;
          child.cost = terminal_cost(child.state, goal, child.effort_cost);
          next.push_back(std::move(child));
          ++expanded;
        }
      }
      std::stable_sort(next.begin(), next.end(), [](const BeamNode& left, const BeamNode& right) {
        if (left.cost != right.cost) return left.cost < right.cost;
        return left.actions < right.actions;
      });
      if (next.size() > beam_width) next.resize(beam_width);
      beam = std::move(next);
    }
    if (beam.empty() || beam[0].actions.empty()) return 3;
    const auto& best = beam[0];
    std::printf("{\"schema\":\"worldmodel.abi269-beam-plan.v1\","
                "\"protocol_identity\":\"round625-preregistered-2026-08-17-amendment-1\","
                "\"analysis_only\":true,\"execution_authorized\":false,"
                "\"sequence\":%llu,\"horizon\":%u,\"beam_width\":%u,"
                "\"expanded_nodes\":%llu,\"selected_effort_n\":%.17g,"
                "\"terminal_cost\":%.17g,\"action_sequence_n\":[",
                sequence, horizon, beam_width, expanded, best.actions[0], best.cost);
    for (std::size_t index = 0; index < best.actions.size(); ++index)
      std::printf("%s%.17g", index == 0 ? "" : ",", best.actions[index]);
    std::printf("],\"transition_identities\":[");
    for (std::size_t index = 0; index < best.transition_identities.size(); ++index)
      std::printf("%s%llu", index == 0 ? "" : ",", best.transition_identities[index]);
    std::printf("]}\n");
    return 0;
  }

  TransitionResult result{};
  if (!transition(initial, sequence, duration, values[12], result)) return 3;
  std::printf("{\"schema\":\"worldmodel.abi269-arbitrary-state-rollout.v1\"," 
              "\"protocol_identity\":\"round625-preregistered-2026-08-17\"," 
              "\"analysis_only\":true,\"execution_authorized\":false," 
              "\"sequence\":%llu,\"step_duration_s\":%.17g,",
              sequence, duration);
  emit_vec3("base_position_world_m", result.state.position.data());
  std::printf("\"base_orientation_xyzw\":[%.17g,%.17g,%.17g,%.17g],",
              0.0, 0.0, 0.0, 1.0);
  emit_vec3("base_linear_velocity_world_m_s", result.state.linear_velocity.data());
  emit_vec3("base_angular_velocity_world_rad_s", result.state.angular_velocity.data());
  std::printf("\"joint_position_m\":%.17g,\"joint_velocity_m_s\":%.17g,"
              "\"commanded_effort_n\":%.17g,\"kinetic_energy_before_j\":%.17g,"
              "\"kinetic_energy_after_j\":%.17g,\"actuator_work_j\":%.17g,"
              "\"work_energy_residual_j\":%.17g,\"transition_identity\":%llu,"
              "\"certificate_id\":%llu}\n",
              result.state.joint_position, result.state.joint_velocity,
              values[12], result.kinetic_energy_before, result.kinetic_energy_after,
              result.actuator_work, result.work_energy_residual,
              result.identity, result.certificate);
  return 0;
}
