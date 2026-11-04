#include "worldmodel_dynamic_grasp_stability.h"
#include "worldmodel_certificate_arena.h"

#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace {
constexpr uint32_t invalid = 1, alias = 7;
uint64_t id(const void* p, size_t n) { return wm_certificate_content_id(static_cast<const unsigned char*>(p), n); }
bool overlaps(const void* a,size_t an,const void* b,size_t bn){if(!a||!b||!an||!bn)return false;const auto x=reinterpret_cast<uintptr_t>(a),y=reinterpret_cast<uintptr_t>(b);return x<y?y-x<an:x-y<bn;}
bool finite3(const double* x){return std::isfinite(x[0])&&std::isfinite(x[1])&&std::isfinite(x[2]);}
void matvec(const double* A,const double* x,double* y){for(int i=0;i<3;++i)y[i]=A[3*i]*x[0]+A[3*i+1]*x[1]+A[3*i+2]*x[2];}
void cross(const double* a,const double* b,double* y){y[0]=a[1]*b[2]-a[2]*b[1];y[1]=a[2]*b[0]-a[0]*b[2];y[2]=a[0]*b[1]-a[1]*b[0];}
bool spd(const double* A){
 for(int i=0;i<3;++i)for(int j=0;j<3;++j)if(!std::isfinite(A[3*i+j])||std::fabs(A[3*i+j]-A[3*j+i])>1e-12)return false;
 const double d1=A[0],d2=A[0]*A[4]-A[1]*A[3];
 const double d3=A[0]*(A[4]*A[8]-A[5]*A[7])-A[1]*(A[3]*A[8]-A[5]*A[6])+A[2]*(A[3]*A[7]-A[4]*A[6]);
 return d1>0&&d2>0&&d3>0;
}
struct dynamic_identity_material {uint64_t evidence,request,provenance,sealing,base,world;double mass,inertia[9],gravity[3],linear[3],omega[3],alpha[3];};
struct certificate_material {uint64_t input,effective,force;double inertial_force[3],inertial_torque[3];uint32_t stable,proposed,reserved0,reserved1;};
}

extern "C" uint32_t wm_certify_dynamic_grasp_stability(
 const wm_dynamic_grasp_stability_request* q,
 wm_dynamic_grasp_stability_certificate* certificate,
 wm_dynamic_grasp_stability_summary* summary){
 if(!q||!certificate||!summary)return invalid;
 if(overlaps(q,sizeof(*q),certificate,sizeof(*certificate))||overlaps(q,sizeof(*q),summary,sizeof(*summary))||overlaps(certificate,sizeof(*certificate),summary,sizeof(*summary)))return alias;
 if(q->struct_size!=sizeof(*q)||q->abi_version!=240||q->proposal_only!=1||q->reserved0||q->reserved1||q->reserved2||q->reserved3||!q->evidence_hash||!q->dynamic_request_id||!q->provenance_hash||!q->sealing_identity||!q->expected_base_force_request_identity||!q->world_frame_id||q->inertia_frame_id!=q->world_frame_id||!std::isfinite(q->mass_kg)||q->mass_kg<=0||!spd(q->inertia_com_world_kg_m2)||!finite3(q->gravity_world_m_s2)||!finite3(q->linear_acceleration_world_m_s2)||!finite3(q->angular_velocity_world_rad_s)||!finite3(q->angular_acceleration_world_rad_s2)||!q->base_force_request)return invalid;
 if(overlaps(certificate,sizeof(*certificate),q->base_force_request,sizeof(*q->base_force_request))||overlaps(summary,sizeof(*summary),q->base_force_request,sizeof(*q->base_force_request)))return alias;
 const auto& base=*q->base_force_request;
 if(base.revision!=q->revision||q->expected_base_force_request_identity!=id(&base,sizeof(base)))return invalid;
 dynamic_identity_material input{};input.evidence=q->evidence_hash;input.request=q->dynamic_request_id;input.provenance=q->provenance_hash;input.sealing=q->sealing_identity;input.base=q->expected_base_force_request_identity;input.world=q->world_frame_id;input.mass=q->mass_kg;std::memcpy(input.inertia,q->inertia_com_world_kg_m2,sizeof(input.inertia));std::memcpy(input.gravity,q->gravity_world_m_s2,sizeof(input.gravity));std::memcpy(input.linear,q->linear_acceleration_world_m_s2,sizeof(input.linear));std::memcpy(input.omega,q->angular_velocity_world_rad_s,sizeof(input.omega));std::memcpy(input.alpha,q->angular_acceleration_world_rad_s2,sizeof(input.alpha));
 wm_polyhedral_force_closure_request effective=base;
 double Ialpha[3],Iomega[3],gyro[3];matvec(q->inertia_com_world_kg_m2,q->angular_acceleration_world_rad_s2,Ialpha);matvec(q->inertia_com_world_kg_m2,q->angular_velocity_world_rad_s,Iomega);cross(q->angular_velocity_world_rad_s,Iomega,gyro);
 double inertial_force[3],inertial_torque[3];for(int j=0;j<3;++j){inertial_force[j]=q->mass_kg*(q->linear_acceleration_world_m_s2[j]-q->gravity_world_m_s2[j]);inertial_torque[j]=Ialpha[j]+gyro[j];}
 for(uint32_t s=0;s<base.external_wrench_count;++s)for(int j=0;j<3;++j){effective.external_wrenches[s].force_world_n[j]=base.external_wrenches[s].force_world_n[j]-inertial_force[j];effective.external_wrenches[s].torque_world_nm[j]=base.external_wrenches[s].torque_world_nm[j]-inertial_torque[j];}
 wm_polyhedral_force_closure_certificate force{};wm_polyhedral_force_closure_summary force_summary{};
 if(wm_certify_polyhedral_force_closure(&effective,&force,&force_summary)!=0)return invalid;
 wm_dynamic_grasp_stability_certificate out{};out.struct_size=sizeof(out);out.abi_version=240;out.accepted=1;out.status=WM_DYNAMIC_GRASP_STABILITY_COMPLETE;out.static_limit=1;for(double x:q->linear_acceleration_world_m_s2)if(x!=0)out.static_limit=0;for(double x:q->angular_velocity_world_rad_s)if(x!=0)out.static_limit=0;for(double x:q->angular_acceleration_world_rad_s2)if(x!=0)out.static_limit=0;out.gyroscopic_term_present=std::fabs(gyro[0])+std::fabs(gyro[1])+std::fabs(gyro[2])>q->base_force_request->solver_tolerance;out.grasp_stable=force.grasp_stable;out.attachment_transition_proposed=force.proposal.attachment_transition_proposed;out.instantaneous_only=1;out.evidence_hash=q->evidence_hash;out.dynamic_request_id=q->dynamic_request_id;out.provenance_hash=q->provenance_hash;out.input_content_identity=id(&input,sizeof(input));out.base_force_request_identity=q->expected_base_force_request_identity;out.effective_force_request_identity=id(&effective,sizeof(effective));std::memcpy(out.inertial_force_world_n,inertial_force,sizeof(inertial_force));std::memcpy(out.inertial_torque_world_nm,inertial_torque,sizeof(inertial_torque));std::memcpy(out.effective_wrenches,effective.external_wrenches,sizeof(out.effective_wrenches));out.force_certificate=force;
 certificate_material cm{};cm.input=out.input_content_identity;cm.effective=out.effective_force_request_identity;cm.force=force.force_closure_certificate_id;std::memcpy(cm.inertial_force,inertial_force,sizeof(inertial_force));std::memcpy(cm.inertial_torque,inertial_torque,sizeof(inertial_torque));cm.stable=out.grasp_stable;cm.proposed=out.attachment_transition_proposed;out.dynamic_certificate_id=id(&cm,sizeof(cm));
 wm_dynamic_grasp_stability_summary brief{};brief.struct_size=sizeof(brief);brief.abi_version=240;brief.status=out.status;brief.accepted=1;brief.static_limit=out.static_limit;brief.gyroscopic_term_present=out.gyroscopic_term_present;brief.grasp_stable=out.grasp_stable;brief.attachment_transition_proposed=out.attachment_transition_proposed;brief.dynamic_request_id=q->dynamic_request_id;brief.dynamic_certificate_id=out.dynamic_certificate_id;brief.force_closure_certificate_id=force.force_closure_certificate_id;brief.proposal_id=force.proposal.proposal_id;brief.maximum_scenario_utilization=force_summary.maximum_scenario_utilization;
 *certificate=out;*summary=brief;return 0;
}
