#include "worldmodel_portable_sha256.h"
#include <array>
#include <cstring>
#include <iostream>
namespace {
bool hex(const std::array<unsigned char, 32> &d, const char *s) {
  static const char h[] = "0123456789abcdef";
  char out[65]{};
  for (size_t i = 0; i < d.size(); ++i) {
    out[2 * i] = h[d[i] >> 4];
    out[2 * i + 1] = h[d[i] & 15];
  }
  return std::strcmp(out, s) == 0;
}
} // namespace
int main() {
  std::array<unsigned char, 32> empty{}, abc{};
  const unsigned char text[] = {'a', 'b', 'c'};
  const bool a =
      worldmodel::crypto::sha256(nullptr, 0, empty) &&
      hex(empty,
          "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855");
  const bool b =
      worldmodel::crypto::sha256(text, sizeof(text), abc) &&
      hex(abc,
          "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");
  std::cout << "{\"round\":532,\"result\":\"" << ((a && b) ? "PASS" : "FAIL")
            << "\",\"empty_vector\":" << (a ? "true" : "false")
            << ",\"abc_vector\":" << (b ? "true" : "false")
            << ",\"project_complete\":false}" << std::endl;
  return a && b ? 0 : 1;
}
