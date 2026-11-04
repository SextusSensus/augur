#ifndef WORLDMODEL_PORTABLE_SHA256_H
#define WORLDMODEL_PORTABLE_SHA256_H

#include <array>
#include <cstddef>

namespace worldmodel::crypto {
bool sha256(const unsigned char* data,size_t size,std::array<unsigned char,32>& out);
}

#endif
