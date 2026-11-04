#include "worldmodel_hybrid_branch_coverage.h"
#include <stddef.h>
int main(void){static wm_hybrid_branch_coverage_certificate c;return WM_HYBRID_BRANCH_COVERAGE_ABI_VERSION==66U&&WM_MAX_HYBRID_BRANCHES==8U&&sizeof(c.transitions)/sizeof(c.transitions[0])==8U?0:1;}
