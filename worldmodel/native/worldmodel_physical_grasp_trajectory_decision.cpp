#include "worldmodel_physical_grasp_trajectory_decision.h"
#include "worldmodel_certificate_arena.h"

#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>

namespace {
constexpr uint32_t invalid = 1, alias = 7;
uint64_t id(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool overlaps(const void *a, size_t an, const void *b, size_t bn) {
  if (!a || !b || !an || !bn) return false;
  const auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y ? y - x < an : x - y < bn;
}
bool secondary_better(double utilization, double dissipation, uint32_t priority,
                      double best_utilization, double best_dissipation,
                      uint32_t best_priority) {
  if (utilization < best_utilization) return true;
  if (utilization > best_utilization) return false;
  if (dissipation < best_dissipation) return true;
  if (dissipation > best_dissipation) return false;
  return priority < best_priority;
}
struct certificate_material {
  uint64_t input;
  uint32_t count, viable, selected_index, selected_priority;
  uint64_t selected_candidate, selected_trajectory;
  double selected_score, selected_utilization, selected_dissipation;
  uint64_t analysis_ids[WM_PHYSICAL_GRASP_TRAJECTORY_MAX_CANDIDATES];
};
}

extern "C" uint32_t wm_decide_physical_grasp_trajectory(
    const wm_physical_grasp_trajectory_decision_request *q,
    wm_physical_grasp_trajectory_decision_certificate *certificate,
    wm_physical_grasp_trajectory_decision_summary *summary) {
  if (!q || !certificate || !summary) return invalid;
  if (overlaps(q, sizeof(*q), certificate, sizeof(*certificate)) ||
      overlaps(q, sizeof(*q), summary, sizeof(*summary)) ||
      overlaps(certificate, sizeof(*certificate), summary, sizeof(*summary))) return alias;
  if (q->struct_size != sizeof(*q) || q->abi_version != 243 || q->recommendation_only != 1 ||
      q->candidate_count < 2 || q->candidate_count > WM_PHYSICAL_GRASP_TRAJECTORY_MAX_CANDIDATES ||
      q->reserved0 || q->reserved1 || q->reserved2 || q->reserved3 ||
      !q->evidence_hash || !q->decision_request_id || !q->provenance_hash || !q->sealing_identity ||
      !std::isfinite(q->goal_weight) || q->goal_weight < 0 ||
      !std::isfinite(q->utilization_weight) || q->utilization_weight < 0 ||
      !std::isfinite(q->dissipation_weight) || q->dissipation_weight < 0 ||
      (q->goal_weight == 0 && q->utilization_weight == 0 && q->dissipation_weight == 0) ||
      !std::isfinite(q->energy_reference_j) || q->energy_reference_j <= 0 ||
      !std::isfinite(q->cost_tie_tolerance) || q->cost_tie_tolerance < 0) return invalid;
  for (uint32_t i = 0; i < q->candidate_count; ++i) {
    const auto &c = q->candidates[i];
    if (!c.priority || c.reserved0 || c.reserved1 || c.reserved2 || !c.candidate_id ||
        !c.expected_trajectory_request_identity || !std::isfinite(c.normalized_goal_cost) ||
        c.normalized_goal_cost < 0 || c.expected_trajectory_request_identity !=
            id(&c.trajectory_request, sizeof(c.trajectory_request))) return invalid;
    for (uint32_t j = 0; j < i; ++j)
      if (c.candidate_id == q->candidates[j].candidate_id || c.priority == q->candidates[j].priority)
        return invalid;
  }

  wm_physical_grasp_trajectory_decision_certificate out{};
  out.struct_size = sizeof(out); out.abi_version = 243; out.accepted = 1;
  out.status = WM_PHYSICAL_GRASP_TRAJECTORY_DECISION_COMPLETE;
  out.candidate_count = q->candidate_count; out.bounded_supplied_candidates_only = 1;
  out.evidence_hash = q->evidence_hash; out.decision_request_id = q->decision_request_id;
  out.provenance_hash = q->provenance_hash; out.input_content_identity = id(q, sizeof(*q));
  uint32_t best = UINT32_MAX;
  double minimum_score = std::numeric_limits<double>::max();
  double best_score = std::numeric_limits<double>::max();
  double best_utilization = std::numeric_limits<double>::max();
  double best_dissipation = std::numeric_limits<double>::max();
  uint32_t best_priority = std::numeric_limits<uint32_t>::max();
  for (uint32_t i = 0; i < q->candidate_count; ++i) {
    wm_multicontact_grasp_trajectory_summary analysis_summary{};
    if (wm_analyze_multicontact_grasp_trajectory(&q->candidates[i].trajectory_request,
        &out.trajectory_analyses[i], &analysis_summary) != 0) return invalid;
    const auto &analysis = out.trajectory_analyses[i];
    if (!analysis.accepted || analysis.trajectory_request_id !=
            q->candidates[i].trajectory_request.trajectory_request_id ||
        analysis.input_content_identity != q->candidates[i].expected_trajectory_request_identity ||
        analysis.base_template_identity !=
            q->candidates[i].trajectory_request.expected_base_template_identity ||
        analysis_summary.trajectory_certificate_id != analysis.trajectory_certificate_id)
      return invalid;
    out.candidate_viable[i] = analysis.trajectory_viable;
    out.candidate_peak_utilizations[i] = analysis_summary.peak_utilization;
    out.candidate_dissipations_j[i] = analysis_summary.total_dissipation_j;
    if (!analysis.trajectory_viable) {
      out.candidate_scores[i] = std::numeric_limits<double>::max();
      continue;
    }
    ++out.viable_candidate_count;
    const double score = q->goal_weight * q->candidates[i].normalized_goal_cost +
        q->utilization_weight * analysis_summary.peak_utilization +
        q->dissipation_weight * analysis_summary.total_dissipation_j / q->energy_reference_j;
    if (!std::isfinite(score)) return invalid;
    out.candidate_scores[i] = score;
    if (score < minimum_score) minimum_score = score;
  }
  for (uint32_t i = 0; i < q->candidate_count; ++i) {
    if (!out.candidate_viable[i] ||
        out.candidate_scores[i] > minimum_score + q->cost_tie_tolerance) continue;
    const double utilization = out.candidate_peak_utilizations[i];
    const double dissipation = out.candidate_dissipations_j[i];
    const uint32_t priority = q->candidates[i].priority;
    if (best == UINT32_MAX || secondary_better(utilization, dissipation, priority,
        best_utilization, best_dissipation, best_priority)) {
      best = i; best_score = out.candidate_scores[i]; best_utilization = utilization;
      best_dissipation = dissipation; best_priority = priority;
    }
  }
  if (best == UINT32_MAX) {
    out.abstained = 1;
  } else {
    out.recommendation_emitted = 1; out.selected_candidate_index = best + 1;
    out.selected_priority = q->candidates[best].priority;
    out.selected_candidate_id = q->candidates[best].candidate_id;
    out.selected_trajectory_certificate_id = out.trajectory_analyses[best].trajectory_certificate_id;
  }
  certificate_material cm{}; cm.input = out.input_content_identity; cm.count = q->candidate_count;
  cm.viable = out.viable_candidate_count; cm.selected_index = out.selected_candidate_index;
  cm.selected_priority = out.selected_priority; cm.selected_candidate = out.selected_candidate_id;
  cm.selected_trajectory = out.selected_trajectory_certificate_id;
  cm.selected_score = best == UINT32_MAX ? 0 : best_score;
  cm.selected_utilization = best == UINT32_MAX ? 0 : best_utilization;
  cm.selected_dissipation = best == UINT32_MAX ? 0 : best_dissipation;
  for (uint32_t i = 0; i < q->candidate_count; ++i)
    cm.analysis_ids[i] = out.trajectory_analyses[i].trajectory_certificate_id;
  out.decision_certificate_id = id(&cm, sizeof(cm));
  wm_physical_grasp_trajectory_decision_summary brief{};
  brief.struct_size = sizeof(brief); brief.abi_version = 243; brief.status = out.status;
  brief.accepted = 1; brief.candidate_count = q->candidate_count;
  brief.viable_candidate_count = out.viable_candidate_count;
  brief.recommendation_emitted = out.recommendation_emitted; brief.abstained = out.abstained;
  brief.selected_candidate_index = out.selected_candidate_index;
  brief.selected_priority = out.selected_priority; brief.decision_request_id = q->decision_request_id;
  brief.decision_certificate_id = out.decision_certificate_id;
  brief.selected_candidate_id = out.selected_candidate_id;
  brief.selected_trajectory_certificate_id = out.selected_trajectory_certificate_id;
  if (best != UINT32_MAX) {
    brief.selected_score = best_score; brief.selected_peak_utilization = best_utilization;
    brief.selected_dissipation_j = best_dissipation;
  }
  *certificate = out; *summary = brief; return 0;
}
