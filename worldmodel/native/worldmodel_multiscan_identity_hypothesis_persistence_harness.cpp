#define WM_AMBIGUOUS_IDENTITY_BRANCH_HARNESS_MAIN multiscan_branch_embedded_main
#include "worldmodel_ambiguous_identity_causal_branch_decision_harness.cpp"
#undef main

#include "worldmodel_multiscan_identity_hypothesis_persistence.h"

#include <array>
#include <cstdio>
#include <memory>

namespace {

void rerun_association(AssociationFixture &association) {
  association.certificate = {};
  association.summary = {};
  if (wm_associate_structured_tracks(&association.request,
                                     &association.certificate,
                                     &association.summary) != 0U) {
    std::abort();
  }
}

struct PersistenceFixture {
  std::array<std::unique_ptr<AssociationFixture>,
             WM_MULTISCAN_IDENTITY_MAX_HYPOTHESES>
      associations{};
  wm_multiscan_identity_hypothesis_request request{};
  wm_multiscan_identity_hypothesis_certificate certificate{};
  wm_multiscan_identity_hypothesis_summary summary{};

  explicit PersistenceFixture(bool ambiguous) {
    associations[0] = std::make_unique<AssociationFixture>(ambiguous);
    request.struct_size = sizeof(request);
    request.abi_version = WM_MULTISCAN_IDENTITY_ABI_VERSION;
    request.analysis_only = 1U;
    request.revision = 1U;
    request.current_scan_sequence = 1U;
    request.association_branch_count = 1U;
    request.maximum_retained_hypotheses =
        WM_MULTISCAN_IDENTITY_MAX_HYPOTHESES;
    request.evidence_hash = 2001U;
    request.request_id = 2002U;
    request.provenance_hash = 2003U;
    request.sealing_identity = 2004U;
    bind_environment_from(0U);
    request.retention_cost_margin = ambiguous ? 1.0 : 0.1;
    bind_association(0U, 0U);
  }

  explicit PersistenceFixture(
      const wm_multiscan_identity_hypothesis_certificate &prior,
      bool ambiguous_children) {
    request.struct_size = sizeof(request);
    request.abi_version = WM_MULTISCAN_IDENTITY_ABI_VERSION;
    request.analysis_only = 1U;
    request.revision = 1U;
    request.prior_scan_sequence = prior.current_scan_sequence;
    request.current_scan_sequence = prior.current_scan_sequence + 1U;
    request.parent_hypothesis_count = prior.hypothesis_count;
    request.association_branch_count = prior.hypothesis_count;
    request.maximum_retained_hypotheses =
        WM_MULTISCAN_IDENTITY_MAX_HYPOTHESES;
    request.evidence_hash = 2101U;
    request.request_id = 2102U;
    request.provenance_hash = 2103U;
    request.sealing_identity = 2104U;
    request.expected_prior_certificate_identity = prior.certificate_id;
    request.prior_certificate = &prior;
    request.retention_cost_margin = ambiguous_children ? 1.0 : 0.5;
    for (uint32_t index = 0; index < prior.hypothesis_count; ++index) {
      associations[index] =
          std::make_unique<AssociationFixture>(ambiguous_children);
      auto &association = *associations[index];
      association.request.environment_snapshot_id = 107U;
      association.request.prediction_epoch_id = 7008U;
      association.request.reasoning_time_s = 12.0;
      for (uint32_t item = 0; item < 2U; ++item) {
        association.request.tracks[item].predicted.timestamp_s = 12.0;
        association.request.detections[item].timestamp_s = 12.0;
        association.request.tracks[item].predicted.entity_id =
            prior.hypotheses[index].pairs[item].entity_id;
        association.request.tracks[item].predicted.track_id =
            prior.hypotheses[index].pairs[item].track_id;
      }
      if (!ambiguous_children && index > 0U) {
        association.request.detections[0].center_world_m[0] += 1.0;
        association.request.detections[1].center_world_m[0] += 1.0;
      }
      rerun_association(association);
      request.parent_hypothesis_ids[index] =
          prior.hypotheses[index].hypothesis_id;
      bind_association(index, request.parent_hypothesis_ids[index]);
    }
    bind_environment_from(0U);
  }

  void bind_environment_from(uint32_t index) {
    request.world_frame_id = associations[index]->request.world_frame_id;
    request.environment_snapshot_id =
        associations[index]->request.environment_snapshot_id;
    request.prediction_epoch_id = associations[index]->request.prediction_epoch_id;
    request.reasoning_time_s = associations[index]->request.reasoning_time_s;
  }

  void bind_association(uint32_t index, uint64_t parent_id) {
    auto &association = *associations[index];
    request.parent_hypothesis_ids[index] = parent_id;
    request.expected_association_request_identities[index] =
        id(&association.request, sizeof(association.request));
    request.expected_association_certificate_identities[index] =
        association.certificate.certificate_id;
    request.association_requests[index] = &association.request;
    request.association_certificates[index] = &association.certificate;
  }
};

bool run_persistence(PersistenceFixture &fixture) {
  return wm_persist_multiscan_identity_hypotheses(
             &fixture.request, &fixture.certificate, &fixture.summary) == 0U;
}

bool rejects_atomically(PersistenceFixture &fixture) {
  const auto old_certificate = fixture.certificate;
  const auto old_summary = fixture.summary;
  return wm_persist_multiscan_identity_hypotheses(
             &fixture.request, &fixture.certificate, &fixture.summary) != 0U &&
         std::memcmp(&old_certificate, &fixture.certificate,
                     sizeof(old_certificate)) == 0 &&
         std::memcmp(&old_summary, &fixture.summary, sizeof(old_summary)) == 0;
}

}  // namespace

#ifndef WM_MULTISCAN_IDENTITY_HARNESS_MAIN
#define WM_MULTISCAN_IDENTITY_HARNESS_MAIN main
#endif
#define main WM_MULTISCAN_IDENTITY_HARNESS_MAIN
int main() {
  auto unique = std::make_unique<PersistenceFixture>(false);
  if (!run_persistence(*unique) || unique->certificate.hypothesis_count != 1U ||
      unique->certificate.ambiguity_retained != 0U ||
      unique->certificate.hypotheses[0].parent_hypothesis_id != 0U ||
      unique->certificate.identity_truth_selected != 0U ||
      unique->certificate.execution_authorized != 0U) {
    return 1;
  }

  auto ambiguous = std::make_unique<PersistenceFixture>(true);
  const auto ambiguous_request_before = ambiguous->request;
  if (!run_persistence(*ambiguous) ||
      ambiguous->certificate.hypothesis_count != 2U ||
      ambiguous->certificate.ambiguity_retained != 1U ||
      ambiguous->certificate.hypotheses[0].mapping_identity ==
          ambiguous->certificate.hypotheses[1].mapping_identity ||
      std::memcmp(&ambiguous_request_before, &ambiguous->request,
                  sizeof(ambiguous_request_before)) != 0) {
    return 2;
  }

  auto replay = std::make_unique<PersistenceFixture>(true);
  if (!run_persistence(*replay) ||
      std::memcmp(&ambiguous->certificate, &replay->certificate,
                  sizeof(ambiguous->certificate)) != 0) {
    return 3;
  }

  const auto prior_before = ambiguous->certificate;
  auto extended =
      std::make_unique<PersistenceFixture>(ambiguous->certificate, true);
  if (!run_persistence(*extended) ||
      extended->certificate.hypothesis_count != 4U ||
      extended->certificate.history_extended != 1U ||
      std::memcmp(&prior_before, &ambiguous->certificate,
                  sizeof(prior_before)) != 0) {
    return 4;
  }
  for (uint32_t parent = 0; parent < 2U; ++parent) {
    uint32_t child_count = 0U;
    for (uint32_t child = 0; child < extended->certificate.hypothesis_count;
         ++child) {
      child_count +=
          extended->certificate.hypotheses[child].parent_hypothesis_id ==
                  ambiguous->certificate.hypotheses[parent].hypothesis_id
              ? 1U
              : 0U;
    }
    if (child_count != 2U) {
      return 5;
    }
  }

  auto collapsed =
      std::make_unique<PersistenceFixture>(ambiguous->certificate, false);
  if (!run_persistence(*collapsed) ||
      collapsed->certificate.hypothesis_count != 1U ||
      collapsed->certificate.pruned_candidate_count != 1U ||
      collapsed->certificate.ambiguity_retained != 0U ||
      std::memcmp(&prior_before, &ambiguous->certificate,
                  sizeof(prior_before)) != 0) {
    return 6;
  }

  auto infeasible =
      std::make_unique<PersistenceFixture>(ambiguous->certificate, false);
  infeasible->associations[1]->request.mahalanobis_gate = 0.000001;
  rerun_association(*infeasible->associations[1]);
  infeasible->bind_association(
      1U, infeasible->request.parent_hypothesis_ids[1]);
  if (!run_persistence(*infeasible) ||
      infeasible->certificate.hypothesis_count != 1U ||
      infeasible->certificate.pruned_candidate_count != 1U) {
    return 7;
  }

  auto decision = std::make_unique<DecisionFixture>(true);
  if (!run(*decision)) {
    return 8;
  }
  for (uint32_t branch = 0; branch < 2U; ++branch) {
    bool found = false;
    for (uint32_t hypothesis = 0;
         hypothesis < ambiguous->certificate.hypothesis_count; ++hypothesis) {
      found = found ||
              decision->certificate.branch_mapping_identities[branch] ==
                  ambiguous->certificate.hypotheses[hypothesis].mapping_identity;
    }
    if (!found) {
      return 9;
    }
  }

  auto bad = std::make_unique<PersistenceFixture>(true);
  bad->request.current_scan_sequence = 2U;
  if (!rejects_atomically(*bad)) {
    return 10;
  }
  bad = std::make_unique<PersistenceFixture>(ambiguous->certificate, false);
  bad->request.parent_hypothesis_ids[1] =
      bad->request.parent_hypothesis_ids[0];
  if (!rejects_atomically(*bad)) {
    return 11;
  }
  bad = std::make_unique<PersistenceFixture>(true);
  bad->request.maximum_retained_hypotheses = 1U;
  if (!rejects_atomically(*bad)) {
    return 12;
  }
  bad = std::make_unique<PersistenceFixture>(true);
  bad->associations[0]->certificate.certificate_id ^= 1U;
  if (!rejects_atomically(*bad)) {
    return 13;
  }
  bad = std::make_unique<PersistenceFixture>(ambiguous->certificate, false);
  bad->request.parent_hypothesis_ids[0] ^= 1U;
  if (!rejects_atomically(*bad)) {
    return 14;
  }
  auto tampered_prior = ambiguous->certificate;
  tampered_prior.hypotheses[0].history_identity ^= 1U;
  bad = std::make_unique<PersistenceFixture>(tampered_prior, false);
  if (!rejects_atomically(*bad)) {
    return 15;
  }
  bad = std::make_unique<PersistenceFixture>(true);
  const auto old = bad->certificate;
  if (wm_persist_multiscan_identity_hypotheses(
          &bad->request, &bad->certificate,
          reinterpret_cast<wm_multiscan_identity_hypothesis_summary *>(
              &bad->certificate)) != 7U ||
      std::memcmp(&old, &bad->certificate, sizeof(old)) != 0) {
    return 16;
  }

  std::printf("ABI256 multi-scan identity: unique=%u ambiguous=%u extended=%u collapsed=%u\n",
              unique->certificate.hypothesis_count,
              ambiguous->certificate.hypothesis_count,
              extended->certificate.hypothesis_count,
              collapsed->certificate.hypothesis_count);
  return 0;
}
