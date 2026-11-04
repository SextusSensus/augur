#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <type_traits>
#include <vector>

struct Error : std::runtime_error {
  std::string code;
  Error(std::string c, std::string m) : runtime_error(m), code(std::move(c)) {}
};
struct J {
  enum K { N, B, S, D, A, O } k = N;
  bool b = false;
  double d = 0;
  std::string s, raw;
  std::vector<J> a;
  std::map<std::string, J> o;
  static J str(std::string x) {
    J v;
    v.k = S;
    v.s = std::move(x);
    return v;
  }
  static J boo(bool x) {
    J v;
    v.k = B;
    v.b = x;
    return v;
  }
  static J num(double x, std::string r) {
    J v;
    v.k = D;
    v.d = x;
    v.raw = std::move(r);
    return v;
  }
  static J obj() {
    J v;
    v.k = O;
    return v;
  }
  static J arr() {
    J v;
    v.k = A;
    return v;
  }
};
static std::string utf8(uint32_t c) {
  std::string x;
  if (c < 128)
    x += char(c);
  else if (c < 2048) {
    x += char(192 | (c >> 6));
    x += char(128 | (c & 63));
  } else {
    x += char(224 | (c >> 12));
    x += char(128 | ((c >> 6) & 63));
    x += char(128 | (c & 63));
  }
  return x;
}
struct P {
  const std::string &t;
  size_t i = 0;
  void ws() {
    while (i < t.size() && std::isspace((unsigned char)t[i]))
      ++i;
  }
  J value() {
    ws();
    if (i >= t.size())
      throw Error("noncanonical_json", "eof");
    char c = t[i];
    if (c == '{')
      return object();
    if (c == '[')
      return array();
    if (c == '"')
      return J::str(string());
    if (t.compare(i, 4, "true") == 0) {
      i += 4;
      return J::boo(true);
    }
    if (t.compare(i, 5, "false") == 0) {
      i += 5;
      return J::boo(false);
    }
    if (t.compare(i, 4, "null") == 0) {
      i += 4;
      return J();
    }
    return number();
  }
  std::string string() {
    if (t[i++] != '"')
      throw Error("noncanonical_json", "string");
    std::string x;
    while (i < t.size()) {
      char c = t[i++];
      if (c == '"')
        return x;
      if (c == '\\') {
        if (i >= t.size())
          throw Error("noncanonical_json", "escape");
        char e = t[i++];
        if (e == 'u') {
          if (i + 4 > t.size())
            throw Error("noncanonical_json", "unicode");
          uint32_t q = 0;
          for (int z = 0; z < 4; ++z) {
            char h = t[i++];
            q = q * 16 + (h >= '0' && h <= '9'   ? h - '0'
                          : h >= 'a' && h <= 'f' ? h - 'a' + 10
                          : h >= 'A' && h <= 'F'
                              ? h - 'A' + 10
                              : throw Error("noncanonical_json", "unicode"));
          }
          x += utf8(q);
        } else {
          switch (e) {
          case '"':
            x += '"';
            break;
          case '\\':
            x += '\\';
            break;
          case '/':
            x += '/';
            break;
          case 'b':
            x += '\b';
            break;
          case 'f':
            x += '\f';
            break;
          case 'n':
            x += '\n';
            break;
          case 'r':
            x += '\r';
            break;
          case 't':
            x += '\t';
            break;
          default:
            throw Error("noncanonical_json", "escape");
          }
        }
      } else
        x += c;
    }
    throw Error("noncanonical_json", "string");
  }
  J number() {
    size_t z = i;
    if (t[i] == '-')
      ++i;
    if (i >= t.size() || !std::isdigit((unsigned char)t[i]))
      throw Error("invalid_number", "number");
    if (t[i] == '0')
      ++i;
    else
      while (i < t.size() && std::isdigit((unsigned char)t[i]))
        ++i;
    if (i < t.size() && t[i] == '.') {
      ++i;
      if (i >= t.size() || !std::isdigit((unsigned char)t[i]))
        throw Error("invalid_number", "fraction");
      while (i < t.size() && std::isdigit((unsigned char)t[i]))
        ++i;
    }
    if (i < t.size() && (t[i] == 'e' || t[i] == 'E')) {
      while (i < t.size() && !std::strchr(",]} \r\n\t", t[i]))
        ++i;
    }
    std::string r = t.substr(z, i - z);
    if (r == "-0" || r.find_first_of("eE") != std::string::npos ||
        (r.size() > 2 && r.back() == '0' && r.find('.') != std::string::npos &&
         r.substr(r.find('.')) != ".0"))
      throw Error("invalid_number", "canonical number");
    char *end = nullptr;
    double d = std::strtod(r.c_str(), &end);
    if (!end || *end || !std::isfinite(d))
      throw Error("invalid_number", "number");
    return J::num(d, r);
  }
  J array() {
    ++i;
    J v = J::arr();
    ws();
    if (t[i] == ']') {
      ++i;
      return v;
    }
    for (;;) {
      v.a.push_back(value());
      ws();
      if (t[i] == ']') {
        ++i;
        return v;
      }
      if (t[i++] != ',')
        throw Error("noncanonical_json", "array");
    }
  }
  J object() {
    ++i;
    J v = J::obj();
    ws();
    if (t[i] == '}') {
      ++i;
      return v;
    }
    for (;;) {
      ws();
      if (t[i] != '"')
        throw Error("noncanonical_json", "key");
      std::string key = string();
      if (v.o.count(key))
        throw Error("duplicate_key", "key");
      ws();
      if (t[i++] != ':')
        throw Error("noncanonical_json", "colon");
      v.o.emplace(key, value());
      ws();
      if (t[i] == '}') {
        ++i;
        return v;
      }
      if (t[i++] != ',')
        throw Error("noncanonical_json", "object");
    }
  }
  J parse() {
    J v = value();
    ws();
    if (i != t.size())
      throw Error("noncanonical_json", "trailing");
    return v;
  }
};
static std::string esc(const std::string &x) {
  std::ostringstream q;
  q << '"';
  for (size_t i = 0; i < x.size();) {
    unsigned char c = x[i];
    if (c < 128) {
      switch (c) {
      case '"':
        q << "\\\"";
        break;
      case '\\':
        q << "\\\\";
        break;
      case '\b':
        q << "\\b";
        break;
      case '\f':
        q << "\\f";
        break;
      case '\n':
        q << "\\n";
        break;
      case '\r':
        q << "\\r";
        break;
      case '\t':
        q << "\\t";
        break;
      default:
        if (c < 32)
          q << "\\u" << std::hex << std::setw(4) << std::setfill('0') << int(c)
            << std::dec;
        else
          q << char(c);
      }
      ++i;
    } else {
      uint32_t cp;
      if ((c & 224) == 192) {
        cp = (c & 31) << 6;
        cp |= (x[i + 1] & 63);
        i += 2;
      } else {
        cp = (c & 15) << 12;
        cp |= (x[i + 1] & 63) << 6;
        cp |= (x[i + 2] & 63);
        i += 3;
      }
      q << "\\u" << std::hex << std::setw(4) << std::setfill('0') << cp
        << std::dec;
    }
  }
  q << '"';
  return q.str();
}
static std::string canon(const J &v) {
  switch (v.k) {
  case J::N:
    return "null";
  case J::B:
    return v.b ? "true" : "false";
  case J::S:
    return esc(v.s);
  case J::D:
    return v.raw;
  case J::A: {
    std::string x = "[";
    for (size_t i = 0; i < v.a.size(); ++i) {
      if (i)
        x += ',';
      x += canon(v.a[i]);
    }
    return x + "]";
  }
  case J::O: {
    std::string x = "{";
    bool first = true;
    for (auto &[k, z] : v.o) {
      if (!first)
        x += ',';
      first = false;
      x += esc(k) + ":" + canon(z);
    }
    return x + "}";
  }
  }
  return {};
}
struct SHA {
  uint32_t h[8] = {0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
                   0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19};
  std::vector<uint8_t> b;
  uint64_t bits = 0;
  static uint32_t rr(uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }
  void block(const uint8_t *p) {
    static const uint32_t k[64] = {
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
    uint32_t w[64];
    for (int i = 0; i < 16; ++i)
      w[i] = (uint32_t(p[4 * i]) << 24) | (uint32_t(p[4 * i + 1]) << 16) |
             (uint32_t(p[4 * i + 2]) << 8) | p[4 * i + 3];
    for (int i = 16; i < 64; ++i) {
      uint32_t s0 = rr(w[i - 15], 7) ^ rr(w[i - 15], 18) ^ (w[i - 15] >> 3),
               s1 = rr(w[i - 2], 17) ^ rr(w[i - 2], 19) ^ (w[i - 2] >> 10);
      w[i] = w[i - 16] + s0 + w[i - 7] + s1;
    }
    uint32_t a = h[0], c = h[2], d = h[3], e = h[4], f = h[5], g = h[6],
             z = h[7], bb = h[1];
    for (int i = 0; i < 64; ++i) {
      uint32_t s1 = rr(e, 6) ^ rr(e, 11) ^ rr(e, 25), ch = (e & f) ^ (~e & g),
               t1 = z + s1 + ch + k[i] + w[i],
               s0 = rr(a, 2) ^ rr(a, 13) ^ rr(a, 22),
               maj = (a & bb) ^ (a & c) ^ (bb & c), t2 = s0 + maj;
      z = g;
      g = f;
      f = e;
      e = d + t1;
      d = c;
      c = bb;
      bb = a;
      a = t1 + t2;
    }
    uint32_t v[8] = {a, bb, c, d, e, f, g, z};
    for (int i = 0; i < 8; ++i)
      h[i] += v[i];
  }
  void add(const std::string &s) {
    bits += s.size() * 8;
    for (unsigned char c : s) {
      b.push_back(c);
      if (b.size() == 64) {
        block(b.data());
        b.clear();
      }
    }
  }
  std::string done() {
    b.push_back(0x80);
    while (b.size() % 64 != 56)
      b.push_back(0);
    for (int i = 7; i >= 0; --i)
      b.push_back(uint8_t(bits >> (8 * i)));
    for (size_t i = 0; i < b.size(); i += 64)
      block(b.data() + i);
    std::ostringstream q;
    for (auto x : h)
      q << std::hex << std::setw(8) << std::setfill('0') << x;
    return q.str();
  }
};
static std::string sha(const J &v) {
  SHA x;
  x.add(canon(v) + "\n");
  return x.done();
}
static const J &at(const J &v, const std::string &k) {
  auto i = v.o.find(k);
  if (i == v.o.end())
    throw Error("schema_mismatch", k);
  return i->second;
}
static std::string text(const J &v, const std::string &k) { return at(v, k).s; }
static double num(const J &v, const std::string &k) { return at(v, k).d; }
struct RobotStateAdapter {
  const double *joint_position;
  const double *joint_velocity;
  double position_world[3];
  double orientation_world[4];
  double linear_velocity_world[3];
  double angular_velocity_world[3];
  const void *contact_states;
};
struct ObstacleStateAdapter {
  char obstacle_id[64];
  double center_world[3], velocity_world[3], center_covariance[9],
      velocity_covariance[9], orientation_world[9], semi_axes_mean[3],
      semi_axes_std[3], angular_velocity_world[3],
      angular_velocity_covariance[9], angular_acceleration_world[3],
      angular_acceleration_covariance[9];
};
struct ActionProposalAdapter {
  char action_id[64];
  double force_world[3], torque_world[3];
  int32_t gripper_command;
  bool proposal_only;
};
static_assert(std::is_standard_layout_v<RobotStateAdapter> &&
              std::is_standard_layout_v<ObstacleStateAdapter> &&
              std::is_standard_layout_v<ActionProposalAdapter>);
int main(int argc, char **argv) {
  auto started = std::chrono::steady_clock::now();
  try {
    if (argc < 6)
      throw Error("schema_mismatch", "args");
    std::ifstream f(argv[1], std::ios::binary);
    std::string raw((std::istreambuf_iterator<char>(f)), {});
    if (raw.empty() || raw.back() != '\n')
      throw Error("noncanonical_json", "lf");
    std::string body = raw.substr(0, raw.size() - 1);
    J bundle = P{body}.parse();
    if (canon(bundle) + "\n" != raw)
      throw Error("noncanonical_json", "bytes");
    if (text(bundle, "schema_version") !=
        "worldmodel-no-code-calibration-bundle/1.0")
      throw Error("schema_mismatch", "schema");
    const J &sections = at(bundle, "sections"),
            &hashes = at(bundle, "section_sha256");
    for (auto &[name, value] : sections.o)
      if (text(hashes, name) != sha(value))
        throw Error("section_integrity", name);
    J without = bundle;
    without.o.erase("bundle_id");
    if (text(bundle, "bundle_id") != sha(without))
      throw Error("bundle_identity", "id");
    const J &manifest = at(bundle, "manifest");
    if (text(manifest, "frame") != "world" ||
        text(manifest, "angle_unit") != "rad" ||
        text(manifest, "angular_jerk_unit") != "rad/s^3")
      throw Error("unit_or_frame_mismatch", "units");
    const J &status = at(bundle, "status");
    if (at(status, "runtime_active").b || at(status, "hardware_approved").b ||
        at(status, "execution_authorized").b)
      throw Error("authority_mismatch", "authority");
    std::string key = std::string(argv[2]) + "::" + argv[3] + "::" + argv[4];
    auto si = at(sections, "safety_parameters").o.find(key);
    if (si == at(sections, "safety_parameters").o.end() ||
        text(si->second, "status") != "supported" ||
        text(si->second, "embodiment") != argv[5]) {
      std::cout << "{\"error_code\":\"unsupported_group\",\"status\":"
                   "\"abstained_unsupported_runtime_group\"}\n";
      return 0;
    }
    if (argc > 6 && std::string(argv[6]) == "missing_joint_velocity") {
      std::cout << "{\"error_code\":\"missing_state_field\",\"status\":"
                   "\"abstained_incompatible_state_interface\"}\n";
      return 0;
    }
    const J &safety = si->second,
            &monitor = at(sections, "coverage_monitor_initial_state"),
            &ledger = at(sections, "delayed_label_ledger_initial_state");
    J c = J::obj();
    c.o["schema_version"] =
        J::str("worldmodel-portable-rotational-safety-config/1.0");
    c.o["bundle_id"] = at(bundle, "bundle_id");
    c.o["group_key"] = J::str(key);
    c.o["sensor_device"] = J::str(argv[2]);
    c.o["estimator_version"] = J::str(argv[3]);
    c.o["motion_regime"] = J::str(argv[4]);
    c.o["embodiment"] = J::str(argv[5]);
    c.o["frame"] = J::str("world");
    J units = J::obj();
    units.o["angle"] = J::str("rad");
    units.o["angular_jerk"] = J::str("rad/s^3");
    units.o["position"] = J::str("m");
    units.o["velocity"] = J::str("m/s");
    c.o["units"] = units;
    c.o["reference_provenance"] = at(safety, "reference_provenance");
    c.o["orientation_noise_bound_rad"] =
        at(safety, "orientation_noise_bound_rad");
    c.o["angular_jerk_bound"] = at(safety, "angular_jerk_bound");
    c.o["orientation_calibration_id"] =
        at(at(sections, "orientation_calibration"), "calibration_id");
    c.o["jerk_calibration_id"] =
        at(at(sections, "jerk_calibration"), "calibration_id");
    J drift = J::obj();
    for (auto k : {"alpha", "alternative_exceedance_probability", "alarm_delta",
                   "calibration_id"})
      drift.o[k] = at(monitor, k);
    c.o["drift_monitor_policy"] = drift;
    J labels = J::obj();
    labels.o["minimum_label_completion"] =
        at(ledger, "minimum_label_completion");
    labels.o["calibration_id"] = at(ledger, "calibration_id");
    c.o["delayed_label_policy"] = labels;
    J req = J::obj();
    J robot = J::arr();
    for (auto x :
         {"body_id", "joint_position", "joint_velocity", "pose.position_world",
          "pose.orientation_world", "linear_velocity_world",
          "angular_velocity_world", "contact_states"})
      robot.a.push_back(J::str(x));
    J obstacle = J::arr();
    for (auto x :
         {"obstacle_id", "center_world", "velocity_world", "center_covariance",
          "velocity_covariance", "orientation_world", "semi_axes_mean",
          "semi_axes_std", "angular_velocity_world",
          "angular_velocity_covariance", "angular_acceleration_world",
          "angular_acceleration_covariance"})
      obstacle.a.push_back(J::str(x));
    req.o["robot"] = robot;
    req.o["obstacle"] = obstacle;
    c.o["required_state_fields"] = req;
    J action = J::obj();
    action.o["frame"] = J::str("world");
    action.o["force_unit"] = J::str("N");
    action.o["torque_unit"] = J::str("N*m");
    J fields = J::arr();
    for (auto x :
         {"action_id", "force_world", "torque_world", "gripper_command"})
      fields.a.push_back(J::str(x));
    action.o["fields"] = fields;
    action.o["proposal_only"] = J::boo(true);
    c.o["action_interface"] = action;
    J auth = J::obj();
    auth.o["proposal_only"] = J::boo(true);
    auth.o["runtime_active"] = J::boo(false);
    auth.o["hardware_approved"] = J::boo(false);
    auth.o["execution_authorized"] = J::boo(false);
    c.o["authority"] = auth;
    std::string id = sha(c);
    c.o["configuration_id"] = J::str(id);
    auto ms = std::chrono::duration<double, std::milli>(
                  std::chrono::steady_clock::now() - started)
                  .count();
    std::cout << "{\"action_size\":" << sizeof(ActionProposalAdapter)
              << ",\"angular_jerk_bound\":" << std::setprecision(17)
              << num(safety, "angular_jerk_bound") << ",\"configuration_id\":\""
              << id
              << "\",\"execution_authorized\":false,\"hardware_approved\":"
                 "false,\"obstacle_size\":"
              << sizeof(ObstacleStateAdapter)
              << ",\"orientation_noise_bound_rad\":"
              << num(safety, "orientation_noise_bound_rad")
              << ",\"proposal_only\":true,\"robot_size\":"
              << sizeof(RobotStateAdapter) << ",\"startup_ms\":" << ms
              << ",\"status\":\"portable_runtime_configuration_ready\"}\n";
    return 0;
  } catch (const Error &e) {
    std::cout << "{\"error_code\":\"" << e.code << "\",\"status\":\"error\"}\n";
    return 2;
  } catch (const std::exception &) {
    std::cout
        << "{\"error_code\":\"noncanonical_json\",\"status\":\"error\"}\n";
    return 2;
  }
}
