#include "worldmodel_held_out_interventional_residual_coverage_audit.h"
#include <stddef.h>
int main(void){
  wm_held_out_interventional_residual_coverage_audit_request q={0};
  wm_held_out_interventional_residual_coverage_audit_certificate c={0};
  wm_held_out_interventional_residual_coverage_audit_summary s={0};
  return (WM_HELD_OUT_INTERVENTIONAL_RESIDUAL_COVERAGE_AUDIT_ABI_VERSION==157u&&
          sizeof(q)>0&&sizeof(c)>sizeof(s)&&offsetof(wm_interventional_residual_coverage_sample,calibration)>0)?0:1;
}
