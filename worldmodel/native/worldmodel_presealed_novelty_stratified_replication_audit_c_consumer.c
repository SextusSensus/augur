#include "worldmodel_presealed_novelty_stratified_replication_audit.h"
#include <stddef.h>
int main(void){
 wm_presealed_novelty_stratified_replication_plan p={0};
 wm_presealed_novelty_stratified_replication_audit_certificate c={0};
 (void)p;(void)c;
 return WM_PRESEALED_NOVELTY_STRATIFIED_REPLICATION_AUDIT_ABI_VERSION==167 &&
  WM_MAX_NOVELTY_STRATA==7 && offsetof(wm_novelty_stratum_replication_result,boundary_plan_id)%8==0?0:1;
}
