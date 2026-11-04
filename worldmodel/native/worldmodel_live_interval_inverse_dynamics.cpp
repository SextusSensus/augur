#include "worldmodel_live_interval_inverse_dynamics.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>

namespace {
constexpr uint32_t invalid = 1, alias = 7;
constexpr double inf = std::numeric_limits<double>::infinity();
struct I { double lo, hi; };
thread_local wm_live_interval_inverse_dynamics_certificate scratch;
uint64_t cid(const void *p, size_t n) { return wm_certificate_content_id(
    static_cast<const unsigned char *>(p), n); }
bool fin(double x) { return std::isfinite(x) != 0; }
bool zero(const void *p, size_t n) { const auto *b = static_cast<const unsigned char *>(p);
  for (size_t k = 0; k < n; ++k) if (b[k]) return false;
  return true; }
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  const auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  if (!an || !bn) return false;
  return x < y ? y - x < an : x - y < bn; }
double down(double x) { return std::nextafter(x, -inf); }
double up(double x) { return std::nextafter(x, inf); }
I add(I a, I b) { return {down(a.lo + b.lo), up(a.hi + b.hi)}; }
I sub(I a, I b) { return {down(a.lo - b.hi), up(a.hi - b.lo)}; }
I mul(I a, I b) {
  const double p[4] = {a.lo*b.lo, a.lo*b.hi, a.hi*b.lo, a.hi*b.hi};
  return {down(*std::min_element(p, p+4)), up(*std::max_element(p, p+4))};
}
I scale(double x, I a) { return mul({x, x}, a); }
bool good(I x) { return fin(x.lo) && fin(x.hi) && x.lo <= x.hi; }
bool contains(I x, double v) { return fin(v) && x.lo <= v && v <= x.hi; }

void cross3(const double *a, const double *b, double *o) {
  o[0]=a[1]*b[2]-a[2]*b[1]; o[1]=a[2]*b[0]-a[0]*b[2];
  o[2]=a[0]*b[1]-a[1]*b[0];
}
void crm(const double *v, const double *x, double *o) {
  cross3(v,x,o); cross3(v,x+3,o+3); double t[3]; cross3(v+3,x,t);
  for(int k=0;k<3;++k)o[k+3]+=t[k];
}
void crfi(const double *v, const I *f, I *o) {
  for(int k=0;k<6;++k)o[k]={0,0};
  auto cross = [&](const double *a,const I *b,I *z){
    z[0]=sub(scale(a[1],b[2]),scale(a[2],b[1]));
    z[1]=sub(scale(a[2],b[0]),scale(a[0],b[2]));
    z[2]=sub(scale(a[0],b[1]),scale(a[1],b[0]));};
  I n[3],p[3],t[3]; cross(v,f,n); cross(v+3,f+3,t); cross(v,f+3,p);
  for(int k=0;k<3;++k){o[k]=add(n[k],t[k]);o[k+3]=p[k];}
}
void mm3(const double *A,const double *B,double *C){for(int i=0;i<3;++i)for(int j=0;j<3;++j){C[3*i+j]=0;for(int k=0;k<3;++k)C[3*i+j]+=A[3*i+k]*B[3*k+j];}}
void skew(const double*x,double*S){S[0]=0;S[1]=-x[2];S[2]=x[1];S[3]=x[2];S[4]=0;S[5]=-x[0];S[6]=-x[1];S[7]=x[0];S[8]=0;}
void rot_axis(const double*a,double q,double*R){const double c=std::cos(q),s=std::sin(q),v=1-c;R[0]=c+a[0]*a[0]*v;R[1]=a[0]*a[1]*v-a[2]*s;R[2]=a[0]*a[2]*v+a[1]*s;R[3]=a[1]*a[0]*v+a[2]*s;R[4]=c+a[1]*a[1]*v;R[5]=a[1]*a[2]*v-a[0]*s;R[6]=a[2]*a[0]*v-a[1]*s;R[7]=a[2]*a[1]*v+a[0]*s;R[8]=c+a[2]*a[2]*v;}
void spatial_x(const double*E,const double*r,double*X){std::memset(X,0,36*sizeof(double));double S[9],SE[9];skew(r,S);mm3(S,E,SE);for(int i=0;i<3;++i)for(int j=0;j<3;++j){X[6*i+j]=E[3*i+j];X[6*(i+3)+(j+3)]=E[3*i+j];X[6*(i+3)+j]=-SE[3*i+j];}}
void compose(const double*A,const double*B,double*C){for(int i=0;i<6;++i)for(int j=0;j<6;++j){C[6*i+j]=0;for(int k=0;k<6;++k)C[6*i+j]+=A[6*i+k]*B[6*k+j];}}
void matv(const double*A,const double*x,double*y){for(int i=0;i<6;++i){y[i]=0;for(int j=0;j<6;++j)y[i]+=A[6*i+j]*x[j];}}
void mati(const double*A,const I*x,I*y){for(int i=0;i<6;++i){y[i]={0,0};for(int j=0;j<6;++j)y[i]=add(y[i],scale(A[6*i+j],x[j]));}}
void matit(const double*A,const I*x,I*y){for(int i=0;i<6;++i){y[i]={0,0};for(int j=0;j<6;++j)y[i]=add(y[i],scale(A[6*j+i],x[j]));}}
void imatv(const I*A,const double*x,I*y){for(int i=0;i<6;++i){y[i]={0,0};for(int j=0;j<6;++j)y[i]=add(y[i],scale(x[j],A[6*i+j]));}}
void imati(const I*A,const I*x,I*y){for(int i=0;i<6;++i){y[i]={0,0};for(int j=0;j<6;++j)y[i]=add(y[i],mul(A[6*i+j],x[j]));}}
void nominal_spatial_inertia(const wm_rigid_body&b,double*I){std::memset(I,0,36*sizeof(double));double C[9],Ct[9],CCt[9];skew(b.center_of_mass_body_m,C);for(int i=0;i<3;++i)for(int j=0;j<3;++j)Ct[3*i+j]=C[3*j+i];mm3(C,Ct,CCt);for(int i=0;i<3;++i)for(int j=0;j<3;++j){I[6*i+j]=b.inertia_com_body_kg_m2[3*i+j]+b.mass_kg*CCt[3*i+j];I[6*i+(j+3)]=b.mass_kg*C[3*i+j];I[6*(i+3)+j]=b.mass_kg*Ct[3*i+j];I[6*(i+3)+(j+3)]=i==j?b.mass_kg:0;}}

bool validate_nominal(const wm_live_inverse_dynamics_input_certificate &a,
                      const wm_live_inverse_dynamics_effort_certificate &e) {
  wm_live_inverse_dynamics_effort_request q{}; q.struct_size=sizeof(q); q.abi_version=209;
  q.proposal_only=1; q.revision=1; q.evidence_hash=e.evidence_hash; q.effort_id=e.effort_id;
  q.provenance_hash=e.provenance_hash; q.expected_assembly_identity=cid(&a,sizeof(a));q.assembly=&a;
  wm_live_inverse_dynamics_effort_certificate actual{};wm_live_inverse_dynamics_effort_summary s{};
  return wm_evaluate_live_inverse_dynamics_effort(&q,&actual,&s)==0 &&
         std::memcmp(&actual,&e,sizeof(e))==0;
}

bool valid_uncertainty(const wm_live_dynamics_uncertainty_manifest &u,
                       const wm_live_inverse_dynamics_input_certificate &a) {
  if(u.struct_size!=sizeof(u)||u.abi_version!=211||u.proposal_only!=1||!u.revision||
     u.body_count!=a.body_count||u.directed_rounding_required!=1||u.reserved0||u.reserved1||
     !u.evidence_hash||!u.uncertainty_id||!u.provenance_hash||!u.sealing_identity||
     u.model_id!=a.model_id||u.embodiment_id!=a.embodiment_id||u.action_space_id!=a.action_space_id)return false;
  for(int k=0;k<3;++k)if(!fin(u.gravity_lower[k])||!fin(u.gravity_upper[k])||u.gravity_lower[k]>u.gravity_upper[k]||u.gravity_lower[k]>a.config.gravity_world[k]||u.gravity_upper[k]<a.config.gravity_world[k])return false;
  for(int k=0;k<6;++k)if(!fin(u.base_spatial_acceleration_lower[k])||!fin(u.base_spatial_acceleration_upper[k])||u.base_spatial_acceleration_lower[k]>u.base_spatial_acceleration_upper[k]||u.base_spatial_acceleration_lower[k]>a.config.base_spatial_acceleration_world[k]||u.base_spatial_acceleration_upper[k]<a.config.base_spatial_acceleration_world[k])return false;
  for(uint32_t k=0;k<WM_MAX_DYNAMICS_BODIES;++k){const auto&r=u.bodies[k];if(k>=u.body_count){if(!zero(&r,sizeof(r)))return false;continue;}if(r.struct_size!=sizeof(r)||r.abi_version!=211||r.body_index!=k||r.reserved0||!r.body_id)return false;int bi=-1;for(uint32_t j=0;j<a.body_count;++j)if(a.bodies[j].body_id==r.body_id)bi=static_cast<int>(j);if(bi<0)return false;for(uint32_t j=0;j<k;++j)if(u.bodies[j].body_id==r.body_id)return false;double nominal[36];nominal_spatial_inertia(a.bodies[bi],nominal);for(int j=0;j<36;++j)if(!fin(r.spatial_inertia_lower[j])||!fin(r.spatial_inertia_upper[j])||r.spatial_inertia_lower[j]>r.spatial_inertia_upper[j]||r.spatial_inertia_lower[j]>nominal[j]||r.spatial_inertia_upper[j]<nominal[j])return false;double w[6]{};for(uint32_t j=0;j<a.external_wrench_count;++j)if(a.external_wrenches[j].body_id==r.body_id)std::memcpy(w,a.external_wrenches[j].wrench_body,sizeof(w));for(int j=0;j<6;++j)if(!fin(r.external_wrench_lower[j])||!fin(r.external_wrench_upper[j])||r.external_wrench_lower[j]>r.external_wrench_upper[j]||r.external_wrench_lower[j]>w[j]||r.external_wrench_upper[j]<w[j])return false;}
  return true;
}
void summarize(const wm_live_interval_inverse_dynamics_certificate&c,wm_live_interval_inverse_dynamics_summary&s){std::memset(&s,0,sizeof(s));s.struct_size=sizeof(s);s.abi_version=211;s.status=c.status;s.accepted=c.accepted;s.evaluated=c.evaluated;s.body_count=c.body_count;s.active_joint_count=c.active_joint_count;s.proposal_only=1;s.nominal_inputs_contained=c.nominal_inputs_contained;s.nominal_outputs_contained=c.nominal_outputs_contained;s.outward_rounding_applied=c.outward_rounding_applied;s.interval_inclusion_proven=c.interval_inclusion_proven;s.exact_interval_hull_proven=c.exact_interval_hull_proven;s.physical_parameter_set_proven=c.physical_parameter_set_proven;s.statistical_coverage_proven=c.statistical_coverage_proven;s.actuator_feasible=c.actuator_feasible;s.execution_authorized=c.execution_authorized;s.interval_effort_id=c.interval_effort_id;s.assembly_id=c.assembly_id;s.effort_id=c.effort_id;s.uncertainty_id=c.uncertainty_id;s.widest_joint_id=c.widest_joint_id;s.maximum_absolute_joint_id=c.maximum_absolute_joint_id;s.maximum_effort_width=c.maximum_effort_width;s.maximum_absolute_effort_bound=c.maximum_absolute_effort_bound;}
}

extern "C" uint32_t wm_evaluate_live_interval_inverse_dynamics(const wm_live_interval_inverse_dynamics_request*q,wm_live_interval_inverse_dynamics_certificate*out,wm_live_interval_inverse_dynamics_summary*sum){
 if(!q||!out||!sum||!q->assembly||!q->effort||!q->uncertainty)return invalid;
 const void*in[]={q,q->assembly,q->effort,q->uncertainty};const size_t sz[]={sizeof(*q),sizeof(*q->assembly),sizeof(*q->effort),sizeof(*q->uncertainty)};if(overlap(out,sizeof(*out),sum,sizeof(*sum)))return alias;for(int k=0;k<4;++k)if(overlap(out,sizeof(*out),in[k],sz[k])||overlap(sum,sizeof(*sum),in[k],sz[k]))return alias;
 if(q->struct_size!=sizeof(*q)||q->abi_version!=211||q->proposal_only!=1||!q->revision||!q->evidence_hash||!q->interval_effort_id||!q->provenance_hash||!q->expected_assembly_identity||!q->expected_effort_identity||!q->expected_uncertainty_identity||q->expected_assembly_identity!=cid(q->assembly,sizeof(*q->assembly))||q->expected_effort_identity!=cid(q->effort,sizeof(*q->effort))||q->expected_uncertainty_identity!=cid(q->uncertainty,sizeof(*q->uncertainty))||q->effort->assembly_identity!=q->expected_assembly_identity||!validate_nominal(*q->assembly,*q->effort)||!valid_uncertainty(*q->uncertainty,*q->assembly))return invalid;
 const auto&a=*q->assembly;const auto&e=*q->effort;const auto&u=*q->uncertainty;double X[32][36]{},V[32][6]{},S[32][6]{};I A[32][6]{},F[32][6]{};int parent[32]{};
 for(uint32_t i=0;i<a.body_count;++i){parent[i]=-1;if(a.bodies[i].parent_body_id)for(uint32_t j=0;j<i;++j)if(a.bodies[j].body_id==a.bodies[i].parent_body_id)parent[i]=static_cast<int>(j);int si=-1;for(uint32_t j=0;j<a.active_joint_count;++j)if(a.states[j].joint_id==a.bodies[i].joint_id)si=static_cast<int>(j);double E0[9],r0[3]{};for(int x=0;x<3;++x)for(int y=0;y<3;++y){E0[3*x+y]=a.bodies[i].body_to_parent_home[4*y+x];r0[x]+=E0[3*x+y]*a.bodies[i].body_to_parent_home[4*y+3];}double Xt[36],Xj[36],Ej[9],rj[3]{};spatial_x(E0,r0,Xt);for(int k=0;k<6;++k)S[i][k]=a.bodies[i].joint_axis_body[k];const double pos=si>=0?a.states[si].position:0,vel=si>=0?a.states[si].velocity:0,acc=si>=0?a.states[si].acceleration:0;if(a.bodies[i].joint_type==WM_JOINT_REVOLUTE){rot_axis(S[i],pos,Ej);double Et[9];for(int x=0;x<3;++x)for(int y=0;y<3;++y)Et[3*x+y]=Ej[3*y+x];spatial_x(Et,rj,Xj);}else{for(int k=0;k<9;++k)Ej[k]=k%4==0?1:0;if(a.bodies[i].joint_type==WM_JOINT_PRISMATIC)for(int k=0;k<3;++k)rj[k]=pos*S[i][k+3];spatial_x(Ej,rj,Xj);}compose(Xj,Xt,X[i]);double vp[6]{};I ap[6];if(parent[i]>=0){std::memcpy(vp,V[parent[i]],sizeof(vp));for(int k=0;k<6;++k)ap[k]=A[parent[i]][k];}else{for(int k=0;k<6;++k)ap[k]={u.base_spatial_acceleration_lower[k],u.base_spatial_acceleration_upper[k]};for(int k=0;k<3;++k)ap[k+3]=sub(ap[k+3],{u.gravity_lower[k],u.gravity_upper[k]});}matv(X[i],vp,V[i]);for(int k=0;k<6;++k)V[i][k]+=S[i][k]*vel;mati(X[i],ap,A[i]);double vj[6],bias[6];for(int k=0;k<6;++k)vj[k]=S[i][k]*vel;crm(V[i],vj,bias);for(int k=0;k<6;++k)A[i][k]=add(A[i][k],{S[i][k]*acc+bias[k],S[i][k]*acc+bias[k]});int ui=-1;for(uint32_t j=0;j<u.body_count;++j)if(u.bodies[j].body_id==a.bodies[i].body_id)ui=static_cast<int>(j);I Ii[36],Iv[6],Ia[6],cf[6];for(int k=0;k<36;++k)Ii[k]={u.bodies[ui].spatial_inertia_lower[k],u.bodies[ui].spatial_inertia_upper[k]};imatv(Ii,V[i],Iv);imati(Ii,A[i],Ia);crfi(V[i],Iv,cf);for(int k=0;k<6;++k){F[i][k]=sub(add(Ia[k],cf[k]),{u.bodies[ui].external_wrench_lower[k],u.bodies[ui].external_wrench_upper[k]});if(!good(F[i][k])||!good(A[i][k]))return invalid;}}
 auto&c=scratch;std::memset(&c,0,sizeof(c));c.struct_size=sizeof(c);c.abi_version=211;c.accepted=1;c.status=WM_LIVE_INTERVAL_INVERSE_DYNAMICS_COMPUTED;c.evaluated=1;c.body_count=a.body_count;c.active_joint_count=a.active_joint_count;c.lineage_valid=1;c.uncertainty_valid=1;c.nominal_inputs_contained=1;c.nominal_outputs_contained=1;c.outward_rounding_applied=1;c.interval_inclusion_proven=1;c.proposal_only=1;c.evidence_hash=q->evidence_hash;c.interval_effort_id=q->interval_effort_id;c.provenance_hash=q->provenance_hash;c.assembly_identity=q->expected_assembly_identity;c.assembly_id=a.assembly_id;c.effort_identity=q->expected_effort_identity;c.effort_id=e.effort_id;c.uncertainty_identity=q->expected_uncertainty_identity;c.uncertainty_id=u.uncertainty_id;c.model_id=a.model_id;c.embodiment_id=a.embodiment_id;c.action_space_id=a.action_space_id;double widest=-1,maxabs=-1;
 for(int ii=static_cast<int>(a.body_count)-1;ii>=0;--ii){I effort{0,0};for(int k=0;k<6;++k)effort=add(effort,scale(S[ii][k],F[ii][k]));const auto&nom=e.results[ii];if(!contains(effort,nom.required_effort))return invalid;auto&z=c.results[ii];z.struct_size=sizeof(z);z.abi_version=211;z.body_index=static_cast<uint32_t>(ii);z.joint_type=nom.joint_type;z.dimension_kind=nom.dimension_kind;z.effort_unit=nom.effort_unit;z.active_joint=nom.active_joint;z.body_id=nom.body_id;z.joint_id=nom.joint_id;z.nominal_effort=nom.required_effort;z.effort_lower=effort.lo;z.effort_upper=effort.hi;z.effort_width=effort.hi-effort.lo;if(!fin(z.effort_width)||z.effort_width<0)return invalid;for(int k=0;k<6;++k){z.transmitted_wrench_lower[k]=F[ii][k].lo;z.transmitted_wrench_upper[k]=F[ii][k].hi;if(!contains(F[ii][k],nom.transmitted_wrench_body[k]))return invalid;}if(z.active_joint){if(z.dimension_kind==WM_LIVE_ACTION_DIMENSION_TORQUE)++c.torque_count;else ++c.force_count;const double ab=std::max(std::fabs(effort.lo),std::fabs(effort.hi));if(z.effort_width>widest||(z.effort_width==widest&&(!c.widest_joint_id||z.joint_id<c.widest_joint_id))){widest=z.effort_width;c.maximum_effort_width=z.effort_width;c.widest_body_id=z.body_id;c.widest_joint_id=z.joint_id;}if(ab>maxabs||(ab==maxabs&&(!c.maximum_absolute_joint_id||z.joint_id<c.maximum_absolute_joint_id))){maxabs=ab;c.maximum_absolute_effort_bound=ab;c.maximum_absolute_body_id=z.body_id;c.maximum_absolute_joint_id=z.joint_id;}}if(parent[ii]>=0){I fp[6];matit(X[ii],F[ii],fp);for(int k=0;k<6;++k){F[parent[ii]][k]=add(F[parent[ii]][k],fp[k]);if(!good(F[parent[ii]][k]))return invalid;}}}
 if(c.torque_count+c.force_count!=c.active_joint_count)return invalid;
 summarize(c,*sum);std::memcpy(out,&c,sizeof(c));return 0;
}
