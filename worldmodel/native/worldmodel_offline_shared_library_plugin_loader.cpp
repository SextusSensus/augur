#include "worldmodel_offline_shared_library_plugin_loader.h"
#include <array>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>
#if defined(_WIN32)
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#else
#include <dlfcn.h>
#endif
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
thread_local wm_offline_plugin_loader_certificate scratch;
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
uint32_t rotr(uint32_t x, uint32_t n) { return (x >> n) | (x << (32 - n)); }
std::array<unsigned char, 32> sha256(const std::vector<unsigned char> &src) {
  static constexpr uint32_t k[64] = {
      0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1,
      0x923f82a4, 0xab1c5ed5, 0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3,
      0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174, 0xe49b69c1, 0xefbe4786,
      0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
      0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147,
      0x06ca6351, 0x14292967, 0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13,
      0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b,
      0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
      0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a,
      0x5b9cca4f, 0x682e6ff3, 0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208,
      0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2};
  std::vector<unsigned char> d = src;
  uint64_t bits = static_cast<uint64_t>(d.size()) * 8;
  d.push_back(0x80);
  while (d.size() % 64 != 56)
    d.push_back(0);
  for (int i = 7; i >= 0; --i)
    d.push_back(static_cast<unsigned char>(bits >> (i * 8)));
  uint32_t h[8] = {0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
                   0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19};
  for (size_t off = 0; off < d.size(); off += 64) {
    uint32_t w[64]{};
    for (uint32_t i = 0; i < 16; ++i)
      w[i] = (uint32_t(d[off + 4 * i]) << 24) |
             (uint32_t(d[off + 4 * i + 1]) << 16) |
             (uint32_t(d[off + 4 * i + 2]) << 8) | d[off + 4 * i + 3];
    for (uint32_t i = 16; i < 64; ++i) {
      uint32_t s0 = rotr(w[i - 15], 7) ^ rotr(w[i - 15], 18) ^ (w[i - 15] >> 3),
               s1 = rotr(w[i - 2], 17) ^ rotr(w[i - 2], 19) ^ (w[i - 2] >> 10);
      w[i] = w[i - 16] + s0 + w[i - 7] + s1;
    }
    uint32_t a = h[0], b = h[1], c = h[2], e = h[4], f = h[5], g = h[6],
             hh = h[7], dd = h[3];
    for (uint32_t i = 0; i < 64; ++i) {
      uint32_t s1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25),
               ch = (e & f) ^ (~e & g), t1 = hh + s1 + ch + k[i] + w[i],
               s0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22),
               maj = (a & b) ^ (a & c) ^ (b & c), t2 = s0 + maj;
      hh = g;
      g = f;
      f = e;
      e = dd + t1;
      dd = c;
      c = b;
      b = a;
      a = t1 + t2;
    }
    h[0] += a;
    h[1] += b;
    h[2] += c;
    h[3] += dd;
    h[4] += e;
    h[5] += f;
    h[6] += g;
    h[7] += hh;
  }
  std::array<unsigned char, 32> o{};
  for (uint32_t i = 0; i < 8; ++i)
    for (uint32_t j = 0; j < 4; ++j)
      o[4 * i + j] = static_cast<unsigned char>(h[i] >> (24 - 8 * j));
  return o;
}
bool file_bytes(const std::filesystem::path &p, std::vector<unsigned char> &v) {
  std::ifstream f(p, std::ios::binary);
  if (!f)
    return false;
  f.seekg(0, std::ios::end);
  auto n = f.tellg();
  if (n < 0)
    return false;
  v.resize(static_cast<size_t>(n));
  f.seekg(0);
  return v.empty() ||
         static_cast<bool>(f.read(reinterpret_cast<char *>(v.data()), n));
}
template <size_t N> bool fixed_string(const char (&a)[N], std::string &s) {
  const void *z = std::memchr(a, 0, N);
  if (!z)
    return false;
  s.assign(a, static_cast<const char *>(z) - a);
  return !s.empty();
}
bool contained(const std::filesystem::path &root,
               const std::filesystem::path &target) {
  auto ri = root.begin(), ti = target.begin();
  for (; ri != root.end(); ++ri, ++ti)
    if (ti == target.end() || *ri != *ti)
      return false;
  return true;
}
bool predecessor_ok(
    const wm_portable_model_provider_plugin_conformance_certificate &c,
    const wm_portable_model_provider_plugin_conformance_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 188 &&
         c.accepted == 1 && (c.status == 1 || c.status == 2) &&
         c.complete + c.abstained == 1 && c.evaluation_id &&
         !c.process_isolation_proven && !c.trained_model_quality_proven &&
         !c.semantic_physical_correctness_proven &&
         !c.causal_sufficiency_proven && !c.realtime_guarantee_proven &&
         !c.safety_proven && !c.deployment_authorized &&
         !c.controller_authorized && !c.runtime_active && !c.model_loaded &&
         !c.hardware_approved && !c.execution_authorized &&
         !c.policy_authorized && !c.safety_authorized && !c.os_library_loaded &&
         !c.network_accessed && !c.device_accessed && !c.actuator_accessed &&
         !c.reserved0 && !c.reserved1 && s.struct_size == sizeof(s) &&
         s.abi_version == 188 && s.status == c.status &&
         s.accepted == c.accepted && s.complete == c.complete &&
         s.abstained == c.abstained && s.proposal_only == 1 &&
         s.evaluation_id == c.evaluation_id &&
         s.plugin_conformant == c.plugin_conformant &&
         !s.trained_model_quality_proven &&
         !s.semantic_physical_correctness_proven &&
         !s.realtime_guarantee_proven && !s.safety_proven &&
         !s.deployment_authorized && !s.execution_authorized &&
         !s.os_library_loaded && !s.network_accessed && !s.device_accessed &&
         !s.actuator_accessed;
}
void event(wm_offline_plugin_loader_certificate &c, uint32_t type, bool ok,
           uint64_t table) {
  auto &i = c.events[c.event_count];
  i.sequence = c.event_count;
  i.event_type = type;
  i.succeeded = ok;
  i.bundle_id = c.bundle_id;
  i.function_table_identity = table;
  i.event_identity = cid(&i, sizeof(i) - sizeof(i.event_identity));
  ++c.event_count;
}
void fill(const wm_offline_plugin_loader_certificate &c,
          wm_offline_plugin_loader_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 189;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.target_class = c.target_class;
  s.event_count = c.event_count;
  s.predecessor_plugin_conformant = c.predecessor_plugin_conformant;
  s.bundle_manifest_valid = c.bundle_manifest_valid;
  s.path_policy_valid = c.path_policy_valid;
  s.platform_valid = c.platform_valid;
  s.dependency_policy_valid = c.dependency_policy_valid;
  s.before_sha256_valid = c.before_sha256_valid;
  s.library_loaded = c.library_loaded;
  s.symbol_resolved = c.symbol_resolved;
  s.table_identity_valid = c.table_identity_valid;
  s.smoke_conformance_valid = c.smoke_conformance_valid;
  s.library_unloaded = c.library_unloaded;
  s.file_unchanged = c.file_unchanged;
  s.valid_positive_load = c.valid_positive_load;
  s.valid_negative_load = c.valid_negative_load;
  s.evaluation_id = c.evaluation_id;
  s.plugin_conformance_evaluation_id = c.plugin_conformance_evaluation_id;
  s.bundle_id = c.bundle_id;
  s.plugin_binary_identity = c.plugin_binary_identity;
  s.function_table_identity = c.function_table_identity;
  s.loader_implementation_identity = c.loader_implementation_identity;
}
} // namespace
extern "C" uint32_t wm_load_offline_shared_library_plugin(
    const wm_offline_plugin_loader_request *r,
    wm_offline_plugin_loader_certificate *out,
    wm_offline_plugin_loader_summary *summary) {
  if (!r || !out || !summary || !r->plugin_conformance_certificate ||
      !r->plugin_conformance_summary || !r->session_certificate ||
      !r->session_summary || !r->provider_manifest || !r->transcript_suite ||
      !r->plugin_descriptor || !r->bundle_manifest)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 189 ||
      r->proposal_only != 1 || !r->evaluation_revision ||
      !r->receipt_capacity ||
      r->receipt_capacity > WM_OFFLINE_PLUGIN_MAX_EVENTS || r->reserved0 ||
      r->reserved1 || r->reserved2 || !r->evaluation_evidence_hash ||
      !r->evaluation_id || !r->evaluation_provenance_hash)
    return INVALID;
  const uint64_t expected[] = {
      r->expected_plugin_conformance_certificate_identity,
      r->expected_plugin_conformance_summary_identity,
      r->expected_session_certificate_identity,
      r->expected_session_summary_identity,
      r->expected_provider_manifest_identity,
      r->expected_transcript_suite_identity,
      r->expected_plugin_descriptor_identity,
      r->expected_bundle_manifest_identity,
      r->expected_plugin_binary_identity,
      r->expected_function_table_identity,
      r->expected_dependency_manifest_identity,
      r->expected_dependency_allowlist_identity,
      r->expected_loader_implementation_identity,
      r->expected_loader_toolchain_identity,
      r->expected_operating_system_policy_identity};
  for (uint32_t i = 0; i < 15; ++i)
    if (!expected[i])
      return INVALID;
  const void *inputs[] = {r,
                          r->plugin_conformance_certificate,
                          r->plugin_conformance_summary,
                          r->session_certificate,
                          r->session_summary,
                          r->provider_manifest,
                          r->transcript_suite,
                          r->plugin_descriptor,
                          r->bundle_manifest};
  const size_t sizes[] = {sizeof(*r),
                          sizeof(*r->plugin_conformance_certificate),
                          sizeof(*r->plugin_conformance_summary),
                          sizeof(*r->session_certificate),
                          sizeof(*r->session_summary),
                          sizeof(*r->provider_manifest),
                          sizeof(*r->transcript_suite),
                          sizeof(*r->plugin_descriptor),
                          sizeof(*r->bundle_manifest)};
  if (overlap(out, sizeof(*out), summary, sizeof(*summary)))
    return ALIAS;
  for (uint32_t i = 0; i < 9; ++i)
    if (overlap(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlap(summary, sizeof(*summary), inputs[i], sizes[i]))
      return ALIAS;
  const auto &pc = *r->plugin_conformance_certificate;
  const auto &ps = *r->plugin_conformance_summary;
  const auto &sc = *r->session_certificate;
  const auto &ss = *r->session_summary;
  const auto &p = *r->provider_manifest;
  const auto &q = *r->transcript_suite;
  const auto &d = *r->plugin_descriptor;
  const auto &m = *r->bundle_manifest;
  if (!predecessor_ok(pc, ps) || cid(&pc, sizeof(pc)) != expected[0] ||
      cid(&ps, sizeof(ps)) != expected[1] ||
      cid(&sc, sizeof(sc)) != expected[2] ||
      cid(&ss, sizeof(ss)) != expected[3] ||
      cid(&p, sizeof(p)) != expected[4] || cid(&q, sizeof(q)) != expected[5] ||
      cid(&d, sizeof(d)) != expected[6] || cid(&m, sizeof(m)) != expected[7])
    return INVALID;
  if (d.struct_size != sizeof(d) || d.abi_version != 188 ||
      d.proposal_only != 1 || pc.plugin_descriptor_identity != expected[6] ||
      pc.session_certificate_identity != expected[2] ||
      pc.provider_manifest_identity != expected[4] ||
      pc.transcript_suite_identity != expected[5])
    return INVALID;
  if (m.struct_size != sizeof(m) || m.abi_version != 189 ||
      m.proposal_only != 1 || !m.revision || m.library_available > 1 ||
      m.immutable_during_session != 1 ||
      m.calling_convention != WM_OFFLINE_PLUGIN_CALL_CDECL ||
      m.plugin_api_major != 1 || m.plugin_api_minor != 0 ||
      m.dependency_count > WM_OFFLINE_PLUGIN_MAX_DEPENDENCIES ||
      m.directory_search_disabled != 1 ||
      m.environment_resolution_disabled != 1 || m.network_access ||
      m.device_access || m.actuator_access || m.controller_access ||
      m.hardware_access || m.execution_access || m.reserved0 || m.reserved1 ||
      !m.evidence_hash || !m.bundle_id || !m.provenance_hash ||
      !m.sealing_identity ||
      m.plugin_conformance_certificate_identity != expected[0] ||
      m.plugin_descriptor_identity != expected[6] ||
      m.plugin_binary_identity != expected[8] ||
      m.function_table_identity != expected[9] ||
      m.dependency_manifest_identity != expected[10] ||
      m.dependency_allowlist_identity != expected[11] ||
      m.loader_implementation_identity != expected[12] ||
      m.loader_toolchain_identity != expected[13] ||
      m.operating_system_policy_identity != expected[14] || !m.file_length)
    return INVALID;
  for (uint32_t i = 0; i < m.dependency_count; ++i)
    if (!m.dependency_identities[i] || !m.allowlisted_dependency_identities[i])
      return INVALID;
  for (uint32_t i = m.dependency_count; i < WM_OFFLINE_PLUGIN_MAX_DEPENDENCIES;
       ++i)
    if (m.dependency_identities[i] || m.allowlisted_dependency_identities[i])
      return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 189;
  c.accepted = 1;
  c.evaluation_revision = r->evaluation_revision;
  c.target_class = q.target_class;
  c.predecessor_plugin_conformant = pc.plugin_conformant;
  c.identity_consistent = 1;
  c.bundle_manifest_valid = 1;
  c.evaluation_evidence_hash = r->evaluation_evidence_hash;
  c.evaluation_id = r->evaluation_id;
  c.evaluation_provenance_hash = r->evaluation_provenance_hash;
  c.plugin_conformance_certificate_identity = expected[0];
  c.plugin_conformance_evaluation_id = pc.evaluation_id;
  c.session_certificate_identity = expected[2];
  c.provider_manifest_identity = expected[4];
  c.transcript_suite_identity = expected[5];
  c.plugin_descriptor_identity = expected[6];
  c.bundle_manifest_identity = expected[7];
  c.bundle_id = m.bundle_id;
  c.plugin_binary_identity = expected[8];
  c.function_table_identity = expected[9];
  c.dependency_manifest_identity = expected[10];
  c.dependency_allowlist_identity = expected[11];
  c.loader_implementation_identity = expected[12];
  c.loader_toolchain_identity = expected[13];
  c.operating_system_policy_identity = expected[14];
  c.sealing_identity = m.sealing_identity;
  if (r->receipt_capacity < WM_OFFLINE_PLUGIN_MAX_EVENTS)
    c.abstention_reason = WM_OFFLINE_PLUGIN_ABSTAIN_CAPACITY;
  else if (pc.abstained || !m.library_available)
    c.abstention_reason = WM_OFFLINE_PLUGIN_ABSTAIN_LIBRARY_UNAVAILABLE;
  else {
    std::string root_s, rel_s, symbol;
    bool strings = fixed_string(m.canonical_bundle_root, root_s) &&
                   fixed_string(m.relative_library_path, rel_s) &&
                   fixed_string(m.entry_symbol, symbol);
    std::filesystem::path root = root_s, rel = rel_s, target;
    bool relok = strings && !rel.is_absolute();
    if (relok)
      for (const auto &part : rel)
        if (part == ".." || part == ".")
          relok = false;
    std::error_code ec;
    auto canon_root = std::filesystem::weakly_canonical(root, ec);
    c.canonical_root_valid =
        !ec && root.is_absolute() && canon_root == root.lexically_normal();
    target = std::filesystem::weakly_canonical(canon_root / rel, ec);
    c.root_containment_valid = !ec && contained(canon_root, target);
    c.no_indirection_valid = c.root_containment_valid &&
                             !std::filesystem::is_symlink(
                                 std::filesystem::symlink_status(target, ec));
    c.path_policy_valid = relok && c.canonical_root_valid &&
                          c.root_containment_valid && c.no_indirection_valid &&
                          symbol == "wm_provider_plugin_get_table_v1";
#if defined(_WIN32)
    c.platform_valid = m.platform == WM_OFFLINE_PLUGIN_PLATFORM_WINDOWS;
#else
    c.platform_valid = m.platform == WM_OFFLINE_PLUGIN_PLATFORM_LINUX;
#endif
#if defined(_M_X64) || defined(__x86_64__)
    c.architecture_valid = m.architecture == WM_OFFLINE_PLUGIN_ARCH_X86_64;
#endif
    c.calling_convention_valid = 1;
    c.dependency_policy_valid = m.dependency_count > 0;
    for (uint32_t i = 0; i < m.dependency_count; ++i)
      if (m.dependency_identities[i] != m.allowlisted_dependency_identities[i])
        c.dependency_policy_valid = 0;
    std::vector<unsigned char> before;
    c.before_length_valid = c.path_policy_valid && file_bytes(target, before) &&
                            before.size() == m.file_length;
    auto bh = sha256(before);
    std::memcpy(c.before_sha256, bh.data(), 32);
    c.before_sha256_valid = c.before_length_valid &&
                            std::memcmp(bh.data(), m.library_sha256, 32) == 0;
    bool eligible = pc.plugin_conformant && c.path_policy_valid &&
                    c.platform_valid && c.architecture_valid &&
                    c.calling_convention_valid && c.dependency_policy_valid &&
                    c.before_sha256_valid;
    const wm_portable_model_provider_plugin_function_table *table = nullptr;
    bool unloaded = false;
#if defined(_WIN32)
    HMODULE handle = nullptr;
    if (eligible)
      handle = LoadLibraryExA(target.string().c_str(), nullptr,
                              LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR |
                                  LOAD_LIBRARY_SEARCH_SYSTEM32);
    c.library_loaded = handle != nullptr;
    event(c, WM_OFFLINE_PLUGIN_EVENT_LOAD, c.library_loaded, 0);
    auto entry = handle ? reinterpret_cast<wm_provider_plugin_get_table_v1_fn>(
                              GetProcAddress(handle, symbol.c_str()))
                        : nullptr;
#else
    void *handle = nullptr;
    if (eligible)
      handle = dlopen(target.string().c_str(), RTLD_NOW | RTLD_LOCAL);
    c.library_loaded = handle != nullptr;
    event(c, WM_OFFLINE_PLUGIN_EVENT_LOAD, c.library_loaded, 0);
    auto entry = handle ? reinterpret_cast<wm_provider_plugin_get_table_v1_fn>(
                              dlsym(handle, symbol.c_str()))
                        : nullptr;
#endif
    c.symbol_resolved = entry != nullptr;
    event(c, WM_OFFLINE_PLUGIN_EVENT_RESOLVE, c.symbol_resolved, 0);
    if (entry && entry(&table) != 0)
      table = nullptr;
    c.table_identity_valid = table && table->struct_size == sizeof(*table) &&
                             table->api_major == 1 && table->api_minor == 0 &&
                             !table->reserved0 &&
                             table->function_table_identity == expected[9];
    event(c, WM_OFFLINE_PLUGIN_EVENT_TABLE, c.table_identity_valid,
          table ? table->function_table_identity : 0);
    wm_portable_model_provider_plugin_conformance_certificate smoke{};
    wm_portable_model_provider_plugin_conformance_summary smokes{};
    if (c.table_identity_valid) {
      wm_portable_model_provider_plugin_conformance_request pr{};
      pr.struct_size = sizeof(pr);
      pr.abi_version = 188;
      pr.proposal_only = 1;
      pr.evaluation_revision = r->evaluation_revision;
      pr.certificate_step_capacity = q.step_count;
      pr.evaluation_evidence_hash = r->evaluation_evidence_hash;
      pr.evaluation_id = r->evaluation_id + UINT64_C(1000);
      pr.evaluation_provenance_hash = r->evaluation_provenance_hash;
      pr.expected_session_certificate_identity = expected[2];
      pr.expected_session_summary_identity = expected[3];
      pr.expected_provider_manifest_identity = expected[4];
      pr.expected_transcript_suite_identity = expected[5];
      pr.expected_plugin_descriptor_identity = expected[6];
      pr.expected_function_table_identity = expected[9];
      pr.expected_plugin_binary_identity = expected[8];
      pr.expected_build_toolchain_identity = d.build_toolchain_identity;
      pr.expected_model_loader_identity = d.model_loader_identity;
      pr.expected_tensor_schema_identity = d.tensor_schema_identity;
      pr.session_certificate = &sc;
      pr.session_summary = &ss;
      pr.provider_manifest = &p;
      pr.transcript_suite = &q;
      pr.plugin_descriptor = &d;
      pr.function_table = table;
      c.smoke_conformance_valid =
          wm_verify_portable_model_provider_plugin_conformance(&pr, &smoke,
                                                               &smokes) == 0 &&
          smoke.plugin_conformant;
    }
    event(c, WM_OFFLINE_PLUGIN_EVENT_SMOKE, c.smoke_conformance_valid,
          table ? table->function_table_identity : 0);
    table = nullptr;
    c.table_released = 1;
    event(c, WM_OFFLINE_PLUGIN_EVENT_RELEASE, true, 0);
#if defined(_WIN32)
    if (handle) {
      unloaded = FreeLibrary(handle) != 0;
      handle = nullptr;
    }
#else
    if (handle) {
      unloaded = dlclose(handle) == 0;
      handle = nullptr;
    }
#endif
    c.library_unloaded = unloaded;
    c.unload_exactly_once_valid = unloaded;
    c.post_unload_table_use_denied = table == nullptr;
    event(c, WM_OFFLINE_PLUGIN_EVENT_UNLOAD, unloaded, 0);
    std::vector<unsigned char> after;
    c.after_length_valid =
        file_bytes(target, after) && after.size() == m.file_length;
    auto ah = sha256(after);
    std::memcpy(c.after_sha256, ah.data(), 32);
    c.after_sha256_valid = c.after_length_valid &&
                           std::memcmp(ah.data(), m.library_sha256, 32) == 0;
    c.file_unchanged = c.before_sha256_valid && c.after_sha256_valid &&
                       std::memcmp(c.before_sha256, c.after_sha256, 32) == 0;
    c.valid_positive_load = eligible && c.library_loaded && c.symbol_resolved &&
                            c.table_identity_valid &&
                            c.smoke_conformance_valid && c.table_released &&
                            c.library_unloaded && c.unload_exactly_once_valid &&
                            c.post_unload_table_use_denied && c.file_unchanged;
    c.valid_negative_load = !c.valid_positive_load;
  }
  if (c.abstention_reason) {
    c.status = WM_OFFLINE_PLUGIN_ABSTAINED;
    c.abstained = 1;
  } else {
    c.status = WM_OFFLINE_PLUGIN_COMPLETE;
    c.complete = 1;
  }
  wm_offline_plugin_loader_summary s{};
  fill(c, s);
  *out = c;
  *summary = s;
  return 0;
}
