#ifndef WORLDMODEL_CANONICAL_CANDIDATE_PARTITION_H
#define WORLDMODEL_CANONICAL_CANDIDATE_PARTITION_H
#include "worldmodel_canonical_certificate.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_CANONICAL_CANDIDATE_PARTITION_ABI_VERSION UINT32_C(70)
#define WM_CANONICAL_CANDIDATE_PARTITION_SCHEMA UINT32_C(1)
#define WM_MAX_CANONICAL_CANDIDATE_PARTITION_BYTES UINT32_C(320)
WM_KIN_API uint32_t wm_canonical_candidate_partition_size(const wm_candidate_partition_certificate*,size_t*);
WM_KIN_API uint32_t wm_encode_canonical_candidate_partition(const wm_candidate_partition_certificate*,unsigned char*,size_t,size_t*);
WM_KIN_API uint32_t wm_decode_canonical_candidate_partition(const unsigned char*,size_t,wm_candidate_partition_certificate*);
WM_KIN_API uint32_t wm_digest_canonical_candidate_partition(const wm_candidate_partition_certificate*,uint64_t*);
#ifdef __cplusplus
}
#endif
#endif

