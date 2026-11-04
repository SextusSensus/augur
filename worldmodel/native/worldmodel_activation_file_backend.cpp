#include "worldmodel_activation_file_backend.h"
#include "worldmodel_portable_sha256.h"

#include <algorithm>
#include <cstring>
#include <filesystem>
#include <limits>

#if defined(_WIN32)
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <bcrypt.h>
#else
#include <cerrno>
#include <fcntl.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <unistd.h>
#if defined(__linux__)
#include <linux/memfd.h>
#include <linux/openat2.h>
#include <sys/syscall.h>
#endif
#endif

namespace worldmodel::activation_file {
namespace {

constexpr uint64_t max_file_bytes = UINT64_C(1073741824);

#if defined(_WIN32)
HANDLE win_handle(const Handle &h) {
  return reinterpret_cast<HANDLE>(h.native);
}
bool sha256(const std::vector<unsigned char> &raw,
            std::array<unsigned char, 32> &out) {
  BCRYPT_ALG_HANDLE a = nullptr;
  BCRYPT_HASH_HANDLE hash = nullptr;
  DWORD os = 0, got = 0;
  std::vector<unsigned char> obj;
  bool ok =
      BCryptOpenAlgorithmProvider(&a, BCRYPT_SHA256_ALGORITHM, nullptr, 0) >=
          0 &&
      BCryptGetProperty(a, BCRYPT_OBJECT_LENGTH, reinterpret_cast<PUCHAR>(&os),
                        sizeof(os), &got, 0) >= 0;
  if (ok) {
    obj.resize(os);
    ok = BCryptCreateHash(a, &hash, obj.data(), os, nullptr, 0, 0) >= 0 &&
         BCryptHashData(hash, const_cast<PUCHAR>(raw.data()),
                        static_cast<ULONG>(raw.size()), 0) >= 0 &&
         BCryptFinishHash(hash, out.data(), 32, 0) >= 0;
  }
  if (hash)
    BCryptDestroyHash(hash);
  if (a)
    BCryptCloseAlgorithmProvider(a, 0);
  return ok;
}
#else
bool sha256(const std::vector<unsigned char> &raw,
            std::array<unsigned char, 32> &out) {
  return worldmodel::crypto::sha256(raw.data(), raw.size(), out);
}
#endif

} // namespace

bool is_open(const Handle &h) {
#if defined(_WIN32)
  return h.native != -1 && win_handle(h) != INVALID_HANDLE_VALUE;
#else
  return h.native >= 0;
#endif
}

bool observe(const Handle &h, Observation &o) {
  if (!is_open(h))
    return false;
#if defined(_WIN32)
  const HANDLE file = win_handle(h);
  BY_HANDLE_FILE_INFORMATION info{};
  if (!GetFileInformationByHandle(file, &info))
    return false;
  o.backend = 1;
  o.device = info.dwVolumeSerialNumber;
  o.file =
      (static_cast<uint64_t>(info.nFileIndexHigh) << 32) | info.nFileIndexLow;
  o.length =
      (static_cast<uint64_t>(info.nFileSizeHigh) << 32) | info.nFileSizeLow;
  if (!o.length || o.length > max_file_bytes || o.length > SIZE_MAX)
    return false;
  o.bytes.resize(static_cast<size_t>(o.length));
  LARGE_INTEGER zero{};
  if (!SetFilePointerEx(file, zero, nullptr, FILE_BEGIN))
    return false;
  size_t off = 0;
  while (off < o.bytes.size()) {
    DWORD got = 0;
    const DWORD want = static_cast<DWORD>(
        std::min<size_t>(o.bytes.size() - off, UINT32_C(1048576)));
    if (!ReadFile(file, o.bytes.data() + off, want, &got, nullptr) || !got)
      return false;
    off += got;
  }
  SetFilePointerEx(file, zero, nullptr, FILE_BEGIN);
  DWORD flags = 0;
  o.noninheritable =
      GetHandleInformation(file, &flags) && !(flags & HANDLE_FLAG_INHERIT);
  o.write_excluded = true;
  o.delete_excluded = true;
  return sha256(o.bytes, o.sha256);
#else
  const int fd = static_cast<int>(h.native);
  struct stat st {};
  if (fstat(fd, &st) || !S_ISREG(st.st_mode) || st.st_size <= 0 ||
      static_cast<uint64_t>(st.st_size) > max_file_bytes)
    return false;
  o.backend = 2;
  o.device = static_cast<uint64_t>(st.st_dev);
  o.file = static_cast<uint64_t>(st.st_ino);
  o.length = static_cast<uint64_t>(st.st_size);
  o.bytes.resize(static_cast<size_t>(o.length));
  size_t off = 0;
  while (off < o.bytes.size()) {
    const ssize_t got = pread(fd, o.bytes.data() + off, o.bytes.size() - off,
                              static_cast<off_t>(off));
    if (got <= 0)
      return false;
    off += static_cast<size_t>(got);
  }
  const int flags = fcntl(fd, F_GETFD);
  o.noninheritable = flags >= 0 && (flags & FD_CLOEXEC);
  const int seals = fcntl(fd, F_GET_SEALS);
  o.immutable_snapshot = seals >= 0 && (seals & F_SEAL_SEAL) &&
                         (seals & F_SEAL_WRITE) && (seals & F_SEAL_GROW) &&
                         (seals & F_SEAL_SHRINK);
  o.write_excluded = o.immutable_snapshot;
  o.delete_excluded = o.immutable_snapshot;
  return sha256(o.bytes, o.sha256);
#endif
}

OpenResult open_declared_exact(const char *root_text, const char *relative_text,
                               const char *supplied_text, Handle &h,
                               Observation &o) {
  if (!root_text || !relative_text || !supplied_text || is_open(h))
    return OpenResult::invalid;
  std::error_code ec;
  const std::filesystem::path root(root_text), relative(relative_text),
      supplied(supplied_text);
  if (!root.is_absolute() || relative.empty() || relative.is_absolute() ||
      !supplied.is_absolute())
    return OpenResult::invalid;
  for (const auto &part : relative)
    if (part == "." || part == "..")
      return OpenResult::invalid;
  const auto canonical_root = std::filesystem::canonical(root, ec);
  if (ec || canonical_root != root.lexically_normal())
    return OpenResult::invalid;
  const auto declared =
      std::filesystem::canonical(canonical_root / relative, ec);
  if (ec)
    return OpenResult::unavailable;
  const auto canonical_supplied = std::filesystem::canonical(supplied, ec);
  if (ec)
    return OpenResult::unavailable;
  if (canonical_supplied != supplied.lexically_normal() ||
      declared != canonical_supplied)
    return OpenResult::invalid;
  o.canonical_path = canonical_supplied.string();
#if defined(_WIN32)
  SECURITY_ATTRIBUTES sa{sizeof(sa), nullptr, FALSE};
  HANDLE file =
      CreateFileA(o.canonical_path.c_str(), GENERIC_READ, FILE_SHARE_READ, &sa,
                  OPEN_EXISTING,
                  FILE_ATTRIBUTE_NORMAL | FILE_FLAG_SEQUENTIAL_SCAN, nullptr);
  if (file == INVALID_HANDLE_VALUE)
    return OpenResult::unavailable;
  h.native = reinterpret_cast<intptr_t>(file);
  if (!observe(h, o)) {
    close(h);
    return OpenResult::invalid;
  }
  return o.noninheritable && o.write_excluded && o.delete_excluded
             ? OpenResult::complete
             : OpenResult::containment_unavailable;
#elif defined(__linux__)
  const int rootfd =
      open(canonical_root.c_str(), O_RDONLY | O_DIRECTORY | O_CLOEXEC);
  if (rootfd < 0)
    return OpenResult::unavailable;
  int fd = -1;
#if defined(SYS_openat2)
  open_how how{};
  how.flags = O_RDONLY | O_CLOEXEC;
  how.resolve = RESOLVE_BENEATH | RESOLVE_NO_SYMLINKS | RESOLVE_NO_MAGICLINKS;
  fd = static_cast<int>(
      syscall(SYS_openat2, rootfd, relative.c_str(), &how, sizeof(how)));
#endif
  ::close(rootfd);
  if (fd < 0)
    return errno == ENOENT ? OpenResult::unavailable : OpenResult::invalid;
  Handle source{};
  source.native = fd;
  Observation source_observation{};
  if (!observe(source, source_observation)) {
    close(source);
    return OpenResult::invalid;
  }
#if defined(SYS_memfd_create)
  const int sealed = static_cast<int>(syscall(SYS_memfd_create,
                                              "worldmodel-authenticated-worker",
                                              MFD_CLOEXEC | MFD_ALLOW_SEALING));
  if (sealed < 0) {
    close(source);
    return OpenResult::containment_unavailable;
  }
  size_t written = 0;
  while (written < source_observation.bytes.size()) {
    const ssize_t n = write(sealed, source_observation.bytes.data() + written,
                            source_observation.bytes.size() - written);
    if (n <= 0) {
      ::close(sealed);
      close(source);
      return OpenResult::containment_unavailable;
    }
    written += static_cast<size_t>(n);
  }
  const bool executable = fchmod(sealed, S_IRUSR | S_IXUSR) == 0;
  const bool sealed_ok =
      executable &&
      fcntl(sealed, F_ADD_SEALS,
            F_SEAL_SEAL | F_SEAL_WRITE | F_SEAL_GROW | F_SEAL_SHRINK) == 0;
  close(source);
  if (!sealed_ok) {
    ::close(sealed);
    return OpenResult::containment_unavailable;
  }
  h.native = sealed;
  if (!observe(h, o) || !o.immutable_snapshot ||
      o.bytes != source_observation.bytes ||
      o.sha256 != source_observation.sha256) {
    close(h);
    return OpenResult::invalid;
  }
  o.canonical_path = canonical_supplied.string();
  return OpenResult::complete;
#else
  close(source);
  return OpenResult::containment_unavailable;
#endif
#else
  return OpenResult::containment_unavailable;
#endif
}

bool close(Handle &h) {
  if (!is_open(h))
    return false;
#if defined(_WIN32)
  const bool ok = CloseHandle(win_handle(h)) != 0;
#else
  const bool ok = ::close(static_cast<int>(h.native)) == 0;
#endif
  h.native = -1;
  return ok;
}

} // namespace worldmodel::activation_file
