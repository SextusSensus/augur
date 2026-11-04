#include "worldmodel_activation_file_backend.h"

#include <cstring>
#include <filesystem>
#include <iostream>
#if defined(__linux__)
#include <cerrno>
#include <unistd.h>
#endif

#if defined(_WIN32)
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#endif

int main(int argc, char **argv) {
  if (argc != 2)
    return 2;
  const std::filesystem::path worker =
      std::filesystem::weakly_canonical(argv[1]);
  const std::filesystem::path root = worker.parent_path();
  const std::string relative = worker.filename().string();
  worldmodel::activation_file::Handle handle{};
  worldmodel::activation_file::Observation first{};
  const auto opened = worldmodel::activation_file::open_declared_exact(
      root.string().c_str(), relative.c_str(), worker.string().c_str(), handle,
      first);
#if defined(_WIN32)
  const bool exact_snapshot =
      opened == worldmodel::activation_file::OpenResult::complete &&
      worldmodel::activation_file::is_open(handle) && first.noninheritable &&
      first.write_excluded && first.delete_excluded && first.length &&
      !first.bytes.empty();
  HANDLE blocked =
      CreateFileA(worker.string().c_str(), GENERIC_WRITE | DELETE,
                  FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                  nullptr, OPEN_EXISTING, 0, nullptr);
  const bool mutation_blocked = blocked == INVALID_HANDLE_VALUE;
  if (blocked != INVALID_HANDLE_VALUE)
    CloseHandle(blocked);
#else
  const bool exact_snapshot =
      opened == worldmodel::activation_file::OpenResult::complete &&
      worldmodel::activation_file::is_open(handle) && first.noninheritable &&
      first.immutable_snapshot && first.write_excluded &&
      first.delete_excluded && first.length && !first.bytes.empty();
  errno = 0;
  const unsigned char byte = 0;
  const bool mutation_blocked =
      write(static_cast<int>(handle.native), &byte, 1) < 0 && errno == EPERM;
#endif
  worldmodel::activation_file::Observation second{};
  const bool stable =
      worldmodel::activation_file::observe(handle, second) &&
      first.device == second.device && first.file == second.file &&
      first.length == second.length && first.sha256 == second.sha256 &&
      first.bytes == second.bytes;
  const bool closed_once = worldmodel::activation_file::close(handle) &&
                           !worldmodel::activation_file::close(handle) &&
                           !worldmodel::activation_file::is_open(handle);
#if defined(_WIN32)
  worldmodel::activation_file::Handle alias_handle{};
  worldmodel::activation_file::Observation alias_observation{};
  const auto alias_path =
      root / "worldmodel_activation_backend_same_bytes_alias.exe";
  bool alias_rejected = false;
  if (CopyFileA(worker.string().c_str(), alias_path.string().c_str(), FALSE)) {
    alias_rejected =
        worldmodel::activation_file::open_declared_exact(
            root.string().c_str(), relative.c_str(),
            alias_path.string().c_str(), alias_handle, alias_observation) ==
        worldmodel::activation_file::OpenResult::invalid;
    DeleteFileA(alias_path.string().c_str());
  }
#else
  worldmodel::activation_file::Handle alias_handle{};
  worldmodel::activation_file::Observation alias_observation{};
  std::error_code alias_error;
  const auto alias_path =
      root / "worldmodel_activation_backend_same_bytes_alias";
  const bool copied = std::filesystem::copy_file(
      worker, alias_path, std::filesystem::copy_options::overwrite_existing,
      alias_error);
  const bool alias_rejected =
      copied &&
      worldmodel::activation_file::open_declared_exact(
          root.string().c_str(), relative.c_str(), alias_path.string().c_str(),
          alias_handle, alias_observation) ==
          worldmodel::activation_file::OpenResult::invalid;
  std::filesystem::remove(alias_path, alias_error);
#endif
  worldmodel::activation_file::Handle missing_handle{};
  worldmodel::activation_file::Observation missing_observation{};
  const auto missing = worldmodel::activation_file::open_declared_exact(
      root.string().c_str(), "definitely_missing_worker",
      worker.string().c_str(), missing_handle, missing_observation);
  const bool unavailable_distinct =
      missing == worldmodel::activation_file::OpenResult::unavailable;
  const bool pass = exact_snapshot && mutation_blocked && stable &&
                    closed_once && alias_rejected && unavailable_distinct;
  std::cout << "{\"round\":532,\"result\":\"" << (pass ? "PASS" : "FAIL")
            << "\",\"backend\":" << first.backend
            << ",\"gates\":{\"exact_declared_file_opened\":"
            << (exact_snapshot ? "true" : "false")
            << ",\"mutation_blocked\":" << (mutation_blocked ? "true" : "false")
            << ",\"same_handle_observation_stable\":"
            << (stable ? "true" : "false")
            << ",\"close_exactly_once\":" << (closed_once ? "true" : "false")
            << ",\"same_bytes_alias_rejected\":"
            << (alias_rejected ? "true" : "false")
            << ",\"unavailable_distinct\":"
            << (unavailable_distinct ? "true" : "false")
            << "},\"linux_runtime_verified\":false,\"project_complete\":false}"
            << std::endl;
  return pass ? 0 : 1;
}
