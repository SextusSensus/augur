#include "worldmodel_ambiguous_identity_causal_branch_decision.h"

#include "worldmodel_certificate_arena.h"

#include <cstdint>
#include <cstring>

namespace {

bool overlaps(const void *a, size_t a_size, const void *b, size_t b_size) {
  const auto a_address = reinterpret_cast<uintptr_t>(a);
  const auto b_address = reinterpret_cast<uintptr_t>(b);
  return a_address < b_address ? b_address - a_address < a_size
                               : a_address - b_address < b_size;
}

uint64_t content_identity(const void *value, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(value), size);
}

struct certificate_seal_material {
  uint64_t input_content_identity;
  uint64_t association_certificate_identity;
  uint64_t branch_mapping_identities[2];
  uint64_t branch_certificate_ids[2];
  uint32_t branch_count;
  uint32_t result;
  uint32_t robust_decision;
  uint32_t branch_disagreement;
};

struct request_content_material {
  wm_ambiguous_identity_branch_request request;
  wm_observation_driven_schedule_revalidation_request branches[2];
};

uint64_t semantic_request_identity(
    const wm_ambiguous_identity_branch_request &request) {
  request_content_material material{};
  material.request = request;
  material.request.association_request = nullptr;
  material.request.association_certificate = nullptr;
  material.request.branch_revalidation_requests[0] = nullptr;
  material.request.branch_revalidation_requests[1] = nullptr;
  for (uint32_t index = 0; index < request.branch_count; ++index) {
    material.branches[index] = *request.branch_revalidation_requests[index];
    material.branches[index].prior_schedule_request = nullptr;
    material.branches[index].prior_schedule_certificate = nullptr;
    material.branches[index].updated_moving_request = nullptr;
    material.branches[index].updated_moving_certificate = nullptr;
  }
  return content_identity(&material, sizeof(material));
}

const wm_track_association_pair *mapping_pairs(
    const wm_track_association_certificate &certificate,
    uint32_t mapping_index) {
  return mapping_index == 0U ? certificate.pairs : certificate.runner_up_pairs;
}

bool branch_matches_mapping(
    const wm_observation_driven_schedule_revalidation_request &branch,
    const wm_track_association_pair *pairs,
    uint32_t track_count) {
  const auto *moving = branch.updated_moving_request;
  if (moving == nullptr || moving->obstacle_count < track_count) {
    return false;
  }
  for (uint32_t index = 0; index < track_count; ++index) {
    const auto &obstacle = moving->obstacles[index];
    if (obstacle.entity_id != pairs[index].entity_id ||
        obstacle.obstacle_id != pairs[index].track_id ||
        obstacle.observation_identity != pairs[index].detection_id) {
      return false;
    }
  }
  return true;
}

}  // namespace

extern "C" uint32_t wm_decide_across_ambiguous_identity_branches(
    const wm_ambiguous_identity_branch_request *request,
    wm_ambiguous_identity_branch_certificate *certificate,
    wm_ambiguous_identity_branch_summary *summary) {
  if (request == nullptr || certificate == nullptr || summary == nullptr) {
    return 1U;
  }
  if (overlaps(request, sizeof(*request), certificate, sizeof(*certificate)) ||
      overlaps(request, sizeof(*request), summary, sizeof(*summary)) ||
      overlaps(certificate, sizeof(*certificate), summary, sizeof(*summary))) {
    return 7U;
  }
  if (request->struct_size != sizeof(*request) ||
      request->abi_version != WM_AMBIGUOUS_IDENTITY_BRANCH_ABI_VERSION ||
      request->analysis_only != 1U || request->revision == 0U ||
      (request->branch_count != 1U && request->branch_count != 2U) ||
      request->reserved0 != 0U || request->evidence_hash == 0U ||
      request->request_id == 0U || request->provenance_hash == 0U ||
      request->sealing_identity == 0U || request->association_request == nullptr ||
      request->association_certificate == nullptr ||
      request->branch_revalidation_requests[0] == nullptr) {
    return 1U;
  }
  if (request->branch_count == 1U) {
    if (request->branch_mapping_indices[0] != 0U ||
        request->branch_mapping_indices[1] != 0U ||
        request->branch_revalidation_requests[1] != nullptr) {
      return 1U;
    }
  } else if (request->branch_mapping_indices[0] > 1U ||
             request->branch_mapping_indices[1] > 1U ||
             request->branch_mapping_indices[0] == request->branch_mapping_indices[1] ||
             request->branch_revalidation_requests[1] == nullptr) {
    return 1U;
  }

  wm_track_association_certificate association_certificate{};
  wm_track_association_summary association_summary{};
  if (wm_associate_structured_tracks(request->association_request,
                                     &association_certificate,
                                     &association_summary) != 0U ||
      association_certificate.certificate_id !=
          request->expected_association_certificate_identity ||
      content_identity(request->association_request,
                       sizeof(*request->association_request)) !=
          request->expected_association_request_identity ||
      std::memcmp(&association_certificate, request->association_certificate,
                  sizeof(association_certificate)) != 0) {
    return 1U;
  }
  if ((association_certificate.result == WM_TRACK_ASSOCIATION_UNIQUE &&
       request->branch_count != 1U) ||
      (association_certificate.result == WM_TRACK_ASSOCIATION_AMBIGUOUS &&
       request->branch_count != 2U) ||
      (association_certificate.result != WM_TRACK_ASSOCIATION_UNIQUE &&
       association_certificate.result != WM_TRACK_ASSOCIATION_AMBIGUOUS)) {
    return 1U;
  }

  wm_ambiguous_identity_branch_certificate candidate{};
  candidate.struct_size = sizeof(candidate);
  candidate.abi_version = WM_AMBIGUOUS_IDENTITY_BRANCH_ABI_VERSION;
  candidate.accepted = 1U;
  candidate.status = 1U;
  candidate.branch_count = request->branch_count;
  candidate.evidence_hash = request->evidence_hash;
  candidate.request_id = request->request_id;
  candidate.provenance_hash = request->provenance_hash;
  candidate.input_content_identity = semantic_request_identity(*request);
  candidate.association_request_identity =
      request->expected_association_request_identity;
  candidate.association_certificate_identity = association_certificate.certificate_id;

  for (uint32_t branch_index = 0; branch_index < request->branch_count;
       ++branch_index) {
    const auto *branch = request->branch_revalidation_requests[branch_index];
    const auto mapping_index = request->branch_mapping_indices[branch_index];
    const auto *pairs = mapping_pairs(association_certificate, mapping_index);
    if (!branch_matches_mapping(*branch, pairs,
                                request->association_request->track_count)) {
      return 1U;
    }
    wm_observation_driven_schedule_revalidation_summary branch_summary{};
    if (wm_revalidate_schedule_with_observation(
            branch, &candidate.branch_certificates[branch_index],
            &branch_summary) != 0U) {
      return 1U;
    }
    candidate.branch_decisions[branch_index] =
        candidate.branch_certificates[branch_index].updated_decision;
    candidate.branch_mapping_identities[branch_index] =
        content_identity(pairs, sizeof(association_certificate.pairs));
  }

  candidate.branch_disagreement =
      request->branch_count == 2U &&
      candidate.branch_decisions[0] != candidate.branch_decisions[1];
  const bool robust_action =
      candidate.branch_disagreement == 0U &&
      candidate.branch_decisions[0] != WM_START_TIME_DECISION_REPLAN;
  candidate.result = robust_action ? WM_IDENTITY_BRANCH_ROBUST_PROPOSAL
                                   : WM_IDENTITY_BRANCH_CONSERVATIVE_REPLAN;
  candidate.robust_decision = robust_action
                                  ? candidate.branch_decisions[0]
                                  : WM_START_TIME_DECISION_REPLAN;

  certificate_seal_material seal{};
  seal.input_content_identity = candidate.input_content_identity;
  seal.association_certificate_identity =
      candidate.association_certificate_identity;
  std::memcpy(seal.branch_mapping_identities,
              candidate.branch_mapping_identities,
              sizeof(seal.branch_mapping_identities));
  for (uint32_t branch_index = 0; branch_index < request->branch_count;
       ++branch_index) {
    seal.branch_certificate_ids[branch_index] =
        candidate.branch_certificates[branch_index].revalidation_certificate_id;
  }
  seal.branch_count = candidate.branch_count;
  seal.result = candidate.result;
  seal.robust_decision = candidate.robust_decision;
  seal.branch_disagreement = candidate.branch_disagreement;
  candidate.certificate_id = content_identity(&seal, sizeof(seal));

  wm_ambiguous_identity_branch_summary candidate_summary{};
  candidate_summary.struct_size = sizeof(candidate_summary);
  candidate_summary.abi_version = WM_AMBIGUOUS_IDENTITY_BRANCH_ABI_VERSION;
  candidate_summary.status = 1U;
  candidate_summary.accepted = 1U;
  candidate_summary.result = candidate.result;
  candidate_summary.robust_decision = candidate.robust_decision;
  candidate_summary.branch_disagreement = candidate.branch_disagreement;
  candidate_summary.request_id = request->request_id;
  candidate_summary.certificate_id = candidate.certificate_id;

  *certificate = candidate;
  *summary = candidate_summary;
  return 0U;
}
