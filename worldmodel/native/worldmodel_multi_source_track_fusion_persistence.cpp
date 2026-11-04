#include "worldmodel_multi_source_track_fusion_persistence.h"
#include "worldmodel_certificate_arena.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>

namespace {
constexpr uint32_t invalid=1,alias=7;
uint64_t cid(const void*p,size_t n){return wm_certificate_content_id(static_cast<const unsigned char*>(p),n);}
bool overlap(const void*a,size_t an,const void*b,size_t bn){const auto x=reinterpret_cast<uintptr_t>(a),y=reinterpret_cast<uintptr_t>(b);return x<y?y-x<an:x-y<bn;}
bool zero(const void*p,size_t n){const auto*b=static_cast<const unsigned char*>(p);for(size_t i=0;i<n;++i)if(b[i])return false;return true;}
bool finite9(const double*a){for(int i=0;i<9;++i)if(!std::isfinite(a[i]))return false;return true;}
bool symmetric(const double*a){return finite9(a)&&std::fabs(a[1]-a[3])<=1e-12&&std::fabs(a[2]-a[6])<=1e-12&&std::fabs(a[5]-a[7])<=1e-12;}
bool invert3(const double*a,double floor,double*out){
 double m[9];for(int i=0;i<9;++i)m[i]=a[i];m[0]+=floor;m[4]+=floor;m[8]+=floor;
 const double d=m[0]*(m[4]*m[8]-m[5]*m[7])-m[1]*(m[3]*m[8]-m[5]*m[6])+m[2]*(m[3]*m[7]-m[4]*m[6]);
 if(!std::isfinite(d)||d<=0)return false;
 out[0]=(m[4]*m[8]-m[5]*m[7])/d;out[1]=(m[2]*m[7]-m[1]*m[8])/d;out[2]=(m[1]*m[5]-m[2]*m[4])/d;
 out[3]=(m[5]*m[6]-m[3]*m[8])/d;out[4]=(m[0]*m[8]-m[2]*m[6])/d;out[5]=(m[2]*m[3]-m[0]*m[5])/d;
 out[6]=(m[3]*m[7]-m[4]*m[6])/d;out[7]=(m[1]*m[6]-m[0]*m[7])/d;out[8]=(m[0]*m[4]-m[1]*m[3])/d;return true;
}
void mulv(const double*a,const double*x,double y[3]){for(int i=0;i<3;++i)y[i]=a[3*i]*x[0]+a[3*i+1]*x[1]+a[3*i+2]*x[2];}
bool psd(const double*a,double floor){if(!symmetric(a)||a[0]<-floor||a[4]<-floor||a[8]<-floor||a[0]*a[4]-a[1]*a[3]<-floor||a[0]*a[8]-a[2]*a[6]<-floor||a[4]*a[8]-a[5]*a[7]<-floor)return false;const double d=a[0]*(a[4]*a[8]-a[5]*a[7])-a[1]*(a[3]*a[8]-a[5]*a[6])+a[2]*(a[3]*a[7]-a[4]*a[6]);if(d<-floor)return false;double inv[9];return invert3(a,floor,inv);}
bool valid_observation(const wm_tracked_object_observation&o,const wm_multi_source_track_fusion_request&q){
 if(o.struct_size!=sizeof(o)||o.abi_version!=252||o.position_unit!=1||o.time_unit!=3||o.velocity_unit!=6||o.covariance_semantics!=1||o.reserved0||o.reserved1||!o.observation_id||!o.entity_id||!o.track_id||!o.source_id||o.world_frame_id!=q.world_frame_id||!o.association_lineage_id||!o.uncertainty_lineage_id||!std::isfinite(o.timestamp_s)||o.timestamp_s<0||o.timestamp_s>q.reasoning_time_s||q.reasoning_time_s-o.timestamp_s>q.maximum_observation_age_s||!std::isfinite(o.physical_radius_m)||o.physical_radius_m<0||!std::isfinite(o.confidence_multiplier)||o.confidence_multiplier<0||!std::isfinite(o.initial_model_residual_m)||o.initial_model_residual_m<0||!std::isfinite(o.model_residual_growth_m_s)||o.model_residual_growth_m_s<0||!std::isfinite(o.required_clearance_m)||o.required_clearance_m<0||!psd(o.position_covariance_m2,q.covariance_floor)||!psd(o.velocity_covariance_m2_s2,q.covariance_floor))return false;
 for(double x:o.center_world_m)if(!std::isfinite(x))return false;for(double x:o.velocity_world_m_s)if(!std::isfinite(x))return false;return true;
}
bool fuse_cov(const double cov[][9],const double values[][3],uint32_t n,double floor,double scale,double out_cov[9],double out_mean[3],double&max_disagreement){
 double info[9]{},rhs[3]{};const double w=1.0/static_cast<double>(n);
 for(uint32_t k=0;k<n;++k){double inv[9],iv[3];if(!invert3(cov[k],floor,inv))return false;for(int j=0;j<9;++j)info[j]+=w*inv[j];mulv(inv,values[k],iv);for(int j=0;j<3;++j)rhs[j]+=w*iv[j];}
 if(!invert3(info,0.0,out_cov))return false;mulv(out_cov,rhs,out_mean);max_disagreement=0;
 for(uint32_t k=0;k<n;++k){double d[3];double n2=0;for(int j=0;j<3;++j){d[j]=values[k][j]-out_mean[j];n2+=d[j]*d[j];}max_disagreement=std::max(max_disagreement,std::sqrt(n2));for(int i=0;i<3;++i)for(int j=0;j<3;++j)out_cov[3*i+j]+=scale*w*d[i]*d[j];}
 for(int i=0;i<3;++i)out_cov[3*i+i]=std::max(out_cov[3*i+i],floor);return true;
}
struct material{uint64_t input,epoch,association;uint32_t state,sources;};
}

extern "C" uint32_t wm_fuse_and_persist_tracked_object_observations(const wm_multi_source_track_fusion_request*q,wm_multi_source_track_fusion_certificate*out,wm_multi_source_track_fusion_summary*sum){
 if(!q||!out||!sum)return invalid;if(overlap(q,sizeof(*q),out,sizeof(*out))||overlap(q,sizeof(*q),sum,sizeof(*sum))||overlap(out,sizeof(*out),sum,sizeof(*sum)))return alias;
 if(q->struct_size!=sizeof(*q)||q->abi_version!=253||q->analysis_only!=1||!q->revision||q->observation_count>8||q->has_prior>1||q->reserved0||q->reserved1||(!q->observation_count&&!q->has_prior)||!q->evidence_hash||!q->request_id||!q->provenance_hash||!q->sealing_identity||!q->world_frame_id||!q->environment_snapshot_id||!q->prediction_epoch_id||!q->association_evidence_id||!std::isfinite(q->reasoning_time_s)||q->reasoning_time_s<0||!std::isfinite(q->maximum_observation_age_s)||q->maximum_observation_age_s<0||!std::isfinite(q->maximum_dropout_age_s)||q->maximum_dropout_age_s<0||!std::isfinite(q->retirement_age_s)||q->retirement_age_s<q->maximum_dropout_age_s||!std::isfinite(q->covariance_floor)||q->covariance_floor<=0||!std::isfinite(q->disagreement_scale)||q->disagreement_scale<1)return invalid;
 wm_multi_source_track_fusion_certificate z{};z.struct_size=sizeof(z);z.abi_version=253;z.accepted=1;z.status=1;z.source_count=q->observation_count;z.evidence_hash=q->evidence_hash;z.request_id=q->request_id;z.provenance_hash=q->provenance_hash;z.association_evidence_id=q->association_evidence_id;z.world_frame_id=q->world_frame_id;z.environment_snapshot_id=q->environment_snapshot_id;z.prediction_epoch_id=q->prediction_epoch_id;z.input_content_identity=cid(q,sizeof(*q));
 wm_tracked_object_observation fused{};
 if(q->observation_count){
  if(q->has_prior||!zero(&q->prior,sizeof(q->prior))||q->prior_last_fresh_time_s!=0)return invalid;
  double pc[8][9]{},vc[8][9]{},pv[8][3]{},vv[8][3]{};const auto&base=q->observations[0];
  for(uint32_t k=0;k<8;++k){const auto&o=q->observations[k];if(k>=q->observation_count){if(!zero(&o,sizeof(o)))return invalid;continue;}if(!valid_observation(o,*q)||o.entity_id!=base.entity_id||o.track_id!=base.track_id||o.association_lineage_id!=base.association_lineage_id||o.uncertainty_lineage_id!=base.uncertainty_lineage_id)return invalid;for(uint32_t j=0;j<k;++j)if(q->observations[j].source_id==o.source_id||q->observations[j].observation_id==o.observation_id)return invalid;const double dt=q->reasoning_time_s-o.timestamp_s;for(int i=0;i<3;++i){pv[k][i]=o.center_world_m[i]+dt*o.velocity_world_m_s[i];vv[k][i]=o.velocity_world_m_s[i];}for(int i=0;i<9;++i){pc[k][i]=o.position_covariance_m2[i]+dt*dt*o.velocity_covariance_m2_s2[i];vc[k][i]=o.velocity_covariance_m2_s2[i];}const double position_trace=std::max(0.0,o.position_covariance_m2[0]+o.position_covariance_m2[4]+o.position_covariance_m2[8]);const double velocity_trace=std::max(0.0,o.velocity_covariance_m2_s2[0]+o.velocity_covariance_m2_s2[4]+o.velocity_covariance_m2_s2[8]);const double cross=2*dt*std::sqrt(position_trace*velocity_trace);for(int i=0;i<3;++i)pc[k][3*i+i]+=cross;}
  double velocity_disagreement=0;if(!fuse_cov(pc,pv,q->observation_count,q->covariance_floor,q->disagreement_scale,fused.position_covariance_m2,fused.center_world_m,z.maximum_source_disagreement_m)||!fuse_cov(vc,vv,q->observation_count,q->covariance_floor,q->disagreement_scale,fused.velocity_covariance_m2_s2,fused.velocity_world_m_s,velocity_disagreement))return invalid;
  fused=base;fused.timestamp_s=q->reasoning_time_s;for(int i=0;i<3;++i){fused.center_world_m[i]=pv[0][i];fused.velocity_world_m_s[i]=vv[0][i];}double dummy=0;if(!fuse_cov(pc,pv,q->observation_count,q->covariance_floor,q->disagreement_scale,fused.position_covariance_m2,fused.center_world_m,z.maximum_source_disagreement_m)||!fuse_cov(vc,vv,q->observation_count,q->covariance_floor,q->disagreement_scale,fused.velocity_covariance_m2_s2,fused.velocity_world_m_s,dummy))return invalid;
  fused.observation_id=cid(q->observations,sizeof(q->observations));fused.source_id=q->request_id;fused.physical_radius_m=0;fused.required_clearance_m=0;fused.confidence_multiplier=1;fused.initial_model_residual_m=0;fused.model_residual_growth_m_s=0;for(uint32_t k=0;k<q->observation_count;++k){fused.physical_radius_m=std::max(fused.physical_radius_m,q->observations[k].physical_radius_m);fused.required_clearance_m=std::max(fused.required_clearance_m,q->observations[k].required_clearance_m);fused.initial_model_residual_m=std::max(fused.initial_model_residual_m,q->observations[k].initial_model_residual_m);fused.model_residual_growth_m_s=std::max(fused.model_residual_growth_m_s,q->observations[k].model_residual_growth_m_s);}
  z.track_state=WM_FUSED_TRACK_UPDATED;z.emitted_observation=1;z.covariance_intersection_used=1;z.disagreement_inflation_used=q->observation_count>1;z.age_since_fresh_s=0;
 }else{
  if(!q->has_prior||!valid_observation(q->prior,*q)||!std::isfinite(q->prior_last_fresh_time_s)||q->prior_last_fresh_time_s<0||q->prior_last_fresh_time_s>q->reasoning_time_s)return invalid;for(uint32_t k=0;k<8;++k)if(!zero(&q->observations[k],sizeof(q->observations[k])))return invalid;
  z.age_since_fresh_s=q->reasoning_time_s-q->prior_last_fresh_time_s;if(z.age_since_fresh_s>q->retirement_age_s){z.track_state=WM_FUSED_TRACK_RETIRED;z.emitted_observation=0;}else{fused=q->prior;const double dt=q->reasoning_time_s-fused.timestamp_s;for(int i=0;i<3;++i){fused.center_world_m[i]+=dt*fused.velocity_world_m_s[i];fused.position_covariance_m2[3*i+i]+=dt*dt*std::max({fused.velocity_covariance_m2_s2[0],fused.velocity_covariance_m2_s2[4],fused.velocity_covariance_m2_s2[8],0.0});}fused.timestamp_s=q->reasoning_time_s;fused.observation_id=cid(&q->prior,sizeof(q->prior));z.track_state=z.age_since_fresh_s<=q->maximum_dropout_age_s?WM_FUSED_TRACK_PREDICTED:WM_FUSED_TRACK_STALE;z.emitted_observation=1;}
 }
 if(z.emitted_observation){z.fused_observation=fused;wm_tracked_object_adapter_request ar{};ar.struct_size=sizeof(ar);ar.abi_version=252;ar.analysis_only=1;ar.revision=1;ar.observation_count=1;ar.evidence_hash=q->evidence_hash;ar.adapter_request_id=q->request_id;ar.provenance_hash=q->provenance_hash;ar.sealing_identity=q->sealing_identity;ar.world_frame_id=q->world_frame_id;ar.environment_snapshot_id=q->environment_snapshot_id;ar.prediction_epoch_id=q->prediction_epoch_id;ar.reasoning_time_s=q->reasoning_time_s;ar.maximum_observation_age_s=0;ar.observations[0]=fused;wm_tracked_object_adapter_summary as{};if(wm_adapt_tracked_object_observations(&ar,&z.adapter_certificate,&as)!=0)return invalid;}
 material m{z.input_content_identity,q->prediction_epoch_id,q->association_evidence_id,z.track_state,z.source_count};z.certificate_id=cid(&m,sizeof(m));wm_multi_source_track_fusion_summary s{};s.struct_size=sizeof(s);s.abi_version=253;s.status=1;s.accepted=1;s.source_count=z.source_count;s.track_state=z.track_state;s.emitted_observation=z.emitted_observation;s.request_id=q->request_id;s.certificate_id=z.certificate_id;if(z.emitted_observation){s.fused_observation_id=z.fused_observation.observation_id;s.hypothesis_id=z.adapter_certificate.results[0].hypothesis_id;}*out=z;*sum=s;return 0;
}
