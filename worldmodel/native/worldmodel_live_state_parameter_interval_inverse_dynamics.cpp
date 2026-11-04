#include "worldmodel_live_state_parameter_interval_inverse_dynamics.h"
#include "worldmodel_live_state_parameter_interval_dynamics_internal.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>

namespace {
constexpr uint32_t invalid=1,alias=7;
constexpr double infinity=std::numeric_limits<double>::infinity();
struct I{double lo,hi;};
thread_local wm_live_state_parameter_interval_dynamics_certificate scratch;
uint64_t cid(const void*p,size_t n){return wm_certificate_content_id(static_cast<const unsigned char*>(p),n);}
bool fin(double x){return std::isfinite(x)!=0;}
bool zero(const void*p,size_t n){const auto*b=static_cast<const unsigned char*>(p);for(size_t k=0;k<n;++k)if(b[k])return false;return true;}
bool overlap(const void*a,size_t an,const void*b,size_t bn){const auto x=reinterpret_cast<uintptr_t>(a),y=reinterpret_cast<uintptr_t>(b);if(!an||!bn)return false;return x<y?y-x<an:x-y<bn;}
double down(double x){return std::nextafter(x,-infinity);}
double up(double x){return std::nextafter(x,infinity);}
I point(double x){return {x,x};}
I add(I a,I b){return {down(a.lo+b.lo),up(a.hi+b.hi)};}
I sub(I a,I b){return {down(a.lo-b.hi),up(a.hi-b.lo)};}
I neg(I a){return {-a.hi,-a.lo};}
I mul(I a,I b){const double p[4]={a.lo*b.lo,a.lo*b.hi,a.hi*b.lo,a.hi*b.hi};return {down(*std::min_element(p,p+4)),up(*std::max_element(p,p+4))};}
I scale(double x,I a){return mul(point(x),a);}
I divide(I a,double x){const double r=1.0/x;return mul(a,{down(r),up(r)});}
I square(I a){if(a.lo<=0&&a.hi>=0){const double m=std::max(std::fabs(a.lo),std::fabs(a.hi));return {0,up(m*m)};}const double p=a.lo*a.lo,q=a.hi*a.hi;return {down(std::min(p,q)),up(std::max(p,q))};}
bool good(I a){return fin(a.lo)&&fin(a.hi)&&a.lo<=a.hi;}
bool contains(I a,double x){return fin(x)&&a.lo<=x&&x<=a.hi;}
double remainder(double x,uint32_t degree){double r=1;for(uint32_t k=1;k<=degree;++k)r=up(up(r*x)/static_cast<double>(k));return r;}
I trig(I x,bool cosine,uint32_t&saturated){if(x.lo < -4||x.hi > 4){++saturated;return {-1,1};}const I x2=square(x);I term=cosine?point(1):x,sum=term;const uint32_t terms=cosine?15:14;for(uint32_t k=1;k<=terms;++k){const uint32_t a=cosine?2*k-1:2*k,b=a+1;term=neg(divide(mul(term,x2),static_cast<double>(a*b)));sum=add(sum,term);}const uint32_t degree=cosine?32:31;const double radius=remainder(std::max(std::fabs(x.lo),std::fabs(x.hi)),degree);I y={down(sum.lo-radius),up(sum.hi+radius)};y.lo=std::max(-1.0,y.lo);y.hi=std::min(1.0,y.hi);return y;}
void cross(const I*a,const I*b,I*o){o[0]=sub(mul(a[1],b[2]),mul(a[2],b[1]));o[1]=sub(mul(a[2],b[0]),mul(a[0],b[2]));o[2]=sub(mul(a[0],b[1]),mul(a[1],b[0]));}
void crm(const I*v,const I*x,I*o){cross(v,x,o);cross(v,x+3,o+3);I t[3];cross(v+3,x,t);for(int k=0;k<3;++k)o[k+3]=add(o[k+3],t[k]);}
void crf(const I*v,const I*f,I*o){I n[3],p[3],t[3];cross(v,f,n);cross(v+3,f+3,t);cross(v,f+3,p);for(int k=0;k<3;++k){o[k]=add(n[k],t[k]);o[k+3]=p[k];}}
void mm3(const I*A,const I*B,I*C){for(int i=0;i<3;++i)for(int j=0;j<3;++j){C[3*i+j]=point(0);for(int k=0;k<3;++k)C[3*i+j]=add(C[3*i+j],mul(A[3*i+k],B[3*k+j]));}}
void skew(const I*x,I*S){S[0]=point(0);S[1]=neg(x[2]);S[2]=x[1];S[3]=x[2];S[4]=point(0);S[5]=neg(x[0]);S[6]=neg(x[1]);S[7]=x[0];S[8]=point(0);}
void spatial_x(const I*E,const I*r,I*X){for(int k=0;k<36;++k)X[k]=point(0);I S[9],SE[9];skew(r,S);mm3(S,E,SE);for(int i=0;i<3;++i)for(int j=0;j<3;++j){X[6*i+j]=E[3*i+j];X[6*(i+3)+(j+3)]=E[3*i+j];X[6*(i+3)+j]=neg(SE[3*i+j]);}}
void compose(const I*A,const I*B,I*C){for(int i=0;i<6;++i)for(int j=0;j<6;++j){C[6*i+j]=point(0);for(int k=0;k<6;++k)C[6*i+j]=add(C[6*i+j],mul(A[6*i+k],B[6*k+j]));}}
void matv(const I*A,const I*x,I*y){for(int i=0;i<6;++i){y[i]=point(0);for(int j=0;j<6;++j)y[i]=add(y[i],mul(A[6*i+j],x[j]));}}
void matvt(const I*A,const I*x,I*y){for(int i=0;i<6;++i){y[i]=point(0);for(int j=0;j<6;++j)y[i]=add(y[i],mul(A[6*j+i],x[j]));}}
void summarize(const wm_live_state_parameter_interval_dynamics_certificate&c,wm_live_state_parameter_interval_dynamics_summary&s){std::memset(&s,0,sizeof(s));s.struct_size=sizeof(s);s.abi_version=214;s.status=c.status;s.accepted=c.accepted;s.evaluated=c.evaluated;s.body_count=c.body_count;s.active_joint_count=c.active_joint_count;s.proposal_only=1;s.outward_rounding_applied=c.outward_rounding_applied;s.interval_inclusion_proven=c.interval_inclusion_proven;s.trigonometric_bounds_valid=c.trigonometric_bounds_valid;s.trigonometric_saturation_count=c.trigonometric_saturation_count;s.exact_interval_hull_proven=c.exact_interval_hull_proven;s.execution_authorized=c.execution_authorized;s.interval_effort_id=c.interval_effort_id;s.state_intervals_id=c.state_intervals_id;s.parameter_interval_id=c.parameter_interval_id;s.assembly_id=c.assembly_id;s.effort_id=c.effort_id;s.uncertainty_id=c.uncertainty_id;s.widest_joint_id=c.widest_joint_id;s.maximum_absolute_joint_id=c.maximum_absolute_joint_id;s.maximum_effort_width=c.maximum_effort_width;s.maximum_absolute_effort_bound=c.maximum_absolute_effort_bound;}
bool replay_parameter(const wm_live_interval_inverse_dynamics_certificate&p,const wm_live_inverse_dynamics_input_certificate&a,const wm_live_inverse_dynamics_effort_certificate&e,const wm_live_dynamics_uncertainty_manifest&u){wm_live_interval_inverse_dynamics_request q{};q.struct_size=sizeof(q);q.abi_version=211;q.proposal_only=1;q.revision=1;q.evidence_hash=p.evidence_hash;q.interval_effort_id=p.interval_effort_id;q.provenance_hash=p.provenance_hash;q.expected_assembly_identity=cid(&a,sizeof(a));q.expected_effort_identity=cid(&e,sizeof(e));q.expected_uncertainty_identity=cid(&u,sizeof(u));q.assembly=&a;q.effort=&e;q.uncertainty=&u;wm_live_interval_inverse_dynamics_certificate actual{};wm_live_interval_inverse_dynamics_summary s{};return wm_evaluate_live_interval_inverse_dynamics(&q,&actual,&s)==0&&!std::memcmp(&actual,&p,sizeof(p));}
int uncertainty_index(const wm_live_dynamics_uncertainty_manifest&u,uint64_t body){int f=-1;for(uint32_t k=0;k<u.body_count;++k)if(u.bodies[k].body_id==body){if(f>=0)return -2;f=static_cast<int>(k);}return f;}
bool valid_states(const wm_live_inverse_dynamics_state_intervals_certificate&s,const wm_live_inverse_dynamics_input_certificate&a,uint64_t aid){if(s.struct_size!=sizeof(s)||s.abi_version!=213||s.accepted!=1||s.status!=WM_LIVE_INVERSE_DYNAMICS_STATE_INTERVALS_ASSEMBLED||s.assembled!=1||s.body_count!=a.body_count||s.active_joint_count!=a.active_joint_count||!s.active_joint_count||s.revolute_count+s.prismatic_count!=s.active_joint_count||s.lineage_valid!=1||s.nominal_assembly_reproduced!=1||s.affine_images_exact!=1||s.nominal_values_contained!=1||s.proposal_only!=1||s.interval_inverse_dynamics_proven||s.actuator_feasible||s.parameter_truth_proven||s.calibration_valid||s.continuous_feedback_proven||s.collision_free||s.runtime_active||s.controller_authorized||s.policy_authorized||s.hardware_approved||s.safety_authorized||s.deployment_authorized||s.execution_authorized||s.reserved0||s.assembly_identity!=aid||s.assembly_id!=a.assembly_id||s.model_id!=a.model_id||s.embodiment_id!=a.embodiment_id||s.action_space_id!=a.action_space_id)return false;uint32_t rev=0,pri=0;double wp=-1,wv=-1,wa=-1;uint64_t jp=0,jv=0,ja=0;for(uint32_t k=0;k<WM_MAX_DYNAMICS_BODIES;++k){const auto&r=s.results[k];if(k>=s.active_joint_count){if(!zero(&r,sizeof(r)))return false;continue;}if(r.struct_size!=sizeof(r)||r.abi_version!=213||r.result_index!=k||r.body_index>=a.body_count||r.reserved0||r.reserved1||!r.body_id||!r.joint_id||!r.entity_id||!r.target_channel_id||r.body_id!=a.bodies[r.body_index].body_id||r.joint_id!=a.bodies[r.body_index].joint_id||r.joint_type!=a.bodies[r.body_index].joint_type||r.affine_image_exact!=1||r.nominal_contained!=1||!fin(r.position_nominal)||!fin(r.position_lower)||!fin(r.position_upper)||!fin(r.position_width)||!fin(r.velocity_nominal)||!fin(r.velocity_lower)||!fin(r.velocity_upper)||!fin(r.velocity_width)||!fin(r.acceleration_nominal)||!fin(r.acceleration_lower)||!fin(r.acceleration_upper)||!fin(r.acceleration_width)||r.position_lower>r.position_nominal||r.position_nominal>r.position_upper||r.velocity_lower>r.velocity_nominal||r.velocity_nominal>r.velocity_upper||r.acceleration_lower>r.acceleration_nominal||r.acceleration_nominal>r.acceleration_upper||r.position_width!=r.position_upper-r.position_lower||r.velocity_width!=r.velocity_upper-r.velocity_lower||r.acceleration_width!=r.acceleration_upper-r.acceleration_lower)return false;if(r.joint_type==WM_JOINT_REVOLUTE)++rev;else if(r.joint_type==WM_JOINT_PRISMATIC)++pri;else return false;auto widest=[](double x,double&best,uint64_t id,uint64_t&which){if(x>best||(x==best&&(!which||id<which))){best=x;which=id;}};widest(r.position_width,wp,r.joint_id,jp);widest(r.velocity_width,wv,r.joint_id,jv);widest(r.acceleration_width,wa,r.joint_id,ja);}return rev==s.revolute_count&&pri==s.prismatic_count&&wp==s.maximum_position_width&&wv==s.maximum_velocity_width&&wa==s.maximum_acceleration_width&&jp==s.widest_position_joint_id&&jv==s.widest_velocity_joint_id&&ja==s.widest_acceleration_joint_id;}
bool valid_state_nominals(const wm_live_inverse_dynamics_state_intervals_certificate&s,const wm_live_inverse_dynamics_input_certificate&a){for(uint32_t k=0;k<s.active_joint_count;++k){const auto&r=s.results[k];int found=-1;for(uint32_t j=0;j<a.active_joint_count;++j)if(a.states[j].joint_id==r.joint_id){if(found>=0)return false;found=static_cast<int>(j);}if(found<0)return false;const auto&n=a.states[found];const uint32_t velocity=r.joint_type==WM_JOINT_REVOLUTE?WM_STATE_UNIT_RADIAN_PER_SECOND:WM_STATE_UNIT_METER_PER_SECOND;if(r.coordinate_unit!=n.coordinate_unit||r.velocity_unit!=velocity||r.acceleration_unit!=n.coordinate_unit||r.position_nominal!=n.position||r.velocity_nominal!=n.velocity||r.acceleration_nominal!=n.acceleration)return false;for(uint32_t j=0;j<k;++j)if(s.results[j].body_index==r.body_index||s.results[j].joint_id==r.joint_id||s.results[j].entity_id==r.entity_id||s.results[j].target_channel_id==r.target_channel_id)return false;}return true;}
}

bool wm_evaluate_live_interval_dynamics_kernel_internal(
    const wm_live_inverse_dynamics_input_certificate& a,
    const wm_live_dynamics_uncertainty_manifest& u,
    const wm_live_interval_dynamics_state_box_internal& state,
    wm_live_interval_dynamics_output_internal& output) {
  if (state.body_count != a.body_count || !a.body_count ||
      a.body_count > WM_MAX_DYNAMICS_BODIES)
    return false;
  I X[WM_MAX_DYNAMICS_BODIES][36]{}, V[WM_MAX_DYNAMICS_BODIES][6]{},
      A[WM_MAX_DYNAMICS_BODIES][6]{}, F[WM_MAX_DYNAMICS_BODIES][6]{},
      S[WM_MAX_DYNAMICS_BODIES][6]{};
  int parent[WM_MAX_DYNAMICS_BODIES];
  uint32_t saturated = 0;
  for (uint32_t bi = 0; bi < a.body_count; ++bi) {
    parent[bi] = -1;
    if (a.bodies[bi].parent_body_id)
      for (uint32_t j = 0; j < bi; ++j)
        if (a.bodies[j].body_id == a.bodies[bi].parent_body_id)
          parent[bi] = static_cast<int>(j);
    const int ui = uncertainty_index(u, a.bodies[bi].body_id);
    if (ui < 0 ||
        (a.bodies[bi].joint_type == WM_JOINT_FIXED) != (!state.active[bi]) ||
        (state.active[bi] && state.joint_id[bi] != a.bodies[bi].joint_id))
      return false;
    for (int k = 0; k < 6; ++k)
      S[bi][k] = point(a.bodies[bi].joint_axis_body[k]);
    double E0d[9], r0d[3]{};
    for (int x = 0; x < 3; ++x)
      for (int y = 0; y < 3; ++y) {
        E0d[3 * x + y] = a.bodies[bi].body_to_parent_home[4 * y + x];
        r0d[x] += E0d[3 * x + y] *
                   a.bodies[bi].body_to_parent_home[4 * y + 3];
      }
    I E0[9], r0[3], Xt[36];
    for (int k = 0; k < 9; ++k) E0[k] = point(E0d[k]);
    for (int k = 0; k < 3; ++k) r0[k] = point(r0d[k]);
    spatial_x(E0, r0, Xt);
    I Ej[9], rj[3] = {point(0), point(0), point(0)}, Xj[36];
    I qv = point(0), qd = point(0), qdd = point(0);
    if (state.active[bi]) {
      qv = {state.position_lower[bi], state.position_upper[bi]};
      qd = {state.velocity_lower[bi], state.velocity_upper[bi]};
      qdd = {state.acceleration_lower[bi], state.acceleration_upper[bi]};
      if (!good(qv) || !good(qd) || !good(qdd)) return false;
    }
    if (a.bodies[bi].joint_type == WM_JOINT_REVOLUTE) {
      const I co = trig(qv, true, saturated), sn = trig(qv, false, saturated),
              one = sub(point(1), co);
      const double* x = a.bodies[bi].joint_axis_body;
      Ej[0] = add(co, scale(x[0] * x[0], one));
      Ej[1] = sub(scale(x[0] * x[1], one), scale(x[2], sn));
      Ej[2] = add(scale(x[0] * x[2], one), scale(x[1], sn));
      Ej[3] = add(scale(x[1] * x[0], one), scale(x[2], sn));
      Ej[4] = add(co, scale(x[1] * x[1], one));
      Ej[5] = sub(scale(x[1] * x[2], one), scale(x[0], sn));
      Ej[6] = sub(scale(x[2] * x[0], one), scale(x[1], sn));
      Ej[7] = add(scale(x[2] * x[1], one), scale(x[0], sn));
      Ej[8] = add(co, scale(x[2] * x[2], one));
      I Et[9];
      for (int x0 = 0; x0 < 3; ++x0)
        for (int y = 0; y < 3; ++y) Et[3 * x0 + y] = Ej[3 * y + x0];
      spatial_x(Et, rj, Xj);
    } else {
      for (int k = 0; k < 9; ++k) Ej[k] = point(k % 4 == 0 ? 1 : 0);
      if (a.bodies[bi].joint_type == WM_JOINT_PRISMATIC)
        for (int k = 0; k < 3; ++k)
          rj[k] = scale(a.bodies[bi].joint_axis_body[k + 3], qv);
      spatial_x(Ej, rj, Xj);
    }
    compose(Xj, Xt, X[bi]);
    I vp[6], ap[6];
    if (parent[bi] >= 0) {
      for (int k = 0; k < 6; ++k) {
        vp[k] = V[parent[bi]][k];
        ap[k] = A[parent[bi]][k];
      }
    } else {
      for (int k = 0; k < 6; ++k) vp[k] = point(0);
      for (int k = 0; k < 6; ++k)
        ap[k] = {u.base_spatial_acceleration_lower[k],
                 u.base_spatial_acceleration_upper[k]};
      for (int k = 0; k < 3; ++k)
        ap[k + 3] = sub(ap[k + 3], {u.gravity_lower[k], u.gravity_upper[k]});
    }
    matv(X[bi], vp, V[bi]);
    for (int k = 0; k < 6; ++k) V[bi][k] = add(V[bi][k], mul(S[bi][k], qd));
    matv(X[bi], ap, A[bi]);
    I vj[6], bias[6];
    for (int k = 0; k < 6; ++k) vj[k] = mul(S[bi][k], qd);
    crm(V[bi], vj, bias);
    for (int k = 0; k < 6; ++k)
      A[bi][k] = add(A[bi][k], add(mul(S[bi][k], qdd), bias[k]));
    I Ii[36], Iv[6], Ia[6], cf[6];
    for (int k = 0; k < 36; ++k)
      Ii[k] = {u.bodies[ui].spatial_inertia_lower[k],
               u.bodies[ui].spatial_inertia_upper[k]};
    matv(Ii, V[bi], Iv);
    matv(Ii, A[bi], Ia);
    crf(V[bi], Iv, cf);
    for (int k = 0; k < 6; ++k) {
      F[bi][k] = sub(add(Ia[k], cf[k]),
                     {u.bodies[ui].external_wrench_lower[k],
                      u.bodies[ui].external_wrench_upper[k]});
      if (!good(V[bi][k]) || !good(A[bi][k]) || !good(F[bi][k])) return false;
    }
  }
  std::memset(&output, 0, sizeof(output));
  output.body_count = a.body_count;
  output.trigonometric_saturation_count = saturated;
  for (int bi = static_cast<int>(a.body_count) - 1; bi >= 0; --bi) {
    I effort = point(0);
    for (int k = 0; k < 6; ++k) effort = add(effort, mul(S[bi][k], F[bi][k]));
    auto& body = output.bodies[bi];
    body.effort_lower = effort.lo;
    body.effort_upper = effort.hi;
    for (int k = 0; k < 6; ++k) {
      body.transmitted_wrench_lower[k] = F[bi][k].lo;
      body.transmitted_wrench_upper[k] = F[bi][k].hi;
    }
    if (parent[bi] >= 0) {
      I fp[6];
      matvt(X[bi], F[bi], fp);
      for (int k = 0; k < 6; ++k) {
        F[parent[bi]][k] = add(F[parent[bi]][k], fp[k]);
        if (!good(F[parent[bi]][k])) return false;
      }
    }
  }
  return true;
}

extern "C" uint32_t wm_bound_live_interval_trigonometry(
    double input_lower, double input_upper,
    wm_live_interval_trigonometry_bounds* out) {
  if (!out || !std::isfinite(input_lower) || !std::isfinite(input_upper) ||
      input_lower > input_upper)
    return invalid;
  wm_live_interval_trigonometry_bounds bounds_result{};
  uint32_t saturated = 0;
  const I sine = trig({input_lower, input_upper}, false, saturated);
  const I cosine = trig({input_lower, input_upper}, true, saturated);
  if (!good(sine) || !good(cosine)) return invalid;
  bounds_result.struct_size = sizeof(bounds_result);
  bounds_result.abi_version = 214;
  bounds_result.accepted = 1;
  bounds_result.saturated = saturated != 0;
  bounds_result.input_lower = input_lower;
  bounds_result.input_upper = input_upper;
  bounds_result.sine_lower = sine.lo;
  bounds_result.sine_upper = sine.hi;
  bounds_result.cosine_lower = cosine.lo;
  bounds_result.cosine_upper = cosine.hi;
  std::memcpy(out, &bounds_result, sizeof(bounds_result));
  return 0;
}

extern "C" uint32_t wm_evaluate_live_state_parameter_interval_inverse_dynamics(const wm_live_state_parameter_interval_dynamics_request*q,wm_live_state_parameter_interval_dynamics_certificate*out,wm_live_state_parameter_interval_dynamics_summary*sum){
 if(!q||!out||!sum||!q->state_intervals||!q->parameter_interval||!q->assembly||!q->effort||!q->uncertainty)return invalid;
 const void*in[]={q,q->state_intervals,q->parameter_interval,q->assembly,q->effort,q->uncertainty};const size_t sz[]={sizeof(*q),sizeof(*q->state_intervals),sizeof(*q->parameter_interval),sizeof(*q->assembly),sizeof(*q->effort),sizeof(*q->uncertainty)};if(overlap(out,sizeof(*out),sum,sizeof(*sum)))return alias;for(int k=0;k<6;++k)if(overlap(out,sizeof(*out),in[k],sz[k])||overlap(sum,sizeof(*sum),in[k],sz[k]))return alias;
 if(q->struct_size!=sizeof(*q)||q->abi_version!=214||q->proposal_only!=1||!q->revision||!q->evidence_hash||!q->interval_effort_id||!q->provenance_hash||!q->expected_state_intervals_identity||!q->expected_parameter_interval_identity||!q->expected_assembly_identity||!q->expected_effort_identity||!q->expected_uncertainty_identity||q->expected_state_intervals_identity!=cid(q->state_intervals,sizeof(*q->state_intervals))||q->expected_parameter_interval_identity!=cid(q->parameter_interval,sizeof(*q->parameter_interval))||q->expected_assembly_identity!=cid(q->assembly,sizeof(*q->assembly))||q->expected_effort_identity!=cid(q->effort,sizeof(*q->effort))||q->expected_uncertainty_identity!=cid(q->uncertainty,sizeof(*q->uncertainty))||!replay_parameter(*q->parameter_interval,*q->assembly,*q->effort,*q->uncertainty)||!valid_states(*q->state_intervals,*q->assembly,q->expected_assembly_identity)||!valid_state_nominals(*q->state_intervals,*q->assembly))return invalid;
 const auto&s=*q->state_intervals;const auto&p=*q->parameter_interval;const auto&a=*q->assembly;const auto&e=*q->effort;const auto&u=*q->uncertainty;if(p.assembly_identity!=q->expected_assembly_identity||p.effort_identity!=q->expected_effort_identity||p.uncertainty_identity!=q->expected_uncertainty_identity)return invalid;
 wm_live_interval_dynamics_state_box_internal state{};state.body_count=a.body_count;for(uint32_t k=0;k<s.active_joint_count;++k){const auto&z=s.results[k];if(z.body_index>=a.body_count||state.active[z.body_index])return invalid;state.active[z.body_index]=1;state.joint_id[z.body_index]=z.joint_id;state.position_lower[z.body_index]=z.position_lower;state.position_upper[z.body_index]=z.position_upper;state.velocity_lower[z.body_index]=z.velocity_lower;state.velocity_upper[z.body_index]=z.velocity_upper;state.acceleration_lower[z.body_index]=z.acceleration_lower;state.acceleration_upper[z.body_index]=z.acceleration_upper;}wm_live_interval_dynamics_output_internal kernel{};if(!wm_evaluate_live_interval_dynamics_kernel_internal(a,u,state,kernel))return invalid;
 auto&c=scratch;std::memset(&c,0,sizeof(c));c.struct_size=sizeof(c);c.abi_version=214;c.accepted=1;c.status=WM_LIVE_STATE_PARAMETER_INTERVAL_DYNAMICS_COMPUTED;c.evaluated=1;c.body_count=a.body_count;c.active_joint_count=a.active_joint_count;c.lineage_valid=1;c.state_intervals_valid=1;c.parameter_intervals_valid=1;c.nominal_effort_reproduced=1;c.parameter_interval_reproduced=1;c.outward_rounding_applied=1;c.interval_inclusion_proven=1;c.trigonometric_bounds_valid=1;c.trigonometric_saturation_count=kernel.trigonometric_saturation_count;c.proposal_only=1;c.evidence_hash=q->evidence_hash;c.interval_effort_id=q->interval_effort_id;c.provenance_hash=q->provenance_hash;c.state_intervals_identity=q->expected_state_intervals_identity;c.state_intervals_id=s.state_intervals_id;c.parameter_interval_identity=q->expected_parameter_interval_identity;c.parameter_interval_id=p.interval_effort_id;c.assembly_identity=q->expected_assembly_identity;c.assembly_id=a.assembly_id;c.effort_identity=q->expected_effort_identity;c.effort_id=e.effort_id;c.uncertainty_identity=q->expected_uncertainty_identity;c.uncertainty_id=u.uncertainty_id;c.model_id=a.model_id;c.embodiment_id=a.embodiment_id;c.action_space_id=a.action_space_id;double widest=-1,maxabs=-1;
 for(int bi=static_cast<int>(a.body_count)-1;bi>=0;--bi){const auto&bounds=kernel.bodies[bi];const auto&n=e.results[bi];if(!contains({bounds.effort_lower,bounds.effort_upper},n.required_effort))return invalid;auto&z=c.results[bi];z.struct_size=sizeof(z);z.abi_version=214;z.body_index=static_cast<uint32_t>(bi);z.joint_type=n.joint_type;z.dimension_kind=n.dimension_kind;z.effort_unit=n.effort_unit;z.active_joint=n.active_joint;z.body_id=n.body_id;z.joint_id=n.joint_id;z.nominal_effort=n.required_effort;z.effort_lower=bounds.effort_lower;z.effort_upper=bounds.effort_upper;z.effort_width=bounds.effort_upper-bounds.effort_lower;for(int k=0;k<6;++k){z.transmitted_wrench_lower[k]=bounds.transmitted_wrench_lower[k];z.transmitted_wrench_upper[k]=bounds.transmitted_wrench_upper[k];if(!contains({bounds.transmitted_wrench_lower[k],bounds.transmitted_wrench_upper[k]},n.transmitted_wrench_body[k]))return invalid;}if(z.active_joint){if(z.dimension_kind==WM_LIVE_ACTION_DIMENSION_TORQUE)++c.torque_count;else ++c.force_count;const double ab=std::max(std::fabs(z.effort_lower),std::fabs(z.effort_upper));if(z.effort_width>widest||(z.effort_width==widest&&(!c.widest_joint_id||z.joint_id<c.widest_joint_id))){widest=z.effort_width;c.maximum_effort_width=widest;c.widest_body_id=z.body_id;c.widest_joint_id=z.joint_id;}if(ab>maxabs||(ab==maxabs&&(!c.maximum_absolute_joint_id||z.joint_id<c.maximum_absolute_joint_id))){maxabs=ab;c.maximum_absolute_effort_bound=ab;c.maximum_absolute_body_id=z.body_id;c.maximum_absolute_joint_id=z.joint_id;}}}
 if(c.torque_count+c.force_count!=c.active_joint_count)return invalid;
 summarize(c,*sum);std::memcpy(out,&c,sizeof(c));return 0;
}
