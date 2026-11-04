#include "worldmodel_independent_interventional_coverage_replication_audit.h"
#include <stddef.h>
int main(void){
 wm_independent_interventional_coverage_replication_audit_request q={0};
 wm_independent_interventional_coverage_replication_audit_certificate c={0};
 return WM_INDEPENDENT_INTERVENTIONAL_COVERAGE_REPLICATION_AUDIT_ABI_VERSION==158u&&sizeof(c)>sizeof(q)&&offsetof(wm_interventional_coverage_replication_batch,coverage_audit)>0?0:1;
}
