#define WM_BOUNDED_MULTIMODE_BEHAVIOR_HARNESS_MAIN joint_behavior_embedded_main
#include "worldmodel_bounded_multimode_behavior_prediction_harness.cpp"
#undef main

#include "worldmodel_bounded_joint_scene_behavior_scenarios.h"

#include <algorithm>
#include <cstdio>
#include <cstring>
#include <memory>
#include <set>
#include <tuple>

namespace {

struct JointFixture {
  std::unique_ptr<BehaviorFixture> behavior;
  wm_joint_scene_behavior_request request{};
  wm_joint_scene_behavior_certificate certificate{};
  wm_joint_scene_behavior_summary summary{};

  JointFixture() : behavior(std::make_unique<BehaviorFixture>()) {
    if (!run_behavior(*behavior)) std::abort();
    bind(behavior->certificate);
  }

  explicit JointFixture(
      const wm_multimode_behavior_prediction_certificate &prior) {
    bind(prior);
  }

  void bind(const wm_multimode_behavior_prediction_certificate &prior) {
    request.struct_size = sizeof(request);
    request.abi_version = WM_JOINT_SCENE_BEHAVIOR_ABI_VERSION;
    request.analysis_only = 1U;
    request.revision = 1U;
    request.maximum_scenarios = WM_JOINT_SCENE_MAX_SCENARIOS;
    request.evidence_hash = 60001U;
    request.request_id = 60002U;
    request.provenance_hash = 60003U;
    request.sealing_identity = 60004U;
    request.world_frame_id = prior.world_frame_id;
    request.environment_snapshot_id = prior.environment_snapshot_id;
    request.prediction_epoch_id = prior.prediction_epoch_id;
    request.expected_behavior_certificate_identity = prior.certificate_id;
    request.behavior_certificate = &prior;
  }
};

bool run_joint(JointFixture &fixture) {
  return wm_construct_bounded_joint_scene_behavior_scenarios(
             &fixture.request, &fixture.certificate, &fixture.summary) == 0U;
}

bool rejects_atomically(JointFixture &fixture) {
  const auto old_certificate = fixture.certificate;
  const auto old_summary = fixture.summary;
  return wm_construct_bounded_joint_scene_behavior_scenarios(
             &fixture.request, &fixture.certificate, &fixture.summary) != 0U &&
         std::memcmp(&old_certificate, &fixture.certificate,
                     sizeof(old_certificate)) == 0 &&
         std::memcmp(&old_summary, &fixture.summary, sizeof(old_summary)) == 0;
}

void reseal_behavior(
    wm_multimode_behavior_prediction_certificate &certificate) {
  certificate.certificate_id = 0U;
  certificate.certificate_id = id(&certificate, sizeof(certificate));
}

}  // namespace

#ifndef WM_JOINT_SCENE_BEHAVIOR_HARNESS_MAIN
#define WM_JOINT_SCENE_BEHAVIOR_HARNESS_MAIN main
#endif
#define main WM_JOINT_SCENE_BEHAVIOR_HARNESS_MAIN
int main() {
  auto fixture = std::make_unique<JointFixture>();
  const auto prior_before = fixture->behavior->certificate;
  if (!run_joint(*fixture) || fixture->certificate.scenario_count != 32U ||
      fixture->certificate.parent_family_count != 2U ||
      fixture->certificate.source_track_count != 4U ||
      fixture->certificate.maximum_entities_per_scenario != 2U ||
      fixture->certificate.cartesian_product_complete != 1U ||
      fixture->certificate.alternatives_preserved != 1U ||
      fixture->certificate.scenario_probabilities_calibrated != 0U ||
      fixture->certificate.intent_truth_selected != 0U ||
      fixture->certificate.execution_authorized != 0U ||
      std::memcmp(&prior_before, &fixture->behavior->certificate,
                  sizeof(prior_before)) != 0) {
    return 1;
  }

  std::set<uint64_t> family_ids;
  std::set<std::tuple<uint64_t, uint32_t, uint32_t>> combinations;
  for (uint32_t index = 0; index < fixture->certificate.scenario_count; ++index) {
    const auto &scenario = fixture->certificate.scenarios[index];
    if (scenario.entity_count != 2U || scenario.entity_ids[0] == 0U ||
        scenario.entity_ids[1] == 0U ||
        scenario.entity_ids[0] >= scenario.entity_ids[1] ||
        scenario.obstacles[0].entity_id != scenario.entity_ids[0] ||
        scenario.obstacles[1].entity_id != scenario.entity_ids[1] ||
        scenario.obstacles[0].hypothesis_id !=
            scenario.mode_prediction_ids[0] ||
        scenario.obstacles[1].hypothesis_id !=
            scenario.mode_prediction_ids[1]) {
      return 2;
    }
    family_ids.insert(scenario.identity_history_id);
    combinations.insert({scenario.identity_history_id, scenario.modes[0],
                         scenario.modes[1]});
  }
  if (family_ids.size() != 2U || combinations.size() != 32U) return 3;

  auto decision_prior = fixture->behavior->predicted->certificate;
  decision_prior.reasoning_time_s = 10.0;
  for (uint32_t parent = 0; parent < decision_prior.hypothesis_count; ++parent) {
    decision_prior.hypotheses[parent].last_fresh_time_s -= 2.0;
    for (uint32_t track = 0;
         track < decision_prior.hypotheses[parent].pair_count; ++track)
      decision_prior.hypotheses[parent].tracks[track].timestamp_s = 10.0;
  }
  reseal(decision_prior);
  auto decision_behavior = std::make_unique<BehaviorFixture>(decision_prior);
  decision_behavior->request.prediction_horizon_s = 4.0;
  if (!run_behavior(*decision_behavior)) return 4;
  auto decision_joint =
      std::make_unique<JointFixture>(decision_behavior->certificate);
  if (!run_joint(*decision_joint) ||
      decision_joint->certificate.scenario_count != 32U) {
    return 4;
  }
  uint32_t conservative_decision = WM_START_TIME_DECISION_EXECUTE_NOW;
  uint32_t evaluated = 0U;
  for (uint32_t index = 0; index < decision_joint->certificate.scenario_count;
       ++index) {
    const auto &scenario = decision_joint->certificate.scenarios[index];
    auto branch = std::make_unique<ScheduleFixture>();
    branch->moving.q.obstacle_count = scenario.entity_count;
    for (uint32_t entity = 0; entity < scenario.entity_count; ++entity)
      branch->moving.q.obstacles[entity] = scenario.obstacles[entity];
    branch->refresh();
    if (!run_schedule(*branch) || branch->c.execution_authorized != 0U) return 4;
    conservative_decision = std::max(conservative_decision, branch->c.decision);
    ++evaluated;
  }
  if (evaluated != 32U || conservative_decision != WM_START_TIME_DECISION_REPLAN)
    return 4;

  auto replay = std::make_unique<JointFixture>();
  if (!run_joint(*replay) ||
      std::memcmp(&fixture->certificate, &replay->certificate,
                  sizeof(fixture->certificate)) != 0) {
    return 5;
  }

  auto coast_behavior = std::make_unique<BehaviorFixture>();
  coast_behavior->request.enabled_mode_mask = WM_BEHAVIOR_MODE_MASK_COAST;
  if (!run_behavior(*coast_behavior)) return 6;
  auto coast_joint = std::make_unique<JointFixture>(coast_behavior->certificate);
  if (!run_joint(*coast_joint) || coast_joint->certificate.scenario_count != 2U ||
      coast_joint->certificate.alternatives_preserved != 0U) {
    return 6;
  }

  auto bad = std::make_unique<JointFixture>();
  bad->request.maximum_scenarios = 31U;
  if (!rejects_atomically(*bad)) return 7;
  bad = std::make_unique<JointFixture>();
  bad->behavior->certificate.modes[0].mode_prediction_id ^= 1U;
  reseal_behavior(bad->behavior->certificate);
  bad->request.expected_behavior_certificate_identity =
      bad->behavior->certificate.certificate_id;
  if (!rejects_atomically(*bad)) return 8;
  bad = std::make_unique<JointFixture>();
  bad->request.world_frame_id ^= 1U;
  if (!rejects_atomically(*bad)) return 9;
  bad = std::make_unique<JointFixture>();
  const auto old = bad->certificate;
  if (wm_construct_bounded_joint_scene_behavior_scenarios(
          &bad->request, &bad->certificate,
          reinterpret_cast<wm_joint_scene_behavior_summary *>(
              &bad->certificate)) != 7U ||
      std::memcmp(&old, &bad->certificate, sizeof(old)) != 0) {
    return 10;
  }

  std::printf("ABI259 joint scenes: families=%u scenarios=%u evaluated=%u decision=%u\n",
              fixture->certificate.parent_family_count,
              fixture->certificate.scenario_count, evaluated,
              conservative_decision);
  return 0;
}
