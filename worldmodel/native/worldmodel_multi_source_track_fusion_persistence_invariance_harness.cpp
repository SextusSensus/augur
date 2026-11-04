#include "worldmodel_multi_source_track_fusion_persistence.h"
#include <cmath>
#include <cstdio>
#include <cstring>
#include <memory>
#include <utility>

namespace {
struct FusionFixture{
 wm_multi_source_track_fusion_request q{};wm_multi_source_track_fusion_certificate c{};wm_multi_source_track_fusion_summary s{};
 FusionFixture(){q.struct_size=sizeof(q);q.abi_version=253;q.analysis_only=1;q.revision=1;q.observation_count=2;q.evidence_hash=20001;q.request_id=20002;q.provenance_hash=20003;q.sealing_identity=20004;q.world_frame_id=905;q.environment_snapshot_id=20005;q.prediction_epoch_id=8008;q.association_evidence_id=20006;q.reasoning_time_s=11;q.maximum_observation_age_s=20;q.maximum_dropout_age_s=2;q.retirement_age_s=5;q.covariance_floor=1e-9;q.disagreement_scale=1;for(uint32_t k=0;k<2;++k){auto&o=q.observations[k];o.struct_size=sizeof(o);o.abi_version=252;o.position_unit=1;o.time_unit=3;o.velocity_unit=6;o.covariance_semantics=1;o.observation_id=20101+k;o.entity_id=20110;o.track_id=20111;o.source_id=20120+k;o.world_frame_id=905;o.association_lineage_id=20130;o.uncertainty_lineage_id=20131;o.timestamp_s=11;o.center_world_m[0]=1;o.velocity_world_m_s[0]=.2;o.physical_radius_m=.1;o.position_covariance_m2[0]=o.position_covariance_m2[4]=o.position_covariance_m2[8]=.04;o.velocity_covariance_m2_s2[0]=o.velocity_covariance_m2_s2[4]=o.velocity_covariance_m2_s2[8]=.01;o.confidence_multiplier=1;o.required_clearance_m=.02;}}
};
bool run(FusionFixture&f){return wm_fuse_and_persist_tracked_object_observations(&f.q,&f.c,&f.s)==0;}
void swap_sources(FusionFixture&f){std::swap(f.q.observations[0],f.q.observations[1]);}
void rotate_vec(double v[3]){const double x=v[0],y=v[1];v[0]=-y;v[1]=x;}
void rotate_cov(double p[9]){double r[9]={0,-1,0,1,0,0,0,0,1},t[9]{},o[9]{};for(int i=0;i<3;++i)for(int j=0;j<3;++j)for(int k=0;k<3;++k)t[3*i+j]+=r[3*i+k]*p[3*k+j];for(int i=0;i<3;++i)for(int j=0;j<3;++j)for(int k=0;k<3;++k)o[3*i+j]+=t[3*i+k]*r[3*j+k];std::memcpy(p,o,sizeof(o));}
bool close(double a,double b){return std::fabs(a-b)<1e-8;}
}

int main(){auto base=std::make_unique<FusionFixture>();base->q.observations[1].center_world_m[0]=1.4;base->q.observations[1].center_world_m[1]=.2;if(!run(*base))return 1;
 auto perm=std::make_unique<FusionFixture>();perm->q.observations[1].center_world_m[0]=1.4;perm->q.observations[1].center_world_m[1]=.2;swap_sources(*perm);if(!run(*perm)||!close(perm->c.fused_observation.center_world_m[0],base->c.fused_observation.center_world_m[0])||!close(perm->c.fused_observation.position_covariance_m2[0],base->c.fused_observation.position_covariance_m2[0]))return 2;
 auto shifted=std::make_unique<FusionFixture>();shifted->q.observations[1].center_world_m[0]=1.4;shifted->q.observations[1].center_world_m[1]=.2;shifted->q.reasoning_time_s+=100;for(uint32_t k=0;k<2;++k)shifted->q.observations[k].timestamp_s+=100;if(!run(*shifted)||!close(shifted->c.fused_observation.center_world_m[0],base->c.fused_observation.center_world_m[0]))return 3;
 auto rot=std::make_unique<FusionFixture>();rot->q.observations[1].center_world_m[0]=1.4;rot->q.observations[1].center_world_m[1]=.2;for(uint32_t k=0;k<2;++k){rotate_vec(rot->q.observations[k].center_world_m);rotate_vec(rot->q.observations[k].velocity_world_m_s);rotate_cov(rot->q.observations[k].position_covariance_m2);rotate_cov(rot->q.observations[k].velocity_covariance_m2_s2);}if(!run(*rot)||!close(rot->c.fused_observation.center_world_m[0],-base->c.fused_observation.center_world_m[1])||!close(rot->c.fused_observation.center_world_m[1],base->c.fused_observation.center_world_m[0]))return 4;
 auto wider=std::make_unique<FusionFixture>();wider->q.observations[1].center_world_m[0]=2;if(!run(*wider)||wider->c.maximum_source_disagreement_m<=base->c.maximum_source_disagreement_m||wider->c.fused_observation.position_covariance_m2[0]<=base->c.fused_observation.position_covariance_m2[0])return 5;
 std::printf("ABI253 invariance: permutation/time/rotation pass; disagreement %.17g -> %.17g\n",base->c.maximum_source_disagreement_m,wider->c.maximum_source_disagreement_m);return 0;}
