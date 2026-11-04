#define WM_JOINT_SCENE_BEHAVIOR_HARNESS_MAIN joint_scene_embedded_main
#include "worldmodel_bounded_joint_scene_behavior_scenarios_harness.cpp"
#undef main

#include "worldmodel_joint_scene_minimax_action_selection.h"

#include <array>
#include <cstdio>
#include <cstring>
#include <memory>

namespace {
constexpr uint32_t kCandidates = 3U;
constexpr uint32_t kScenarios = 32U;

uint64_t scene_request_identity(const wm_joint_scene_behavior_request &request) {
  auto material = request;
  material.behavior_certificate = nullptr;
  return id(&material, sizeof(material));
}

struct MinimaxFixture {
  uint32_t scenario_count{};
  std::unique_ptr<BehaviorFixture> behavior;
  std::unique_ptr<JointFixture> joint;
  std::array<std::unique_ptr<ScheduleFixture>, kCandidates * kScenarios> schedules;
  wm_joint_scene_minimax_action_request request{};
  wm_joint_scene_minimax_action_certificate certificate{};
  wm_joint_scene_minimax_action_summary summary{};

  explicit MinimaxFixture(bool far_world = true,
                          uint32_t mode_mask = UINT32_C(15),
                          double uncertainty_growth = 0.01) {
    auto decision_prior = std::make_unique<BehaviorFixture>()->predicted->certificate;
    decision_prior.reasoning_time_s = 10.0;
    for (uint32_t parent = 0; parent < decision_prior.hypothesis_count; ++parent) {
      decision_prior.hypotheses[parent].last_fresh_time_s -= 2.0;
      for (uint32_t track = 0;
           track < decision_prior.hypotheses[parent].pair_count; ++track) {
        decision_prior.hypotheses[parent].tracks[track].timestamp_s = 10.0;
        if (far_world)
          decision_prior.hypotheses[parent].tracks[track].center_world_m[1] +=
              100.0;
      }
    }
    reseal(decision_prior);
    behavior = std::make_unique<BehaviorFixture>(decision_prior);
    behavior->request.prediction_horizon_s = 4.0;
    behavior->request.enabled_mode_mask = mode_mask;
    behavior->request.model_uncertainty_growth_m_s = uncertainty_growth;
    if (!run_behavior(*behavior)) std::abort();
    joint = std::make_unique<JointFixture>(behavior->certificate);
    if (!run_joint(*joint)) std::abort();
    scenario_count = joint->certificate.scenario_count;

    request.struct_size = sizeof(request);
    request.abi_version = WM_JOINT_SCENE_MINIMAX_ABI_VERSION;
    request.analysis_only = 1U;
    request.revision = 1U;
    request.candidate_count = kCandidates;
    request.scenario_count = scenario_count;
    request.evidence_hash = 61001U;
    request.request_id = 61002U;
    request.provenance_hash = 61003U;
    request.sealing_identity = 61004U;
    request.cost_tie_tolerance = 1e-12;
    request.scene_request = &joint->request;
    request.scene_certificate = &joint->certificate;
    request.expected_scene_request_identity = scene_request_identity(joint->request);
    request.expected_scene_certificate_identity = joint->certificate.certificate_id;
    for (uint32_t candidate = 0; candidate < kCandidates; ++candidate) {
      request.action_candidate_ids[candidate] = 71001U + candidate;
      for (uint32_t scenario = 0; scenario < scenario_count; ++scenario) {
        const uint32_t index = candidate * scenario_count + scenario;
        schedules[index] = std::make_unique<ScheduleFixture>();
        auto &schedule = *schedules[index];
        const auto &world = joint->certificate.scenarios[scenario];
        schedule.moving.q.environment_snapshot_id =
            joint->certificate.environment_snapshot_id;
        schedule.moving.q.prediction_epoch_id =
            joint->certificate.prediction_epoch_id;
        schedule.q.prediction_epoch_id = joint->certificate.prediction_epoch_id;
        schedule.moving.q.obstacle_count = world.entity_count;
        for (uint32_t entity = 0; entity < world.entity_count; ++entity)
          schedule.moving.q.obstacles[entity] = world.obstacles[entity];
        schedule.q.evidence_hash = 62000U + index;
        schedule.q.schedule_request_id = 63000U + index;
        schedule.q.provenance_hash = 64000U + index;
        schedule.q.sealing_identity = 65000U + index;
        schedule.q.risk_weight = static_cast<double>(candidate + 1U);
        schedule.refresh();
        if (!run_schedule(schedule)) std::abort();
        request.schedule_requests[index] = &schedule.q;
        request.schedule_certificates[index] = &schedule.c;
      }
    }
  }
};

bool run(MinimaxFixture &fixture) {
  return wm_select_joint_scene_minimax_action(
             &fixture.request, &fixture.certificate, &fixture.summary) == 0U;
}
bool rejects_atomically(MinimaxFixture &fixture) {
  const auto old_certificate = fixture.certificate;
  const auto old_summary = fixture.summary;
  return wm_select_joint_scene_minimax_action(
             &fixture.request, &fixture.certificate, &fixture.summary) != 0U &&
         std::memcmp(&old_certificate, &fixture.certificate,
                     sizeof(old_certificate)) == 0 &&
         std::memcmp(&old_summary, &fixture.summary, sizeof(old_summary)) == 0;
}
}  // namespace

#ifndef WM_JOINT_SCENE_MINIMAX_HARNESS_MAIN
#define WM_JOINT_SCENE_MINIMAX_HARNESS_MAIN main
#endif
#define main WM_JOINT_SCENE_MINIMAX_HARNESS_MAIN
int main() {
  auto fixture = std::make_unique<MinimaxFixture>();
  if (!run(*fixture)) {
    wm_joint_scene_behavior_certificate rebuilt{};
    wm_joint_scene_behavior_summary rebuilt_summary{};
    const auto scene_rc = wm_construct_bounded_joint_scene_behavior_scenarios(
        fixture->request.scene_request, &rebuilt, &rebuilt_summary);
    wm_causal_start_time_decision_certificate verified{};
    wm_causal_start_time_decision_summary verified_summary{};
    const auto schedule_rc = wm_evaluate_causal_start_time_decision(
        fixture->request.schedule_requests[0], &verified, &verified_summary);
    const auto &moving = *fixture->request.schedule_requests[0]->moving_request;
    const auto &scene = fixture->joint->certificate.scenarios[0];
    std::printf("ABI260 rejected scene_rc=%u scene_equal=%d request_id=%llu/%llu cert=%llu/%llu schedule_rc=%u schedule_equal=%d frame=%llu/%llu snapshot=%llu/%llu epoch=%llu/%llu obstacles=%u/%u obstacle_equal=%d\n",
                scene_rc, std::memcmp(&rebuilt, fixture->request.scene_certificate,
                                      sizeof(rebuilt)) == 0,
                static_cast<unsigned long long>(fixture->request.expected_scene_request_identity),
                static_cast<unsigned long long>(scene_request_identity(*fixture->request.scene_request)),
                static_cast<unsigned long long>(fixture->request.expected_scene_certificate_identity),
                static_cast<unsigned long long>(rebuilt.certificate_id), schedule_rc,
                std::memcmp(&verified, fixture->request.schedule_certificates[0],
                            sizeof(verified)) == 0,
                static_cast<unsigned long long>(moving.world_frame_id),
                static_cast<unsigned long long>(rebuilt.world_frame_id),
                static_cast<unsigned long long>(moving.environment_snapshot_id),
                static_cast<unsigned long long>(rebuilt.environment_snapshot_id),
                static_cast<unsigned long long>(moving.prediction_epoch_id),
                static_cast<unsigned long long>(rebuilt.prediction_epoch_id),
                moving.obstacle_count, scene.entity_count,
                std::memcmp(&moving.obstacles[0], &scene.obstacles[0],
                            sizeof(moving.obstacles[0])) == 0);
    return 1;
  }
  if (fixture->certificate.matrix_cell_count != 96U ||
      fixture->certificate.complete_matrix_evaluated != 1U ||
      fixture->certificate.lower_level_results_recomputed != 1U ||
      fixture->certificate.scenario_set_complete != 1U ||
      fixture->certificate.execution_authorized != 0U)
    return 2;
  if (fixture->certificate.robust_candidate_count != 3U ||
      !fixture->certificate.proposed || fixture->certificate.abstained ||
      fixture->certificate.selected_action_candidate_id != 71001U ||
      fixture->certificate.action_selection_performed != 1U) {
    return 3;
  }

  auto replay = std::make_unique<MinimaxFixture>();
  if (!run(*replay) ||
      std::memcmp(&fixture->certificate, &replay->certificate,
                  sizeof(fixture->certificate)) != 0)
    return 4;

  auto permuted = std::make_unique<MinimaxFixture>();
  std::swap(permuted->request.action_candidate_ids[0],
            permuted->request.action_candidate_ids[2]);
  for (uint32_t scenario = 0; scenario < fixture->scenario_count; ++scenario) {
    std::swap(permuted->request.schedule_requests[scenario],
              permuted->request.schedule_requests[
                  2U * fixture->scenario_count + scenario]);
    std::swap(permuted->request.schedule_certificates[scenario],
              permuted->request.schedule_certificates[
                  2U * fixture->scenario_count + scenario]);
  }
  if (!run(*permuted) ||
      std::memcmp(&fixture->certificate, &permuted->certificate,
                  sizeof(fixture->certificate)) != 0)
    return 9;

  auto tied = std::make_unique<MinimaxFixture>();
  for (uint32_t candidate = 1U; candidate < kCandidates; ++candidate) {
    for (uint32_t scenario = 0; scenario < tied->scenario_count; ++scenario) {
      const uint32_t index = candidate * tied->scenario_count + scenario;
      tied->schedules[index]->q.risk_weight = 1.0;
      tied->schedules[index]->refresh();
      if (!run_schedule(*tied->schedules[index])) return 10;
    }
  }
  if (!run(*tied) || !tied->certificate.abstained ||
      tied->certificate.abstention_reason !=
          WM_JOINT_MINIMAX_ABSTAIN_NONUNIQUE ||
      tied->certificate.minimax_tie_count != 3U)
    return 10;

  auto unsafe = std::make_unique<MinimaxFixture>(false);
  if (!run(*unsafe) || !unsafe->certificate.abstained ||
      unsafe->certificate.abstention_reason !=
          WM_JOINT_MINIMAX_ABSTAIN_NO_ROBUST_CANDIDATE ||
      unsafe->certificate.robust_candidate_count != 0U)
    return 11;

  auto bad = std::make_unique<MinimaxFixture>();
  bad->request.schedule_certificates[0] = nullptr;
  if (!rejects_atomically(*bad)) return 5;
  bad = std::make_unique<MinimaxFixture>();
  bad->schedules[0]->c.schedule_certificate_id ^= 1U;
  if (!rejects_atomically(*bad)) return 6;
  bad = std::make_unique<MinimaxFixture>();
  bad->schedules[0]->moving.q.obstacles[0].entity_id ^= 1U;
  bad->schedules[0]->refresh();
  run_schedule(*bad->schedules[0]);
  if (!rejects_atomically(*bad)) return 7;
  bad = std::make_unique<MinimaxFixture>();
  const auto old = bad->certificate;
  if (wm_select_joint_scene_minimax_action(
          &bad->request, &bad->certificate,
          reinterpret_cast<wm_joint_scene_minimax_action_summary *>(
              &bad->certificate)) != 7U ||
      std::memcmp(&old, &bad->certificate, sizeof(old)) != 0)
    return 8;

  std::printf("ABI260 minimax: candidates=%u scenarios=%u cells=%u robust=%u proposed=%u abstained=%u\n",
              fixture->certificate.candidate_count,
              fixture->certificate.scenario_count,
              fixture->certificate.matrix_cell_count,
              fixture->certificate.robust_candidate_count,
              fixture->certificate.proposed, fixture->certificate.abstained);
  return 0;
}
