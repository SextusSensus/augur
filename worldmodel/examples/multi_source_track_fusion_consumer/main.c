#include <worldmodel_multi_source_track_fusion_persistence.h>
int main(void){wm_multi_source_track_fusion_request q={0};wm_multi_source_track_fusion_certificate c={0};wm_multi_source_track_fusion_summary s={0};q.struct_size=(uint32_t)sizeof(q);q.abi_version=WM_MULTI_SOURCE_TRACK_FUSION_ABI_VERSION;return (int)(c.accepted+s.accepted);}
