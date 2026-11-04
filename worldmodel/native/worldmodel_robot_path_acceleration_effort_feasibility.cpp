#include "worldmodel_robot_path_acceleration_effort_feasibility.h"
#include "worldmodel_certificate_arena.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>

namespace {
constexpr uint32_t invalid = 1, alias = 7;
uint64_t content_id(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y ? y - x < an : x - y < bn;
}
bool all_zero(const void *p, size_t n) {
  const auto *b = static_cast<const unsigned char *>(p);
  for (size_t i = 0; i < n; ++i) if (b[i]) return false;
  return true;
}
double shape(double u) { return u*u*u*(10.0+u*(-15.0+6.0*u)); }
double dshape(double u) { return 30.0*u*u*(1.0-u)*(1.0-u); }
double ddshape(double u) { return 60.0*u-180.0*u*u+120.0*u*u*u; }
struct certificate_material {
  uint64_t input, collision, model, selected;
  uint32_t feasible, infeasible, unresolved, choice;
  double duration, score;
};
}

extern "C" uint32_t wm_evaluate_robot_path_acceleration_effort(
    const wm_robot_path_acceleration_effort_request *q,
    wm_robot_path_acceleration_effort_certificate *out,
    wm_robot_path_acceleration_effort_summary *summary) {
  if (!q || !out || !summary || !q->collision_request || !q->collision_certificate)
    return invalid;
  if (overlap(q,sizeof(*q),out,sizeof(*out)) ||
      overlap(q,sizeof(*q),summary,sizeof(*summary)) ||
      overlap(out,sizeof(*out),summary,sizeof(*summary)) ||
      overlap(q->collision_request,sizeof(*q->collision_request),out,sizeof(*out)) ||
      overlap(q->collision_certificate,sizeof(*q->collision_certificate),out,sizeof(*out)))
    return alias;
  if (q->struct_size != sizeof(*q) || q->abi_version != 248 ||
      q->analysis_only != 1 || !q->revision || q->candidate_count < 2 ||
      q->candidate_count > WM_PHYSICAL_GRASP_TRAJECTORY_MAX_CANDIDATES ||
      !q->joint_count || q->joint_count > WM_ROBOT_GRASP_MAX_JOINTS ||
      q->body_count != q->joint_count || q->sample_count < 3 ||
      q->sample_count > WM_ROBOT_PATH_DYNAMIC_MAX_SAMPLES ||
      q->continuous_effort_bounds_provided > 1 || q->reserved0 || q->reserved1 ||
      q->reserved2 || !q->evidence_hash || !q->dynamic_request_id ||
      !q->provenance_hash || !q->sealing_identity || !q->robot_id ||
      !q->embodiment_id || !q->dynamics_model_id ||
      !q->expected_collision_request_identity ||
      q->expected_collision_certificate_identity !=
          content_id(q->collision_certificate,sizeof(*q->collision_certificate)))
    return invalid;

  wm_swept_robot_environment_collision_certificate cc{};
  wm_swept_robot_environment_collision_summary cs{};
  if (wm_evaluate_swept_robot_environment_collision(q->collision_request,&cc,&cs) ||
      std::memcmp(&cc,q->collision_certificate,sizeof(cc))) return invalid;
  const auto &cr = *q->collision_request;
  const auto &p = *cr.path_request;
  if (q->expected_collision_request_identity != cc.input_content_identity ||
      q->revision != cr.revision || q->candidate_count != cr.candidate_count ||
      q->joint_count != p.joint_count || q->robot_id != cr.robot_id ||
      q->embodiment_id != cr.embodiment_id) return invalid;

  for (uint32_t j=0;j<WM_ROBOT_GRASP_MAX_JOINTS;++j) {
    if (j>=q->joint_count) {
      if (!all_zero(&q->bodies[j],sizeof(q->bodies[j])) ||
          q->maximum_joint_acceleration[j] || q->positive_joint_effort_limit[j] ||
          q->negative_joint_effort_limit[j] || q->continuous_effort_remainder_bound[j])
        return invalid;
      continue;
    }
    if (q->bodies[j].joint_id != p.joint_column_ids[j] ||
        !std::isfinite(q->maximum_joint_acceleration[j]) ||
        q->maximum_joint_acceleration[j] <= 0 ||
        !std::isfinite(q->positive_joint_effort_limit[j]) ||
        q->positive_joint_effort_limit[j] <= 0 ||
        !std::isfinite(q->negative_joint_effort_limit[j]) ||
        q->negative_joint_effort_limit[j] <= 0 ||
        !std::isfinite(q->continuous_effort_remainder_bound[j]) ||
        q->continuous_effort_remainder_bound[j] < 0) return invalid;
  }

  wm_robot_path_acceleration_effort_certificate z{};
  z.struct_size=sizeof(z); z.abi_version=248; z.accepted=1; z.status=1;
  z.candidate_count=q->candidate_count; z.evidence_hash=q->evidence_hash;
  z.dynamic_request_id=q->dynamic_request_id; z.provenance_hash=q->provenance_hash;
  z.robot_id=q->robot_id; z.embodiment_id=q->embodiment_id;
  z.dynamics_model_id=q->dynamics_model_id;
  z.collision_request_identity=q->expected_collision_request_identity;
  z.collision_certificate_identity=q->expected_collision_certificate_identity;
  auto material=*q; material.collision_request=nullptr; material.collision_certificate=nullptr;
  z.input_content_identity=content_id(&material,sizeof(material));
  const double peak_ddshape = 10.0/std::sqrt(3.0);

  for (uint32_t k=0;k<q->candidate_count;++k) {
    auto &r=z.candidates[k]; r.candidate_index=k; r.candidate_id=cc.candidates[k].candidate_id;
    r.collision_free=cc.candidates[k].collision_free; r.duration_s=cc.candidates[k].duration_s;
    if (!r.collision_free || !q->continuous_effort_bounds_provided) {
      r.status=WM_ROBOT_PATH_DYNAMIC_UNRESOLVED; ++z.unresolved_candidate_count; continue;
    }
    bool path_law=true, accel_ok=true, effort_ok=true;
    for (uint32_t j=0;j<q->joint_count;++j) {
      const double q0=p.joint_positions[k][0][j], q1=p.joint_positions[k][p.node_count-1][j];
      for (uint32_t n=0;n<p.node_count;++n) {
        const double expected=q0+(q1-q0)*shape(double(n)/double(p.node_count-1));
        if (std::fabs(expected-p.joint_positions[k][n][j]) > 1e-9) path_law=false;
      }
      const double ratio=std::fabs(q1-q0)*peak_ddshape/
                         (r.duration_s*r.duration_s*q->maximum_joint_acceleration[j]);
      r.maximum_acceleration_ratio=std::max(r.maximum_acceleration_ratio,ratio);
      if (ratio>1) { accel_ok=false; if(!r.first_failed_joint_index){r.first_failed_joint_index=j+1;r.limiting_joint_id=p.joint_column_ids[j];} }
    }
    if (!path_law) { r.status=WM_ROBOT_PATH_DYNAMIC_UNRESOLVED; ++z.unresolved_candidate_count; continue; }
    for (uint32_t s=0;s<q->sample_count;++s) {
      const double u=double(s)/double(q->sample_count-1), t=u*r.duration_s;
      wm_joint_dynamics_state state[WM_ROBOT_GRASP_MAX_JOINTS]{};
      for (uint32_t j=0;j<q->joint_count;++j) {
        const double q0=p.joint_positions[k][0][j], delta=p.joint_positions[k][p.node_count-1][j]-q0;
        auto &x=state[j]; x.struct_size=sizeof(x); x.abi_version=9;
        x.joint_id=p.joint_column_ids[j]; x.position=q0+delta*shape(u);
        x.velocity=delta*dshape(u)/r.duration_s;
        x.acceleration=delta*ddshape(u)/(r.duration_s*r.duration_s);
        x.coordinate_unit=p.joints[j].coordinate_unit; x.time_unit=3;
      }
      wm_joint_effort_result efforts[WM_ROBOT_GRASP_MAX_JOINTS]{};
      wm_inverse_dynamics_summary ds{};
      if (wm_evaluate_inverse_dynamics(&q->dynamics_config,q->bodies,q->body_count,
            state,q->joint_count,nullptr,0,efforts,q->joint_count,&ds)) return invalid;
      ++r.evaluated_samples;
      for (uint32_t j=0;j<q->joint_count;++j) {
        int e=-1; for(uint32_t x=0;x<q->joint_count;++x) if(efforts[x].joint_id==p.joint_column_ids[j]) e=static_cast<int>(x);
        if(e<0) return invalid;
        const double tau=efforts[e].required_effort, rem=q->continuous_effort_remainder_bound[j];
        const double positive_ratio=std::max(0.0,tau+rem)/q->positive_joint_effort_limit[j];
        const double negative_ratio=std::max(0.0,-tau+rem)/q->negative_joint_effort_limit[j];
        const bool positive_limiting=positive_ratio>=negative_ratio;
        const double ratio=positive_limiting?positive_ratio:negative_ratio;
        const double bound=positive_limiting?q->positive_joint_effort_limit[j]:q->negative_joint_effort_limit[j];
        if(ratio>r.maximum_effort_ratio){r.maximum_effort_ratio=ratio;r.limiting_required_effort=tau;r.limiting_effort_bound=bound;r.limiting_joint_id=p.joint_column_ids[j];}
        if(ratio>1){effort_ok=false;if(!r.first_failed_sample_index){r.first_failed_sample_index=s+1;r.first_failed_joint_index=j+1;}}
      }
      (void)t;
    }
    r.acceleration_feasible=accel_ok; r.effort_feasible=effort_ok;
    if(accel_ok&&effort_ok){r.status=WM_ROBOT_PATH_DYNAMIC_FEASIBLE;r.dynamically_feasible=1;++z.dynamically_feasible_candidate_count;}
    else {r.status=WM_ROBOT_PATH_DYNAMIC_INFEASIBLE;++z.dynamically_infeasible_candidate_count;}
  }
  if(z.dynamically_feasible_candidate_count){
    const auto &vc=*p.velocity_certificate; const auto &sc=*p.velocity_request->synthesis_certificate;
    double best=std::numeric_limits<double>::infinity();
    for(uint32_t k=0;k<q->candidate_count;++k)if(z.candidates[k].dynamically_feasible)best=std::min(best,vc.candidate_scores[k]);
    uint32_t choice=UINT32_MAX;
    for(uint32_t k=0;k<q->candidate_count;++k)if(z.candidates[k].dynamically_feasible&&vc.candidate_scores[k]<=best+p.velocity_request->synthesis_request->cost_tie_tolerance){
      if(choice==UINT32_MAX||sc.decision_certificate.candidate_peak_utilizations[k]<sc.decision_certificate.candidate_peak_utilizations[choice]||
        (sc.decision_certificate.candidate_peak_utilizations[k]==sc.decision_certificate.candidate_peak_utilizations[choice]&&sc.generated_decision_request.candidates[k].priority<sc.generated_decision_request.candidates[choice].priority))choice=k;
    }
    z.recommendation_emitted=1;z.selected_candidate_index=choice+1;z.selected_candidate_id=z.candidates[choice].candidate_id;
    z.selected_duration_s=z.candidates[choice].duration_s;z.selected_score=vc.candidate_scores[choice];
    z.continuous_acceleration_feasibility_proven=1;z.continuous_effort_feasibility_proven=1;z.collision_free=1;
  } else z.abstained=1;
  certificate_material cm{z.input_content_identity,z.collision_certificate_identity,z.dynamics_model_id,z.selected_candidate_id,
    z.dynamically_feasible_candidate_count,z.dynamically_infeasible_candidate_count,z.unresolved_candidate_count,z.selected_candidate_index,z.selected_duration_s,z.selected_score};
  z.dynamic_certificate_id=content_id(&cm,sizeof(cm));
  wm_robot_path_acceleration_effort_summary s{};s.struct_size=sizeof(s);s.abi_version=248;s.status=1;s.accepted=1;
  s.candidate_count=z.candidate_count;s.dynamically_feasible_candidate_count=z.dynamically_feasible_candidate_count;
  s.dynamically_infeasible_candidate_count=z.dynamically_infeasible_candidate_count;s.unresolved_candidate_count=z.unresolved_candidate_count;
  s.recommendation_emitted=z.recommendation_emitted;s.abstained=z.abstained;s.selected_candidate_index=z.selected_candidate_index;
  s.dynamic_request_id=z.dynamic_request_id;s.dynamic_certificate_id=z.dynamic_certificate_id;s.robot_id=z.robot_id;s.embodiment_id=z.embodiment_id;
  s.selected_candidate_id=z.selected_candidate_id;s.selected_duration_s=z.selected_duration_s;s.selected_score=z.selected_score;
  *out=z;*summary=s;return 0;
}
