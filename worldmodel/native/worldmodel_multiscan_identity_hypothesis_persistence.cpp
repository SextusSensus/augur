#include "worldmodel_multiscan_identity_hypothesis_persistence.h"

#include "worldmodel_certificate_arena.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>

namespace {

constexpr uint32_t kMaximumCandidates =
    WM_MULTISCAN_IDENTITY_MAX_HYPOTHESES * 2U;

bool overlaps(const void *a, size_t a_size, const void *b, size_t b_size) {
  const auto a_address = reinterpret_cast<uintptr_t>(a);
  const auto b_address = reinterpret_cast<uintptr_t>(b);
  return a_address < b_address ? b_address - a_address < a_size
                               : a_address - b_address < b_size;
}

uint64_t content_identity(const void *value, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(value), size);
}

bool all_zero(const void *value, size_t size) {
  const auto *bytes = static_cast<const unsigned char *>(value);
  for (size_t index = 0; index < size; ++index) {
    if (bytes[index] != 0U) {
      return false;
    }
  }
  return true;
}

uint64_t certificate_identity(
    const wm_multiscan_identity_hypothesis_certificate &certificate) {
  auto material = certificate;
  material.certificate_id = 0U;
  return content_identity(&material, sizeof(material));
}

struct request_content_material {
  wm_multiscan_identity_hypothesis_request request;
  wm_track_association_request
      associations[WM_MULTISCAN_IDENTITY_MAX_HYPOTHESES];
};

uint64_t request_identity(const wm_multiscan_identity_hypothesis_request &request) {
  request_content_material material{};
  material.request = request;
  material.request.prior_certificate = nullptr;
  for (uint32_t index = 0; index < WM_MULTISCAN_IDENTITY_MAX_HYPOTHESES;
       ++index) {
    material.request.association_requests[index] = nullptr;
    material.request.association_certificates[index] = nullptr;
    if (index < request.association_branch_count) {
      material.associations[index] = *request.association_requests[index];
    }
  }
  return content_identity(&material, sizeof(material));
}

uint64_t mapping_identity(const wm_track_association_pair *pairs) {
  return content_identity(pairs,
                          sizeof(wm_track_association_pair) *
                              WM_TRACK_ASSOCIATION_MAX_ITEMS);
}

struct history_material {
  uint64_t parent_history_identity;
  uint64_t association_certificate_id;
  uint64_t mapping_identity;
  uint64_t prediction_epoch_id;
  uint32_t scan_sequence;
  uint32_t mapping_index;
};

struct hypothesis_material {
  uint64_t parent_hypothesis_id;
  uint64_t root_hypothesis_id;
  uint64_t history_identity;
  uint64_t prediction_epoch_id;
};

struct branch_evidence {
  uint64_t parent_hypothesis_id;
  const wm_multiscan_identity_hypothesis *parent;
  wm_track_association_certificate association;
};

struct candidate {
  wm_multiscan_identity_hypothesis hypothesis;
};

bool valid_prior(const wm_multiscan_identity_hypothesis_certificate &prior,
                 const wm_multiscan_identity_hypothesis_request &request) {
  if (prior.struct_size != sizeof(prior) ||
      prior.abi_version != WM_MULTISCAN_IDENTITY_ABI_VERSION ||
      prior.accepted != 1U || prior.status != WM_MULTISCAN_IDENTITY_COMPLETE ||
      prior.current_scan_sequence != request.prior_scan_sequence ||
      prior.hypothesis_count == 0U ||
      prior.hypothesis_count > WM_MULTISCAN_IDENTITY_MAX_HYPOTHESES ||
      prior.world_frame_id != request.world_frame_id ||
      prior.certificate_id != request.expected_prior_certificate_identity ||
      certificate_identity(prior) != prior.certificate_id) {
    return false;
  }
  for (uint32_t index = 0; index < prior.hypothesis_count; ++index) {
    const auto &hypothesis = prior.hypotheses[index];
    if (hypothesis.struct_size != sizeof(hypothesis) ||
        hypothesis.abi_version != WM_MULTISCAN_IDENTITY_ABI_VERSION ||
        hypothesis.active != 1U || hypothesis.hypothesis_id == 0U ||
        hypothesis.root_hypothesis_id == 0U ||
        hypothesis.history_identity == 0U ||
        hypothesis.pair_count == 0U ||
        hypothesis.pair_count > WM_TRACK_ASSOCIATION_MAX_ITEMS ||
        !std::isfinite(hypothesis.cumulative_cost) ||
        hypothesis.cumulative_cost < 0.0) {
      return false;
    }
  }
  return true;
}

const wm_multiscan_identity_hypothesis *find_parent(
    const wm_multiscan_identity_hypothesis_certificate &prior,
    uint64_t hypothesis_id) {
  const wm_multiscan_identity_hypothesis *found = nullptr;
  for (uint32_t index = 0; index < prior.hypothesis_count; ++index) {
    if (prior.hypotheses[index].hypothesis_id == hypothesis_id) {
      if (found != nullptr) {
        return nullptr;
      }
      found = &prior.hypotheses[index];
    }
  }
  return found;
}

bool association_conditioned_on_parent(
    const wm_track_association_request &association,
    const wm_multiscan_identity_hypothesis &parent) {
  if (association.track_count != parent.pair_count) {
    return false;
  }
  for (uint32_t index = 0; index < association.track_count; ++index) {
    const auto &predicted = association.tracks[index].predicted;
    const auto &prior_pair = parent.pairs[index];
    if (predicted.entity_id != prior_pair.entity_id ||
        predicted.track_id != prior_pair.track_id) {
      return false;
    }
  }
  return true;
}

bool candidate_less(const candidate &left, const candidate &right) {
  if (left.hypothesis.cumulative_cost != right.hypothesis.cumulative_cost) {
    return left.hypothesis.cumulative_cost < right.hypothesis.cumulative_cost;
  }
  if (left.hypothesis.parent_hypothesis_id !=
      right.hypothesis.parent_hypothesis_id) {
    return left.hypothesis.parent_hypothesis_id <
           right.hypothesis.parent_hypothesis_id;
  }
  return left.hypothesis.mapping_identity < right.hypothesis.mapping_identity;
}

}  // namespace

extern "C" uint32_t wm_persist_multiscan_identity_hypotheses(
    const wm_multiscan_identity_hypothesis_request *request,
    wm_multiscan_identity_hypothesis_certificate *certificate,
    wm_multiscan_identity_hypothesis_summary *summary) {
  if (request == nullptr || certificate == nullptr || summary == nullptr) {
    return 1U;
  }
  if (overlaps(request, sizeof(*request), certificate, sizeof(*certificate)) ||
      overlaps(request, sizeof(*request), summary, sizeof(*summary)) ||
      overlaps(certificate, sizeof(*certificate), summary, sizeof(*summary))) {
    return 7U;
  }
  if (request->struct_size != sizeof(*request) ||
      request->abi_version != WM_MULTISCAN_IDENTITY_ABI_VERSION ||
      request->analysis_only != 1U || request->revision == 0U ||
      request->current_scan_sequence == 0U ||
      request->current_scan_sequence != request->prior_scan_sequence + 1U ||
      request->association_branch_count == 0U ||
      request->association_branch_count > WM_MULTISCAN_IDENTITY_MAX_HYPOTHESES ||
      request->maximum_retained_hypotheses == 0U ||
      request->maximum_retained_hypotheses >
          WM_MULTISCAN_IDENTITY_MAX_HYPOTHESES ||
      request->reserved0 != 0U || request->reserved1 != 0U ||
      request->reserved2 != 0U || request->evidence_hash == 0U ||
      request->request_id == 0U || request->provenance_hash == 0U ||
      request->sealing_identity == 0U || request->world_frame_id == 0U ||
      request->environment_snapshot_id == 0U ||
      request->prediction_epoch_id == 0U ||
      !std::isfinite(request->reasoning_time_s) ||
      !std::isfinite(request->retention_cost_margin) ||
      request->retention_cost_margin < 0.0) {
    return 1U;
  }

  const bool bootstrap = request->prior_scan_sequence == 0U;
  if (bootstrap) {
    if (request->parent_hypothesis_count != 0U ||
        request->association_branch_count != 1U ||
        request->prior_certificate != nullptr ||
        request->expected_prior_certificate_identity != 0U ||
        request->parent_hypothesis_ids[0] != 0U) {
      return 1U;
    }
  } else {
    if (request->prior_certificate == nullptr ||
        request->parent_hypothesis_count == 0U ||
        request->parent_hypothesis_count != request->association_branch_count ||
        request->expected_prior_certificate_identity == 0U ||
        !valid_prior(*request->prior_certificate, *request) ||
        request->parent_hypothesis_count !=
            request->prior_certificate->hypothesis_count) {
      return 1U;
    }
  }

  for (uint32_t index = request->association_branch_count;
       index < WM_MULTISCAN_IDENTITY_MAX_HYPOTHESES; ++index) {
    if (request->parent_hypothesis_ids[index] != 0U ||
        request->expected_association_request_identities[index] != 0U ||
        request->expected_association_certificate_identities[index] != 0U ||
        request->association_requests[index] != nullptr ||
        request->association_certificates[index] != nullptr) {
      return 1U;
    }
  }

  std::array<branch_evidence, WM_MULTISCAN_IDENTITY_MAX_HYPOTHESES> branches{};
  for (uint32_t index = 0; index < request->association_branch_count; ++index) {
    if (request->association_requests[index] == nullptr ||
        request->association_certificates[index] == nullptr ||
        request->expected_association_request_identities[index] == 0U ||
        request->expected_association_certificate_identities[index] == 0U) {
      return 1U;
    }
    auto &branch = branches[index];
    branch.parent_hypothesis_id = request->parent_hypothesis_ids[index];
    if (!bootstrap) {
      branch.parent = find_parent(*request->prior_certificate,
                                  branch.parent_hypothesis_id);
      if (branch.parent == nullptr ||
          !association_conditioned_on_parent(
              *request->association_requests[index], *branch.parent)) {
        return 1U;
      }
    }
    for (uint32_t prior_index = 0; prior_index < index; ++prior_index) {
      if (branches[prior_index].parent_hypothesis_id ==
          branch.parent_hypothesis_id) {
        return 1U;
      }
    }
    const auto &association_request = *request->association_requests[index];
    if (association_request.world_frame_id != request->world_frame_id ||
        association_request.environment_snapshot_id !=
            request->environment_snapshot_id ||
        association_request.prediction_epoch_id != request->prediction_epoch_id ||
        association_request.reasoning_time_s != request->reasoning_time_s ||
        content_identity(&association_request, sizeof(association_request)) !=
            request->expected_association_request_identities[index]) {
      return 1U;
    }
    wm_track_association_summary association_summary{};
    if (wm_associate_structured_tracks(&association_request, &branch.association,
                                       &association_summary) != 0U ||
        branch.association.certificate_id !=
            request->expected_association_certificate_identities[index] ||
        std::memcmp(&branch.association,
                    request->association_certificates[index],
                    sizeof(branch.association)) != 0 ||
        branch.association.result < WM_TRACK_ASSOCIATION_UNIQUE ||
        branch.association.result > WM_TRACK_ASSOCIATION_IMPOSSIBLE) {
      return 1U;
    }
  }
  std::sort(branches.begin(),
            branches.begin() + request->association_branch_count,
            [](const branch_evidence &left, const branch_evidence &right) {
              return left.parent_hypothesis_id < right.parent_hypothesis_id;
            });

  std::array<candidate, kMaximumCandidates> candidates{};
  uint32_t candidate_count = 0U;
  uint32_t infeasible_parent_count = 0U;
  for (uint32_t branch_index = 0;
       branch_index < request->association_branch_count; ++branch_index) {
    const auto &branch = branches[branch_index];
    uint32_t mapping_count = 1U;
    if (branch.association.result == WM_TRACK_ASSOCIATION_AMBIGUOUS) {
      mapping_count = 2U;
    } else if (branch.association.result == WM_TRACK_ASSOCIATION_UNMATCHED ||
               branch.association.result == WM_TRACK_ASSOCIATION_IMPOSSIBLE) {
      mapping_count = 0U;
      ++infeasible_parent_count;
    }
    for (uint32_t mapping_index = 0; mapping_index < mapping_count;
         ++mapping_index) {
      if (candidate_count >= kMaximumCandidates) {
        return 1U;
      }
      const auto *pairs = mapping_index == 0U ? branch.association.pairs
                                              : branch.association.runner_up_pairs;
      const double association_cost =
          mapping_index == 0U ? branch.association.best_cost
                              : branch.association.runner_up_cost;
      const double parent_cost =
          branch.parent == nullptr ? 0.0 : branch.parent->cumulative_cost;
      auto &hypothesis = candidates[candidate_count++].hypothesis;
      hypothesis.struct_size = sizeof(hypothesis);
      hypothesis.abi_version = WM_MULTISCAN_IDENTITY_ABI_VERSION;
      hypothesis.active = 1U;
      hypothesis.depth = request->current_scan_sequence;
      hypothesis.pair_count = branch.association.association_count;
      hypothesis.mapping_index = mapping_index;
      hypothesis.parent_hypothesis_id = branch.parent_hypothesis_id;
      hypothesis.association_certificate_id = branch.association.certificate_id;
      hypothesis.mapping_identity = mapping_identity(pairs);
      hypothesis.cumulative_cost = parent_cost + association_cost;
      std::memcpy(hypothesis.pairs, pairs, sizeof(hypothesis.pairs));
      history_material history{};
      history.parent_history_identity =
          branch.parent == nullptr ? 0U : branch.parent->history_identity;
      history.association_certificate_id = branch.association.certificate_id;
      history.mapping_identity = hypothesis.mapping_identity;
      history.prediction_epoch_id = request->prediction_epoch_id;
      history.scan_sequence = request->current_scan_sequence;
      history.mapping_index = mapping_index;
      hypothesis.history_identity = content_identity(&history, sizeof(history));
      hypothesis.root_hypothesis_id =
          branch.parent == nullptr ? 0U : branch.parent->root_hypothesis_id;
      hypothesis_material identity{};
      identity.parent_hypothesis_id = hypothesis.parent_hypothesis_id;
      identity.root_hypothesis_id = hypothesis.root_hypothesis_id;
      identity.history_identity = hypothesis.history_identity;
      identity.prediction_epoch_id = request->prediction_epoch_id;
      hypothesis.hypothesis_id = content_identity(&identity, sizeof(identity));
      if (branch.parent == nullptr) {
        hypothesis.root_hypothesis_id = hypothesis.hypothesis_id;
      }
    }
  }
  if (candidate_count == 0U) {
    return 1U;
  }
  std::sort(candidates.begin(), candidates.begin() + candidate_count,
            candidate_less);
  for (uint32_t index = 1U; index < candidate_count; ++index) {
    if (candidates[index - 1U].hypothesis.hypothesis_id ==
            candidates[index].hypothesis.hypothesis_id ||
        candidates[index - 1U].hypothesis.history_identity ==
            candidates[index].hypothesis.history_identity) {
      return 1U;
    }
  }

  const double cutoff =
      candidates[0].hypothesis.cumulative_cost + request->retention_cost_margin;
  uint32_t retained_count = 0U;
  while (retained_count < candidate_count &&
         candidates[retained_count].hypothesis.cumulative_cost <= cutoff) {
    ++retained_count;
  }
  if (retained_count > request->maximum_retained_hypotheses) {
    return 1U;
  }

  wm_multiscan_identity_hypothesis_certificate result{};
  result.struct_size = sizeof(result);
  result.abi_version = WM_MULTISCAN_IDENTITY_ABI_VERSION;
  result.accepted = 1U;
  result.status = WM_MULTISCAN_IDENTITY_COMPLETE;
  result.prior_scan_sequence = request->prior_scan_sequence;
  result.current_scan_sequence = request->current_scan_sequence;
  result.hypothesis_count = retained_count;
  result.generated_candidate_count = candidate_count;
  result.pruned_candidate_count =
      candidate_count - retained_count + infeasible_parent_count;
  result.ambiguity_retained = retained_count > 1U;
  result.history_extended = bootstrap ? 0U : 1U;
  result.evidence_hash = request->evidence_hash;
  result.request_id = request->request_id;
  result.provenance_hash = request->provenance_hash;
  result.world_frame_id = request->world_frame_id;
  result.environment_snapshot_id = request->environment_snapshot_id;
  result.prediction_epoch_id = request->prediction_epoch_id;
  result.prior_certificate_identity =
      request->expected_prior_certificate_identity;
  result.input_content_identity = request_identity(*request);
  result.best_cumulative_cost = candidates[0].hypothesis.cumulative_cost;
  result.retention_cost_margin = request->retention_cost_margin;
  for (uint32_t index = 0; index < retained_count; ++index) {
    result.hypotheses[index] = candidates[index].hypothesis;
  }
  for (uint32_t index = 0; index < request->association_branch_count; ++index) {
    result.association_certificates[index] = branches[index].association;
  }
  result.certificate_id = certificate_identity(result);

  wm_multiscan_identity_hypothesis_summary result_summary{};
  result_summary.struct_size = sizeof(result_summary);
  result_summary.abi_version = WM_MULTISCAN_IDENTITY_ABI_VERSION;
  result_summary.status = WM_MULTISCAN_IDENTITY_COMPLETE;
  result_summary.accepted = 1U;
  result_summary.current_scan_sequence = result.current_scan_sequence;
  result_summary.hypothesis_count = result.hypothesis_count;
  result_summary.pruned_candidate_count = result.pruned_candidate_count;
  result_summary.ambiguity_retained = result.ambiguity_retained;
  result_summary.request_id = result.request_id;
  result_summary.certificate_id = result.certificate_id;
  result_summary.best_cumulative_cost = result.best_cumulative_cost;

  *certificate = result;
  *summary = result_summary;
  return 0U;
}
