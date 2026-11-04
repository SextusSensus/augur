#include "worldmodel_occlusion_aware_identity_survival_reacquisition.h"

#include "worldmodel_certificate_arena.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>

namespace {

constexpr uint32_t kComplete = 1U;
constexpr uint32_t kMaximumCandidates = 8U;

bool overlaps(const void *a, size_t a_size, const void *b, size_t b_size) {
  const auto x = reinterpret_cast<uintptr_t>(a);
  const auto y = reinterpret_cast<uintptr_t>(b);
  return x < y ? y - x < a_size : x - y < b_size;
}

uint64_t identity(const void *value, size_t size) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(value), size);
}

bool zero(const void *value, size_t size) {
  const auto *bytes = static_cast<const unsigned char *>(value);
  for (size_t index = 0; index < size; ++index) {
    if (bytes[index] != 0U) {
      return false;
    }
  }
  return true;
}

uint64_t multiscan_certificate_identity(
    const wm_multiscan_identity_hypothesis_certificate &certificate) {
  auto material = certificate;
  material.certificate_id = 0U;
  return identity(&material, sizeof(material));
}

uint64_t occlusion_certificate_identity(
    const wm_occlusion_identity_certificate &certificate) {
  auto material = certificate;
  material.certificate_id = 0U;
  return identity(&material, sizeof(material));
}

struct request_material {
  wm_occlusion_identity_request request;
  wm_multi_source_track_fusion_request
      track_requests[WM_OCCLUSION_IDENTITY_MAX_TRACK_RESULTS];
  wm_track_association_request
      association_requests[WM_OCCLUSION_IDENTITY_MAX_HYPOTHESES];
};

uint64_t request_identity(const wm_occlusion_identity_request &request) {
  request_material material{};
  material.request = request;
  material.request.initial_identity_certificate = nullptr;
  material.request.prior_occlusion_certificate = nullptr;
  for (uint32_t index = 0; index < WM_OCCLUSION_IDENTITY_MAX_TRACK_RESULTS;
       ++index) {
    material.request.track_requests[index] = nullptr;
    material.request.track_certificates[index] = nullptr;
    if (request.track_requests[index] != nullptr) {
      material.track_requests[index] = *request.track_requests[index];
    }
  }
  for (uint32_t index = 0; index < WM_OCCLUSION_IDENTITY_MAX_HYPOTHESES;
       ++index) {
    material.request.association_requests[index] = nullptr;
    material.request.association_certificates[index] = nullptr;
    if (request.association_requests[index] != nullptr) {
      material.association_requests[index] = *request.association_requests[index];
    }
  }
  return identity(&material, sizeof(material));
}

struct parent_view {
  uint64_t hypothesis_id;
  uint64_t root_hypothesis_id;
  uint64_t history_id;
  uint64_t evidence_identity;
  uint32_t depth;
  uint32_t pair_count;
  uint32_t missed_scan_count;
  uint32_t state;
  double cumulative_cost;
  double last_fresh_time_s;
  wm_track_association_pair pairs[WM_TRACK_ASSOCIATION_MAX_ITEMS];
  wm_tracked_object_observation tracks[WM_TRACK_ASSOCIATION_MAX_ITEMS];
};

bool load_multiscan_parent(
    const wm_multiscan_identity_hypothesis_certificate &certificate,
    uint64_t hypothesis_id, parent_view &parent) {
  const wm_multiscan_identity_hypothesis *found = nullptr;
  for (uint32_t index = 0; index < certificate.hypothesis_count; ++index) {
    if (certificate.hypotheses[index].hypothesis_id == hypothesis_id) {
      if (found != nullptr) {
        return false;
      }
      found = &certificate.hypotheses[index];
    }
  }
  if (found == nullptr || found->active != 1U || found->pair_count == 0U ||
      found->pair_count > WM_TRACK_ASSOCIATION_MAX_ITEMS) {
    return false;
  }
  parent.hypothesis_id = found->hypothesis_id;
  parent.root_hypothesis_id = found->root_hypothesis_id;
  parent.history_id = found->history_identity;
  parent.evidence_identity = found->association_certificate_id;
  parent.depth = found->depth;
  parent.pair_count = found->pair_count;
  parent.state = WM_OCCLUSION_IDENTITY_OBSERVED;
  parent.cumulative_cost = found->cumulative_cost;
  std::memcpy(parent.pairs, found->pairs, sizeof(parent.pairs));
  return true;
}

bool load_occlusion_parent(const wm_occlusion_identity_certificate &certificate,
                           uint64_t hypothesis_id, parent_view &parent) {
  const wm_occlusion_identity_hypothesis *found = nullptr;
  for (uint32_t index = 0; index < certificate.hypothesis_count; ++index) {
    if (certificate.hypotheses[index].hypothesis_id == hypothesis_id) {
      if (found != nullptr) {
        return false;
      }
      found = &certificate.hypotheses[index];
    }
  }
  if (found == nullptr || found->pair_count == 0U ||
      found->pair_count > WM_TRACK_ASSOCIATION_MAX_ITEMS) {
    return false;
  }
  parent.hypothesis_id = found->hypothesis_id;
  parent.root_hypothesis_id = found->root_hypothesis_id;
  parent.history_id = found->identity_history_id;
  parent.evidence_identity = found->evidence_identity;
  parent.depth = found->depth;
  parent.pair_count = found->pair_count;
  parent.missed_scan_count = found->missed_scan_count;
  parent.state = found->state;
  parent.cumulative_cost = found->cumulative_cost;
  parent.last_fresh_time_s = found->last_fresh_time_s;
  std::memcpy(parent.pairs, found->pairs, sizeof(parent.pairs));
  std::memcpy(parent.tracks, found->tracks, sizeof(parent.tracks));
  return true;
}

struct history_material {
  uint64_t parent_history_id;
  uint64_t evidence_identity;
  uint64_t prediction_epoch_id;
  uint32_t scan_sequence;
  uint32_t state;
  uint32_t mapping_index;
  uint32_t reserved;
};

struct hypothesis_material {
  uint64_t parent_hypothesis_id;
  uint64_t root_hypothesis_id;
  uint64_t history_id;
  uint64_t prediction_epoch_id;
};

uint64_t make_history_id(uint64_t parent_history_id, uint64_t evidence_identity,
                         const wm_occlusion_identity_request &request,
                         uint32_t state, uint32_t mapping_index) {
  const history_material material{parent_history_id,
                                  evidence_identity,
                                  request.prediction_epoch_id,
                                  request.current_scan_sequence,
                                  state,
                                  mapping_index,
                                  0U};
  return identity(&material, sizeof(material));
}

uint64_t make_hypothesis_id(uint64_t parent_hypothesis_id, uint64_t root_id,
                            uint64_t history_id,
                            const wm_occlusion_identity_request &request) {
  const hypothesis_material material{parent_hypothesis_id, root_id, history_id,
                                     request.prediction_epoch_id};
  return identity(&material, sizeof(material));
}

wm_tracked_object_observation observed_track(
    const wm_track_association_request &association,
    const wm_track_association_pair &pair) {
  const auto &detection = association.detections[pair.detection_index];
  wm_tracked_object_observation track{};
  track.struct_size = sizeof(track);
  track.abi_version = WM_TRACKED_OBJECT_ADAPTER_ABI_VERSION;
  track.position_unit = detection.position_unit;
  track.time_unit = detection.time_unit;
  track.velocity_unit = detection.velocity_unit;
  track.covariance_semantics = detection.covariance_semantics;
  track.observation_id = detection.detection_id;
  track.entity_id = pair.entity_id;
  track.track_id = pair.track_id;
  track.source_id = detection.source_id;
  track.world_frame_id = detection.world_frame_id;
  track.association_lineage_id = association.request_id;
  track.uncertainty_lineage_id = detection.uncertainty_lineage_id;
  track.timestamp_s = detection.timestamp_s;
  std::memcpy(track.center_world_m, detection.center_world_m,
              sizeof(track.center_world_m));
  std::memcpy(track.velocity_world_m_s, detection.velocity_world_m_s,
              sizeof(track.velocity_world_m_s));
  track.physical_radius_m = detection.physical_radius_m;
  std::memcpy(track.position_covariance_m2, detection.position_covariance_m2,
              sizeof(track.position_covariance_m2));
  std::memcpy(track.velocity_covariance_m2_s2,
              detection.velocity_covariance_m2_s2,
              sizeof(track.velocity_covariance_m2_s2));
  track.confidence_multiplier = detection.confidence_multiplier;
  track.required_clearance_m = detection.required_clearance_m;
  return track;
}

struct candidate {
  wm_occlusion_identity_hypothesis hypothesis;
};

bool candidate_less(const candidate &left, const candidate &right) {
  if (left.hypothesis.cumulative_cost != right.hypothesis.cumulative_cost) {
    return left.hypothesis.cumulative_cost < right.hypothesis.cumulative_cost;
  }
  if (left.hypothesis.parent_hypothesis_id !=
      right.hypothesis.parent_hypothesis_id) {
    return left.hypothesis.parent_hypothesis_id <
           right.hypothesis.parent_hypothesis_id;
  }
  return left.hypothesis.identity_history_id <
         right.hypothesis.identity_history_id;
}

bool valid_common_request(const wm_occlusion_identity_request &request) {
  return request.struct_size == sizeof(request) &&
         request.abi_version == WM_OCCLUSION_IDENTITY_ABI_VERSION &&
         request.analysis_only == 1U && request.revision != 0U &&
         (request.update_mode == WM_OCCLUSION_IDENTITY_UPDATE_MISSED ||
          request.update_mode == WM_OCCLUSION_IDENTITY_UPDATE_REACQUIRE) &&
         request.current_scan_sequence == request.prior_scan_sequence + 1U &&
         request.prior_hypothesis_count > 0U &&
         request.prior_hypothesis_count <=
             WM_OCCLUSION_IDENTITY_MAX_HYPOTHESES &&
         request.maximum_retained_hypotheses > 0U &&
         request.maximum_retained_hypotheses <=
             WM_OCCLUSION_IDENTITY_MAX_HYPOTHESES &&
         request.reserved0 == 0U && request.reserved1 == 0U &&
         request.evidence_hash != 0U && request.request_id != 0U &&
         request.provenance_hash != 0U && request.sealing_identity != 0U &&
         request.world_frame_id != 0U && request.environment_snapshot_id != 0U &&
         request.prediction_epoch_id != 0U &&
         request.expected_prior_certificate_identity != 0U &&
         std::isfinite(request.reasoning_time_s) &&
         request.reasoning_time_s >= 0.0 &&
         std::isfinite(request.retention_cost_margin) &&
         request.retention_cost_margin >= 0.0;
}

}  // namespace

extern "C" uint32_t wm_update_occlusion_aware_identity_histories(
    const wm_occlusion_identity_request *request,
    wm_occlusion_identity_certificate *certificate,
    wm_occlusion_identity_summary *summary) {
  if (request == nullptr || certificate == nullptr || summary == nullptr) {
    return 1U;
  }
  if (overlaps(request, sizeof(*request), certificate, sizeof(*certificate)) ||
      overlaps(request, sizeof(*request), summary, sizeof(*summary)) ||
      overlaps(certificate, sizeof(*certificate), summary, sizeof(*summary))) {
    return 7U;
  }
  if (!valid_common_request(*request)) {
    return 1U;
  }

  const bool has_initial = request->initial_identity_certificate != nullptr;
  const bool has_occlusion = request->prior_occlusion_certificate != nullptr;
  if (has_initial == has_occlusion ||
      (request->update_mode == WM_OCCLUSION_IDENTITY_UPDATE_REACQUIRE &&
       !has_occlusion)) {
    return 1U;
  }
  if (has_initial) {
    const auto &prior = *request->initial_identity_certificate;
    if (prior.struct_size != sizeof(prior) ||
        prior.abi_version != WM_MULTISCAN_IDENTITY_ABI_VERSION ||
        prior.accepted != 1U || prior.status != WM_MULTISCAN_IDENTITY_COMPLETE ||
        prior.current_scan_sequence != request->prior_scan_sequence ||
        prior.hypothesis_count != request->prior_hypothesis_count ||
        prior.world_frame_id != request->world_frame_id ||
        prior.certificate_id != request->expected_prior_certificate_identity ||
        multiscan_certificate_identity(prior) != prior.certificate_id) {
      return 1U;
    }
  } else {
    const auto &prior = *request->prior_occlusion_certificate;
    if (prior.struct_size != sizeof(prior) ||
        prior.abi_version != WM_OCCLUSION_IDENTITY_ABI_VERSION ||
        prior.accepted != 1U || prior.status != kComplete ||
        prior.current_scan_sequence != request->prior_scan_sequence ||
        prior.hypothesis_count != request->prior_hypothesis_count ||
        prior.world_frame_id != request->world_frame_id ||
        prior.reasoning_time_s >= request->reasoning_time_s ||
        prior.certificate_id != request->expected_prior_certificate_identity ||
        occlusion_certificate_identity(prior) != prior.certificate_id) {
      return 1U;
    }
  }

  std::array<parent_view, WM_OCCLUSION_IDENTITY_MAX_HYPOTHESES> parents{};
  for (uint32_t index = 0; index < request->prior_hypothesis_count; ++index) {
    if (request->parent_hypothesis_ids[index] == 0U ||
        (has_initial && !load_multiscan_parent(
                            *request->initial_identity_certificate,
                            request->parent_hypothesis_ids[index], parents[index])) ||
        (has_occlusion && !load_occlusion_parent(
                              *request->prior_occlusion_certificate,
                              request->parent_hypothesis_ids[index], parents[index]))) {
      return 1U;
    }
    for (uint32_t earlier = 0; earlier < index; ++earlier) {
      if (parents[earlier].hypothesis_id == parents[index].hypothesis_id) {
        return 1U;
      }
    }
  }
  for (uint32_t index = request->prior_hypothesis_count;
       index < WM_OCCLUSION_IDENTITY_MAX_HYPOTHESES; ++index) {
    if (request->parent_hypothesis_ids[index] != 0U) {
      return 1U;
    }
  }

  wm_occlusion_identity_certificate result{};
  result.struct_size = sizeof(result);
  result.abi_version = WM_OCCLUSION_IDENTITY_ABI_VERSION;
  result.accepted = 1U;
  result.status = kComplete;
  result.update_mode = request->update_mode;
  result.prior_scan_sequence = request->prior_scan_sequence;
  result.current_scan_sequence = request->current_scan_sequence;
  result.evidence_hash = request->evidence_hash;
  result.request_id = request->request_id;
  result.provenance_hash = request->provenance_hash;
  result.world_frame_id = request->world_frame_id;
  result.environment_snapshot_id = request->environment_snapshot_id;
  result.prediction_epoch_id = request->prediction_epoch_id;
  result.prior_certificate_identity = request->expected_prior_certificate_identity;
  result.reasoning_time_s = request->reasoning_time_s;
  result.retention_cost_margin = request->retention_cost_margin;

  if (request->update_mode == WM_OCCLUSION_IDENTITY_UPDATE_MISSED) {
    if (request->association_branch_count != 0U) {
      return 1U;
    }
    uint32_t expected_track_count = 0U;
    for (uint32_t parent_index = 0;
         parent_index < request->prior_hypothesis_count; ++parent_index) {
      const auto &parent = parents[parent_index];
      auto &output = result.hypotheses[result.hypothesis_count++];
      output.struct_size = sizeof(output);
      output.abi_version = WM_OCCLUSION_IDENTITY_ABI_VERSION;
      output.depth = request->current_scan_sequence;
      output.pair_count = parent.pair_count;
      output.missed_scan_count = parent.missed_scan_count + 1U;
      output.parent_hypothesis_id = parent.hypothesis_id;
      output.root_hypothesis_id = parent.root_hypothesis_id;
      output.cumulative_cost = parent.cumulative_cost;
      std::memcpy(output.pairs, parent.pairs, sizeof(output.pairs));
      uint32_t aggregate_state = WM_OCCLUSION_IDENTITY_PREDICTED_ONLY;
      double last_fresh = request->reasoning_time_s;
      uint64_t evidence_ids[WM_TRACK_ASSOCIATION_MAX_ITEMS]{};
      for (uint32_t track_index = 0; track_index < parent.pair_count;
           ++track_index) {
        const uint32_t slot = parent_index * WM_TRACK_ASSOCIATION_MAX_ITEMS +
                              track_index;
        ++expected_track_count;
        if (request->track_requests[slot] == nullptr ||
            request->track_certificates[slot] == nullptr ||
            request->expected_track_request_identities[slot] == 0U ||
            request->expected_track_certificate_identities[slot] == 0U) {
          return 1U;
        }
        const auto &track_request = *request->track_requests[slot];
        if (track_request.observation_count != 0U || track_request.has_prior != 1U ||
            track_request.prior.entity_id != parent.pairs[track_index].entity_id ||
            track_request.prior.track_id != parent.pairs[track_index].track_id ||
            track_request.association_evidence_id != parent.evidence_identity ||
            track_request.world_frame_id != request->world_frame_id ||
            track_request.environment_snapshot_id !=
                request->environment_snapshot_id ||
            track_request.prediction_epoch_id != request->prediction_epoch_id ||
            track_request.reasoning_time_s != request->reasoning_time_s ||
            identity(&track_request, sizeof(track_request)) !=
                request->expected_track_request_identities[slot]) {
          return 1U;
        }
        if (has_occlusion && parent.state != WM_OCCLUSION_IDENTITY_RETIRED &&
            std::memcmp(&track_request.prior, &parent.tracks[track_index],
                        sizeof(track_request.prior)) != 0) {
          return 1U;
        }
        wm_multi_source_track_fusion_summary track_summary{};
        auto &track_certificate = result.track_certificates[slot];
        if (wm_fuse_and_persist_tracked_object_observations(
                &track_request, &track_certificate, &track_summary) != 0U ||
            track_certificate.certificate_id !=
                request->expected_track_certificate_identities[slot] ||
            std::memcmp(&track_certificate, request->track_certificates[slot],
                        sizeof(track_certificate)) != 0) {
          return 1U;
        }
        evidence_ids[track_index] = track_certificate.certificate_id;
        output.track_states[track_index] = track_certificate.track_state;
        output.tracks[track_index] = track_certificate.emitted_observation
                                         ? track_certificate.fused_observation
                                         : track_request.prior;
        last_fresh = std::min(last_fresh, track_request.prior_last_fresh_time_s);
        if (track_certificate.track_state == WM_FUSED_TRACK_RETIRED) {
          aggregate_state = WM_OCCLUSION_IDENTITY_RETIRED;
        } else if (track_certificate.track_state == WM_FUSED_TRACK_STALE &&
                   aggregate_state != WM_OCCLUSION_IDENTITY_RETIRED) {
          aggregate_state = WM_OCCLUSION_IDENTITY_STALE;
        }
      }
      output.state = aggregate_state;
      output.active = aggregate_state == WM_OCCLUSION_IDENTITY_RETIRED ? 0U : 1U;
      output.last_fresh_time_s = last_fresh;
      output.age_since_fresh_s = request->reasoning_time_s - last_fresh;
      output.evidence_identity = identity(evidence_ids, sizeof(evidence_ids));
      output.identity_history_id =
          make_history_id(parent.history_id, output.evidence_identity, *request,
                          output.state, 0U);
      output.hypothesis_id = make_hypothesis_id(
          output.parent_hypothesis_id, output.root_hypothesis_id,
          output.identity_history_id, *request);
      if (output.state == WM_OCCLUSION_IDENTITY_RETIRED) {
        ++result.retired_count;
      } else if (output.state == WM_OCCLUSION_IDENTITY_STALE) {
        ++result.stale_count;
        ++result.active_count;
      } else {
        ++result.predicted_count;
        ++result.active_count;
      }
    }
    if (request->track_evidence_count != expected_track_count) {
      return 1U;
    }
    result.generated_candidate_count = result.hypothesis_count;
    result.ambiguity_retained = result.active_count > 1U;
  } else {
    if (request->track_evidence_count != 0U ||
        request->association_branch_count != request->prior_hypothesis_count) {
      return 1U;
    }
    std::array<candidate, kMaximumCandidates> candidates{};
    uint32_t candidate_count = 0U;
    uint32_t ineligible_count = 0U;
    for (uint32_t parent_index = 0;
         parent_index < request->prior_hypothesis_count; ++parent_index) {
      const auto &parent = parents[parent_index];
      if (parent.state == WM_OCCLUSION_IDENTITY_RETIRED) {
        ++ineligible_count;
        continue;
      }
      if (request->association_requests[parent_index] == nullptr ||
          request->association_certificates[parent_index] == nullptr ||
          request->expected_association_request_identities[parent_index] == 0U ||
          request->expected_association_certificate_identities[parent_index] == 0U) {
        return 1U;
      }
      const auto &association_request =
          *request->association_requests[parent_index];
      if (association_request.track_count != parent.pair_count ||
          association_request.world_frame_id != request->world_frame_id ||
          association_request.environment_snapshot_id !=
              request->environment_snapshot_id ||
          association_request.prediction_epoch_id != request->prediction_epoch_id ||
          association_request.reasoning_time_s != request->reasoning_time_s ||
          identity(&association_request, sizeof(association_request)) !=
              request->expected_association_request_identities[parent_index]) {
        return 1U;
      }
      for (uint32_t track_index = 0; track_index < parent.pair_count;
           ++track_index) {
        if (std::memcmp(&association_request.tracks[track_index].predicted,
                        &parent.tracks[track_index],
                        sizeof(parent.tracks[track_index])) != 0) {
          return 1U;
        }
      }
      for (uint32_t detection_index = 0;
           detection_index < association_request.detection_count;
           ++detection_index) {
        if (association_request.detections[detection_index].timestamp_s !=
            request->reasoning_time_s) {
          return 1U;
        }
      }
      wm_track_association_summary association_summary{};
      auto &association_certificate =
          result.association_certificates[parent_index];
      if (wm_associate_structured_tracks(&association_request,
                                         &association_certificate,
                                         &association_summary) != 0U ||
          association_certificate.certificate_id !=
              request->expected_association_certificate_identities[parent_index] ||
          std::memcmp(&association_certificate,
                      request->association_certificates[parent_index],
                      sizeof(association_certificate)) != 0) {
        return 1U;
      }
      uint32_t mapping_count = 1U;
      if (association_certificate.result == WM_TRACK_ASSOCIATION_AMBIGUOUS) {
        mapping_count = 2U;
      } else if (association_certificate.result == WM_TRACK_ASSOCIATION_UNMATCHED ||
                 association_certificate.result ==
                     WM_TRACK_ASSOCIATION_IMPOSSIBLE) {
        mapping_count = 0U;
        ++ineligible_count;
      }
      for (uint32_t mapping_index = 0; mapping_index < mapping_count;
           ++mapping_index) {
        if (candidate_count >= kMaximumCandidates) {
          return 1U;
        }
        const auto *pairs = mapping_index == 0U
                                ? association_certificate.pairs
                                : association_certificate.runner_up_pairs;
        auto &output = candidates[candidate_count++].hypothesis;
        output.struct_size = sizeof(output);
        output.abi_version = WM_OCCLUSION_IDENTITY_ABI_VERSION;
        output.active = 1U;
        output.state = WM_OCCLUSION_IDENTITY_OBSERVED;
        output.depth = request->current_scan_sequence;
        output.pair_count = association_request.track_count;
        output.mapping_index = mapping_index;
        output.parent_hypothesis_id = parent.hypothesis_id;
        output.root_hypothesis_id = parent.root_hypothesis_id;
        output.evidence_identity = association_certificate.certificate_id;
        output.last_fresh_time_s = request->reasoning_time_s;
        output.cumulative_cost =
            parent.cumulative_cost +
            (mapping_index == 0U ? association_certificate.best_cost
                                 : association_certificate.runner_up_cost);
        std::memcpy(output.pairs, pairs, sizeof(output.pairs));
        for (uint32_t track_index = 0; track_index < output.pair_count;
             ++track_index) {
          output.tracks[track_index] =
              observed_track(association_request, pairs[track_index]);
          output.track_states[track_index] = WM_FUSED_TRACK_UPDATED;
        }
        output.identity_history_id = make_history_id(
            parent.history_id, output.evidence_identity, *request, output.state,
            mapping_index);
        output.hypothesis_id = make_hypothesis_id(
            output.parent_hypothesis_id, output.root_hypothesis_id,
            output.identity_history_id, *request);
      }
    }
    if (candidate_count == 0U) {
      return 1U;
    }
    std::sort(candidates.begin(), candidates.begin() + candidate_count,
              candidate_less);
    const double cutoff = candidates[0].hypothesis.cumulative_cost +
                          request->retention_cost_margin;
    uint32_t retained_count = 0U;
    while (retained_count < candidate_count &&
           candidates[retained_count].hypothesis.cumulative_cost <= cutoff) {
      ++retained_count;
    }
    if (retained_count > request->maximum_retained_hypotheses) {
      return 1U;
    }
    result.hypothesis_count = retained_count;
    result.active_count = retained_count;
    result.generated_candidate_count = candidate_count;
    result.pruned_candidate_count =
        candidate_count - retained_count + ineligible_count;
    result.ambiguity_retained = retained_count > 1U;
    result.fresh_observation_used = 1U;
    for (uint32_t index = 0; index < retained_count; ++index) {
      result.hypotheses[index] = candidates[index].hypothesis;
    }
  }

  for (uint32_t index = 0; index < WM_OCCLUSION_IDENTITY_MAX_TRACK_RESULTS;
       ++index) {
    const bool used = request->update_mode == WM_OCCLUSION_IDENTITY_UPDATE_MISSED &&
                      request->track_requests[index] != nullptr;
    if (!used &&
        (request->expected_track_request_identities[index] != 0U ||
         request->expected_track_certificate_identities[index] != 0U ||
         request->track_requests[index] != nullptr ||
         request->track_certificates[index] != nullptr)) {
      return 1U;
    }
  }
  for (uint32_t index = 0; index < WM_OCCLUSION_IDENTITY_MAX_HYPOTHESES;
       ++index) {
    const bool used = request->update_mode ==
                          WM_OCCLUSION_IDENTITY_UPDATE_REACQUIRE &&
                      index < request->association_branch_count &&
                      parents[index].state != WM_OCCLUSION_IDENTITY_RETIRED;
    if (!used &&
        (request->expected_association_request_identities[index] != 0U ||
         request->expected_association_certificate_identities[index] != 0U ||
         request->association_requests[index] != nullptr ||
         request->association_certificates[index] != nullptr)) {
      return 1U;
    }
  }

  result.input_content_identity = request_identity(*request);
  result.certificate_id = occlusion_certificate_identity(result);
  wm_occlusion_identity_summary result_summary{};
  result_summary.struct_size = sizeof(result_summary);
  result_summary.abi_version = WM_OCCLUSION_IDENTITY_ABI_VERSION;
  result_summary.status = kComplete;
  result_summary.accepted = 1U;
  result_summary.update_mode = result.update_mode;
  result_summary.current_scan_sequence = result.current_scan_sequence;
  result_summary.hypothesis_count = result.hypothesis_count;
  result_summary.active_count = result.active_count;
  result_summary.predicted_count = result.predicted_count;
  result_summary.stale_count = result.stale_count;
  result_summary.retired_count = result.retired_count;
  result_summary.ambiguity_retained = result.ambiguity_retained;
  result_summary.request_id = result.request_id;
  result_summary.certificate_id = result.certificate_id;
  *certificate = result;
  *summary = result_summary;
  return 0U;
}
