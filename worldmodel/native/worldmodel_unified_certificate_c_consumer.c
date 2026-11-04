#include "worldmodel_unified_certificate.h"
#include <stddef.h>
#include <stdio.h>
int main(void){printf("{\"abi\":%u,\"offsets\":[%zu,%zu,%zu],\"sizes\":[%zu,%zu]}\n",WM_UNIFIED_CERTIFICATE_ABI_VERSION,offsetof(wm_unified_geometric_certificate,external_certificate),offsetof(wm_unified_geometric_certificate,self_certificate),offsetof(wm_unified_certificate_summary,proposal_only),sizeof(wm_unified_geometric_certificate),sizeof(wm_unified_certificate_summary));return 0;}
