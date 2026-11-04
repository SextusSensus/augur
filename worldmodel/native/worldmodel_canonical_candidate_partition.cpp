#include "worldmodel_canonical_candidate_partition.h"
#include <cstddef>
#include <cstring>
namespace {
constexpr uint32_t INVALID = 1, CAPACITY = 2;
thread_local unsigned char scratch[WM_MAX_CANONICAL_CANDIDATE_PARTITION_BYTES];
thread_local wm_candidate_partition_certificate decoded;
bool sem(const wm_candidate_partition_certificate &c) {
  if (c.struct_size != sizeof(c) || c.abi_version != 50 || c.accepted != 1 ||
      !c.candidate_count || c.candidate_count > WM_MAX_PARTITION_CANDIDATES ||
      c.exact_admissible_count + c.geometric_admissible_count +
              c.rejected_count + c.unresolved_count !=
          c.candidate_count ||
      !c.partition_evidence_hash || !c.action_space_id || !c.provenance_hash)
    return false;
  const uint64_t *sets[] = {c.exact_admissible_ids, c.geometric_admissible_ids,
                            c.rejected_ids, c.unresolved_ids};
  const uint32_t counts[] = {c.exact_admissible_count,
                             c.geometric_admissible_count, c.rejected_count,
                             c.unresolved_count};
  for (unsigned s = 0; s < 4; ++s)
    for (uint32_t k = 0; k < counts[s]; ++k) {
      if (!sets[s][k] || (k && sets[s][k] <= sets[s][k - 1]))
        return false;
      for (unsigned q = 0; q <= s; ++q) {
        uint32_t end = q == s ? k : counts[q];
        for (uint32_t j = 0; j < end; ++j)
          if (sets[q][j] == sets[s][k])
            return false;
      }
    }
  return true;
}
size_t count(const wm_candidate_partition_certificate &c) {
  return 64u + 8u * c.candidate_count;
}
void u32(unsigned char *&p, uint32_t v) {
  for (unsigned k = 0; k < 4; ++k)
    *p++ = (unsigned char)(v >> (8 * k));
}
void u64(unsigned char *&p, uint64_t v) {
  for (unsigned k = 0; k < 8; ++k)
    *p++ = (unsigned char)(v >> (8 * k));
}
bool r32(const unsigned char *&p, const unsigned char *e, uint32_t &v) {
  if ((size_t)(e - p) < 4)
    return false;
  v = 0;
  for (unsigned k = 0; k < 4; ++k)
    v |= (uint32_t)*p++ << (8 * k);
  return true;
}
bool r64(const unsigned char *&p, const unsigned char *e, uint64_t &v) {
  if ((size_t)(e - p) < 8)
    return false;
  v = 0;
  for (unsigned k = 0; k < 8; ++k)
    v |= (uint64_t)*p++ << (8 * k);
  return true;
}
void encode(const wm_candidate_partition_certificate &c, unsigned char *out) {
  auto *p = out;
  *p++ = 'W';
  *p++ = 'M';
  *p++ = 'C';
  *p++ = 'P';
  u32(p, 1);
  u32(p, WM_CANONICAL_BYTE_ORDER_MARKER);
  u32(p, (uint32_t)count(c));
  u32(p, c.accepted);
  u32(p, c.candidate_count);
  u32(p, c.exact_admissible_count);
  u32(p, c.geometric_admissible_count);
  u32(p, c.rejected_count);
  u32(p, c.unresolved_count);
  u64(p, c.partition_evidence_hash);
  u64(p, c.action_space_id);
  u64(p, c.provenance_hash);
  const uint64_t *sets[] = {c.exact_admissible_ids, c.geometric_admissible_ids,
                            c.rejected_ids, c.unresolved_ids};
  const uint32_t counts[] = {c.exact_admissible_count,
                             c.geometric_admissible_count, c.rejected_count,
                             c.unresolved_count};
  for (unsigned s = 0; s < 4; ++s)
    for (uint32_t k = 0; k < counts[s]; ++k)
      u64(p, sets[s][k]);
}
} // namespace
extern "C" uint32_t wm_canonical_candidate_partition_size(
    const wm_candidate_partition_certificate *c, size_t *out) {
  if (!c || !out || !sem(*c))
    return INVALID;
  *out = count(*c);
  return 0;
}
extern "C" uint32_t wm_encode_canonical_candidate_partition(
    const wm_candidate_partition_certificate *c, unsigned char *out, size_t cap,
    size_t *written) {
  if (!c || !out || !written || !sem(*c))
    return INVALID;
  size_t n = count(*c);
  if (cap < n)
    return CAPACITY;
  encode(*c, scratch);
  std::memcpy(out, scratch, n);
  *written = n;
  return 0;
}
extern "C" uint32_t wm_decode_canonical_candidate_partition(
    const unsigned char *in, size_t n,
    wm_candidate_partition_certificate *out) {
  if (!in || !out || n < 64 || n > WM_MAX_CANONICAL_CANDIDATE_PARTITION_BYTES)
    return INVALID;
  const auto *p = in, *e = in + n;
  if (*p++ != 'W' || *p++ != 'M' || *p++ != 'C' || *p++ != 'P')
    return INVALID;
  uint32_t schema = 0, order = 0, length = 0;
  if (!r32(p, e, schema) || !r32(p, e, order) || !r32(p, e, length) ||
      schema != 1 || order != WM_CANONICAL_BYTE_ORDER_MARKER || length != n)
    return INVALID;
  auto &c = decoded;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 50;
  if (!r32(p, e, c.accepted) || !r32(p, e, c.candidate_count) ||
      !r32(p, e, c.exact_admissible_count) ||
      !r32(p, e, c.geometric_admissible_count) ||
      !r32(p, e, c.rejected_count) || !r32(p, e, c.unresolved_count) ||
      !r64(p, e, c.partition_evidence_hash) || !r64(p, e, c.action_space_id) ||
      !r64(p, e, c.provenance_hash) || count(c) != n)
    return INVALID;
  uint64_t *sets[] = {c.exact_admissible_ids, c.geometric_admissible_ids,
                      c.rejected_ids, c.unresolved_ids};
  const uint32_t counts[] = {c.exact_admissible_count,
                             c.geometric_admissible_count, c.rejected_count,
                             c.unresolved_count};
  for (unsigned s = 0; s < 4; ++s)
    for (uint32_t k = 0; k < counts[s]; ++k)
      if (!r64(p, e, sets[s][k]))
        return INVALID;
  if (p != e || !sem(c))
    return INVALID;
  *out = c;
  return 0;
}
extern "C" uint32_t wm_digest_canonical_candidate_partition(
    const wm_candidate_partition_certificate *c, uint64_t *out) {
  if (!c || !out || !sem(*c))
    return INVALID;
  size_t n = count(*c);
  encode(*c, scratch);
  *out = wm_certificate_content_id(scratch, n);
  return 0;
}
