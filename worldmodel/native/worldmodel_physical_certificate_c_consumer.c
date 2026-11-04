#include "worldmodel_physical_certificate.h"
#include <stdio.h>
int main(void){printf("%u %zu %zu %zu %zu\n",WM_PHYSICAL_CERTIFICATE_ABI_VERSION,sizeof(wm_physical_request),sizeof(wm_physical_inputs),sizeof(wm_physical_certificate),sizeof(wm_physical_summary));return WM_PHYSICAL_CERTIFICATE_ABI_VERSION==12?0:1;}
