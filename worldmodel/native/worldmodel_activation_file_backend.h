#ifndef WORLDMODEL_ACTIVATION_FILE_BACKEND_H
#define WORLDMODEL_ACTIVATION_FILE_BACKEND_H

#include <array>
#include <cstdint>
#include <string>
#include <vector>

namespace worldmodel::activation_file {

enum class OpenResult : uint32_t { complete = 0, unavailable = 1, invalid = 2, containment_unavailable = 3 };

struct Handle {
 intptr_t native = -1;
};

struct Observation {
 uint32_t backend = 0;
 bool noninheritable = false;
 bool write_excluded = false;
 bool delete_excluded = false;
 bool immutable_snapshot = false;
 uint64_t device = 0;
 uint64_t file = 0;
 uint64_t length = 0;
 std::array<unsigned char,32> sha256{};
 std::vector<unsigned char> bytes;
 std::string canonical_path;
};

OpenResult open_declared_exact(const char* bundle_root,const char* relative_worker,
 const char* supplied_canonical_path,Handle& handle,Observation& observation);
bool observe(const Handle& handle,Observation& observation);
bool close(Handle& handle);
bool is_open(const Handle& handle);

} // namespace worldmodel::activation_file

#endif
