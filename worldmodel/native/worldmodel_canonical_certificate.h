#ifndef WORLDMODEL_CANONICAL_CERTIFICATE_H
#define WORLDMODEL_CANONICAL_CERTIFICATE_H
#include "worldmodel_certificate_arena.h"
#ifdef __cplusplus
extern "C" {
#endif
#define WM_CANONICAL_CERTIFICATE_ABI_VERSION UINT32_C(69)
#define WM_CANONICAL_ARENA_SCHEMA UINT32_C(1)
#define WM_CANONICAL_BYTE_ORDER_MARKER UINT32_C(0x01020304)
#define WM_MAX_CANONICAL_ARENA_BYTES UINT32_C(952)
WM_KIN_API uint32_t wm_canonical_arena_size(const wm_certificate_arena_certificate*,size_t*);
WM_KIN_API uint32_t wm_encode_canonical_arena(const wm_certificate_arena_certificate*,unsigned char*,size_t,size_t*);
WM_KIN_API uint32_t wm_decode_canonical_arena(const unsigned char*,size_t,wm_certificate_arena_certificate*);
WM_KIN_API uint32_t wm_digest_canonical_arena(const wm_certificate_arena_certificate*,uint64_t*);
#ifdef __cplusplus
}
#endif
#endif
